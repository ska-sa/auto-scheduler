import json
import pytest
from fastapi.encoders import jsonable_encoder
from fastapi.testclient import TestClient
from main import app, timetables, router_url_prefix
from model import CreateTimetableModel, TimetableModel, ProposalModel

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

@pytest.fixture(autouse=True)
def clear_timetables():
    """Clear timetables before each test."""
    timetables.clear()

@pytest.fixture(autouse=True)
def clear_timetables():
    """Clear timetables before each test."""
    timetables.clear()

@pytest.mark.parametrize("create_timetable_json", [
    json.dumps({
        "start_date": "2023-10-01",
        "end_date": "2023-10-31",
        "proposals": jsonable_encoder(PROPOSAL_MODELS[:2])
    }),
    json.dumps({
        "start_date": "2024-11-01",
        "end_date": "2024-11-30",
        "proposals": jsonable_encoder(PROPOSAL_MODELS)
    }),
    json.dumps({
        "start_date": "2023-12-01",
        "end_date": "2023-12-15",
        "proposals": jsonable_encoder([])
    })
])
def test_create_timetable(create_timetable_json: str):
    """Tests the creation of a new timetable."""
    with TestClient(app) as client:
        response = client.post(router_url_prefix, content=create_timetable_json, headers={"Content-Type": "application/json"})
        assert response.status_code == 200
        
        data = response.json()
        
        # Check that the response is an object of TimetableModel
        assert isinstance(data, dict)
        
        # Check that TimetableModel fields are present
        required_keys = TimetableModel.model_fields.keys()
        assert all(key in data.keys() for key in required_keys)
        
        # Validate the values returned
        assert data["start_date"] == json.loads(create_timetable_json)["start_date"]
        assert data["end_date"] == json.loads(create_timetable_json)["end_date"]
        assert len(data["proposals"]) == len(json.loads(create_timetable_json)["proposals"])


def test_get_timetables():
    """Tests retrieving all timetables."""
    # Define a list of timetables to create
    timetables_to_create = [
        CreateTimetableModel(
            start_date="2023-10-01",
            end_date="2023-10-31",
            proposals=PROPOSAL_MODELS[:2]
        ),
        CreateTimetableModel(
            start_date="2024-11-01",
            end_date="2024-11-30",
            proposals=PROPOSAL_MODELS
        ),
        CreateTimetableModel(
            start_date="2023-12-01",
            end_date="2023-12-15",
            proposals=[]
        )
    ]
    
    with TestClient(app) as client:
        # Post each timetable to the API
        for create_timetable in timetables_to_create:
            response = client.post(router_url_prefix, json=create_timetable.model_dump())
            assert response.status_code == 200  # Ensure each post is successful

        # Retrieve all timetables
        response = client.get(router_url_prefix)
        assert response.status_code == 200
        
        data = response.json()
        
        # Check that the response is a list
        assert isinstance(data, list)
        
        # Check that all items in the list are of type TimetableModel and contain required keys
        for item in data:
            assert isinstance(item, dict)
            required_keys = TimetableModel.model_fields.keys()
            assert all(key in item.keys() for key in required_keys)
        
        # Check that the number of timetables matches
        assert len(data) == len(timetables_to_create)

def test_update_timetable():
    """Tests updating an existing timetable."""
    # Create and post a timetable
    initial_timetable = CreateTimetableModel(
        start_date="2023-10-01",
        end_date="2023-10-31",
        proposals=PROPOSAL_MODELS[:2]
    )

    with TestClient(app) as client:
        # Post the initial timetable
        response = client.post(router_url_prefix, json=initial_timetable.model_dump())
        assert response.status_code == 200
        created_timetable = response.json()
        
        updated_timetable = created_timetable
        updated_timetable["start_date"] = "2023-11-01"
        updated_timetable["end_date"] = "2023-11-30"

        # PUT request to update the timetable
        update_response = client.put(f"{router_url_prefix}{created_timetable['id']}", json=updated_timetable)
        assert update_response.status_code == 200
        
        updated_data = update_response.json()
        # Check that TimetableModel fields are present
        required_keys = TimetableModel.model_fields.keys()
        assert all(key in updated_data.keys() for key in required_keys)
        
@pytest.mark.parametrize("timetable_id", [
    (0), # Does not exist
    (1),
    (3),
    (15) # Does not exist
])
def test_delete_timetable(timetable_id: int):
    """Tests deleting existing timetables."""
    
    # Create and post a list of timetables
    timetables_to_create = [
        CreateTimetableModel(
            start_date="2023-10-01",
            end_date="2023-10-31",
            proposals=PROPOSAL_MODELS[:2]
        ),
        CreateTimetableModel(
            start_date="2024-11-01",
            end_date="2024-11-30",
            proposals=PROPOSAL_MODELS
        ),
        CreateTimetableModel(
            start_date="2023-12-01",
            end_date="2023-12-15",
            proposals=[]
        )
    ]

    with TestClient(app) as client:
        # Post each timetable to the API
        for create_timetable in timetables_to_create:
            response = client.post(router_url_prefix, json=create_timetable.model_dump())
            assert response.status_code == 200
        
        # Retrieve all timetables to get their IDs
        response = client.get(router_url_prefix)
        assert response.status_code == 200
        data = response.json()
        
        # Check that we have the expected number of timetables
        assert len(data) == len(timetables_to_create)

        # Attempt to delete the timetable
        delete_response = client.delete(f"{router_url_prefix}{timetable_id}")
        assert delete_response.status_code == 200

        if delete_response.json() is not None:
            # If we expected a timetable to be returned, check its fields
            required_keys = TimetableModel.model_fields.keys()
            assert all(key in delete_response.json().keys() for key in required_keys)

            # Check that the deleted timetable is no longer in the list
            response_after_delete = client.get(router_url_prefix)
            assert response_after_delete.status_code == 200
            updated_data = response_after_delete.json()
            
            # Check the length after deletion
            assert len(updated_data) == len(timetables_to_create) - 1
            assert all(t["id"] != timetable_id for t in updated_data)
