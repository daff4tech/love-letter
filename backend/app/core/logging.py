"""Logging dengan redaksi otomatis untuk nilai yang resemblesecret."""

from __future__ import annotations

import logging
import re
import sys

_PATTERNS = [
    re.compile(r"(Bearer\s+)[A-Za-z0-9._\-]{8,}", re.I),
    re.compile(r"((?:api[_-]?key|key|token|secret|password|authorization)\"?\s*[:=]\s*\"?)[^\s\"',;]{6,}", re.I),
    re.compile(r"([?&](?:key|token|api_key)=)[^&\s]{6,}", re.I),
    re.compile(r"\b(sk-[A-Za-z0-9_\-]{8,})\b"),
    re.compile(r"\b(AIza[0-9A-Za-z_\-]{10,})\b"),
    re.compile(r"\b(gsk_[A-Za-z0-9_\-]{10,})\b"),
    re.compile(r"\b(hf_[A-Za-z0-9]{10,})\b"),
]


def redact(text: str) -> str:
    out = text
    for pattern in _PATTERNS:
        out = pattern.sub(lambda m: m.group(1) + "***REDACTED***", out)
    return out


class RedactingFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:  # noqa: A003
        try:
            message = record.getMessage()
        except Exception:  # pragma: no cover
            return True
        record.msg = redact(message)
        record.args = ()
        return True


def configure_logging(level: int = logging.INFO) -> None:
    root = logging.getLogger()
    if any(getattr(h, "_d4ai", False) for h in root.handlers):
        return
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)-7s %(name)s: %(message)s"))
    handler.addFilter(RedactingFilter())
    handler._d4ai = True  # type: ignore[attr-defined]
    root.addHandler(handler)
    root.setLevel(level)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
