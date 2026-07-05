from __future__ import annotations

import json
from typing import Any


def unpack_result_json_by_card(package: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(package, dict):
        raise ValueError("package must be a JSON object")

    items = package.get("items")
    if items is None:
        raise ValueError("items is required")
    if not isinstance(items, list):
        raise ValueError("items must be an array")
    if not items:
        return {}

    result: dict[str, Any] = {}
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            raise ValueError(f"items[{index}] must be an object")

        card_unique_id = item.get("card_unique_id")
        if not isinstance(card_unique_id, str) or not card_unique_id.strip():
            raise ValueError(f"items[{index}] requires a non-empty card_unique_id")

        if card_unique_id in result:
            raise ValueError(f"duplicate card_unique_id: {card_unique_id!r}")

        outputs = item.get("outputs")
        if not isinstance(outputs, list) or not outputs:
            raise ValueError(
                f"items[{index}] ({card_unique_id!r}) requires a non-empty outputs array"
            )

        first_output = outputs[0]
        if not isinstance(first_output, dict):
            raise ValueError(f"items[{index}] outputs[0] must be an object")

        output = first_output.get("output")
        if not isinstance(output, dict):
            raise ValueError(f"items[{index}] outputs[0].output must be an object")

        if "result_json" not in output:
            raise ValueError(
                f"items[{index}] outputs[0].output.result_json is required"
            )

        result_json = output["result_json"]
        if not isinstance(result_json, list):
            raise ValueError(
                f"items[{index}] outputs[0].output.result_json must be an array"
            )

        result[card_unique_id] = result_json

    return result


def _looks_like_result_map(parsed: dict[str, Any]) -> bool:
    if "items" in parsed:
        return False
    if not parsed:
        return True
    return all(isinstance(key, str) and key.strip() for key in parsed) and all(
        isinstance(value, list) for value in parsed.values()
    )


def unpack_result_json_by_card_from_json(json_str: str) -> dict[str, Any]:
    if not (json_str or "").strip():
        raise ValueError("package_json must be non-empty")

    try:
        parsed = json.loads(json_str)
    except json.JSONDecodeError as exc:
        raise ValueError(f"package_json must be valid JSON: {exc}") from exc

    if not isinstance(parsed, dict):
        raise ValueError("package_json root must be a JSON object")

    if "items" in parsed:
        return unpack_result_json_by_card(parsed)

    if _looks_like_result_map(parsed):
        return parsed

    raise ValueError("items is required")
