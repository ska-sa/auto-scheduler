from datetime import date, time, datetime, timedelta
from unittest.mock import patch, MagicMock
from ...shared.lst_window_utilization import calculate_lst_windows_utilization
from ...model import ProposalModel, TimetableModel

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
        build_time=3600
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
        build_time=3600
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
        build_time=3600
    ),
]

@pytest.mark.parametrize(
    "create_timetable_json", [
    ]
)
te
