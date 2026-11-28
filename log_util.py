"""Minimal logger: prints each line now and appends the lines to a file on flush."""

import time
from pathlib import Path

LOG_LINES: list[str] = []   # pending lines, shared by every module that imports this


def log(message: str) -> None:
    """Print a timestamped line and keep it for the next flush_log()."""
    line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {message}"
    LOG_LINES.append(line)
    print(line)


def flush_log(path: str | Path) -> None:
    """Append the pending lines to the log file, then clear them."""
    with open(path, "a", encoding="utf-8") as f:
        f.writelines(line + "\n" for line in LOG_LINES)
    LOG_LINES.clear()
