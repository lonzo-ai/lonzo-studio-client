"""Typed Python client for the Lonzo Studio v2 HTTP API."""
from __future__ import annotations

import hashlib, http.client, math, re
import json
import mimetypes
import os
import pathlib
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from email.utils import parsedate_to_datetime
from typing import Any, Callable

from .errors import LonzoAPIError, LonzoConfigError, LonzoTimeoutError
from .models import CapabilitiesResponse, SchemaResponse, ValidationResponse

Transport = Callable[
    [str, str, dict[str, str], bytes | None, float],
    tuple[int, dict[str, str], bytes],
]


def _default_transport(
    method: str,
    url: str,
    headers: dict[str, str],
    body: bytes | None,
    timeout_s: float,
) -> tuple[int, dict[str, str], bytes]:
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            resp_headers = {k.lower(): v for k, v in resp.headers.items()}
            return resp.status, resp_headers, resp.read()
    except urllib.error.HTTPError as exc:
        resp_headers = {k.lower(): v for k, v in exc.headers.items()} if exc.headers else {}
        return exc.code, resp_headers, exc.read()


def _parse_retry_after(headers: dict[str, str]) -> float | None:
    raw = headers.get("retry-after")
    if not raw:
        return None
    try:
        value = float(raw.strip())
        return max(0.0, value) if math.isfinite(value) else None
    except ValueError:
        try:
            return max(0.0, parsedate_to_datetime(raw).timestamp() - time.time())
        except (TypeError, ValueError, OverflowError):
            return None


SPEC_DONE_STATES = frozenset({
    "in_review", "approved", "rejected", "withdrawn",
    "queued", "publishing", "published", "failed", "dead_letter",
})
PREVIEW_DONE_STATES = frozenset({"done", "failed"})


