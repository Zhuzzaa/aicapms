"""Helpers for the strict UTC timestamp format YYYY-MM-DDTHH:MM:SSZ (docs/spec.md, section 7)."""
import re
from datetime import datetime, timezone

_PATTERN = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")


def parse_utc_timestamp(value):
    """Return a timezone-aware datetime, or raise ValueError if the string is not in the exact format."""
    if not isinstance(value, str):
        raise ValueError("timestamp must be a string")
    if not _PATTERN.fullmatch(value):
        raise ValueError("timestamp must look like 2026-12-15T09:00:00Z")
    return datetime.fromisoformat(value)  # Python 3.11+ understands the suffix Z


def format_utc(moment):
    """Format a datetime as YYYY-MM-DDTHH:MM:SSZ."""
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
