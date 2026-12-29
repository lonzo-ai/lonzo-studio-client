# Getting Started

## Prerequisites
Obtain these values from your Lonzo Studio provider or channel administrator:
1. **API Base URL**: set `LONZO_STUDIO_BASE_URL` to the service root, without a trailing `/v1` or `/mcp`.
2. **Channel API Key**: set `LONZO_STUDIO_API_KEY`.

The client and the examples in these guides send:
```text
Authorization: Bearer <your-channel-api-key>
```
The server also accepts the `X-API-Key` header. Your key determines which channel you can access.

## Install
Requires Python 3.10+.
```bash
pip install git+https://github.com/lonzo-ai/lonzo-studio-client
export LONZO_STUDIO_BASE_URL="https://api.example.com"
export LONZO_STUDIO_API_KEY="your-channel-api-key"
lonzo-studio health
lonzo-studio capabilities
```
You can instead pass `base_url=` and `api_key=` to `LonzoStudioClient()`. For the CLI, put the global `--base-url` option before the subcommand. Prefer the environment variable for your API key.

## Discover Capabilities First
Query `GET /v1/capabilities` (`client.get_capabilities()`, MCP `get_capabilities`) rather than hard-coding limits:

- `renderers.shot_types`: accepted `shot_type` values for `shotlist_v1`.
- `renderers.graphic_kinds`: supported graphic shot kinds.
- `channel.channel_id`: the channel associated with your key; use it as `identity.channel_id` in your spec.
- `channel.usable_templates`: templates your channel can currently use.
- `channel.effective_qa_limits`: quality thresholds applied to `shotlist_v1` renders for your channel.
- `channel.previews_used_today`, `channel.previews_remaining_today`, `channel.preview_daily_limit`: daily preview usage and allowance.
- `features`: feature flags such as `structured_errors`, `openapi`, `mcp_structured_content`, and `schema_discovery`.

## Runtime Schemas
- OpenAPI 3.1: `GET /v1/openapi.json` or `lonzo-studio openapi`.
- Spec schemas: `GET /v1/schemas` and `GET /v1/schemas/{name}`, or `lonzo-studio schemas` and `lonzo-studio schema shotlist_v1`.

The JSON Schema itself is returned in the `json_schema` field. A value of `"partial"` for `x-schema-completeness` means the schema does not describe every validation rule. Always call `POST /v1/specs/validate` before submitting.
