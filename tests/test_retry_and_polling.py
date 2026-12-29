"""Unit tests for retry safety, polling timeouts, and artifact downloads."""
from __future__ import annotations

import json
import urllib.error

import pytest

from lonzo_studio import LonzoAPIError, LonzoStudioClient, LonzoTimeoutError
from lonzo_studio import client as client_module


def retryable():
    return 503, {}, {"ok": False, "error_detail": {"code": "unavailable", "message": "Try again", "retryable": True}}


def make(outcomes, **kwargs):
    calls = []
    sleeps = []

    def transport(method, url, headers, body, timeout_s):
        calls.append({"method": method, "url": url, "headers": dict(headers), "timeout": timeout_s})
        outcome = outcomes[min(len(calls) - 1, len(outcomes) - 1)]
        if isinstance(outcome, Exception):
            raise outcome
        status, response_headers, payload = outcome
        raw = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
        return status, response_headers, raw

    client = LonzoStudioClient(
        base_url="https://api.example.com", api_key="example-key",
        transport=transport, sleep_fn=kwargs.pop("sleep_fn", sleeps.append), **kwargs,
    )
    return client, calls, sleeps


UNSAFE = [
    lambda c: c.create_preview_review_page(items=[{"preview_id": "prv_1", "label": "Cut A"}]),
    lambda c: c.create_asset_upload(kind="image", filename="a.png", content_type="image/png", size_bytes=3),
    lambda c: c.withdraw_spec("sp_1"),
]


@pytest.mark.parametrize("invoke", UNSAFE, ids=["review-page", "asset-upload", "withdraw"])
@pytest.mark.parametrize("failure", [retryable(), urllib.error.URLError("connection lost"), TimeoutError("timed out")])
def test_non_idempotent_writes_are_not_retried(invoke, failure):
    client, calls, sleeps = make([failure, (200, {}, {"ok": True})])
    with pytest.raises(LonzoAPIError) as info:
        invoke(client)
    assert info.value.retryable is False
    assert len(calls) == 1
    assert sleeps == []


@pytest.mark.parametrize("invoke", [
    lambda c: c.submit_spec({"spec_version": "short-spec-v1"}),
    lambda c: c.create_preview(spec={"spec_version": "short-spec-v1"}),
], ids=["submit", "preview"])
def test_keyed_writes_retry_transport_errors_with_same_key(invoke):
    client, calls, sleeps = make([urllib.error.URLError("connection lost"), (202, {}, {"ok": True})])
    assert invoke(client)["ok"] is True
    assert len(calls) == 2
    key = calls[0]["headers"]["Idempotency-Key"]
    assert key and calls[1]["headers"]["Idempotency-Key"] == key
    assert sleeps == [0.5]


def test_retry_after_within_cap_is_honored():
    status, _, body = retryable()
    client, calls, sleeps = make([(status, {"retry-after": "3"}, body), (200, {}, {"ok": True})])
    assert client.get_capabilities()["ok"] is True
    assert len(calls) == 2
    assert sleeps == [3.0]


def test_long_retry_after_raises_without_sleeping():
    status, _, body = retryable()
    client, calls, sleeps = make([(status, {"retry-after": "3600"}, body), (200, {}, {"ok": True})])
    with pytest.raises(LonzoAPIError) as info:
        client.get_capabilities()
    assert info.value.retry_after_s == 3600
    assert info.value.retryable is True
    assert len(calls) == 1
    assert sleeps == []


def test_exponential_backoff_is_capped():
    client, calls, sleeps = make(
        [TimeoutError("timed out")], max_retries=3, backoff_base_s=4, max_retry_delay_s=5,
    )
    with pytest.raises(LonzoAPIError) as info:
        client.get_capabilities()
    assert info.value.code == "transport_error"
    assert len(calls) == 4
    assert sleeps == [4, 5, 5]


@pytest.fixture
def clock(monkeypatch):
    now = [100.0]
    monkeypatch.setattr(client_module.time, "monotonic", lambda: now[0])

    def sleep(seconds):
        now[0] += seconds

    return now, sleep


