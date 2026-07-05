from __future__ import annotations

import json
from typing import Any


def _coerce_integer_field(body: dict[str, Any], field: str, errors: list[str]) -> int | None:
    value = body.get(field)
    coerced: int | None

    if isinstance(value, int) and not isinstance(value, bool):
        coerced = value
    elif isinstance(value, float) and value.is_integer():
        coerced = int(value)
    elif isinstance(value, str) and value.strip() != "":
        try:
            coerced = int(value)
        except ValueError:
            coerced = None
    else:
        coerced = None

    if coerced is None or not isinstance(coerced, int):
        errors.append(f"{field} must be an integer")
        return None

    return coerced


def _assert_string(
    value: Any,
    field: str,
    errors: list[str],
    *,
    allow_empty: bool = False,
) -> None:
    if not isinstance(value, str):
        errors.append(f"{field} must be a string")
        return
    if not allow_empty and not value.strip():
        errors.append(f"{field} must be a non-empty string")


def _assert_object(value: Any, field: str, errors: list[str]) -> None:
    if not isinstance(value, dict):
        errors.append(f"{field} must be an object")


def validate_stage_webhook_payload(body: dict[str, Any]) -> dict[str, Any]:
    errors: list[str] = []

    agent_id = _coerce_integer_field(body, "agent_id", errors)
    agent_participation_enabled = _coerce_integer_field(
        body, "agent_participation_enabled", errors
    )
    mission_id = _coerce_integer_field(body, "mission_id", errors)
    mission_item_id = _coerce_integer_field(body, "mission_item_id", errors)
    tenant_id = _coerce_integer_field(body, "tenant_id", errors)

    _assert_string(body.get("ask_user_api"), "ask_user_api", errors)
    _assert_string(body.get("card_description"), "card_description", errors, allow_empty=True)
    _assert_string(body.get("request_id"), "request_id", errors)
    _assert_string(body.get("tenant_user_id"), "tenant_user_id", errors)
    _assert_string(body.get("token"), "token", errors)
    _assert_object(body.get("package"), "package", errors)

    form_unique_id = body.get("form_unique_id")
    if form_unique_id is not None and not isinstance(form_unique_id, str):
        errors.append("form_unique_id must be a string")

    if errors:
        raise ValueError("; ".join(errors))

    return {
        **body,
        "agent_id": agent_id,
        "agent_participation_enabled": agent_participation_enabled,
        "mission_id": mission_id,
        "mission_item_id": mission_item_id,
        "tenant_id": tenant_id,
    }


def payload_to_outputs(payload: dict[str, Any]) -> tuple[Any, ...]:
    form_unique_id = payload.get("form_unique_id")
    form_unique_id_str = "" if form_unique_id is None else form_unique_id

    token_str = payload["token"]

    package = payload.get("package", {})
    package_json = json.dumps(package, ensure_ascii=False, separators=(",", ":"))

    return (
        payload["agent_id"],
        payload["agent_participation_enabled"],
        payload["ask_user_api"],
        payload["card_description"],
        form_unique_id_str,
        payload["mission_id"],
        payload["mission_item_id"],
        package_json,
        payload["request_id"],
        payload["tenant_id"],
        payload["tenant_user_id"],
        token_str,
    )
