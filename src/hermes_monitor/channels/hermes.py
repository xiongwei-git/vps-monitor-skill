from __future__ import annotations

import json
from typing import Any, Protocol


class HermesChannel(Protocol):
    def send(self, event: dict[str, Any]) -> None:
        ...


class StdoutHermesChannel:
    def send(self, event: dict[str, Any]) -> None:
        print(json.dumps(event, sort_keys=True, separators=(",", ":")))

