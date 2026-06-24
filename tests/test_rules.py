import unittest

from hermes_monitor.rules import RuleEngine
from hermes_monitor.state import StateStore


def event(service: str, check_type: str, status: str, timestamp: int, meta: dict | None = None) -> dict:
    return {
        "service": service,
        "type": check_type,
        "status": status,
        "previous_status": None,
        "is_recovery": False,
        "is_alert": False,
        "timestamp": timestamp,
        "meta": meta or {},
    }


class RuleEngineTests(unittest.TestCase):
    def test_first_down_alerts_and_stores_state(self) -> None:
        store = StateStore()
        engine = RuleEngine(store)

        evaluated = engine.evaluate(event("US VPS", "tcp", "down", 1000))

        self.assertTrue(evaluated["is_alert"])
        self.assertFalse(evaluated["is_recovery"])
        self.assertIsNone(evaluated["previous_status"])
        self.assertEqual(store.snapshot()["US VPS|tcp"], {"last_status": "down", "last_alert_time": 1000})

    def test_same_down_is_deduped_inside_five_minutes(self) -> None:
        engine = RuleEngine(StateStore())
        engine.evaluate(event("US VPS", "tcp", "down", 1000))

        evaluated = engine.evaluate(event("US VPS", "tcp", "down", 1100))

        self.assertFalse(evaluated["is_alert"])
        self.assertEqual(evaluated["previous_status"], "down")

    def test_same_down_alerts_after_five_minutes(self) -> None:
        engine = RuleEngine(StateStore())
        engine.evaluate(event("US VPS", "tcp", "down", 1000))

        evaluated = engine.evaluate(event("US VPS", "tcp", "down", 1300))

        self.assertTrue(evaluated["is_alert"])
        self.assertFalse(evaluated["is_recovery"])

    def test_down_to_up_sends_recovery_and_clears_state(self) -> None:
        store = StateStore()
        engine = RuleEngine(store)
        engine.evaluate(event("US VPS", "http", "down", 1000))

        evaluated = engine.evaluate(event("US VPS", "http", "up", 1060))

        self.assertTrue(evaluated["is_alert"])
        self.assertTrue(evaluated["is_recovery"])
        self.assertEqual(evaluated["previous_status"], "down")
        self.assertEqual(store.snapshot(), {})

    def test_stable_up_does_not_alert(self) -> None:
        engine = RuleEngine(StateStore())

        first = engine.evaluate(event("US VPS", "tcp", "up", 1000))
        second = engine.evaluate(event("US VPS", "tcp", "up", 1060))

        self.assertFalse(first["is_alert"])
        self.assertFalse(second["is_alert"])
        self.assertEqual(second["previous_status"], "up")

    def test_ssl_below_seven_days_alerts_once(self) -> None:
        engine = RuleEngine(StateStore())

        first = engine.evaluate(event("Example SSL", "ssl", "up", 1000, {"days_left": 6.5}))
        second = engine.evaluate(event("Example SSL", "ssl", "up", 2000, {"days_left": 6.0}))

        self.assertEqual(first["status"], "down")
        self.assertTrue(first["is_alert"])
        self.assertFalse(second["is_alert"])
        self.assertEqual(second["previous_status"], "down")

    def test_ssl_transport_down_alerts_even_without_days_left(self) -> None:
        engine = RuleEngine(StateStore())

        evaluated = engine.evaluate(event("Example SSL", "ssl", "down", 1000, {"error": "timeout"}))

        self.assertEqual(evaluated["status"], "down")
        self.assertTrue(evaluated["is_alert"])


if __name__ == "__main__":
    unittest.main()
