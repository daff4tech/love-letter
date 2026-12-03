"""Ekstraksi JSON dari keluaran LLM dan bantuan skema."""

from __future__ import annotations

import json
import re
from typing import Any

from pydantic import BaseModel, ValidationError

_FENCE = re.compile(r"```(?:json|JSON)?\s*(.*?)```", re.S)
_TRAILING_COMMA = re.compile(r",\s*([}\]])")


class JSONExtractionError(ValueError):
    pass


def _balanced_object(text: str) -> str | None:
    """Ambil objek/array JSON pertama yang seimbang secara kurung."""
    start = None
    for index, char in enumerate(text):
        if char in "{[":
            start = index
            break
    if start is None:
        return None
    stack: list[str] = []
    in_string = False
    escape = False
    for index in range(start, len(text)):
        char = text[index]
        if in_string:
            if escape:
                escape = False
            elif char == "\\":
                escape = True
            elif char == '"':
                in_string = False
            continue
        if char == '"':
            in_string = True
        elif char in "{[":
            stack.append("}" if char == "{" else "]")
        elif char in "}]":
            if not stack:
                return None
            expected = stack.pop()
            if char != expected:
                return None
            if not stack:
                return text[start : index + 1]
    return None


def extract_json(text: str) -> Any:
    """Ekstrak JSON dari teks LLM (code fence, prosa pengantar, trailing comma)."""
    if text is None:
        raise JSONExtractionError("Keluaran LLM kosong")
    candidates: list[str] = []
    for match in _FENCE.finditer(text):
        candidates.append(match.group(1).strip())
    stripped = text.strip()
    candidates.append(stripped)
    balanced = _balanced_object(stripped)
    if balanced:
        candidates.append(balanced)
    last_error: Exception | None = None
    for candidate in candidates:
        if not candidate:
            continue
        for attempt in (candidate, _TRAILING_COMMA.sub(r"\1", candidate)):
            try:
                return json.loads(attempt)
            except json.JSONDecodeError as exc:
                last_error = exc
    raise JSONExtractionError(f"Tidak ditemukan JSON yang valid: {last_error}")


def _example_for_annotation(annotation: Any, depth: int = 0) -> Any:
    """Nilai contoh untuk sebuah anotasi tipe Pydantic."""
    if depth > 4:
        return "..."
    origin = getattr(annotation, "__origin__", None)
    if origin is list or origin is set or origin is tuple:
        args = getattr(annotation, "__args__", (Any,))
        return [_example_for_annotation(args[0], depth + 1)]
    if origin is dict:
        args = getattr(annotation, "__args__", (Any, Any))
        return {"key": _example_for_annotation(args[1], depth + 1)}
    if origin is not None:  # Union / Optional
        args = [a for a in getattr(annotation, "__args__", ()) if a is not type(None)]
        return _example_for_annotation(args[0], depth + 1) if args else None
    if isinstance(annotation, type) and issubclass(annotation, BaseModel):
        return schema_example(annotation, depth + 1)
    if annotation is str:
        return "text"
    if annotation is int:
        return 0
    if annotation is float:
        return 0.0
    if annotation is bool:
        return False
    return "text"


def schema_example(schema: type[BaseModel], depth: int = 0) -> dict[str, Any]:
    example: dict[str, Any] = {}
    for name, field in schema.model_fields.items():
        example[name] = _example_for_annotation(field.annotation, depth)
    return example


def describe_schema(schema: type[BaseModel]) -> str:
    """Penjelasan skema yang ringkas untuk prompt model kecil."""
    lines: list[str] = []
    for name, field in schema.model_fields.items():
        annotation = field.annotation
        origin = getattr(annotation, "__origin__", None)
        if origin is list:
            inner = getattr(annotation, "__args__", (Any,))[0]
            kind = f"array of {getattr(inner, '__name__', 'values')}"
        elif isinstance(annotation, type) and issubclass(annotation, BaseModel):
            kind = "object {" + ", ".join(annotation.model_fields) + "}"
        else:
            kind = getattr(annotation, "__name__", "value")
        description = (field.description or "").strip()
        required = "required" if field.is_required() else "optional"
        lines.append(f"- {name} ({kind}, {required}){': ' + description if description else ''}")
    return "\n".join(lines)


def validate(schema: type[BaseModel], data: Any) -> BaseModel:
    return schema.model_validate(data)


def format_validation_error(exc: ValidationError | JSONExtractionError) -> str:
    if isinstance(exc, JSONExtractionError):
        return str(exc)
    messages = []
    for error in exc.errors():
        location = ".".join(str(part) for part in error.get("loc", ()))
        messages.append(f"{location or 'root'}: {error.get('msg', '')}")
    return "; ".join(messages[:8])
