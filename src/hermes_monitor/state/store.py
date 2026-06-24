from __future__ import annotations

from typing import Any


class StateStore:
    def __init__(self) -> None:
        self._items: dict[str, dict[str, Any]] = {}

    def key_for(self, service: str, check_type: str) -> str:
        return f"{service}|{check_type}"

    def get(self, service: str, check_type: str) -> dict[str, Any] | None:
        item = self._items.get(self.key_for(service, check_type))
        return dict(item) if item is not None else None

    def set(self, service: str, check_type: str, *, last_status: str, last_alert_time: int | None) -> None:
        self._items[self.key_for(service, check_type)] = {
            "last_status": last_status,
            "last_alert_time": last_alert_time,
        }

    def clear(self, service: str, check_type: str) -> None:
        self._items.pop(self.key_for(service, check_type), None)

    def snapshot(self) -> dict[str, dict[str, Any]]:
        return {key: dict(value) for key, value in self._items.items()}

