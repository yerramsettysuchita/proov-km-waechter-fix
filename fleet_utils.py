"""Small helpers used by the nightly fleet report."""

KM_PER_MILE = 1.609344   # exact, by definition


def km_to_miles(km: float) -> float:
    """Convert kilometres to miles (used by the UK partner report)."""
    return km / KM_PER_MILE


def format_number(value: float) -> str:
    """Format a number with one decimal place."""
    return f"{value:.1f}"
