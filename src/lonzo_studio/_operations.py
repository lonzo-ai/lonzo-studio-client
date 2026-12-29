"""Generated operation metadata derived from the Lonzo Studio v2 contract."""
from __future__ import annotations

from typing import Any

OPERATIONS: list[dict[str, Any]] = [
  {
    "auth_required": true,
    "input_fields": [],
    "mcp_tool": "get_capabilities",
    "method": "GET",
    "name": "get_capabilities",
    "output_fields": [
      "ok",
      "contract_version",
      "api_version",
      "mcp_protocol_versions",
      "worker_image_tag",
      "openapi_path",
      "renderers",
      "features",
      "limits",
      "operations",
      "channel"
    ],
    "path": "/v1/capabilities",
    "tags": [
      "discovery"
    ]
  },
  {
    "auth_required": true,
    "input_fields": [
      "spec",
      "strict"
    ],
    "mcp_tool": "validate_spec",
    "method": "POST",
    "name": "validate_spec",
    "output_fields": [
      "ok",
      "errors",
      "warnings",
      "field_errors",
      "error",
      "message",
      "error_detail",
      "resolved_template",
      "resolved_features",
      "missing_assets",
      "bandit_dimensions"
    ],
    "path": "/v1/specs/validate",
    "tags": [
      "specs"
    ]
  },
  {
    "auth_required": true,
    "input_fields": [
      "spec_id"
    ],
    "mcp_tool": "get_spec_status",
    "method": "GET",
    "name": "get_spec_status",
    "output_fields": [
      "ok",
      "spec",
      "render",
      "review",
      "evidence_urls"
    ],
    "path": "/v1/specs/{spec_id}",
    "tags": [
      "specs"
    ]
  },
  {
    "auth_required": true,
    "input_fields": [
      "spec",
      "idempotency_key"
    ],
    "mcp_tool": "submit_spec",
    "method": "POST",
    "name": "submit_spec",
    "output_fields": [
      "ok",
      "spec_id",
      "render_id",
      "channel_id",
      "state",
      "template_ref",
      "feature_refs",
      "spec_s3_uri",
      "batch_job_id",
      "variance_profile",
      "bandit_dimensions",
      "warnings"
    ],
    "path": "/v1/specs",
    "tags": [
      "specs"
    ]
  },
  {
    "auth_required": true,
    "input_fields": [
      "limit"
    ],
    "mcp_tool": "list_specs",
    "method": "GET",
    "name": "list_specs",
    "output_fields": [
      "ok",
      "specs"
    ],
    "path": "/v1/specs",
    "tags": [
      "specs"
    ]
  },
  {
    "auth_required": true,
    "input_fields": [
      "spec_id"
    ],
    "mcp_tool": "withdraw_spec",
    "method": "POST",
    "name": "withdraw_spec",
    "output_fields": [
      "ok",
      "spec_id",
      "state"
    ],
    "path": "/v1/specs/{spec_id}/withdraw",
    "tags": [
      "specs"
    ]
  },
  {
    "auth_required": true,
    "input_fields": [
      "spec",
      "spec_id",
      "options",
      "idempotency_key"
    ],
    "mcp_tool": "create_preview",
    "method": "POST",
    "name": "create_preview",
    "output_fields": [
      "ok",
      "preview_id",
      "state",
      "source_spec_id",
      "options",
      "warnings"
    ],
    "path": "/v1/previews",
    "tags": [
      "previews"
    ]
  },
  {
    "auth_required": true,
    "input_fields": [
      "preview_id"
    ],
    "mcp_tool": "get_preview",
    "method": "GET",
    "name": "get_preview",
    "output_fields": [
      "ok",
      "preview_id",
      "state",
      "artifacts"
    ],
    "path": "/v1/previews/{preview_id}",
    "tags": [
      "previews"
    ]
  },
  {
    "auth_required": true,
    "input_fields": [
      "spec_id",
      "limit"
    ],
    "mcp_tool": "list_previews",
    "method": "GET",
    "name": "list_previews",
    "output_fields": [
      "ok",
      "previews"
    ],
    "path": "/v1/previews",
    "tags": [
      "previews"
    ]
  },
  {
    "auth_required": true,
    "input_fields": [
      "kind",
      "filename",
      "content_type",
      "size_bytes",
      "sha256",
      "metadata"
    ],
    "mcp_tool": "create_asset_upload",
    "method": "POST",
    "name": "create_asset_upload",
    "output_fields": [
      "ok",
      "asset_id",
      "channel_id",
      "kind",
      "filename",
      "content_type",
      "size_bytes",
      "max_size_bytes",
      "upload"
    ],
    "path": "/v1/assets",
    "tags": [
      "assets"
    ]
  },
  {
    "auth_required": true,
    "input_fields": [
      "kind",
      "limit"
    ],
    "mcp_tool": "list_assets",
    "method": "GET",
    "name": "list_assets",
    "output_fields": [
      "ok",
      "assets"
    ],
    "path": "/v1/assets",
    "tags": [
      "assets"
    ]
  },
  {
    "auth_required": true,
    "input_fields": [
      "asset_id"
    ],
    "mcp_tool": "get_asset",
    "method": "GET",
    "name": "get_asset",
    "output_fields": [
      "ok",
      "asset"
    ],
    "path": "/v1/assets/{asset_id}",
    "tags": [
      "assets"
    ]
  },
  {
    "auth_required": true,
    "input_fields": [
      "spec_id",
      "spec",
      "reason",
      "idempotency_key"
    ],
    "mcp_tool": "revise_spec",
    "method": "POST",
    "name": "revise_spec",
    "output_fields": [
      "ok",
      "spec_id",
      "render_id",
      "revises_spec_id",
      "spec_revision",
      "superseded_review_ids",
      "superseded_spec_ids",
      "batch_job_id",
      "state",
      "warnings"
    ],
    "path": "/v1/specs/{spec_id}/revise",
    "tags": [
      "specs"
    ]
  },
  {
    "auth_required": true,
    "input_fields": [
      "spec_id"
    ],
    "mcp_tool": "list_spec_revisions",
    "method": "GET",
    "name": "list_spec_revisions",
    "output_fields": [
      "ok",
      "revisions"
    ],
    "path": "/v1/specs/{spec_id}/revisions",
    "tags": [
      "specs"
    ]
  },
  {
    "auth_required": true,
    "input_fields": [
      "spec_id",
      "reason",
      "idempotency_key"
    ],
    "mcp_tool": "rerender_spec",
    "method": "POST",
    "name": "rerender_spec",
    "output_fields": [
      "ok",
      "spec_id",
      "render_id",
      "previous_state",
      "batch_job_id",
      "state",
      "warnings"
    ],
    "path": "/v1/specs/{spec_id}/rerender",
    "tags": [
      "specs"
    ]
  },
  {
    "auth_required": true,
    "input_fields": [
      "spec_id"
    ],
    "mcp_tool": "get_spec_artifacts",
    "method": "GET",
    "name": "get_spec_artifacts",
    "output_fields": [
      "ok",
      "spec_id",
      "render_id",
      "state",
      "attempt_count",
      "artifacts"
    ],
    "path": "/v1/specs/{spec_id}/artifacts",
    "tags": [
      "specs"
    ]
  },
  {
    "auth_required": true,
    "input_fields": [
      "spec_id"
    ],
    "mcp_tool": "get_spec_qa_report",
    "method": "GET",
    "name": "get_spec_qa_report",
    "output_fields": [
      "ok",
      "spec_id",
      "render_id",
      "state",
      "qa_report",
      "qa_results"
    ],
    "path": "/v1/specs/{spec_id}/qa-report",
    "tags": [
      "specs"
    ]
  },
  {
    "auth_required": true,
    "input_fields": [
      "title",
      "items"
    ],
    "mcp_tool": "create_preview_review_page",
    "method": "POST",
    "name": "create_preview_review_page",
    "output_fields": [
      "ok",
      "review_page"
    ],
    "path": "/v1/preview-review-pages",
    "tags": [
      "previews"
    ]
  },
  {
    "auth_required": true,
    "input_fields": [
      "limit"
    ],
    "mcp_tool": "list_preview_review_pages",
    "method": "GET",
    "name": "list_preview_review_pages",
    "output_fields": [
      "ok",
      "review_pages"
    ],
    "path": "/v1/preview-review-pages",
    "tags": [
      "previews"
    ]
  },
  {
    "auth_required": true,
    "input_fields": [
      "review_page_id"
    ],
    "mcp_tool": "get_preview_review_page",
    "method": "GET",
    "name": "get_preview_review_page",
    "output_fields": [
      "ok",
      "review_page"
    ],
    "path": "/v1/preview-review-pages/{review_page_id}",
    "tags": [
      "previews"
    ]
  },
  {
    "auth_required": true,
    "input_fields": [
      "review_page_id"
    ],
    "mcp_tool": "revoke_preview_review_page",
    "method": "DELETE",
    "name": "revoke_preview_review_page",
    "output_fields": [
      "ok",
      "review_page"
    ],
    "path": "/v1/preview-review-pages/{review_page_id}",
    "tags": [
      "previews"
    ]
  },
  {
    "auth_required": true,
    "input_fields": [
      "review_page_id"
    ],
    "mcp_tool": null,
    "method": "POST",
    "name": "revoke_preview_review_page_post",
    "output_fields": [
      "ok",
      "review_page"
    ],
    "path": "/v1/preview-review-pages/{review_page_id}/revoke",
    "tags": [
      "previews"
    ]
  },
  {
    "auth_required": true,
    "input_fields": [],
    "mcp_tool": null,
    "method": "GET",
    "name": "list_schemas",
    "output_fields": [
      "ok",
      "engine_rules_available",
      "schemas"
    ],
    "path": "/v1/schemas",
    "tags": [
      "discovery"
    ]
  },
  {
    "auth_required": true,
    "input_fields": [
      "name"
    ],
    "mcp_tool": "get_schema",
    "method": "GET",
    "name": "get_schema",
    "output_fields": [
      "ok",
      "name",
      "kind",
      "engine_rules_available",
      "json_schema",
      "defaults",
      "enums",
      "schemas",
      "note"
    ],
    "path": "/v1/schemas/{name}",
    "tags": [
      "discovery"
    ]
  }
]

OPERATIONS_BY_NAME: dict[str, dict[str, Any]] = {op["name"]: op for op in OPERATIONS}
