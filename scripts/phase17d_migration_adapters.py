"""Shared value adapters for the Phase 17D data-merge paths."""

from __future__ import annotations

import json
from typing import Any, Iterable

from psycopg.types.json import Json, Jsonb


def _adapt(value: Any, wrapper: type[Json] | type[Jsonb]) -> Any:
    if value is None or isinstance(value, wrapper):
        return value
    if isinstance(value, str):
        # Database drivers sometimes return JSON/JSONB values as serialized
        # text. Parse structured JSON once so it is not stored as a quoted
        # JSON string. Invalid JSON remains an ordinary JSON string value.
        try:
            decoded = json.loads(value)
        except (TypeError, ValueError, json.JSONDecodeError):
            decoded = value
        if decoded is not value:
            value = decoded
    if isinstance(value, (dict, list, tuple, str, int, float, bool)):
        return wrapper(value)
    raise TypeError("unsupported_json_value_type")


def adapt_json(value: Any) -> Any:
    """Adapt a Python value for a PostgreSQL JSON placeholder."""

    return _adapt(value, Json)


def adapt_jsonb(value: Any) -> Any:
    """Adapt a Python value for a PostgreSQL JSONB placeholder."""

    return _adapt(value, Jsonb)


def adapt_values(
    columns: Iterable[str],
    values: Iterable[Any],
    json_columns: Iterable[str] = (),
    jsonb_columns: Iterable[str] = (),
) -> tuple[Any, ...]:
    """Apply typed adapters only to schema-declared JSON/JSONB columns."""

    json_names = frozenset(json_columns)
    jsonb_names = frozenset(jsonb_columns)
    if json_names & jsonb_names:
        raise ValueError("json_column_declared_as_json_and_jsonb")
    return tuple(
        adapt_json(value) if column in json_names else adapt_jsonb(value) if column in jsonb_names else value
        for column, value in zip(columns, values, strict=True)
    )
