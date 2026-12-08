from app import db

from ..models.resources import ResourceAvailability


def available_resources() -> ResourceAvailability:
    instrument_resources = [
        'APSUSE',
        'BLUSE',
        'CBF',
        'FBFUSE',
        'TUSE',
        'PTUSE',
        'SDP',
        'X089', 'E017', 'E018', 'E107', 'E110',
        'E115', 'E116', 'E117', 'E118', 'E119', 'E121'
    ]

    minimum_antennas = 58

    instrument_band = ['l', 's', 'u']

    return {
        "instrument_pool_resources": instrument_resources,
        "minimum_antennas": minimum_antennas,
        "instrument_band": instrument_band
    }

def update_resource_defaults(configuration) -> ResourceAvailability:
    resource_defaults_collection = db['resource_defaults']
    resource_defaults_collection.update_one(
        {"type": "resource_defaults"},
        {
            "$set": configuration.model_dump()
        },
        upsert=True,
    )

    return {
        "message": "Resource defaults saved successfully",
        "configuration": configuration,
    }