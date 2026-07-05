from __future__ import annotations

import json

from ..shared.json_path import (
    extract_by_path,
    normalize_path,
    parse_json_path,
    value_to_string,
)


class SkoponJsonGetNode:
    CATEGORY = "skopon"
    FUNCTION = "get_value"
    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("value",)

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "json_input": (
                    "STRING",
                    {
                        "default": "",
                        "multiline": True,
                        "tooltip": (
                            "JSON object or array. When linked, Preview reads upstream output; "
                            "paste manually only when disconnected."
                        ),
                    },
                ),
                "path": (
                    "STRING",
                    {
                        "default": "request_id",
                        "multiline": False,
                        "tooltip": (
                            "Dot and bracket path into json_input. Examples: "
                            "request_id, package.request_id, package.items[0].name, "
                            "$.token. Leave empty to return the whole object root; "
                            "array roots require a path."
                        ),
                    },
                ),
                "value_preview": (
                    "STRING",
                    {
                        "default": "",
                        "multiline": True,
                        "tooltip": "Read-only preview. Use the Preview button to populate.",
                    },
                ),
            }
        }

    @classmethod
    def VALIDATE_INPUTS(cls, json_input: str, path: str, value_preview: str = ""):
        # Linked inputs appear empty in widget values during pre-queue validation.
        if not (json_input or "").strip():
            return True

        try:
            parsed = json.loads(json_input)
        except json.JSONDecodeError as exc:
            return f"json_input must be valid JSON: {exc}"

        if not isinstance(parsed, (dict, list)):
            return "json_input root must be a JSON object or array"

        normalized_path = normalize_path(path)
        if not normalized_path:
            if isinstance(parsed, dict):
                return True
            return "path is required when json_input root is an array"

        try:
            tokens = parse_json_path(path)
            extract_by_path(parsed, tokens)
        except ValueError as exc:
            return str(exc)

        return True

    def get_value(self, json_input: str, path: str, value_preview: str = ""):
        if not (json_input or "").strip():
            raise ValueError("json_input must be non-empty")

        try:
            parsed = json.loads(json_input)
        except json.JSONDecodeError as exc:
            raise ValueError(f"json_input must be valid JSON: {exc}") from exc

        if not isinstance(parsed, (dict, list)):
            raise ValueError("json_input root must be a JSON object or array")

        normalized_path = normalize_path(path)
        if not normalized_path:
            if isinstance(parsed, dict):
                return (value_to_string(parsed),)
            raise ValueError("path is required when json_input root is an array")

        tokens = parse_json_path(path)
        extracted = extract_by_path(parsed, tokens)
        return (value_to_string(extracted),)
