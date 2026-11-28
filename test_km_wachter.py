"""Tests for the service-due rule in km_wachter.py."""

import pytest

import km_wachter
from config_loader import get_int, load_settings
from km_wachter import car_wear, needs_service, wear_percent


def test_almost_due_car_is_flagged():
    # A car at 14,900 of its 15,000 km window is about 99% worn and MUST be flagged.
    assert needs_service({"id": "VOS-4471", "odometer": 14900, "last_service_km": 0}) is True


def test_missing_reading_is_not_treated_as_zero():
    # A car with NO last-service reading must not be treated as fully worn.
    assert needs_service({"id": "VOS-7788", "odometer": 92000}) is False


def test_wear_percent_uses_true_division():
    assert wear_percent(14900, 15000) == pytest.approx(99.333, abs=0.001)
    assert wear_percent(7500, 15000) == pytest.approx(50.0)
    assert wear_percent(0, 15000) == 0


def test_car_wear_is_unknown_without_a_reading():
    assert car_wear({"id": "VOS-7788", "odometer": 92000}) is None
    assert car_wear({"id": "VOS-2210", "odometer": 48400, "last_service_km": 45000}) == pytest.approx(22.667, abs=0.001)


@pytest.mark.parametrize(("km_since", "due"), [(11999, False), (12000, True), (12001, True)])
def test_flag_threshold_is_exactly_80_percent(km_since, due):
    # 80% of 15,000 km is 12,000 km: one km short is not due, 12,000 is.
    car = {"id": "X", "odometer": 50000 + km_since, "last_service_km": 50000}
    assert needs_service(car) is due


def test_rules_match_settings_cfg():
    # settings.cfg says "keep them identical, always". This test enforces it.
    settings = load_settings()
    assert km_wachter.SERVICE_INTERVAL_KM == get_int(settings, "service_interval_km", -1) == 15000
    assert km_wachter.WARN_AT_PERCENT == get_int(settings, "warn_at_percent", -1) == 80
