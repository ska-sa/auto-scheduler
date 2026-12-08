from app import db

from ..models.resources import ResourceAvailability


def available_resources() -> ResourceAvailability:
    instrument_resources = [
        'APSUSE_1', 'APSUSE_2', 'APSUSE_3', 'APSUSE_4',
        'BLUSE_1', 'BLUSE_2', 'BLUSE_3', 'BLUSE_4',
        'CBF_1', 'CBF_2', 'CBF_3', 'CBF_4',
        'CBF_DEV_1', 'CBF_DEV_2', 'CBF_DEV_3', 'CBF_DEV_4',
        'CBF_PLUS_DEV_1', 'CBF_PLUS_DEV_2',
        'CBF_PLUS_DEV_3', 'CBF_PLUS_DEV_4',
        'FBFUSE_1', 'FBFUSE_2', 'FBFUSE_3', 'FBFUSE_4',
        'TUSE_1', 'TUSE_2', 'TUSE_3', 'TUSE_4',
        'PTUSE_1', 'PTUSE_2', 'PTUSE_3', 'PTUSE_4',
        'SDP_1', 'SDP_2', 'SDP_3', 'SDP_4',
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