"""Structured error types for the Lonzo Studio v2 API."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


class LonzoConfigError(ValueError):
    """Raised when required client configuration (base URL or API key) is missing."""


@dataclass(frozen=True)
class FieldError:
    """Single structured field or request error returned by the API."""

    code: str
    message: str
    field: str | None = None
    allowed_values: list[Any] | None = None
    retryable: bool = False

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "FieldError":
        allowed = data.get("allowed_values")
        return cls(
            code=str(data.get("code") or "api_error"),
            message=str(data.get("message") or ""),
            field=data.get("field") if isinstance(data.get("field"), str) else None,
            allowed_values=list(allowed) if isinstance(allowed, list) else None,
            retryable=bool(data.get("retryable", False)),
        )


class LonzoAPIError(Exception):
    """Structured error raised for non-2xx responses from the Lonzo Studio API."""

    def __init__(
        self,
        *,
        status_code: int,
        code: str,
        message: str,
        field: str | None = None,
        allowed_values: list[Any] | None = None,
        retryable: bool = False,
        field_errors: list[FieldError] | None = None,
        raw: dict[str, Any] | None = None,
        retry_after_s: float | None = None,
    ) -> None:
        self.status_code = status_code
        self.code = code
        self.message = message
        self.field = field
        self.allowed_values = allowed_values
        self.retryable = retryable
        self.field_errors: list[FieldError] = field_errors or []
        self.raw: dict[str, Any] = raw or {}
        self.retry_after_s = retry_after_s
        loc = f" (field={field})" if field else ""
        super().__init__(f"HTTP {status_code} [{code}]{loc}: {message}")

    @classmethod
    def from_response(
        cls,
        status_code: int,
        body: Any,
        *,
        retry_after_s: float | None = None,
    ) -> "LonzoAPIError":
        if not isinstance(body, dict):
            retryable = status_code in (429, 502, 503, 504)
            return cls(
                status_code=status_code,
                code="http_error",
                message=str(body or f"HTTP {status_code}"),
                retryable=retryable,
                raw={"raw": body},
                retry_after_s=retry_after_s,
            )

        detail = body.get("error_detail") if isinstance(body.get("error_detail"), dict) else {}
        raw_fe = body.get("field_errors")
        field_errors = [
            FieldError.from_dict(item)
            for item in (raw_fe if isinstance(raw_fe, list) else [])
            if isinstance(item, dict)
        ]
        code = str(detail.get("code") or body.get("error") or f"http_{status_code}")
        message = str(
            detail.get("message")
            or body.get("message")
            or ("; ".join(str(e) for e in body.get("errors", [])) if isinstance(body.get("errors"), list) else "")
            or f"HTTP {status_code}"
        )
        field_name = detail.get("field") if isinstance(detail.get("field"), str) else None
        allowed = detail.get("allowed_values") if isinstance(detail.get("allowed_values"), list) else None
        if "retryable" in detail:
            retryable = bool(detail["retryable"])
        elif field_errors:
            retryable = any(fe.retryable for fe in field_errors)
        else:
            retryable = status_code in (429, 502, 503, 504)
        return cls(
            status_code=status_code,
            code=code,
            message=message,
            field=field_name,
            allowed_values=list(allowed) if allowed is not None else None,
            retryable=retryable,
            field_errors=field_errors,
            raw=body,
            retry_after_s=retry_after_s,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "status_code": self.status_code,
            "code": self.code,
            "message": self.message,
            "field": self.field,
            "allowed_values": self.allowed_values,
            "retryable": self.retryable,
            "field_errors": [
                {
                    "code": fe.code,
                    "message": fe.message,
                    "field": fe.field,
                    "allowed_values": fe.allowed_values,
                    "retryable": fe.retryable,
                }
                for fe in self.field_errors
            ],
        }


class LonzoTimeoutError(TimeoutError):
    """Raised when polling times out. The server-side job is not cancelled."""

    def __init__(self, message: str, *, last_response: dict[str, Any] | None = None):
        super().__init__(message)
        self.last_response = last_response
