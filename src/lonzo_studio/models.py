"""Typed response aliases for the Lonzo Studio v2 API."""
from __future__ import annotations

from typing import Any, TypedDict


class RendererCapabilitiesDict(TypedDict, total=False):
    live_renderers: list[str]
    released_style_renderers: list[str]
    reject_non_shotlist_submissions: bool
    shot_types: list[str]
    graphic_kinds: list[str]


class ChannelCapabilitiesDict(TypedDict, total=False):
    channel_id: str
    published_templates: list[str]
    usable_templates: list[str]
    legacy_published_templates: list[str]
    enabled_style_renderers: list[str]
    preview_daily_limit: int | None
    preview_retention_days: int | None
    previews_used_today: int | None
    previews_remaining_today: int | None
    effective_qa_limits: dict[str, Any] | None


class CapabilitiesResponse(TypedDict, total=False):
    ok: bool
    contract_version: str
    api_version: str
    mcp_protocol_versions: list[str]
    worker_image_tag: str
    openapi_path: str
    renderers: RendererCapabilitiesDict
    features: dict[str, bool]
    limits: dict[str, Any]
    operations: list[dict[str, Any]]
    channel: ChannelCapabilitiesDict | None


class ValidationResponse(TypedDict, total=False):
    ok: bool
    errors: list[Any]
    warnings: list[Any]
    field_errors: list[dict[str, Any]]
    error: str | None
    message: str | None
    error_detail: dict[str, Any] | None
    resolved_template: dict[str, Any] | None
    resolved_features: list[str]


class SchemaResponse(TypedDict, total=False):
    ok: bool
    name: str
    kind: str
    engine_rules_available: bool
    json_schema: dict[str, Any]
    defaults: dict[str, Any] | None
