from __future__ import annotations

from ..shared.package_item_extract import (
    PACKAGE_ITEM_FIELDS,
    extract_package_item_from_json,
    parse_result_map_json,
)


class SkoponGetPackageItemNode:
    CATEGORY = "skopon"
    FUNCTION = "get_item"
    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("value",)

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "result_map_json": (
                    "STRING",
                    {
                        "default": "",
                        "multiline": True,
                        "tooltip": (
                            "Result map JSON keyed by card_unique_id. When linked, Preview "
                            "reads upstream Skopon Unpack output; paste manually only when "
                            "disconnected."
                        ),
                    },
                ),
                "card_key": (
                    "STRING",
                    {
                        "default": "",
                        "multiline": False,
                        "tooltip": (
                            "Card unique id key in result_map_json, e.g. "
                            "card-57f9bca0a8ea49f4ab5f1c6a03aa3283"
                        ),
                    },
                ),
                "field": (
                    PACKAGE_ITEM_FIELDS,
                    {
                        "default": "url",
                        "tooltip": (
                            "Field to read from the first element of the card_key array: "
                            "url, content, or data"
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
    def VALIDATE_INPUTS(
        cls,
        result_map_json: str,
        card_key: str,
        field: str,
        value_preview: str = "",
    ):
        if not (result_map_json or "").strip():
            return True

        normalized_key = (card_key or "").strip()

        try:
            parse_result_map_json(result_map_json)
            if not normalized_key:
                return True
            extract_package_item_from_json(result_map_json, normalized_key, field)
        except ValueError as exc:
            return str(exc)

        return True

    def get_item(
        self,
        result_map_json: str,
        card_key: str,
        field: str,
        value_preview: str = "",
    ):
        return (extract_package_item_from_json(result_map_json, card_key, field),)
