import json
import pytest
from unittest.mock import Mock, patch
from fastapi.encoders import jsonable_encoder
from fastapi.testclient import TestClient
from ..main import app, router_url_prefix
from ..dependencies import get_current_user
from ..db import document_to_timetable_model
from .. import db
from ..models.proposal_model import ProposalModel
from app.models.proposal import Proposal
from ..models.timetable_model import CreateTimetableModel, TimetableModel
from ..models.unavailable_time_model import UnavailableTimeModel
from app.models.unavailable_time import UnavailableTime
from datetime import datetime, time
import app.ga.main as ga_main
from katmlutils.utils import BUILD_DURATION

PROPOSAL_MODELS: list[ProposalModel] = [
    ProposalModel(
        id="20230110085746",
        description="Enhance Instrument Calibration",
        proposal_id="RSA-202110141-DC-50",
        owner_email="abcd@pytest.com",
        instrument_product="c1234M4k",
        instrument_integration_time="11",
        instrument_band="s",
        instrument_pool_resources="3KzWvP",
        instrument_center_freq="123Hz",
        lst_start="16:00",
        lst_start_end="19:44",
        simulated_duration="10800",
        night_obs="Yes",
        avoid_sunrise_sunset="No",
        minimum_antennas="72",
        general_comments="Improve instrument calibration for improved accuracy.",
        scheduled_start_datetime="",
        preferred_dates_start_date=[],
        preferred_dates_end_date=[],
        build_time=3600,
    ),
    ProposalModel(
        id="20230110085749",
        description="Enhance Data Visualization",
        proposal_id="SCI-20214615-DC-12",
        owner_email="real@py.ac.za",
        instrument_product="c84Mk",
        instrument_integration_time="15",
        instrument_band="l",
        instrument_pool_resources="pRg3Kz",
        instrument_center_freq="123Hz",
        lst_start="22:00",
        lst_start_end="23:44",
        simulated_duration="2468",
        night_obs="Yes",
        avoid_sunrise_sunset="No",
        minimum_antennas="100",
        general_comments="Improve data visualization for better insights.",
        scheduled_start_datetime="",
        preferred_dates_start_date=[],
        preferred_dates_end_date=[],
        build_time=3600,
    ),
    ProposalModel(
        id="20230110085747",
        description="Integrate with External Data Server",
        proposal_id="RSA-201007534-BS-31",
        owner_email="hansi@flick.com",
        instrument_product="c856M4k",
        instrument_integration_time="10",
        instrument_band="l",
        instrument_pool_resources="wKo3Q6",
        instrument_center_freq="123Hz",
        lst_start="18:00",
        lst_start_end="21:44",
        simulated_duration="8200",
        night_obs="Yes",
        avoid_sunrise_sunset="Yes",
        minimum_antennas="80",
        general_comments="Integrate with external data server for improved data processing.",
        scheduled_start_datetime="",
        preferred_dates_start_date=[],
        preferred_dates_end_date=[],
        build_time=3600,
    ),
]

UNAVAILABLE_TIMES: list[UnavailableTimeModel] = [
    UnavailableTimeModel(
        start_datetime="2023-10-02T06:00:00Z",
        end_datetime="2023-10-02T07:00:00Z",
        label="SKAO Flight",
    ),
    UnavailableTimeModel(
        start_datetime="2023-10-02T14:00:00Z",
        end_datetime="2023-10-02T15:00:00Z",
        label="SKAO Flight",
    ),
]

GA_UNAVAILABLE_BLOCK: UnavailableTime = UnavailableTime(
    start_datetime=datetime(2026, 8, 12, 6, 0, 0),
    end_datetime=datetime(2026, 8, 12, 7, 0, 0),
    label="Flight",
)

def create_test_proposal(pid: int) -> Proposal:
    """Helper to create a flexible, constraint-free proposal for timeline testing."""
    return Proposal(
        id=pid,
        description="Test Obs",
        proposal_id=f"SCI-{pid}",
        owner_email="test@test.com",
        instrument_product="cband",
        instrument_integration_time=8.0,
        instrument_band="L",
        instrument_pool_resources="pool1",
        instrument_center_freq="1.28GHz",
        lst_start_time=time(0, 0),
        lst_start_end_time=time(23, 59),
        simulated_duration=1800,  # 30 minutes
        night_obs=False,
        avoid_sunrise_sunset=False,
        minimum_antennas=40,
        general_comments="",
    )

