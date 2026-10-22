from datetime import date, datetime, timedelta, timezone
import pytest

from ...models.proposal_model import ProposalModel
from ...models.timetable_model import CreateTimetableModel, TimetableModel
from ...models.unavailable_time_model import UnavailableTimeModel
from ..timetable_generator import generate_timetable, regenerate_timetable
from ..conversion import parse_utc_datetime

# Sample proposal models for testing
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


@pytest.mark.parametrize(
    "create_timetable, expected_timetable",
    [
        (
            CreateTimetableModel(
                start_date="2023-10-01",
                end_date="2023-10-03",
                is_public="Yes",
                proposals=PROPOSAL_MODELS[:2],
                created_by="tester",
                csv_filenames=["sample.csv"],
            ),
            TimetableModel(
                id=1,
                name="Test Timetable 1",
                start_date="2023-10-01",
                end_date="2023-10-03",
                is_public="Yes",
                proposals=PROPOSAL_MODELS[:2],
                created_by="tester",
                csv_filenames=["sample.csv"],
                date_created="2023-01-01T00:00:00",
                date_modified="2023-01-01T00:00:00",
            ),
        ),
        (
            CreateTimetableModel(
                start_date="2023-09-05",
                end_date="2023-09-05",
                proposals=[],
                created_by="tester",
                csv_filenames=["sample2.csv"],
            ),
            TimetableModel(
                id=1,
                name="Test Timetable 1",
                start_date="2023-09-05",
                end_date="2023-09-05",
                proposals=[],
                created_by="tester",
                csv_filenames=["sample2.csv"],
                date_created="2023-01-01T00:00:00",
                date_modified="2023-01-01T00:00:00",
            ),
        ),
    ],
)
def test_generate_timetable(
    create_timetable: CreateTimetableModel, expected_timetable: TimetableModel
):
    """Tests the generate_timetable function to ensure it produces the expected timetable structure.

    Args:
        create_timetable (CreateTimetableModel): The model containing the start and end dates along with proposals.
        expected_timetable (TimetableModel): The timetable structure expected from generation.
    """
    timetable_id = 1
    timetable_name = "Test Timetable 1"

    # Generate the timetable using the function under test
    generated_timetable = generate_timetable(
        timetable_id,
        timetable_name,
        create_timetable,
    )

    # Assertions to verify the generated timetable matches expectations
    assert generated_timetable.id == timetable_id
    assert generated_timetable.name == timetable_name
    assert generated_timetable.start_date == create_timetable.start_date
    assert generated_timetable.end_date == create_timetable.end_date
    assert generated_timetable.is_public == create_timetable.is_public
    assert isinstance(generated_timetable.proposals, list)
    assert len(generated_timetable.proposals) == len(expected_timetable.proposals)

    # Check that all fields are the same except for scheduled_start_datetime
    for gen_prop, exp_prop in zip(
        generated_timetable.proposals, expected_timetable.proposals
    ):
        for field in ProposalModel.model_fields.keys():
            if field == "scheduled_start_datetime":
                continue  # Allow differences in scheduled_start_datetime

            gen_val = getattr(gen_prop, field)
            exp_val = getattr(exp_prop, field)

            # Compare strings case-insensitively
            if isinstance(gen_val, str) and isinstance(exp_val, str):
                assert gen_val.lower() == exp_val.lower()

            # Compare lists element-wise
            elif isinstance(gen_val, list) and isinstance(exp_val, list):
                assert len(gen_val) == len(exp_val)
                for a, b in zip(gen_val, exp_val):
                    # strings inside list
                    if isinstance(a, str) and isinstance(b, str):
                        assert a.lower() == b.lower()
                    else:
                        assert a == b

            # Simple equality for everything else
            elif field != "build_time":
                assert gen_val == exp_val


