from __future__ import annotations

import logging
import time
from typing import Any

from hermes_monitor.channels import HermesChannel
from hermes_monitor.monitor import run_check
from hermes_monitor.rules import RuleEngine

logger = logging.getLogger(__name__)


def run_once(
    config: dict[str, Any],
    channel: HermesChannel,
    rule_engine: RuleEngine | None = None,
) -> list[dict[str, Any]]:
    engine = rule_engine or RuleEngine()
    events = []
    for check in config["checks"]:
        event = run_check(check)
        evaluated = engine.evaluate(event)
        if evaluated["is_alert"]:
            channel.send(evaluated)
        events.append(evaluated)
    return events


def run_scheduler(config: dict[str, Any], channel: HermesChannel, rule_engine: RuleEngine | None = None) -> None:
    interval = config["interval_seconds"]
    engine = rule_engine or RuleEngine()
    while True:
        started = time.monotonic()
        try:
            run_once(config, channel, engine)
        except Exception:
            logger.exception("scheduler iteration failed")

        elapsed = time.monotonic() - started
        time.sleep(max(0, interval - elapsed))