@pytest.mark.parametrize(
    "start_datetime, end_datetime, expected_scheduled, expected_total_build_time",
    [
        # Both proposals (same config) fit before the unavailable time block, so only the first needs a build block.
        (
            datetime(2026, 8, 12, 4, 0, 0),
            datetime(2026, 8, 12, 6, 0, 0),
            2,
            BUILD_DURATION,
        ),
        # One before the unavailable block, one after, here the block forces a build block on the second even though the configuration has not changed.
        (
            datetime(2026, 8, 12, 5, 0, 0),
            datetime(2026, 8, 12, 9, 0, 0),
            2,
            2 * BUILD_DURATION,
        ),
        # After the unavailable block there is room for the observation but not for its mandatory build block, so the second proposal stays unscheduled.
        (
            datetime(2026, 8, 12, 5, 0, 0),
            datetime(2026, 8, 12, 7, 45, 0),
            1,
            BUILD_DURATION,
        ),
    ],
)
def test_build_block_required_after_unavailable_time(
    start_datetime: datetime,
    end_datetime: datetime,
    expected_scheduled: int,
    expected_total_build_time: int,
):
    """
    Tests that the first proposal scheduled after an unavailable block always gets a build block.

    Args:
        start_datetime (datetime): Start of the range to fill.
        end_datetime (datetime): End of the range to fill.
        expected_scheduled (int): Expected number of scheduled proposals.
        expected_total_build_time (int): Expected sum of build time across them.
    """
    proposals = [
        create_test_proposal(pid)
        for pid in range(1, 3)
    ]

    with patch("app.ga.main.UNAVAILABLE_TIMES", [GA_UNAVAILABLE_BLOCK]), \
         patch("app.ga.main.random.random", return_value=1.0), \
         patch.object(Proposal, "all_constraints_met", return_value=True), \
         patch(
             "app.ga.main.get_global_vars",
             return_value=(start_datetime.date(), end_datetime.date(), [], False),
         ):
        individual = ga_main.Individual(schedules=proposals)
        individual._fill_timeline(start_datetime, end_datetime)

    scheduled = [p for p in individual.schedules if p.scheduled_start_datetime is not None]
    total_build_time = sum(p.build_time for p in scheduled)

    assert len(scheduled) == expected_scheduled, (
        f"Expected {expected_scheduled} scheduled proposals, got {len(scheduled)}"
    )
    assert total_build_time == expected_total_build_time, (
        f"Expected total build time of {expected_total_build_time}s, got {total_build_time}s"
    )

def make_timetable(
    timetable_id: int, create_model: CreateTimetableModel
) -> TimetableModel:
    """
    Helper function to create a TimetableModel from a CreateTimetableModel for testing purposes.

    Args:
        timetable_id (int): The ID to assign to the new timetable.
        create_model (CreateTimetableModel): The model containing the fields to populate the timetable with.

    Returns:
        TimetableModel: A new timetable model with the specified ID and fields from the create model
    """
    return TimetableModel(
        id=timetable_id,
        name="Test",
        start_date=create_model.start_date,
        end_date=create_model.end_date,
        is_public=create_model.is_public,
        proposals=create_model.proposals,
        unavailable_times=create_model.unavailable_times,
        scheduling_method=create_model.scheduling_method,
        created_by=create_model.created_by,
        source=create_model.source,
        date_created="2023-01-01T00:00:00",
        date_modified="2023-01-01T00:00:00",
    )


@pytest.mark.parametrize(
    "source_fields, expected",
    [
        ({"csv_filename": "sample.csv"}, "sample.csv"),
        ({"csv_filenames": ["one.csv", "two.csv"]}, "one.csv, two.csv"),
        ({"source": "OPT query", "csv_filename": "old.csv"}, "OPT query"),
    ],
)
def test_document_to_timetable_source(source_fields: dict, expected: str):
    """Read legacy CSV metadata without replacing the current source."""
    document = {
        "id": 1, "name": "Test", "start_date": "2026-12-02",
        "end_date": "2026-12-02", "proposals": [], **source_fields,
    }
    timetable = document_to_timetable_model(document)
    assert timetable.source == expected
    assert "csv_filename" not in timetable.model_dump()
    assert "csv_filenames" not in timetable.model_dump()


