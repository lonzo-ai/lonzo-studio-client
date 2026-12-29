# Lonzo Studio v2 Client Package

Typed Python client, CLI, OpenAPI 3.1 specification, JSON Schemas, guides, and agent skills for the **Lonzo Studio v2 API**.

## What Is Included
- `schemas/`: OpenAPI 3.1 (`openapi.json`), operation manifest (`manifest.json`), and partial JSON Schema 2020-12 files for `shotlist_v1` and each supported shot type.
- `src/lonzo_studio/`: Python client (`LonzoStudioClient`) and CLI (`lonzo-studio`), with no required third-party runtime dependencies.
- `examples/minimal_spec.json`: A complete example video specification.
- `docs/`:
  - [Getting Started](docs/getting-started.md)
  - [MCP Connection](docs/mcp-connection.md)
  - [Making a Video End to End](docs/making-a-video.md)
  - [Previews and Review Pages](docs/previews-and-review-pages.md)
  - [Errors and Retries](docs/errors-and-retries.md)
- `skills/`: Agent skills `lonzo-studio-video-workflow` and `lonzo-studio-preview-review`.

## Quick Install & Setup
```bash
pip install git+https://github.com/lonzo-ai/lonzo-studio-client
export LONZO_STUDIO_BASE_URL="https://api.example.com"
export LONZO_STUDIO_API_KEY="your-channel-api-key"
lonzo-studio capabilities
```

Replace the example URL and key with the values provided for your channel. To install from a local checkout, run `pip install -e .` in the repository root.

```python
from lonzo_studio import LonzoStudioClient

client = LonzoStudioClient()  # reads LONZO_STUDIO_BASE_URL and LONZO_STUDIO_API_KEY
caps = client.get_capabilities()
print(caps["channel"]["usable_templates"])
```
