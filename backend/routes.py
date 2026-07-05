from __future__ import annotations

import asyncio
import json

from .shared.mock_api import MockApiParams, fetch_mock_stage_webhook


def _read_request_string(body: dict, field: str) -> str:
    value = body.get(field, "")
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValueError(f"{field} must be a string")
    return value


def register_routes() -> None:
    try:
        from server import PromptServer
    except ImportError:
        return

    try:
        routes = PromptServer.instance.routes
    except AttributeError:
        return

    @routes.post("/skopon/fetch_mock")
    async def skopon_fetch_mock(request):
        try:
            body = await request.json()
        except json.JSONDecodeError:
            return _json_response({"error": "Request body must be valid JSON"}, status=400)

        if not isinstance(body, dict):
            return _json_response({"error": "Request body must be a JSON object"}, status=400)

        try:
            payload = await asyncio.to_thread(
                fetch_mock_stage_webhook,
                MockApiParams(
                    api_host=_read_request_string(body, "api_host"),
                    account=_read_request_string(body, "account"),
                    password=_read_request_string(body, "password"),
                    card_unique_id=_read_request_string(body, "card_unique_id"),
                ),
            )
        except ValueError as exc:
            return _json_response({"error": str(exc)}, status=400)
        except Exception as exc:
            return _json_response({"error": str(exc)}, status=500)

        payload_json = json.dumps(payload, ensure_ascii=False, indent=2)
        return _json_response({"payload_json": payload_json})


def _json_response(payload: dict, *, status: int = 200):
    from aiohttp import web

    return web.json_response(payload, status=status)
