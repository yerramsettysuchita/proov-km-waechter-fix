"""Tests for the nightly fleet report in fleet_report.py."""

import pytest

from fleet_report import fleet_summary
from fleet_utils import km_to_miles

SAMPLE = [
    {"id": "VOS-4471", "odometer": 14900, "last_service_km": 0},
    {"id": "VOS-2210", "odometer": 48400, "last_service_km": 45000},
]


def test_summary_counts_due_cars():
    # Only VOS-4471 is nearly worn, so exactly one car is due.
    assert fleet_summary(SAMPLE)["due"] == 1


def test_summary_survives_a_car_with_no_reading():
    # VOS-7788 has no "last_service_km" (as in fleet_sample.json). The report must not crash,
    # must not count it as due, and must list it as unknown instead of folding it into the average.
    fleet = SAMPLE + [{"id": "VOS-7788", "odometer": 92000}]
    s = fleet_summary(fleet)
    assert s["count"] == 3
    assert s["due"] == 1
    assert s["unknown"] == ["VOS-7788"]
    assert s["average_wear"] == pytest.approx(fleet_summary(SAMPLE)["average_wear"])


def test_average_wear_is_not_floored():
    fleet = [
        {"id": "A", "odometer": 14900, "last_service_km": 0},
        {"id": "B", "odometer": 3000, "last_service_km": 0},
    ]
    # (99.33% + 20%) / 2 = 59.67%
    assert fleet_summary(fleet)["average_wear"] == pytest.approx(59.667, abs=0.001)


def test_empty_fleet_does_not_crash():
    assert fleet_summary([]) == {"count": 0, "due": 0, "average_wear": 0.0, "unknown": []}


def test_km_to_miles():
    # 100 km is 62.14 miles. The old code multiplied instead of dividing and said 160.9.
    assert km_to_miles(100) == pytest.approx(62.137, abs=0.001)
