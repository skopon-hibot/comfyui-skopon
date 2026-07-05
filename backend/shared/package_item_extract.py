from __future__ import annotations

import json
from typing import Any

PACKAGE_ITEM_FIELDS = ("url", "content", "data")


def parse_result_map_json(json_str: str) -> dict[str, Any]:
    if not (json_str or "").strip():
        raise ValueError("result_map_json must be non-empty")

    try:
        parsed = json.loads(json_str)
    except json.JSONDecodeError as exc:
        raise ValueError(f"result_map_json must be valid JSON: {exc}") from exc

    if not isinstance(parsed, dict):
        raise ValueError("result_map_json root must be a JSON object")

    return parsed


def package_item_value_to_string(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def extract_package_item_value(
    result_map: dict[str, Any],
    card_key: str,
    field: str,
) -> Any:
    if field not in PACKAGE_ITEM_FIELDS:
        raise ValueError(f"field must be one of {', '.join(PACKAGE_ITEM_FIELDS)}")

    normalized_key = (card_key or "").strip()
    if not normalized_key:
        raise ValueError("card_key is required")

    if normalized_key not in result_map:
        raise ValueError(f"card_key not found: {normalized_key!r}")

    items = result_map[normalized_key]
    if not isinstance(items, list):
        raise ValueError(f"card_key {normalized_key!r} must map to an array")
    if not items:
        raise ValueError(f"card_key {normalized_key!r} has an empty array")

    first_item = items[0]
    if not isinstance(first_item, dict):
        raise ValueError(f"card_key {normalized_key!r} first item must be an object")

    if field not in first_item:
        raise ValueError(f"field {field!r} missing on first item for {normalized_key!r}")

    return first_item[field]


def extract_package_item_from_json(
    json_str: str,
    card_key: str,
    field: str,
) -> str:
    result_map = parse_result_map_json(json_str)
    value = extract_package_item_value(result_map, card_key, field)
    return package_item_value_to_string(value)