class LonzoStudioClient:
    """Synchronous typed client for the Lonzo Studio v2 API."""

    def __init__(
        self,
        *,
        base_url: str | None = None,
        api_key: str | None = None,
        timeout_s: float = 30.0,
        max_retries: int = 3,
        backoff_base_s: float = 0.5,
        transport: Transport | None = None,
        sleep_fn: Callable[[float], None] = time.sleep,
        max_retry_delay_s: float = 30.0,
    ) -> None:
        resolved_base = (base_url or os.environ.get("LONZO_STUDIO_BASE_URL") or "").strip().rstrip("/")
        if not resolved_base:
            raise LonzoConfigError(
                "Missing API base URL. Pass base_url=... or set LONZO_STUDIO_BASE_URL."
            )
        resolved_key = (api_key or os.environ.get("LONZO_STUDIO_API_KEY") or "").strip()
        if not resolved_key:
            raise LonzoConfigError(
                "Missing channel API key. Pass api_key=... or set LONZO_STUDIO_API_KEY."
            )
        self.base_url = resolved_base
        self._api_key = resolved_key
        self.timeout_s = timeout_s
        self.max_retries = max(0, int(max_retries))
        self.backoff_base_s = max(0.0, float(backoff_base_s))
        self.max_retry_delay_s = max(0.0, float(max_retry_delay_s))
        self._wait_deadline: float | None = None
        self._transport = transport or _default_transport
        self._sleep = sleep_fn

    def _request(
        self,
        method: str,
        path: str,
        *,
        query: dict[str, Any] | None = None,
        body: dict[str, Any] | None = None,
        idempotency_key: str | None = None,
        auto_idempotency: bool = False,
        auth: bool = True,
    ) -> dict[str, Any]:
        url = f"{self.base_url}{path}"
        if query:
            filtered = {k: str(v) for k, v in query.items() if v is not None}
            if filtered:
                url = f"{url}?{urllib.parse.urlencode(filtered)}"

        headers: dict[str, str] = {"Accept": "application/json"}
        if auth:
            headers["Authorization"] = f"Bearer {self._api_key}"

        raw_body: bytes | None = None
        if body is not None:
            raw_body = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"

        effective_idem = idempotency_key
        if not effective_idem and auto_idempotency:
            effective_idem = uuid.uuid4().hex
        method = method.upper()
        supports_key = method == "POST" and (
            path in ("/v1/specs", "/v1/previews")
            or bool(re.fullmatch(r"/v1/specs/[^/]+/(revise|rerender)", path))
        )
        if not supports_key:
            effective_idem = None
        if effective_idem:
            headers["Idempotency-Key"] = effective_idem
        can_retry = (
            method in ("GET", "HEAD")
            or (method == "POST" and path == "/v1/specs/validate")
            or bool(supports_key and effective_idem)
        )

        def can_again():
            return can_retry and attempt < self.max_retries and (
                self._wait_deadline is None or time.monotonic() < self._wait_deadline
            )

        def pause(delay):
            delay = min(self.max_retry_delay_s, max(0.0, delay))
            if self._wait_deadline is not None:
                delay = min(delay, max(0.0, self._wait_deadline - time.monotonic()))
            self._sleep(delay)

        attempt = 0
        while True:
            timeout = self.timeout_s
            if self._wait_deadline is not None:
                timeout = min(timeout, max(0.001, self._wait_deadline - time.monotonic()))
            try:
                status, resp_headers, resp_bytes = self._transport(method, url, headers, raw_body, timeout)
            except (urllib.error.URLError, TimeoutError, OSError, http.client.HTTPException) as exc:
                if not can_again():
                    raise LonzoAPIError(status_code=0, code="transport_error", message=str(exc), retryable=can_retry) from exc
                pause(self.backoff_base_s * (2 ** min(attempt, 16)))
                attempt += 1
                continue

            if not resp_bytes:
                parsed: Any = {}
            else:
                try:
                    parsed = json.loads(resp_bytes.decode("utf-8"))
                except (UnicodeDecodeError, json.JSONDecodeError):
                    parsed = resp_bytes.decode("utf-8", errors="replace")

            if 200 <= status < 300:
                return parsed if isinstance(parsed, dict) else {"data": parsed}

            retry_after = _parse_retry_after(resp_headers)
            err = LonzoAPIError.from_response(status, parsed, retry_after_s=retry_after)
            if not can_retry:
                err.retryable = False
            if err.retryable and can_again():
                if retry_after is not None and retry_after > self.max_retry_delay_s:
                    # Avoid both an excessive wait and retrying too early.
                    raise err
                delay = retry_after if retry_after is not None else self.backoff_base_s * (2 ** min(attempt, 16))
                pause(delay)
                attempt += 1
                continue
            raise err

    # --- Discovery & Health ---

    def health(self) -> dict[str, Any]:
        return self._request("GET", "/v1/health", auth=False)

    def get_capabilities(self) -> CapabilitiesResponse:
        return self._request("GET", "/v1/capabilities")  # type: ignore[return-value]

    def get_openapi(self) -> dict[str, Any]:
        return self._request("GET", "/v1/openapi.json")

    def list_schemas(self) -> dict[str, Any]:
        return self._request("GET", "/v1/schemas")

    def get_schema(self, name: str) -> SchemaResponse:
        return self._request("GET", f"/v1/schemas/{urllib.parse.quote(name, safe='')}")  # type: ignore[return-value]

    # --- Specs ---

    def validate_spec(self, spec: dict[str, Any], *, strict: bool = False) -> ValidationResponse:
        payload: dict[str, Any] = {"spec": spec}
        if strict:
            payload["strict"] = True
        return self._request("POST", "/v1/specs/validate", body=payload)  # type: ignore[return-value]

    def submit_spec(self, spec: dict[str, Any], *, idempotency_key: str | None = None) -> dict[str, Any]:
        return self._request(
            "POST",
            "/v1/specs",
            body={"spec": spec},
            idempotency_key=idempotency_key,
            auto_idempotency=True,
        )

    def list_specs(self, *, limit: int | None = None) -> dict[str, Any]:
        return self._request("GET", "/v1/specs", query={"limit": limit})

    def get_spec_status(self, spec_id: str) -> dict[str, Any]:
        return self._request("GET", f"/v1/specs/{urllib.parse.quote(spec_id, safe='')}")

    def withdraw_spec(self, spec_id: str) -> dict[str, Any]:
        return self._request("POST", f"/v1/specs/{urllib.parse.quote(spec_id, safe='')}/withdraw", body={})

    def revise_spec(
        self,
        spec_id: str,
        spec: dict[str, Any],
        *,
        reason: str | None = None,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {"spec": spec}
        if reason is not None:
            payload["reason"] = reason
        return self._request(
            "POST",
            f"/v1/specs/{urllib.parse.quote(spec_id, safe='')}/revise",
            body=payload,
            idempotency_key=idempotency_key,
            auto_idempotency=True,
        )

    def list_spec_revisions(self, spec_id: str) -> dict[str, Any]:
        return self._request("GET", f"/v1/specs/{urllib.parse.quote(spec_id, safe='')}/revisions")

    def rerender_spec(
        self,
        spec_id: str,
        *,
        reason: str | None = None,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {}
        if reason is not None:
            payload["reason"] = reason
        return self._request(
            "POST",
            f"/v1/specs/{urllib.parse.quote(spec_id, safe='')}/rerender",
            body=payload,
            idempotency_key=idempotency_key,
            auto_idempotency=True,
        )

    def get_spec_artifacts(self, spec_id: str) -> dict[str, Any]:
        return self._request("GET", f"/v1/specs/{urllib.parse.quote(spec_id, safe='')}/artifacts")

    def get_spec_qa_report(self, spec_id: str) -> dict[str, Any]:
        return self._request("GET", f"/v1/specs/{urllib.parse.quote(spec_id, safe='')}/qa-report")

    # --- Previews ---

    def create_preview(
        self,
        *,
        spec: dict[str, Any] | None = None,
        spec_id: str | None = None,
        options: dict[str, Any] | None = None,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {}
        if spec is not None:
            payload["spec"] = spec
        if spec_id is not None:
            payload["spec_id"] = spec_id
        if options is not None:
            payload["options"] = options
        return self._request(
            "POST",
            "/v1/previews",
            body=payload,
            idempotency_key=idempotency_key,
            auto_idempotency=True,
        )

    def get_preview(self, preview_id: str) -> dict[str, Any]:
        return self._request("GET", f"/v1/previews/{urllib.parse.quote(preview_id, safe='')}")

    def list_previews(self, *, spec_id: str | None = None, limit: int | None = None) -> dict[str, Any]:
        return self._request("GET", "/v1/previews", query={"spec_id": spec_id, "limit": limit})

    # --- Preview Review Pages (strict schema) ---

    def create_preview_review_page(
        self,
        *,
        items: list[dict[str, Any]],
        title: str | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {"items": items}
        if title is not None:
            payload["title"] = title
        return self._request("POST", "/v1/preview-review-pages", body=payload)

    def list_preview_review_pages(self, *, limit: int | None = None) -> dict[str, Any]:
        return self._request("GET", "/v1/preview-review-pages", query={"limit": limit})

    def get_preview_review_page(self, review_page_id: str) -> dict[str, Any]:
        return self._request("GET", f"/v1/preview-review-pages/{urllib.parse.quote(review_page_id, safe='')}")

    def revoke_preview_review_page(self, review_page_id: str) -> dict[str, Any]:
        return self._request("DELETE", f"/v1/preview-review-pages/{urllib.parse.quote(review_page_id, safe='')}")

    # --- Assets ---

    def create_asset_upload(
        self,
        *,
        kind: str,
        filename: str,
        content_type: str,
        size_bytes: int,
        sha256: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "kind": kind,
            "filename": filename,
            "content_type": content_type,
            "size_bytes": size_bytes,
        }
        if sha256 is not None:
            payload["sha256"] = sha256
        if metadata is not None:
            payload["metadata"] = metadata
        return self._request("POST", "/v1/assets", body=payload)

    def list_assets(self, *, kind: str | None = None, limit: int | None = None) -> dict[str, Any]:
        return self._request("GET", "/v1/assets", query={"kind": kind, "limit": limit})

    def get_asset(self, asset_id: str) -> dict[str, Any]:
        return self._request("GET", f"/v1/assets/{urllib.parse.quote(asset_id, safe='')}")

    # --- High-level Binary Helpers ---

    def upload_asset(
        self,
        file_path: str | pathlib.Path,
        *,
        kind: str = "image",
        content_type: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        path = pathlib.Path(file_path)
        data = path.read_bytes()
        resolved_ct = content_type or mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        digest = hashlib.sha256(data).hexdigest()
        created = self.create_asset_upload(
            kind=kind,
            filename=path.name,
            content_type=resolved_ct,
            size_bytes=len(data),
            sha256=digest,
            metadata=metadata,
        )
        upload = created.get("upload")
        if not isinstance(upload, dict) or not upload.get("url"):
            raise LonzoAPIError(status_code=500, code="missing_upload_url",
                                message="Asset upload response did not include upload.url.",
                                retryable=False, raw=created)
        upload_url = upload["url"]
        if str(upload.get("method") or "PUT").upper() != "PUT":
            raise LonzoAPIError(status_code=500, code="unsupported_upload_method",
                                message="Asset upload response specified an unsupported method.",
                                retryable=False, raw=created)
        put_headers = {str(k): str(v) for k, v in (upload.get("headers") or {}).items()}
        status, _, resp_bytes = self._transport("PUT", str(upload_url), put_headers, data, self.timeout_s)
        if not (200 <= status < 300):
            raise LonzoAPIError(
                status_code=status,
                code="asset_upload_put_failed",
                message=resp_bytes.decode("utf-8", errors="replace") or f"Presigned PUT failed ({status})",
                retryable=status in (429, 500, 502, 503, 504),
            )
        return created

    def download_file(self, url: str, dest_path: str | pathlib.Path) -> pathlib.Path:
        target = pathlib.Path(dest_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        status, _, data = self._transport("GET", url, {}, None, self.timeout_s)
        if not (200 <= status < 300):
            raise LonzoAPIError(
                status_code=status,
                code="artifact_download_failed",
                message=f"Download failed with HTTP {status}",
                retryable=status in (429, 500, 502, 503, 504),
            )
        target.write_bytes(data)
        return target

    def download_artifacts(
        self,
        artifacts: dict[str, Any],
        dest_dir: str | pathlib.Path,
    ) -> dict[str, pathlib.Path]:
        """Download spec or preview artifacts and skip streaming copies.

        Pass the full get_spec_artifacts response to include its top-level
        covers and cover_replacements. An inner artifacts object also works.
        """
        if "artifacts" in artifacts and (
            isinstance(artifacts.get("artifacts"), dict) or artifacts.get("artifacts") is None
        ):
            collected: dict[str, Any] = dict(artifacts.get("artifacts") or {})
            for key in ("covers", "cover_replacements"):
                if key in artifacts:
                    collected[key] = artifacts[key]
            artifacts = collected

        out_dir = pathlib.Path(dest_dir).resolve()
        out_dir.mkdir(parents=True, exist_ok=True)
        found: list[tuple[str, str]] = []

        def walk(value: Any, key: str) -> None:
            if isinstance(value, str):
                if value.startswith(("http://", "https://")):
                    found.append((key, value))
            elif isinstance(value, dict):
                if "url" in value or "download_url" in value:
                    url = value.get("url") or value.get("download_url")
                    if isinstance(url, str):
                        walk(url, key)
                    return
                for child, item in value.items():
                    name = str(child)
                    if name in ("cover_applications", "labels", "qa", "warnings") or "stream" in name.lower():
                        continue
                    walk(item, f"{key}.{name}" if key else name)
            elif isinstance(value, list):
                for i, item in enumerate(value):
                    walk(item, f"{key}[{i}]")

        walk(artifacts, "")
        downloaded: dict[str, pathlib.Path] = {}
        seen: dict[tuple[str, str, str], pathlib.Path] = {}
        used: set[str] = set()
        for key, url in found:
            parsed = urllib.parse.urlparse(url)
            identity = (parsed.scheme, parsed.netloc, parsed.path)
            if identity in seen:
                downloaded[key] = seen[identity]
                continue
            raw_name = urllib.parse.unquote(parsed.path).replace(chr(92), "/").split("/")[-1]
            name = re.sub(r"[^A-Za-z0-9._-]", "_", raw_name).lstrip(".")
            if not name:
                name = (re.sub(r"[^A-Za-z0-9_-]", "_", key) or "artifact") + ".bin"
            if len(name) > 180:
                suffix = pathlib.PurePosixPath(name).suffix[:20]
                name = name[:180-len(suffix)] + suffix
            stem, suffix = pathlib.PurePosixPath(name).stem, pathlib.PurePosixPath(name).suffix
            candidate, n = name, 1
            while candidate.casefold() in used:
                candidate = f"{stem}-{n}{suffix}"
                n += 1
            used.add(candidate.casefold())
            target = out_dir / candidate
            if target.is_symlink() or target.resolve().parent != out_dir:
                raise ValueError(f"Unsafe artifact destination: {candidate}")
            path = self.download_file(url, target)
            downloaded[key] = path
            seen[identity] = path
        return downloaded

    def download_spec_artifacts(self, spec_id: str, dest_dir: str | pathlib.Path) -> dict[str, pathlib.Path]:
        return self.download_artifacts(self.get_spec_artifacts(spec_id), dest_dir)

    def download_preview_artifacts(self, preview_id: str, dest_dir: str | pathlib.Path) -> dict[str, pathlib.Path]:
        return self.download_artifacts(self.get_preview(preview_id), dest_dir)

    def _wait(
        self,
        fetch: Callable[[], dict[str, Any]],
        state_of: Callable[[dict[str, Any]], Any],
        done: frozenset[str],
        timeout_s: float,
        poll_interval_s: float,
    ) -> dict[str, Any]:
        if timeout_s < 0 or poll_interval_s <= 0:
            raise ValueError("timeout_s must be >= 0 and poll_interval_s must be > 0")
        deadline = time.monotonic() + timeout_s
        last: dict[str, Any] | None = None
        previous = self._wait_deadline
        self._wait_deadline = deadline

        def timeout_error() -> LonzoTimeoutError:
            state = state_of(last) if last is not None else None
            return LonzoTimeoutError(f"Timed out after {timeout_s:g} seconds (last state: {state})", last_response=last)

        try:
            while True:
                try:
                    last = fetch()
                except LonzoAPIError as exc:
                    if time.monotonic() >= deadline:
                        raise timeout_error() from exc
                    raise
                if state_of(last) in done:
                    return last
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise timeout_error()
                self._sleep(min(poll_interval_s, remaining))
                if time.monotonic() >= deadline:
                    raise timeout_error()
        finally:
            self._wait_deadline = previous

    def wait_for_spec(self, spec_id: str, *, timeout_s: float = 600.0, poll_interval_s: float = 5.0) -> dict[str, Any]:
        """Wait until spec.state is no longer draft, rendering, or rendered.

        Returns the status response for both success and failure. Timing out
        does not cancel the server-side job.
        """
        return self._wait(lambda: self.get_spec_status(spec_id),
                          lambda r: (r.get("spec") or {}).get("state"),
                          SPEC_DONE_STATES, timeout_s, poll_interval_s)

    def wait_for_preview(self, preview_id: str, *, timeout_s: float = 300.0, poll_interval_s: float = 5.0) -> dict[str, Any]:
        """Wait until a preview reaches done or failed."""
        return self._wait(lambda: self.get_preview(preview_id), lambda r: r.get("state"),
                          PREVIEW_DONE_STATES, timeout_s, poll_interval_s)
