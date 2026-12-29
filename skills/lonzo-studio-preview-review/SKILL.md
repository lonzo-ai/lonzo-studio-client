---
name: lonzo-studio-preview-review
description: Create preview renders, check preview quota and timing, and manage private preview review pages in Lonzo Studio v2.
---

# Lonzo Studio Preview & Review Page Workflow

1. **Check quota**: call `get_capabilities` and read `channel.previews_used_today`, `channel.previews_remaining_today`, and `channel.preview_daily_limit`. Stop or ask the user if no previews remain.
2. **Create a preview**: call `create_preview` with either `spec` or `spec_id`, `options={"fps": 12, "scale": 0.5, "tts": "synthetic"}`, and an `idempotency_key`.
3. **Wait**: use `client.wait_for_preview(preview_id, timeout_s=300)` or `lonzo-studio wait-preview PREVIEW_ID`. MCP callers poll `get_preview` with a deadline. States are `queued`, `rendering`, `done`, and `failed`. On failure, read `error_class` and `error_summary`.
4. **Inspect**: download with `client.download_preview_artifacts(preview_id, directory)`. Check `gates`, because `done` does not necessarily mean all quality checks passed. In the downloaded report, read `structure_check.shots` and compare durations with `channel.effective_qa_limits`. Look at the contact sheet for visual problems.
5. **Create a private review page** if the user wants one: call `create_preview_review_page` with optional `title` and 1–24 `items`. Each item requires the `preview_id` of a finished preview and a `label`; `description` is optional. Unknown fields are rejected.
6. **Save the link**: `review_page.view_url` is returned only at creation. Give it only to the intended reviewer. The page is private and read-only, and it expires at `review_page.expires_at`. It cannot approve or publish videos.
7. **Do not automatically retry creation**: creating a review page has no idempotency key. If the outcome is unclear, call `list_preview_review_pages` first.
8. **Revoke** when the user no longer wants access: `revoke_preview_review_page` with `review_page_id`, or `lonzo-studio review-page-revoke REVIEW_PAGE_ID`.
