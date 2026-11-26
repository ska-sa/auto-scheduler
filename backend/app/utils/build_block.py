from ..models.proposal import Proposal
from ..models.proposal_model import ProposalModel


def requires_build(
    previous: Proposal | ProposalModel | None,
    current: Proposal | ProposalModel | None,
) -> bool:
    """Check whether the observation needs a build before it can start.

    Args:
        previous (Proposal | ProposalModel | None): The previous observation, or None at the start of scheduling or after unavailable time.
        current (Proposal | ProposalModel | None): The observation to schedule, or None when its configuration is unknown.

    Returns:
        bool: True if a configuration is unknown or the build settings differ.
    """
    if previous is None or current is None:
        return True

    # TODO: Explore subset matching or smarter build recalculation after the schedule is finalised.
    return (
        previous.instrument_product != current.instrument_product
        or previous.instrument_band != current.instrument_band
        or previous.instrument_center_freq != current.instrument_center_freq
        or float(previous.instrument_integration_time) != float(current.instrument_integration_time)
        or {resource.strip() for resource in previous.instrument_pool_resources.split(",") if resource.strip()}
        != {resource.strip() for resource in current.instrument_pool_resources.split(",") if resource.strip()}
    )
