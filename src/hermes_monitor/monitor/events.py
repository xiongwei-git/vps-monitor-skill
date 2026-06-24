from __future__ import annotations

import time
from typing import Any


def build_event(*, check: dict[str, Any], status: str, meta: dict[str, Any] | None = None) -> dict[str, Any]:
    event_meta = dict(meta or {})
    if "group" in check:
        event_meta["group"] = check["group"]

    return {
        "service": check["name"],
        "type": check["type"],
        "status": status,
        "previous_status": None,
        "is_recovery": False,
        "is_alert": False,
        "timestamp": int(time.time()),
        "meta": event_meta,
    }
