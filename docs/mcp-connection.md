# Hosted MCP Connection

## Endpoint & Headers
- **URL**: `POST {LONZO_STUDIO_BASE_URL}/mcp` (Streamable HTTP).
- **Headers**: `Authorization: Bearer <your-channel-api-key>`, `Content-Type: application/json`, and `Accept: application/json, text/event-stream`.
- **Methods**: `POST` only; `GET` and `DELETE` return HTTP 405.
- **Protocol versions**: `2025-03-26` and `2025-06-18`.

## Discovering Tools
Call `tools/list` to retrieve available tools and their `inputSchema` and `outputSchema` definitions. Additional tools may be available on the server.

- Discovery: `get_capabilities`, `get_schema` (arguments: `{"name": "shotlist_v1"}`).
- Assets: `create_asset_upload`, `list_assets`, `get_asset`.
- Specs: `validate_spec`, `submit_spec`, `list_specs`, `get_spec_status`, `get_spec_artifacts`, `get_spec_qa_report`, `revise_spec`, `list_spec_revisions`, `rerender_spec`, `withdraw_spec`.
- Previews and review pages: `create_preview`, `get_preview`, `list_previews`, `create_preview_review_page`, `list_preview_review_pages`, `get_preview_review_page`, `revoke_preview_review_page`.

Listing schemas (`GET /v1/schemas`) is available through REST and the CLI; it has no separate MCP tool.

Pass `idempotency_key` as a tool argument to `submit_spec`, `revise_spec`, `rerender_spec`, and `create_preview`. It is required for revising and rerendering.

## Response Format
- **Success**: `content[0].text` contains JSON, and `structuredContent` contains the corresponding object.
- **Tool/API error**: `isError` is `true`; read the structured error JSON from `content[0].text`.
- **Unexpected server error**: JSON-RPC error code `-32603` ("Internal error").

## Binary Uploads & Downloads
1. Call `create_asset_upload` with `kind` (`image`, `font`, or `audio`), `filename`, `content_type`, `size_bytes`, and optionally `sha256` and `metadata`.
2. Read the response's `upload` object: `upload.method` (`PUT`), `upload.url`, `upload.headers`, and `upload.expires_in_seconds`. Send the file bytes to `upload.url` using that method and **all** of those headers, including `Content-Type` and `Content-Length`. Do not send your channel API key to the upload URL.
3. If needed, call `get_asset` with `{"asset_id": "..."}` to confirm the upload. Check that `asset.uploaded` is `true` and that `asset.uploaded_size_bytes` matches the file size.
4. Add the returned top-level `asset_id` to `visual.assets` and reference it from image shots.
5. Call `get_spec_artifacts` or `get_preview` for short-lived download URLs. Spec artifacts contain `artifacts[name].url`, with optional `covers` and `cover_replacements` lists at the top level. Preview artifacts contain direct URLs such as `artifacts.video_url`.

See [Errors and Retries](errors-and-retries.md) before retrying MCP write operations.

## Example JSON-RPC Call
```bash
curl -sS -X POST "$LONZO_STUDIO_BASE_URL/mcp" \
  -H "Authorization: Bearer $LONZO_STUDIO_API_KEY" \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  --data-raw '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"get_schema","arguments":{"name":"shotlist_v1"}}}'
```
