PHASE_UP_DURATION = 15 * 60  # Seconds.


def requires_phase_up(instrument_product: str) -> bool:
    """Check whether the current observation's product requires phase-up.

    Args:
        instrument_product (str): The instrument product used by the observation.

    Returns:
        bool: True if the product starts with "bc", otherwise False.
    """
    return instrument_product.startswith("bc")
