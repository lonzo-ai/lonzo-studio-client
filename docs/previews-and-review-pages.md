# Previews and Review Pages

A preview lets you inspect timing, layout, and quality before submitting a production video. It does not create a review or publish anything.

## Check Your Daily Preview Quota
Check `channel.previews_used_today` and `channel.previews_remaining_today` from `GET /v1/capabilities`. The counter resets at midnight in the channel's `publish.timezone` (default `America/Los_Angeles`) and counts previews created that day in every state.

## Create a Preview
Pass either an inline `spec` or an existing `spec_id`. Both are keyword-only arguments in the Python client.

```python
prv = client.create_preview(
    spec=spec,
    options={"fps": 12, "scale": 0.5, "tts": "synthetic"},
)
preview_id = prv["preview_id"]
preview = client.wait_for_preview(preview_id, timeout_s=300, poll_interval_s=5)
```

Preview `state` starts as `queued`, changes to `rendering`, and finishes as `done` or `failed`. `wait_for_preview` raises `LonzoTimeoutError` if time runs out; the preview continues on the server. A `done` preview can still have failed quality gates, so inspect `gates`. For a `failed` preview, inspect `error_class` and `error_summary`.

CLI equivalent:
```bash
PREVIEW_ID=$(lonzo-studio preview --spec-file my_spec.json --options '{"fps":12,"scale":0.5,"tts":"synthetic"}' | python -c 'import json,sys; print(json.load(sys.stdin)["preview_id"])')
lonzo-studio wait-preview "$PREVIEW_ID" --timeout 300 --download-dir ./preview-out
```

## Inspect Preview Artifacts & `structure_check`
When finished, `get_preview(preview_id)` returns short-lived URLs in `artifacts`:
- `video_url`: downloadable video.
- `stream_video_url`: video for streaming playback; `download_artifacts` skips it to avoid downloading a second copy.
- `contact_sheet_url`: overview image.
- `report_url`: JSON report with gate results and, for `shotlist_v1`, `structure_check`. Its `shots` list contains `shot_id`, `start_s`, `end_s`, and `duration_s`.

```python
saved = client.download_preview_artifacts(preview_id, "./preview-out")
```

Previews expire according to `channel.preview_retention_days` (default 7 days). Fetch the preview again to get fresh download URLs.

## Preview Review Pages
A review page is a **private, read-only** page showing 1–24 finished previews. Anyone who receives its viewing link can open it, so send the link only to the intended reviewer. Viewing the page does not approve or publish a video.

This endpoint is strict: unknown fields return HTTP 422. Each item requires `preview_id` and `label` (1–80 characters), and may include a `description` (up to 300 characters).

```python
created = client.create_preview_review_page(
    title="Candidate Cuts",
    items=[{"preview_id": preview_id, "label": "Cut A"}],
)
page = created["review_page"]
review_page_id = page["review_page_id"]
view_url = page["view_url"]  # Save or send this link now.

pages = client.list_preview_review_pages(limit=20)
details = client.get_preview_review_page(review_page_id)
client.revoke_preview_review_page(review_page_id)
```

`view_url` is returned **only when the page is created**. Later get and list responses do not include it; create a new page if you lose the link. The page expires at `expires_at`, which is the earliest expiry among its previews. Its `state` is `active`, `revoked`, or `expired`.

Creating a review page does not support idempotency keys, and the client does not automatically retry it. If the request fails without a clear response, call `list_preview_review_pages` before creating another page.
