"""Reads settings.cfg: one `key = value` per line, `#` starts a comment."""

from pathlib import Path

# Found next to this file, so the nightly job works from any working directory.
SETTINGS_FILE = Path(__file__).with_name("settings.cfg")

KNOWN_KEYS = frozenset({
    "service_interval_km",
    "warn_at_percent",
    "report_title",
    "history_file",
    "log_file",
    "mileage_unit",
})


def load_settings(path: str | Path = SETTINGS_FILE) -> dict[str, str]:
    """Parse the settings file into a dict of strings.

    Raises ValueError on a line without "=" or on an unknown key, so a typo in the
    maintenance rules is reported instead of silently ignored.
    """
    settings = {}
    text = Path(path).read_text(encoding="utf-8")
    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        key, sep, value = line.partition("=")   # split on the FIRST "=" only
        key = key.strip()
        if not sep:
            raise ValueError(f"{path}:{lineno}: expected 'key = value', got {raw!r}")
        if key not in KNOWN_KEYS:
            raise ValueError(f"{path}:{lineno}: unknown setting {key!r}")
        settings[key] = value.strip()
    return settings


def get_int(settings: dict[str, str], key: str, fallback: int) -> int:
    """Return a setting as an int, or the fallback if the setting is absent.

    Raises ValueError if the setting is present but is not a whole number.
    """
    if key not in settings:
        return fallback
    return int(settings[key])