@pytest.mark.parametrize(
    "operation, arguments",
    [
        (db.rename_timetable, (1, "Renamed")),
        (db.update_timetable_visibility, (1, "Yes")),
        (db.delete_timetable, (1,)),
    ],
)
def test_mutations_return_legacy_source(operation, arguments: tuple, monkeypatch):
    """Normalize old source metadata in mutation responses as well as reads."""
    document = {
        "id": 1, "name": "Test", "start_date": "2026-12-02",
        "end_date": "2026-12-02", "proposals": [], "csv_filename": "sample.csv",
    }
    collection = Mock()
    collection.find_one_and_update.return_value = document
    collection.find_one_and_delete.return_value = document
    monkeypatch.setattr(db, "timetable_collection", collection)
    assert operation(*arguments).source == "sample.csv"


@pytest.fixture(autouse=True)
def mock_db():
    """
    Mocks the db module for all tests to avoid touching MongoDB.

    Args:
        None

    Returns:
        MagicMock: A mock of the db module with side effects to simulate in-memory storage of timetables.
    """
    store: dict[int, TimetableModel | None] = {}
    next_id = [1]

    def get_next_timetable_id() -> int:
        timetable_id = next_id[0]
        next_id[0] += 1
        store[timetable_id] = None  # reserve the id
        return timetable_id

    def replace_timetable(timetable_id: int, timetable: TimetableModel):
        if timetable_id not in store:
            return None
        store[timetable_id] = timetable
        return timetable

    def add_timetable(timetable: TimetableModel):
        store[timetable.id] = timetable
        return timetable

    def rename_timetable(timetable_id: int, name: str):
        timetable = store.get(timetable_id)
        if timetable is None:
            return None
        renamed = TimetableModel(**{**timetable.model_dump(), "name": name})
        store[timetable_id] = renamed
        return renamed

    with patch("app.main.db") as db_mock:
        db_mock.get_timetables.side_effect = lambda _created_by: [
            t for t in store.values() if t is not None
        ]
        db_mock.get_timetable.side_effect = lambda tid, _created_by=None: store.get(tid)
        db_mock.get_next_timetable_id.side_effect = get_next_timetable_id
        db_mock.check_timetable_exists.side_effect = (
            lambda tid: store.get(tid) is not None
        )
        db_mock.add_timetable.side_effect = add_timetable
        db_mock.delete_timetable.side_effect = lambda tid: store.pop(tid, None)
        db_mock.rename_timetable.side_effect = rename_timetable
        db_mock.replace_timetable.side_effect = replace_timetable
        yield db_mock


@pytest.fixture(autouse=True)
def mock_authenticated_user():
    app.dependency_overrides[get_current_user] = lambda: {
        "id": "test-user",
        "name": "Test User",
        "roles": [
            "timetable-read",
            "timetable-create",
            "timetable-update",
            "timetable-delete",
        ],
    }
    yield
    app.dependency_overrides.pop(get_current_user, None)


