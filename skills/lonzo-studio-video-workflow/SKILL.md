---
name: lonzo-studio-video-workflow
description: Create, validate, submit, monitor, download, and revise short videos through the Lonzo Studio v2 API or MCP server.
---

# Lonzo Studio Video Workflow

Set `LONZO_STUDIO_BASE_URL` and `LONZO_STUDIO_API_KEY`, or connect to MCP at `POST {LONZO_STUDIO_BASE_URL}/mcp` with the same Bearer key.

## Workflow
1. **Discover capabilities**: call `get_capabilities`. Read `channel.channel_id`, `channel.usable_templates`, `renderers.shot_types`, and `channel.effective_qa_limits`.
2. **Read the schema**: call `get_schema` with `name="shotlist_v1"`. The schema is partial; `validate_spec` is authoritative. Start from `examples/minimal_spec.json`.
3. **Upload assets**: use `client.upload_asset()` or `lonzo-studio upload-asset FILE --kind image`. Over MCP, call `create_asset_upload`, then send the file with the returned `upload.method` to `upload.url`, including all `upload.headers` (`Content-Type` and `Content-Length`). Do not send the channel API key to that URL. If needed, call `get_asset` and confirm `asset.uploaded` is true.
4. **Validate**: call `validate_spec` with `spec`. On validation errors, fix the reported `field_errors` and validate again. Review warning messages.
5. **Preview**: call `create_preview` with `spec` and `options={"fps": 12, "scale": 0.5, "tts": "synthetic"}`. Follow the `lonzo-studio-preview-review` skill.
6. **Submit**: only submit a production render when the user wants one. Call `submit_spec` with `spec` and a stable `idempotency_key`.
7. **Wait**: use `client.wait_for_spec(spec_id, timeout_s=600)` or `lonzo-studio wait-spec SPEC_ID`. Poll `spec.state` from `get_spec_status`. Keep waiting during `draft`, `rendering`, and `rendered`; stop at `in_review` or any later state. Inspect the returned state because failed and withdrawn specs also stop polling.
8. **Download and review**: call `get_spec_qa_report` and `get_spec_artifacts`. Use `client.download_spec_artifacts(spec_id, directory)` to download video artifacts and covers. Signed URLs are temporary.
9. **Change or retry**:
   - `revise_spec` creates a new `spec_id` and withdraws the earlier spec and its pending reviews.
   - `rerender_spec` is allowed only for `failed`, `dead_letter`, `withdrawn`, or `rejected` specs that have no publishing queue items and have not been superseded.
   - `withdraw_spec` withdraws an unapproved or failed spec; use it only when requested.

See [Errors and Retries](../../docs/errors-and-retries.md). Never blindly retry a write operation that does not support idempotency keys.
