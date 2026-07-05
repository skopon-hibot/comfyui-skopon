from __future__ import annotations

import json

from ..shared.package_unpack import unpack_result_json_by_card_from_json


PREVIEW_SPAWN_TYPES = ("none", "get_node", "get_item")


class SkoponUnpackNode:
    CATEGORY = "skopon"
    FUNCTION = "unpack"
    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("result_map_json",)

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "package_json": (
                    "STRING",
                    {
                        "default": "",
                        "multiline": True,
                        "tooltip": (
                            "Skopon package JSON with items[]. For each item, uses "
                            "outputs[0].output.result_json keyed by card_unique_id. "
                            "When linked, Preview reads upstream JSON; paste manually "
                            "only when disconnected."
                        ),
                    },
                ),
                "preview_spawn_type": (
                    PREVIEW_SPAWN_TYPES,
                    {
                        "default": "none",
                        "tooltip": (
                            "Preview-only: when not running a workflow, spawn downstream "
                            "nodes per card after Preview. none = no spawn; get_node = "
                            "Skopon JSON Get; get_item = Skopon Get Package Item."
                        ),
                    },
                ),
                "result_preview": (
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
        package_json: str,
        preview_spawn_type: str = "none",
        result_preview: str = "",
    ):
        # Linked inputs appear empty in widget values during pre-queue validation.
        if not (package_json or "").strip():
            return True

        try:
            unpack_result_json_by_card_from_json(package_json)
        except ValueError as exc:
            return str(exc)

        return True

    def unpack(
        self,
        package_json: str,
        preview_spawn_type: str = "none",
        result_preview: str = "",
    ):
        result = unpack_result_json_by_card_from_json(package_json)
        result_json = json.dumps(result, ensure_ascii=False, separators=(",", ":"))
        return (result_json,)