@pytest.mark.parametrize(
    "create_timetable_json",
    [
        json.dumps(
            {
                "start_date": "2023-10-01",
                "end_date": "2023-10-31",
                "scheduling_method": "genetic_algorithm",
                "created_by": "tester",
                "source": "sample.csv",
                "proposals": jsonable_encoder(PROPOSAL_MODELS[:2]),
                "unavailable_times": [],
            }
        ),
        json.dumps(
            {
                "start_date": "2024-11-01",
                "end_date": "2024-11-30",
                "scheduling_method": "genetic_algorithm",
                "created_by": "tester",
                "source": "sample2.csv",
                "proposals": jsonable_encoder(PROPOSAL_MODELS),
                "unavailable_times": [],
            }
        ),
        json.dumps(
            {
                "start_date": "2023-12-01",
                "end_date": "2023-12-15",
                "scheduling_method": "genetic_algorithm",
                "created_by": "tester",
                "source": "sample3.csv",
                "proposals": jsonable_encoder([]),
                "unavailable_times": [],
            }
        ),
        # With unavailable times supplied
        json.dumps(
            {
                "start_date": "2023-10-01",
                "end_date": "2023-10-03",
                "scheduling_method": "genetic_algorithm",
                "created_by": "tester",
                "source": "sample3.csv",
                "proposals": jsonable_encoder(PROPOSAL_MODELS[:2]),
                "unavailable_times": jsonable_encoder(UNAVAILABLE_TIMES),
            }
        ),
    ],
)
def test_create_timetable(create_timetable_json: str):
    """Tests that creating a timetable returns a valid TimetableModel with correct fields."""
    with TestClient(app) as client:
        response = client.post(
            router_url_prefix,
            content=create_timetable_json,
            headers={"Content-Type": "application/json"},
        )
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, dict)

        required_keys = TimetableModel.model_fields.keys()
        assert all(key in data.keys() for key in required_keys)

        parsed = json.loads(create_timetable_json)
        assert data["start_date"] == parsed["start_date"]
        assert data["end_date"] == parsed["end_date"]
        assert data["is_public"] == parsed["is_public"]
        assert data["created_by"] == parsed["created_by"]
        assert data["source"] == parsed["source"]
        assert len(data["proposals"]) == len(parsed["proposals"])
        assert len(data["unavailable_times"]) == len(parsed["unavailable_times"])


def test_get_timetables():
    """Tests that all created timetables are returned correctly."""
    timetables_to_create = [
        CreateTimetableModel(
            start_date="2023-10-01",
            end_date="2023-10-31",
            proposals=PROPOSAL_MODELS[:2],
            created_by="tester",
            source="sample.csv",
        ),
        CreateTimetableModel(
            start_date="2024-11-01",
            end_date="2024-11-30",
            proposals=PROPOSAL_MODELS,
            unavailable_times=UNAVAILABLE_TIMES,
            created_by="tester",
            source="sample2.csv",
        ),
        CreateTimetableModel(
            start_date="2023-12-01",
            end_date="2023-12-15",
            proposals=[],
            created_by="tester",
            source="sample3.csv",
        ),
    ]

    with TestClient(app) as client:
        for create_timetable in timetables_to_create:
            response = client.post(
                router_url_prefix, json=jsonable_encoder(create_timetable)
            )
            assert response.status_code == 200

        response = client.get(router_url_prefix)
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, list)
        assert len(data) == len(timetables_to_create)

        required_keys = TimetableModel.model_fields.keys()
        for item in data:
            assert isinstance(item, dict)
            assert all(key in item.keys() for key in required_keys)


@pytest.mark.parametrize(
    "timetable_id",
    [
        0,  # does not exist
        1,
        3,
        15,  # does not exist
    ],
)
def test_delete_timetable(timetable_id: int):
    """Tests deleting timetables including non-existent IDs."""
    timetables_to_create = [
        CreateTimetableModel(
            start_date="2023-10-01",
            end_date="2023-10-31",
            proposals=PROPOSAL_MODELS[:2],
            created_by="tester",
            source="sample.csv",
        ),
        CreateTimetableModel(
            start_date="2024-11-01",
            end_date="2024-11-30",
            proposals=PROPOSAL_MODELS,
            created_by="tester",
            source="sample2.csv",
        ),
        CreateTimetableModel(
            start_date="2023-12-01",
            end_date="2023-12-15",
            proposals=[],
            created_by="tester",
            source="sample3.csv",
        ),
    ]

    with TestClient(app) as client:
        for create_timetable in timetables_to_create:
            response = client.post(
                router_url_prefix, json=jsonable_encoder(create_timetable)
            )
            assert response.status_code == 200

        response = client.get(router_url_prefix)
        assert response.status_code == 200
        assert len(response.json()) == len(timetables_to_create)

        delete_response = client.delete(f"{router_url_prefix}{timetable_id}")
        assert delete_response.status_code == 200

        if delete_response.json() is not None:
            required_keys = TimetableModel.model_fields.keys()
            assert all(key in delete_response.json().keys() for key in required_keys)

            response_after = client.get(router_url_prefix)
            assert response_after.status_code == 200
            updated_data = response_after.json()
            assert len(updated_data) == len(timetables_to_create) - 1
            assert all(t["id"] != timetable_id for t in updated_data)