@pytest.mark.parametrize("terminal", sorted(client_module.SPEC_DONE_STATES))
def test_wait_for_spec_returns_when_rendering_stops(clock, terminal):
    now, sleep = clock
    states = ["draft", "rendering", "rendered", terminal]
    client, calls, _ = make([(200, {}, {"spec": {"state": s}}) for s in states], sleep_fn=sleep)
    assert client.wait_for_spec("sp_1", timeout_s=60, poll_interval_s=5)["spec"]["state"] == terminal
    assert len(calls) == 4


@pytest.mark.parametrize("terminal", ["done", "failed"])
def test_wait_for_preview_returns_terminal_result(clock, terminal):
    now, sleep = clock
    states = ["queued", "rendering", terminal]
    client, calls, _ = make([(200, {}, {"state": s}) for s in states], sleep_fn=sleep)
    assert client.wait_for_preview("prv_1", timeout_s=60, poll_interval_s=5)["state"] == terminal
    assert len(calls) == 3


def test_wait_timeout_keeps_last_response_and_restores_request_timeout(clock):
    now, sleep = clock
    client, calls, _ = make([(200, {}, {"spec": {"state": "rendering"}})], sleep_fn=sleep, timeout_s=30)
    with pytest.raises(LonzoTimeoutError) as info:
        client.wait_for_spec("sp_1", timeout_s=12, poll_interval_s=5)
    assert now[0] == 112.0
    assert info.value.last_response == {"spec": {"state": "rendering"}}
    assert all(c["method"] == "GET" for c in calls)
    assert calls[-1]["timeout"] <= 2
    client.get_capabilities()
    assert calls[-1]["timeout"] == 30


def test_preview_timeout_with_failed_poll_request(clock):
    now, sleep = clock
    client, calls, _ = make([TimeoutError("timed out")], sleep_fn=sleep, backoff_base_s=3)
    with pytest.raises(LonzoTimeoutError):
        client.wait_for_preview("prv_1", timeout_s=5, poll_interval_s=1)
    assert now[0] == 105.0


def test_download_nested_artifacts_deduplicates_and_stays_in_directory(tmp_path):
    client, calls, _ = make([(200, {}, b"data")])
    dest = tmp_path / "out"
    response = {
        "artifacts": {
            "master_mp4": {"url": "https://files.example.com/a/master.mp4?sig=one", "expires_in_seconds": 900},
            "stream_video_url": "https://files.example.com/a/stream.mp4",
        },
        "covers": [
            {"url": "https://files.example.com/a/..%2F..%2Fescape.png"},
            {"url": "https://files.example.com/b/escape.png?sig=two"},
            {"url": "https://files.example.com/a/master.mp4?sig=other"},
            {"url": None},
        ],
        "cover_replacements": [{"url": "https://files.example.com/a/%2E%2E"}],
    }
    saved = client.download_artifacts(response, dest)
    assert len(calls) == 4
    assert "stream_video_url" not in saved
    assert saved["covers[2]"] == saved["master_mp4"]
    assert len(set(saved.values())) == 4
    assert all(p.resolve().parent == dest.resolve() for p in saved.values())
    assert sorted(p.name for p in tmp_path.iterdir()) == ["out"]

    preview, preview_calls, _ = make([(200, {}, b"data")])
    result = preview.download_artifacts({
        "video_url": "https://files.example.com/p/preview.mp4",
        "stream_video_url": "https://files.example.com/p/preview_stream.mp4",
        "report_url": "https://files.example.com/p/report.json",
    }, tmp_path / "preview")
    assert set(result) == {"video_url", "report_url"}
    assert len(preview_calls) == 2


def test_download_refuses_symlink_destination(tmp_path):
    client, calls, _ = make([(200, {}, b"data")])
    dest = tmp_path / "out"
    dest.mkdir()
    outside = tmp_path / "outside.mp4"
    outside.write_bytes(b"original")
    (dest / "master.mp4").symlink_to(outside)
    with pytest.raises(ValueError, match="Unsafe"):
        client.download_artifacts({"master_mp4": {"url": "https://files.example.com/master.mp4"}}, dest)
    assert calls == []
    assert outside.read_bytes() == b"original"


def test_example_spec_matches_bundled_schema():
    import pathlib
    jsonschema = pytest.importorskip("jsonschema")
    root = pathlib.Path(__file__).resolve().parents[1]
    spec = json.loads((root / "examples" / "minimal_spec.json").read_text())
    schema = json.loads((root / "schemas" / "shotlist_v1.json").read_text())["json_schema"]
    jsonschema.validate(spec, schema)
