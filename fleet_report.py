"""Prints the nightly fleet-health summary for Vossberg Mobility."""

import json
import sys
from collections.abc import Sequence
from statistics import fmean
from typing import Any

from config_loader import load_settings
from fleet_utils import format_number, km_to_miles
from km_wachter import Car, car_wear, needs_service
from log_util import flush_log, log


def fleet_summary(fleet: Sequence[Car]) -> dict[str, Any]:
    """Count the cars and the cars due for service, and average their wear.

    Cars with no last-service reading are listed under "unknown" and left out of the
    average, because their wear cannot be computed.
    """
    wears = [car_wear(car) for car in fleet]
    known = [w for w in wears if w is not None]
    return {
        "count": len(fleet),
        "due": sum(1 for car in fleet if needs_service(car)),
        "average_wear": fmean(known) if known else 0.0,
        "unknown": [car["id"] for car, w in zip(fleet, wears) if w is None],
    }


def print_report(fleet: Sequence[Car]) -> None:
    """Print the nightly report and append its title line to the log file."""
    settings = load_settings()
    log(settings.get("report_title", "Nightly fleet report"))
    s = fleet_summary(fleet)
    print(f"Fleet: {s['count']} cars")
    print(f"Due for service: {s['due']}")
    print(f"Average wear: {s['average_wear']:.1f}%")
    if s["unknown"]:
        print(f"No last-service reading (check the data): {', '.join(s['unknown'])}")
    total_km = sum(car["odometer"] for car in fleet)
    # The partner garage in England wants the distance in miles (since 2015).
    print(f"Fleet distance: {format_number(km_to_miles(total_km))} miles")
    flush_log(settings.get("log_file", "km_wachter.log"))


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "fleet_sample.json"
    with open(path, encoding="utf-8") as f:
        print_report(json.load(f))
