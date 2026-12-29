"""Standalone unit tests for the Lonzo Studio Python client, CLI, and bundled schemas."""
from __future__ import annotations

import json
import pathlib
from typing import Any

import pytest

from lonzo_studio import CONTRACT_VERSION, LonzoAPIError, LonzoConfigError, LonzoStudioClient
from lonzo_studio.cli import main as cli_main

PKG_ROOT = pathlib.Path(__file__).resolve().parents[1]


def _make_transport(responses: list[tuple[int, dict[str, str], dict[str, Any] | bytes]]):
    calls: list[dict[str, Any]] = []

    def _transport(method: str, url: str, headers: dict[str, str], body: bytes | None, timeout_s: float):
        calls.append({"method": method, "url": url, "headers": dict(headers), "body": body})
        status, rh, payload = responses[min(len(calls) - 1, len(responses) - 1)]
        raw = payload if isinstance(payload, bytes) else json.dumps(payload).encode("utf-8")
        return status, rh, raw

    return calls, _transport


def test_config_requires_base_url_and_api_key(monkeypatch):
    monkeypatch.delenv("LONZO_STUDIO_BASE_URL", raising=False)
    monkeypatch.delenv("LONZO_STUDIO_API_KEY", raising=False)
    with pytest.raises(LonzoConfigError):
        LonzoStudioClient()
    with pytest.raises(LonzoConfigError):
        LonzoStudioClient(base_url="https://api.example.com")


def test_retries_only_when_retryable_true():
    calls, transport = _make_transport([
        (
            503,
            {"retry-after": "0"},
            {
                "ok": False,
                "error": "asset_check_unavailable",
                "error_detail": {"code": "asset_check_unavailable", "message": "Try again", "retryable": True},
            },
        ),
        (200, {}, {"ok": True, "errors": [], "warnings": []}),
    ])
    sleeps: list[float] = []
    client = LonzoStudioClient(
        base_url="https://api.example.com",
        api_key="example-key",
        max_retries=2,
        transport=transport,
        sleep_fn=sleeps.append,
    )
    res = client.validate_spec({"spec_version": "short-spec-v1"})
    assert res["ok"] is True
    assert len(calls) == 2
    assert sleeps == [0.0]


def test_never_retries_non_retryable_422():
    calls, transport = _make_transport([
        (
            422,
            {},
            {
                "ok": False,
                "error": "validation_error",
                "error_detail": {
                    "code": "validation_error",
                    "message": "visual.caption_style must be an object",
                    "field": "visual.caption_style",
                    "retryable": False,
                },
                "field_errors": [
                    {
                        "code": "validation_error",
                        "message": "visual.caption_style must be an object",
                        "field": "visual.caption_style",
                        "retryable": False,
                    }
                ],
            },
        ),
    ])
    sleeps: list[float] = []
    client = LonzoStudioClient(
        base_url="https://api.example.com",
        api_key="example-key",
        max_retries=3,
        transport=transport,
        sleep_fn=sleeps.append,
    )
    with pytest.raises(LonzoAPIError) as exc_info:
        client.validate_spec({"visual": {"caption_style": "editorial"}})
    err = exc_info.value
    assert err.status_code == 422
    assert err.retryable is False
    assert err.field == "visual.caption_style"
    assert len(err.field_errors) == 1
    assert len(calls) == 1
    assert sleeps == []


def test_idempotency_key_auto_and_explicit():
    calls, transport = _make_transport([
        (202, {}, {"ok": True, "spec_id": "sp_1", "state": "queued"}),
        (202, {}, {"ok": True, "spec_id": "sp_2", "state": "queued"}),
    ])
    client = LonzoStudioClient(base_url="https://api.example.com", api_key="example-key", transport=transport)
    client.submit_spec({"spec_version": "short-spec-v1"})
    client.submit_spec({"spec_version": "short-spec-v1"}, idempotency_key="fixed-key-123")
    assert calls[0]["headers"].get("Idempotency-Key")
    assert calls[1]["headers"].get("Idempotency-Key") == "fixed-key-123"


def test_upload_asset_and_download_artifacts(tmp_path):
    sample = tmp_path / "photo.png"
    sample.write_bytes(b"PNGDATA12345")
    calls, transport = _make_transport([
        (201, {}, {"ok": True, "asset_id": "ast_1", "upload": {"method": "PUT", "url": "https://uploads.example.com/put/1", "headers": {"Content-Type": "image/png", "Content-Length": "12"}, "expires_in_seconds": 900}}),
        (200, {}, b""),
        (200, {}, b"MP4BYTES"),
    ])
    client = LonzoStudioClient(base_url="https://api.example.com", api_key="example-key", transport=transport)
    created = client.upload_asset(sample, kind="image")
    assert created["asset_id"] == "ast_1"
    assert calls[1]["method"] == "PUT"
    assert calls[1]["headers"] == {"Content-Type": "image/png", "Content-Length": "12"}
    assert calls[1]["body"] == b"PNGDATA12345"
    saved = client.download_artifacts(
        {"video_url": "https://downloads.example.com/files/preview.mp4?sig=1"},
        tmp_path / "out",
    )
    assert saved["video_url"].read_bytes() == b"MP4BYTES"


def test_cli_capabilities_and_error_exit(capsys):
    _, transport = _make_transport([
        (200, {}, {"ok": True, "contract_version": CONTRACT_VERSION}),
        (422, {}, {"ok": False, "error_detail": {"code": "bad_spec", "message": "invalid", "retryable": False}}),
    ])
    client = LonzoStudioClient(base_url="https://api.example.com", api_key="example-key", transport=transport)
    assert cli_main(["capabilities"], client=client) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["contract_version"] == CONTRACT_VERSION
    assert cli_main(["schema", "missing"], client=client) == 1
    err = json.loads(capsys.readouterr().err)
    assert err["code"] == "bad_spec"
    assert err["retryable"] is False


def test_bundled_schemas_and_openapi_present():
    oa = json.loads((PKG_ROOT / "schemas" / "openapi.json").read_text(encoding="utf-8"))
    assert oa["openapi"] == "3.1.0"
    assert "/v1/capabilities" in oa["paths"]
    assert "/v1/schemas/{name}" in oa["paths"]
    sl = json.loads((PKG_ROOT / "schemas" / "shotlist_v1.json").read_text(encoding="utf-8"))
    assert sl["json_schema"]["x-schema-completeness"] == "partial"
