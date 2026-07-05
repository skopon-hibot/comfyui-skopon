from __future__ import annotations

import json
from typing import Any

from ..shared.mock_api import MockApiParams, fetch_mock_stage_webhook, validate_mock_api_host
from ..shared.validate_stage_payload import payload_to_outputs, validate_stage_webhook_payload

PREVIEW_EXTENSION_TYPES = ("无", "unpackage")


class SkoponStageInputNode:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "mode": (["MOCK", "PROD"],),
                "api_host": (
                    "STRING",
                    {
                        "default": "",
                        "multiline": False,
                    },
                ),
                "card_unique_id": (
                    "STRING",
                    {
                        "default": "",
                        "multiline": False,
                    },
                ),
                "account": (
                    "STRING",
                    {
                        "default": "",
                        "multiline": False,
                    },
                ),
                "password": (
                    "STRING",
                    {
                        "default": "",
                        "multiline": False,
                    },
                ),
                "preview_extension_type": (
                    PREVIEW_EXTENSION_TYPES,
                    {
                        "default": "无",
                        "tooltip": (
                            "Fetch Mock Data preview extension: 无 = no downstream nodes; "
                            "unpackage = auto-spawn Skopon Unpack connected to package_json."
                        ),
                    },
                ),
                "mock_payload_json": (
                    "STRING",
                    {
                        "default": "",
                        "multiline": True,
                        "tooltip": (
                            "Mock stage payload JSON. Use Fetch Mock Data to populate, "
                            "or paste manually. If empty when queuing, the node fetches "
                            "from the API on each run."
                        ),
                    },
                ),
                "prod_payload_json": (
                    "STRING",
                    {
                        "default": "",
                        "multiline": True,
                    },
                ),
            }
        }

    RETURN_TYPES = (
        "INT",
        "INT",
        "STRING",
        "STRING",
        "STRING",
        "INT",
        "INT",
        "STRING",
        "STRING",
        "INT",
        "STRING",
        "STRING",
    )
    RETURN_NAMES = (
        "agent_id",
        "agent_participation_enabled",
        "ask_user_api",
        "card_description",
        "form_unique_id",
        "mission_id",
        "mission_item_id",
        "package_json",
        "request_id",
        "tenant_id",
        "tenant_user_id",
        "token",
    )
    FUNCTION = "run"
    CATEGORY = "skopon"

    @classmethod
    def VALIDATE_INPUTS(
        cls,
        mode: str,
        api_host: str,
        card_unique_id: str,
        account: str,
        password: str,
        preview_extension_type: str,
        mock_payload_json: str,
        prod_payload_json: str,
    ):
        # Linked inputs appear empty in widget values during pre-queue validation.
        prod_payload = (prod_payload_json or "").strip()
        mock_payload = (mock_payload_json or "").strip()
        host = (api_host or "").strip()
        card_id = (card_unique_id or "").strip()
        account_value = (account or "").strip()
        password_value = (password or "").strip()

        if mode == "PROD":
            if not prod_payload:
                return "PROD mode requires prod_payload_json"
            try:
                parsed = json.loads(prod_payload_json)
            except json.JSONDecodeError:
                return "prod_payload_json must be valid JSON"
            if not isinstance(parsed, dict):
                return "prod_payload_json must be a JSON object"
            try:
                validate_stage_webhook_payload(parsed)
            except ValueError as exc:
                return str(exc)
            return True

        if mock_payload:
            try:
                parsed = json.loads(mock_payload_json)
            except json.JSONDecodeError:
                return "mock_payload_json must be valid JSON when provided"
            if not isinstance(parsed, dict):
                return "mock_payload_json must be a JSON object"
            try:
                validate_stage_webhook_payload(parsed)
            except ValueError as exc:
                return str(exc)
            return True

        if not host:
            return "MOCK mode requires api_host when mock_payload_json is empty"
        if not card_id:
            return "MOCK mode requires card_unique_id when mock_payload_json is empty"
        if not account_value:
            return "MOCK mode requires account when mock_payload_json is empty"
        if not password_value:
            return "MOCK mode requires password when mock_payload_json is empty"
        try:
            validate_mock_api_host(api_host)
        except ValueError as exc:
            return str(exc)
        return True

    def run(
        self,
        mode: str,
        api_host: str,
        card_unique_id: str,
        account: str,
        password: str,
        preview_extension_type: str,
        mock_payload_json: str,
        prod_payload_json: str,
    ):
        prod_payload_json = prod_payload_json or ""
        mock_payload_json = mock_payload_json or ""
        api_host = api_host or ""
        card_unique_id = card_unique_id or ""
        account = account or ""
        password = password or ""

        if mode == "PROD":
            payload = self._parse_payload_json(prod_payload_json, "prod_payload_json")
            validated = validate_stage_webhook_payload(payload)
            return payload_to_outputs(validated)

        if mock_payload_json.strip():
            payload = self._parse_payload_json(mock_payload_json, "mock_payload_json")
            validated = validate_stage_webhook_payload(payload)
            return payload_to_outputs(validated)

        validated = fetch_mock_stage_webhook(
            MockApiParams(
                api_host=api_host,
                account=account,
                password=password,
                card_unique_id=card_unique_id,
            )
        )
        return payload_to_outputs(validated)

    @staticmethod
    def _parse_payload_json(raw_json: str | None, field_name: str) -> dict[str, Any]:
        try:
            parsed = json.loads(raw_json or "")
        except json.JSONDecodeError as exc:
            raise ValueError(f"{field_name} must be valid JSON") from exc

        if not isinstance(parsed, dict):
            raise ValueError(f"{field_name} must be a JSON object")

        return parsed
