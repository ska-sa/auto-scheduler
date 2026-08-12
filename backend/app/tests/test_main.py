import json
import pytest
from unittest.mock import patch
from fastapi.encoders import jsonable_encoder
from fastapi.testclient import TestClient
from ..main import app, router_url_prefix
from ..models.proposal_model import ProposalModel
from ..models.timetable_model import CreateTimetableModel, TimetableModel
from ..models.unavailable_time_model import UnavailableTimeModel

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
        proposals=create_model.proposals,
        unavailable_times=create_model.unavailable_times,
        scheduling_method=create_model.scheduling_method,
        created_by=create_model.created_by,
        csv_filename=create_model.csv_filename,
        date_created="2023-01-01T00:00:00",
        date_modified="2023-01-01T00:00:00",
    )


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
        db_mock.get_timetables.side_effect = lambda: [
            t for t in store.values() if t is not None
        ]
        db_mock.get_timetable.side_effect = lambda tid: store.get(tid)
        db_mock.get_next_timetable_id.side_effect = get_next_timetable_id
        db_mock.check_timetable_exists.side_effect = (
            lambda tid: store.get(tid) is not None
        )
        db_mock.add_timetable.side_effect = add_timetable
        db_mock.delete_timetable.side_effect = lambda tid: store.pop(tid, None)
        db_mock.rename_timetable.side_effect = rename_timetable
        db_mock.replace_timetable.side_effect = replace_timetable
        yield db_mock


@pytest.mark.parametrize(
    "create_timetable_json",
    [
        json.dumps(
            {
                "start_date": "2023-10-01",
                "end_date": "2023-10-31",
                "scheduling_method": "genetic_algorithm",
                "created_by": "tester",
                "csv_filename": "sample.csv",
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
                "csv_filename": "sample2.csv",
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
                "csv_filename": "sample3.csv",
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
                "csv_filename": "sample3.csv",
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
        assert data["created_by"] == parsed["created_by"]
        assert data["csv_filename"] == parsed["csv_filename"]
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
            csv_filename="sample.csv",
        ),
        CreateTimetableModel(
            start_date="2024-11-01",
            end_date="2024-11-30",
            proposals=PROPOSAL_MODELS,
            unavailable_times=UNAVAILABLE_TIMES,
            created_by="tester",
            csv_filename="sample2.csv",
        ),
        CreateTimetableModel(
            start_date="2023-12-01",
            end_date="2023-12-15",
            proposals=[],
            created_by="tester",
            csv_filename="sample3.csv",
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
            csv_filename="sample.csv",
        ),
        CreateTimetableModel(
            start_date="2024-11-01",
            end_date="2024-11-30",
            proposals=PROPOSAL_MODELS,
            created_by="tester",
            csv_filename="sample2.csv",
        ),
        CreateTimetableModel(
            start_date="2023-12-01",
            end_date="2023-12-15",
            proposals=[],
            created_by="tester",
            csv_filename="sample3.csv",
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
