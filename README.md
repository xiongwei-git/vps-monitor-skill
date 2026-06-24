# VPS Monitor Skill

Lightweight Hermes/Codex skill and Python monitor for VPS health checks.

It supports TCP, HTTP, and SSL expiration checks, YAML target configuration, rule-based alerting, in-memory deduplication, and recovery notifications.

## Skill

Install or share the skill from:

```text
skills/vps-monitor
```

The skill includes:

```text
SKILL.md
config.example.yaml
scripts/init_config.sh
scripts/run_once.sh
scripts/validate.sh
```

Create a local runtime config after install:

```bash
skills/vps-monitor/scripts/init_config.sh
```

Run validation from the repo root:

```bash
skills/vps-monitor/scripts/validate.sh .
```

Run one monitoring pass:

```bash
skills/vps-monitor/scripts/run_once.sh .
```

## Code Structure

```text
src/hermes_monitor/
  channels/      Hermes channel protocol and stdout adapter
  monitor/       TCP, HTTP, and SSL checks that produce unified events
  rules/         RuleEngine and alert rules
  scheduler/     monitor -> event -> rule_engine -> dedup -> hermes loop
  state/         in-memory StateStore
  cli.py         command-line entry point
  config.py      minimal YAML config loader
```

## Event Shape

```json
{
  "service": "US VPS",
  "type": "tcp",
  "status": "down",
  "previous_status": "up",
  "is_recovery": false,
  "is_alert": true,
  "timestamp": 123456,
  "meta": {}
}
```

## Alert Rules

- TCP / HTTP: `status == "down"` triggers alert handling.
- SSL: `meta.days_left < 7` triggers certificate alert handling.
- First DOWN sends an alert.
- Repeated DOWN is deduped for 5 minutes.
- DOWN to UP sends a recovery notification and clears state.
- SSL under 7 days only sends the first threshold notification while unchanged.

State is kept in memory:

```json
{
  "US VPS|tcp": {
    "last_status": "down",
    "last_alert_time": 123456
  }
}
```

## Run

```bash
cp config.example.yaml config.yaml
PYTHONPATH=src python3.11 -m hermes_monitor.cli --config config.yaml
```

Run one iteration:

```bash
PYTHONPATH=src python3.11 -m hermes_monitor.cli --config config.yaml --once
```

## Tests

```bash
PYTHONPATH=src python3.11 -m unittest discover -s tests
```
