"""KM-Waechter: decides when a Vossberg Mobility car needs a service."""

from collections.abc import Iterable, Mapping
from typing import Any

SERVICE_INTERVAL_KM = 15000
WARN_AT_PERCENT = 80

Car = Mapping[str, Any]


def wear_percent(km_since_service: float, interval: float) -> float:
    """Return how much of the service interval has been used, as a percentage."""
    return km_since_service / interval * 100


def car_wear(car: Car) -> float | None:
    """Return the car's wear percentage, or None if it has no last-service reading."""
    last = car.get("last_service_km")
    if last is None:
        return None
    return wear_percent(car["odometer"] - last, SERVICE_INTERVAL_KM)


def needs_service(car: Car) -> bool:
    """Return True if the car has used at least WARN_AT_PERCENT of its service interval.

    A car with no last-service reading is not flagged: its wear is unknown, not 100%.
    """
    pct = car_wear(car)
    return pct is not None and pct >= WARN_AT_PERCENT


def check_fleet(fleet: Iterable[Car]) -> list[str]:
    """Print and return the ids of the cars that are due for a service.

    Cars with no last-service reading are printed as a data warning, so they are not
    silently skipped.
    """
    flagged = []
    for car in fleet:
        if needs_service(car):
            flagged.append(car["id"])
            print(f"SERVICE DUE: {car['id']}")
        elif car_wear(car) is None:
            print(f"CHECK DATA: {car['id']} has no last-service reading")
    return flagged
