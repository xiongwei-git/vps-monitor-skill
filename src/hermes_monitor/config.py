from __future__ import annotations

from pathlib import Path
from typing import Any

try:
    import yaml
except ModuleNotFoundError:  # pragma: no cover - exercised when PyYAML is absent.
    yaml = None


DEFAULT_INTERVAL_SECONDS = 60


def load_config(path: str | Path) -> dict[str, Any]:
    text = Path(path).read_text(encoding="utf-8")
    if yaml is not None:
        data = yaml.safe_load(text) or {}
    else:
        data = _parse_minimal_yaml(text)

    if not isinstance(data, dict):
        raise ValueError("config root must be a YAML mapping")

    interval = data.get("interval_seconds", DEFAULT_INTERVAL_SECONDS)
    if not isinstance(interval, int) or interval <= 0:
        raise ValueError("interval_seconds must be a positive integer")

    checks = data.get("checks", [])
    if not isinstance(checks, list):
        raise ValueError("checks must be a list")

    for index, check in enumerate(checks):
        if not isinstance(check, dict):
            raise ValueError(f"checks[{index}] must be a mapping")
        if not check.get("name"):
            raise ValueError(f"checks[{index}] is missing name")
        check_type = check.get("type")
        if check_type not in {"tcp", "http", "ssl"}:
            raise ValueError(f"checks[{index}] has unsupported type")
        if check_type == "tcp":
            _require_fields(check, index, "host", "port")
        if check_type == "http":
            _require_fields(check, index, "url")
        if check_type == "ssl":
            _require_fields(check, index, "host")

    return {"interval_seconds": interval, "checks": checks}


def _require_fields(check: dict[str, Any], index: int, *fields: str) -> None:
    missing = [field for field in fields if field not in check]
    if missing:
        names = ", ".join(missing)
        raise ValueError(f"checks[{index}] is missing required field(s): {names}")


def _parse_minimal_yaml(text: str) -> dict[str, Any]:
    data: dict[str, Any] = {}
    current_list: list[dict[str, Any]] | None = None
    current_item: dict[str, Any] | None = None

    for line_number, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.split("#", 1)[0].rstrip()
        if not line.strip():
            continue

        indent = len(line) - len(line.lstrip(" "))
        stripped = line.strip()

        if indent == 0:
            key, value = _split_key_value(stripped, line_number)
            if value == "":
                if key != "checks":
                    raise ValueError(f"line {line_number}: only checks may contain nested values")
                current_list = []
                data[key] = current_list
                current_item = None
            else:
                data[key] = _parse_scalar(value)
                current_list = None
                current_item = None
            continue

        if current_list is None:
            raise ValueError(f"line {line_number}: unexpected indentation")

        if stripped.startswith("- "):
            item_text = stripped[2:].strip()
            current_item = {}
            current_list.append(current_item)
            if item_text:
                key, value = _split_key_value(item_text, line_number)
                current_item[key] = _parse_scalar(value)
            continue

        if current_item is None:
            raise ValueError(f"line {line_number}: list item value without item")

        key, value = _split_key_value(stripped, line_number)
        current_item[key] = _parse_scalar(value)

    return data


def _split_key_value(text: str, line_number: int) -> tuple[str, str]:
    if ":" not in text:
        raise ValueError(f"line {line_number}: expected key: value")
    key, value = text.split(":", 1)
    key = key.strip()
    if not key:
        raise ValueError(f"line {line_number}: empty key")
    return key, value.strip()


def _parse_scalar(value: str) -> Any:
    if value == "":
        return ""
    if value in {"true", "True"}:
        return True
    if value in {"false", "False"}:
        return False
    if value == "[]":
        return []
    if value.startswith(("'", '"')) and value.endswith(("'", '"')):
        return value[1:-1]
    try:
        return int(value)
    except ValueError:
        pass
    try:
        return float(value)
    except ValueError:
        return value
