from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from hermes_monitor.state import StateStore


DEFAULT_DEDUP_SECONDS = 300
SSL_ALERT_DAYS = 7


class Rule(Protocol):
    def applies(self, event: dict) -> bool:
        ...

    def is_problem(self, event: dict) -> bool:
        ...

    def repeat_after_seconds(self, event: dict) -> int | None:
        ...


@dataclass(frozen=True)
class DownStatusRule:
    check_types: frozenset[str] = frozenset({"tcp", "http"})

    def applies(self, event: dict) -> bool:
        return event["type"] in self.check_types

    def is_problem(self, event: dict) -> bool:
        return event["status"] == "down"

    def repeat_after_seconds(self, event: dict) -> int | None:
        return int(event.get("meta", {}).get("dedup_seconds", DEFAULT_DEDUP_SECONDS))


@dataclass(frozen=True)
class SslExpiryRule:
    alert_days: int = SSL_ALERT_DAYS

    def applies(self, event: dict) -> bool:
        return event["type"] == "ssl"

    def is_problem(self, event: dict) -> bool:
        if event["status"] == "down":
            return True
        days_left = event.get("meta", {}).get("days_left")
        return days_left is not None and float(days_left) < self.alert_days

    def repeat_after_seconds(self, event: dict) -> int | None:
        return None


class RuleEngine:
    def __init__(
        self,
        state_store: StateStore | None = None,
        rules: list[Rule] | None = None,
        dedup_seconds: int = DEFAULT_DEDUP_SECONDS,
    ) -> None:
        self.state_store = state_store or StateStore()
        self.rules = rules or [DownStatusRule(), SslExpiryRule()]
        self.dedup_seconds = dedup_seconds

    def evaluate(self, event: dict) -> dict:
        event = dict(event)
        event["meta"] = dict(event.get("meta", {}))

        service = event["service"]
        check_type = event["type"]
        now = int(event["timestamp"])
        state = self.state_store.get(service, check_type)
        previous_status = state["last_status"] if state else None
        last_alert_time = state["last_alert_time"] if state else None

        rule = self._rule_for(event)
        is_problem = rule.is_problem(event) if rule is not None else event["status"] == "down"
        current_status = "down" if is_problem else "up"

        event["status"] = current_status
        event["previous_status"] = previous_status
        event["is_recovery"] = False
        event["is_alert"] = False

        if current_status == "up":
            if previous_status == "down":
                event["is_recovery"] = True
                event["is_alert"] = True
                self.state_store.clear(service, check_type)
                return event

            self.state_store.set(service, check_type, last_status="up", last_alert_time=None)
            return event

        if previous_status != "down":
            event["is_alert"] = True
            self.state_store.set(service, check_type, last_status="down", last_alert_time=now)
            return event

        repeat_after = rule.repeat_after_seconds(event) if rule is not None else self.dedup_seconds
        if repeat_after is not None and (last_alert_time is None or now - last_alert_time >= repeat_after):
            event["is_alert"] = True
            self.state_store.set(service, check_type, last_status="down", last_alert_time=now)
            return event

        self.state_store.set(service, check_type, last_status="down", last_alert_time=last_alert_time)
        return event

    def _rule_for(self, event: dict) -> Rule | None:
        for rule in self.rules:
            if rule.applies(event):
                return rule
        return None
