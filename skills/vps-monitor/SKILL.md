---
name: vps-monitor
description: Use when a Hermes user asks to check or monitor VPS/server status, endpoint availability, SSH-port reachability, HTTP health, SSL expiry, alerts, recovery, or scheduled VPS reports. Also covers configuring, running, testing, sharing, or extending the VPS Monitor project. VPS administration and SSH changes are outside this skill.
---

# VPS Monitor

Use this skill to monitor VPS and service health from a Hermes-accessible Python repo.

## Capability Boundary

This skill performs configured TCP, HTTP, and SSL endpoint checks and reports monitoring results. It does not perform SSH administration, service restarts, upgrades, firewall changes, repository edits, or server reboots. Route those operations to a separate reviewed operations capability.

The skill contains:

```text
SKILL.md                 Agent instructions
config.example.yaml      Shareable config template
config.yaml              Local editable runtime config
scripts/init_config.sh   Create config.yaml from the template when missing
scripts/run_once.sh      Run one monitoring pass with the skill config
scripts/validate.sh      Validate project tests and config loading
```

Do not treat `config.yaml` as portable if it contains private hosts. For sharing, keep `config.example.yaml` generic and let each owner create or edit their own `config.yaml`.

## Onboarding Flow

When a user asks to set up or configure this skill:

1. Ask for the repo root that contains `pyproject.toml` and `src/hermes_monitor` if it is not obvious.
2. Run `scripts/init_config.sh` from the installed skill directory if `config.yaml` is missing.
3. Help the user edit `config.yaml` with their VPS targets.
4. Run `scripts/validate.sh <repo-root>`.
5. Run one real check with `scripts/run_once.sh <repo-root>` only in a runtime with public DNS and outbound TCP/HTTPS access.
6. Ask whether they want scheduled monitoring, then configure the host/Hermes scheduler outside the skill.

Skills do not have an automatic install-time hook. An installed skill cannot proactively message the owner immediately after installation by itself. Use this onboarding flow when the user invokes the skill or asks Hermes to configure VPS monitoring.

## Project Contract

The monitor is a minimal Python system with no database and no UI.

Required flow:

```text
monitor -> event -> rule_engine -> dedup -> hermes.send(event)
```

Expected module layout:

```text
src/hermes_monitor/
  channels/      Hermes channel protocol and adapters
  monitor/       TCP, HTTP, SSL checks
  rules/         RuleEngine and alert rules
  scheduler/     scheduler loop and run_once
  state/         in-memory StateStore
  channel.py     compatibility re-export for channels/
  checks.py      compatibility re-export for monitor/
  events.py      compatibility re-export for monitor/events.py
  config.py      YAML config loader
  cli.py         CLI entry point
```

Primary imports should use the package directories, for example:

```python
from hermes_monitor.monitor import run_check
from hermes_monitor.channels import StdoutHermesChannel
```

The top-level `channel.py`, `checks.py`, and `events.py` modules are compatibility shims for older imports. Do not add new behavior there unless preserving a public import path requires it.

## Event Contract

All monitor checks must produce this event shape:

```json
{
  "service": "US VPS",
  "type": "tcp",
  "status": "up",
  "previous_status": null,
  "is_recovery": false,
  "is_alert": false,
  "timestamp": 123456,
  "meta": {}
}
```

Use only `up` and `down` for status.

## Alert Rules

RuleEngine must decide whether Hermes receives the event.

- TCP / HTTP: `status == "down"` is a problem.
- SSL: `meta.days_left < 7` is a problem. The SSL monitor should also convert certificate threshold breaches into `status == "down"` before RuleEngine evaluation; the SSL rule keeps the `days_left` check as an explicit guard.
- First UP -> DOWN sends an alert.
- Repeated DOWN is deduped for 5 minutes.
- DOWN persisting longer than 5 minutes may alert again.
- DOWN -> UP sends a recovery notification.
- Recovery clears dedup state.
- Stable UP sends nothing.
- Stable SSL threshold breach sends only the first alert.

StateStore shape:

```json
{
  "US VPS|tcp": {
    "last_status": "down",
    "last_alert_time": 123456
  }
}
```

## Development Workflow

1. Locate the repo root containing `pyproject.toml` and `src/hermes_monitor`.
2. Keep changes modular inside `monitor/`, `rules/`, `state/`, `scheduler/`, or `channels/`.
3. Add or update focused tests for rule changes and scheduler send/no-send behavior.
4. Do not add a database, background service framework, web UI, or external queue.
5. Verify with the skill script:

```bash
skills/vps-monitor/scripts/validate.sh .
```

The validation script automatically selects `python3.11`, `python3.10`, or another `python3` that satisfies Python >= 3.10.

## Runtime Config

The editable runtime config lives in the skill folder:

```text
skills/vps-monitor/config.yaml
```

Create it from the shareable template when missing:

```bash
skills/vps-monitor/scripts/init_config.sh
```

Run one check pass with the skill config:

```bash
skills/vps-monitor/scripts/run_once.sh .
```

Pass a different repo root or config path only when needed:

```bash
skills/vps-monitor/scripts/run_once.sh /path/to/VPSMonitor /path/to/config.yaml
```

Use this shape for `config.yaml`:

```yaml
interval_seconds: 60

checks:
  - name: US VPS
    group: Proxy
    type: tcp
    host: ssh.example.com
    port: 22
    timeout_seconds: 3

  - name: API
    group: Web
    type: http
    url: https://api.example.com/health
    timeout_seconds: 5
    expected_status: 200

  - name: Website SSL
    group: Web
    type: ssl
    host: example.com
    port: 443
    timeout_seconds: 5
    alert_days: 7
```

## Scheduling

For daily checks, ask the scheduler to run:

```bash
/path/to/skill/scripts/run_once.sh /path/to/VPSMonitor
```

For full deduplication and recovery detection, prefer a long-running process:

```bash
cd /path/to/VPSMonitor
PYTHONPATH=src python3.11 -m hermes_monitor.cli --config /path/to/skill/config.yaml
```

Use one-shot scheduled checks when daily anomaly detection is enough. Use long-running mode when DOWN -> UP recovery notification and in-memory dedup state must persist between checks.

## Message Delivery

`run_once.sh` emits JSON lines for alert-worthy events. A Hermes scheduler or wrapper should send each JSON object through the message channel.

Recommended message fields:

```text
service, meta.group, type, status, previous_status, is_recovery,
meta.host, meta.port, meta.url, meta.status_code, meta.days_left, meta.error
```

If the command prints nothing, there is no alert to notify for that run.

## Sharing Checklist

Before sharing this skill:

1. Keep `config.example.yaml` generic.
2. Remove private hosts from `config.yaml`, or tell recipients to replace it.
3. Keep scripts executable.
4. Verify from the repo root:

```bash
skills/vps-monitor/scripts/validate.sh .
```
