"""Row helpers shared by the event log."""

from __future__ import annotations

from datetime import datetime, timezone

SEVERITIES = ("info", "safe", "caution", "danger")


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def row_to_dict(row) -> dict:
    if row is None:
        return {}
    return {key: row[key] for key in row.keys()}
