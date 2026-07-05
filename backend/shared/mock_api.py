from __future__ import annotations

import ipaddress
import json
import socket
import ssl
from dataclasses import dataclass
from typing import Any
from urllib import error, parse, request

from .validate_stage_payload import validate_stage_webhook_payload

SSL_TROUBLESHOOTING_HINT = (
    "Verify the Mock API supports TLS 1.2+, uses a valid certificate, and is reachable "
    "from the ComfyUI container. Self-signed certificates are not accepted by default."
)

MAX_MOCK_API_RESPONSE_BYTES = 5 * 1024 * 1024

MOCK_API_USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)

CLOUDFLARE_1010_HINT = (
    "Cloudflare blocked the server-side Mock API request (error 1010: Browser Integrity Check). "
    "On the API host, disable Browser Integrity Check or add a WAF exception for "
    "/api/v1/mock/card_webhook_mock, or allow the ComfyUI server IP."
)


@dataclass(frozen=True)
class MockApiParams:
    api_host: str
    account: str
    password: str
    card_unique_id: str


def normalize_api_host(api_host: str) -> str:
    normalized = api_host.strip().rstrip("/")
    if not normalized:
        return normalized

    parsed = parse.urlparse(normalized)
    if not parsed.scheme:
        normalized = f"https://{normalized.lstrip('/')}"

    return normalized


def is_mock_api_success(success: Any) -> bool:
    return success is True or success == 1


