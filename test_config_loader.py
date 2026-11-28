"""Tests for the settings.cfg reader in config_loader.py."""

import pytest

from config_loader import get_int, load_settings


def write_cfg(tmp_path, text):
    path = tmp_path / "settings.cfg"
    path.write_text(text, encoding="utf-8")
    return path


def test_real_settings_file_loads():
    settings = load_settings()
    assert settings["service_interval_km"] == "15000"
    assert settings["warn_at_percent"] == "80"


def test_value_containing_equals_sign_is_kept_whole(tmp_path):
    # The old parser split on every "=" and kept only the first piece: "Fleet A".
    path = write_cfg(tmp_path, "report_title = Fleet A = B\n")
    assert load_settings(path)["report_title"] == "Fleet A = B"


def test_misspelled_key_is_reported(tmp_path):
    path = write_cfg(tmp_path, "warn_at_procent = 50\n")
    with pytest.raises(ValueError, match="unknown setting 'warn_at_procent'"):
        load_settings(path)


def test_line_without_equals_sign_is_reported(tmp_path):
    path = write_cfg(tmp_path, "service_interval_km 15000\n")
    with pytest.raises(ValueError, match="expected 'key = value'"):
        load_settings(path)


def test_get_int_rejects_a_value_that_is_not_a_number():
    with pytest.raises(ValueError):
        get_int({"warn_at_percent": "8O"}, "warn_at_percent", 80)
    assert get_int({}, "warn_at_percent", 80) == 80
