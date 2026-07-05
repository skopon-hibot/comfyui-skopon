from __future__ import annotations

import json
import re
from typing import Any

_INDEX_TOKEN_PATTERN = re.compile(r"^\[\s*(?P<index>-?\d+)\s*\]")
_KEY_TOKEN_PATTERN = re.compile(r"^[^.\[\]]+")


def normalize_path(path: str) -> str:
    normalized = (path or "").strip()
    if normalized.startswith("$."):
        return normalized[2:].strip()
    if normalized == "$":
        return ""
    if normalized.startswith("$"):
        return normalized[1:].lstrip(".").strip()
    return normalized


def parse_json_path(path: str) -> list[str | int]:
    normalized = normalize_path(path)
    if not normalized:
        return []

    tokens: list[str | int] = []
    pos = 0
    length = len(normalized)

    while pos < length:
        if normalized[pos] == ".":
            raise ValueError(f"Invalid JSON path: unexpected '.' in {path!r}")

        remainder = normalized[pos:]
        index_match = _INDEX_TOKEN_PATTERN.match(remainder)
        if index_match is not None:
            index = int(index_match.group("index"))
            if index < 0:
                raise ValueError(
                    f"Invalid JSON path: negative index [{index}] is not supported"
                )
            tokens.append(index)
            pos += index_match.end()
        else:
            key_match = _KEY_TOKEN_PATTERN.match(remainder)
            if key_match is None:
                raise ValueError(f"Invalid JSON path: {path!r}")
            tokens.append(key_match.group(0))
            pos += key_match.end()

        if pos < length:
            if normalized[pos] == "[":
                continue

            if normalized[pos] != ".":
                raise ValueError(f"Invalid JSON path: unexpected character in {path!r}")

            pos += 1
            if pos >= length:
                raise ValueError(f"Invalid JSON path: trailing '.' in {path!r}")
            if normalized[pos] == ".":
                raise ValueError(f"Invalid JSON path: empty path segment in {path!r}")
            if normalized[pos] == "[":
                raise ValueError(
                    f"Invalid JSON path: use bracket notation directly after key in {path!r}"
                )

    if not tokens:
        raise ValueError(f"Invalid JSON path: {path!r}")

    return tokens


def extract_by_path(data: Any, tokens: list[str | int]) -> Any:
    current = data

    for token in tokens:
        if isinstance(token, int):
            if not isinstance(current, list):
                raise ValueError(
                    f"Expected list for index [{token}], got {type(current).__name__}"
                )
            if token < 0 or token >= len(current):
                raise ValueError(f"List index out of range: [{token}]")
            current = current[token]
            continue

        if not isinstance(current, dict):
            if isinstance(current, list) and isinstance(token, str) and token.isdigit():
                raise ValueError(
                    f"Expected object for key {token!r}, got list; "
                    f"use bracket notation such as [{token}] for array indexes"
                )
            raise ValueError(
                f"Expected object for key {token!r}, got {type(current).__name__}"
            )
        if token not in current:
            raise ValueError(f"Key not found: {token!r}")
        current = current[token]

    return current


def value_to_string(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)
