from __future__ import annotations

from typing import Any
import unittest
from unittest import mock

from hermes_monitor.scheduler import run_once
from hermes_monitor.rules import RuleEngine
from hermes_monitor.state import StateStore


class MemoryChannel:
    def __init__(self) -> None:
        self.events: list[dict[str, Any]] = []

    def send(self, event: dict[str, Any]) -> None:
        self.events.append(event)


class SchedulerTests(unittest.TestCase):
    def test_run_once_sends_only_alert_events(self) -> None:
        checks = [{"name": "x", "type": "tcp"}]
        down_event = {
            "service": "x",
            "type": "tcp",
            "status": "down",
            "previous_status": None,
            "is_recovery": False,
            "is_alert": False,
            "timestamp": 1000,
            "meta": {},
        }
        up_event = dict(down_event, status="up", timestamp=1001)

        with mock.patch("hermes_monitor.scheduler.loop.run_check", side_effect=[down_event, up_event]):
            channel = MemoryChannel()
            engine = RuleEngine(StateStore())
            events = run_once({"interval_seconds": 60, "checks": checks + checks}, channel, engine)

        self.assertEqual(len(events), 2)
        self.assertTrue(events[0]["is_alert"])
        self.assertTrue(events[1]["is_recovery"])
        self.assertEqual(channel.events, events)


if __name__ == "__main__":
    unittest.main()