def test_generate_timetable_returns_unavailable_times():
    """Tests that the unavailable times passed in are carried through to the generated timetable."""
    unavailable_times = [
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

    create_timetable = CreateTimetableModel(
        start_date="2023-10-01",
        end_date="2023-10-03",
        proposals=PROPOSAL_MODELS,
        unavailable_times=unavailable_times,
        created_by="tester",
        csv_filenames=["sample.csv"],
    )
    generated_timetable = generate_timetable(1, "Test Timetable", create_timetable)

    assert len(generated_timetable.unavailable_times) == len(unavailable_times)
    for generated, expected in zip(
        generated_timetable.unavailable_times, unavailable_times
    ):
        assert generated.start_datetime == expected.start_datetime
        assert generated.end_datetime == expected.end_datetime
        assert generated.label == expected.label


def test_generate_timetable_respects_unavailable_times():
    """
    Tests that no scheduled proposal overlaps an unavailable time block.

    Uses a wide unavailable window so that any observation placed inside it is a
    clear constraint violation, regardless of which proposals the GA happens to pick.
    """
    unavailable_times = [
        UnavailableTimeModel(
            start_datetime="2023-10-02T00:00:00Z",
            end_datetime="2023-10-02T23:59:00Z",
            label="Full Day Outage",
        ),
    ]

    create_timetable = CreateTimetableModel(
        start_date="2023-10-01",
        end_date="2023-10-03",
        proposals=PROPOSAL_MODELS,
        unavailable_times=unavailable_times,
        created_by="tester",
        csv_filenames=["sample.csv"],
    )
    generated_timetable = generate_timetable(1, "Test Timetable", create_timetable)

    blocked_start = parse_utc_datetime(unavailable_times[0].start_datetime)
    blocked_end = parse_utc_datetime(unavailable_times[0].end_datetime)

    for proposal in generated_timetable.proposals:
        if not proposal.scheduled_start_datetime.strip():
            continue

        obs_start = parse_utc_datetime(proposal.scheduled_start_datetime)
        obs_end = obs_start + timedelta(seconds=int(proposal.simulated_duration))

        assert not (obs_start < blocked_end and obs_end > blocked_start), (
            f"Proposal {proposal.proposal_id} scheduled at {obs_start} - {obs_end} "
            f"overlaps unavailable block {blocked_start} - {blocked_end}"
        )


@pytest.mark.parametrize(
    "timetable",
    [
        TimetableModel(
            id=1,
            name="Test Timetable 1",
            start_date="2023-10-01",
            end_date="2023-10-31",
            proposals=PROPOSAL_MODELS[1:],
            created_by="tester",
            csv_filenames=["sample.csv"],
            date_created="2023-01-01T00:00:00",
            date_modified="2023-01-01T00:00:00",
        ),
        TimetableModel(
            id=2,
            name="Test Timetable 2",
            start_date="2024-11-01",
            end_date="2024-11-30",
            proposals=PROPOSAL_MODELS,
            unavailable_times=[
                UnavailableTimeModel(
                    start_datetime="2024-11-06T06:00:00Z",
                    end_datetime="2024-11-06T07:00:00Z",
                    label="SARAO Flight",
                ),
            ],
            created_by="tester",
            csv_filenames=["sample2.csv"],
            date_created="2023-01-01T00:00:00",
            date_modified="2023-01-01T00:00:00",
        ),
        TimetableModel(
            id=3,
            name="Test Timetable 3",
            start_date="2023-12-01",
            end_date="2023-12-15",
            proposals=[],
            created_by="tester",
            csv_filenames=["sample3.csv"],
            date_created="2023-01-01T00:00:00",
            date_modified="2023-01-01T00:00:00",
        ),
    ],
)
def test_regenerate_timetable(timetable: TimetableModel):
    """Tests the regenerate_timetable function to ensure it produces the expected timetable structure.

    Args:
        timetable (TimetableModel): The initial timetable model containing the details for regeneration.
    """
    regenerated_timetable: TimetableModel = regenerate_timetable(timetable)

    # Assertions to verify the regenerated timetable matches expectations
    assert regenerated_timetable.id == timetable.id
    assert regenerated_timetable.name == timetable.name
    assert regenerated_timetable.start_date == timetable.start_date
    assert regenerated_timetable.end_date == timetable.end_date
    assert regenerated_timetable.is_public == timetable.is_public
    assert isinstance(regenerated_timetable.proposals, list)

    # Unavailable times must survive a regeneration unchanged
    assert len(regenerated_timetable.unavailable_times) == len(
        timetable.unavailable_times
    )

    # Count empty scheduled_start_datetime in both original and regenerated timetables
    original_empty_count = sum(
        1 for proposal in timetable.proposals if proposal.scheduled_start_datetime == ""
    )
    regenerated_empty_count = sum(
        1
        for proposal in regenerated_timetable.proposals
        if proposal.scheduled_start_datetime == ""
    )

    # Assert that the regenerated timetable has fewer empty scheduled times
    assert regenerated_empty_count <= original_empty_count