def _validate_resolved_ip(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> None:
    if ip.is_link_local or ip.is_multicast or ip.is_reserved:
        raise ValueError("API Host must not point to a link-local or reserved address")
    if ip.is_private and not ip.is_loopback:
        raise ValueError("API Host must not point to a private network address")


def _validate_hostname_resolves_to_allowed_ips(hostname: str, port: int) -> None:
    try:
        ip = ipaddress.ip_address(hostname)
    except ValueError:
        pass
    else:
        _validate_resolved_ip(ip)
        return

    try:
        addr_infos = socket.getaddrinfo(
            hostname,
            port,
            type=socket.SOCK_STREAM,
        )
    except socket.gaierror as exc:
        raise ValueError(f"API Host could not be resolved: {exc}") from exc

    if not addr_infos:
        raise ValueError("API Host could not be resolved")

    seen_ips: set[str] = set()
    for _, _, _, _, sockaddr in addr_infos:
        ip_str = sockaddr[0]
        if ip_str in seen_ips:
            continue
        seen_ips.add(ip_str)
        _validate_resolved_ip(ipaddress.ip_address(ip_str))


def validate_mock_api_host(api_host: str) -> None:
    normalized = normalize_api_host(api_host)
    if not normalized:
        raise ValueError("API Host is required")

    parsed = parse.urlparse(normalized)
    if parsed.scheme not in {"http", "https"}:
        raise ValueError("API Host must use http or https")
    if parsed.username or parsed.password:
        raise ValueError("API Host must not include embedded credentials")

    hostname = parsed.hostname
    if not hostname:
        raise ValueError("API Host must include a valid hostname")

    if parsed.port is not None:
        port = parsed.port
    elif parsed.scheme == "https":
        port = 443
    else:
        port = 80

    _validate_hostname_resolves_to_allowed_ips(hostname, port)


def _create_ssl_context(*, max_tls13: bool = True) -> ssl.SSLContext:
    context = ssl.create_default_context()
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    if not max_tls13:
        context.maximum_version = ssl.TLSVersion.TLSv1_2

    try:
        context.set_ciphers("DEFAULT:@SECLEVEL=1")
    except ssl.SSLError:
        pass

    return context


def _is_ssl_unexpected_eof_error(exc: BaseException) -> bool:
    if isinstance(exc, ssl.SSLError):
        return "UNEXPECTED_EOF_WHILE_READING" in str(exc)

    reason = getattr(exc, "reason", None)
    if reason is None:
        return False

    if isinstance(reason, ssl.SSLError):
        return "UNEXPECTED_EOF_WHILE_READING" in str(reason)

    return "UNEXPECTED_EOF_WHILE_READING" in str(reason)


def _format_ssl_error(reason: Any) -> str:
    return (
        f"Mock API request failed: {reason}. {SSL_TROUBLESHOOTING_HINT}"
    )


class _NoRedirectHandler(request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError(f"Mock API redirect to {newurl} is not allowed")


def _build_urlopen_opener(*, context: ssl.SSLContext | None) -> request.OpenerDirector:
    handlers: list[request.BaseHandler] = [_NoRedirectHandler()]
    if context is not None:
        handlers.append(request.HTTPSHandler(context=context))
    return request.build_opener(*handlers)


def _read_limited_response_body(response: Any, *, max_bytes: int) -> bytes:
    data = response.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise ValueError(
            f"Mock API response exceeds {max_bytes} bytes"
        )
    return data


def _build_mock_api_request_headers() -> dict[str, str]:
    return {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": MOCK_API_USER_AGENT,
    }


def _format_http_error(status_code: int, detail: str) -> str:
    message = f"Mock API request failed: HTTP {status_code} {detail}"
    if status_code == 403 and "1010" in detail:
        return f"{message}. {CLOUDFLARE_1010_HINT}"
    return message


def _read_urlopen_response(
    req: request.Request,
    *,
    timeout: float,
    context: ssl.SSLContext | None,
    max_bytes: int = MAX_MOCK_API_RESPONSE_BYTES,
) -> str:
    opener = _build_urlopen_opener(context=context)

    try:
        with opener.open(req, timeout=timeout) as response:
            body = _read_limited_response_body(response, max_bytes=max_bytes)
            try:
                return body.decode("utf-8")
            except UnicodeDecodeError as exc:
                raise ValueError("Mock API response is not valid UTF-8") from exc
    except error.HTTPError as exc:
        error_body = _read_limited_response_body(exc, max_bytes=max_bytes)
        detail = error_body.decode("utf-8", errors="replace")
        raise ValueError(_format_http_error(exc.code, detail)) from exc
    except error.URLError as exc:
        if _is_ssl_unexpected_eof_error(exc):
            raise exc
        raise ValueError(f"Mock API request failed: {exc.reason}") from exc


def _post_json(url: str, body: bytes, *, timeout: float = 30) -> str:
    req = request.Request(
        url,
        data=body,
        headers=_build_mock_api_request_headers(),
        method="POST",
    )

    parsed = parse.urlparse(url)
    if parsed.scheme == "http":
        return _read_urlopen_response(req, timeout=timeout, context=None)

    if parsed.scheme != "https":
        raise ValueError("Mock API URL must use http or https")

    try:
        return _read_urlopen_response(
            req,
            timeout=timeout,
            context=_create_ssl_context(max_tls13=True),
        )
    except error.URLError as exc:
        if not _is_ssl_unexpected_eof_error(exc):
            raise ValueError(f"Mock API request failed: {exc.reason}") from exc

        try:
            return _read_urlopen_response(
                req,
                timeout=timeout,
                context=_create_ssl_context(max_tls13=False),
            )
        except error.URLError as retry_exc:
            reason = retry_exc.reason if retry_exc.reason is not None else retry_exc
            raise ValueError(_format_ssl_error(reason)) from retry_exc


def fetch_mock_stage_webhook(params: MockApiParams) -> dict[str, Any]:
    api_host = params.api_host.strip()
    card_unique_id = params.card_unique_id.strip()
    account = params.account.strip()
    password = params.password.strip()

    if not api_host:
        raise ValueError("API Host is required")
    if not card_unique_id:
        raise ValueError("Card Unique ID is required")
    if not account:
        raise ValueError("Account is required")
    if not password:
        raise ValueError("Password is required")

    validate_mock_api_host(api_host)

    url = f"{normalize_api_host(api_host)}/api/v1/mock/card_webhook_mock"
    body = json.dumps(
        {
            "account": account,
            "password": password,
            "card_unique_id": card_unique_id,
        }
    ).encode("utf-8")

    raw = _post_json(url, body)

    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError("Mock API returned invalid JSON") from exc

    if not isinstance(parsed, dict):
        raise ValueError("Mock API returned an unexpected response")

    if not is_mock_api_success(parsed.get("success")):
        message = parsed.get("message") or "Mock API returned an unsuccessful response"
        status_code = parsed.get("status_code", "unknown")
        raise ValueError(f"{message} (status_code: {status_code})")

    if "data" not in parsed or parsed["data"] is None:
        message = parsed.get("message") or "Mock API returned an unsuccessful response"
        status_code = parsed.get("status_code", "unknown")
        raise ValueError(f"{message} (status_code: {status_code})")

    data = parsed["data"]
    if not isinstance(data, dict):
        raise ValueError("Mock API data must be an object")

    try:
        return validate_stage_webhook_payload(data)
    except ValueError as exc:
        raise ValueError(f"Mock API data validation failed: {exc}") from exc
