"""Small CLI for the Lonzo Studio v2 API (lonzo-studio)."""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
from typing import Any

from .client import LonzoStudioClient
from .errors import LonzoAPIError, LonzoConfigError


def _read_json(path_or_dash: str) -> Any:
    raw = sys.stdin.read() if path_or_dash == "-" else pathlib.Path(path_or_dash).read_text(encoding="utf-8")
    return json.loads(raw)


def _print_json(data: Any) -> None:
    print(json.dumps(data, indent=2, sort_keys=False))


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="lonzo-studio", description="Lonzo Studio v2 API CLI")
    p.add_argument("--base-url", help="API base URL (or set LONZO_STUDIO_BASE_URL)")
    p.add_argument("--api-key", help="Channel API key (or set LONZO_STUDIO_API_KEY)")
    p.add_argument("--idempotency-key", help="Explicit Idempotency-Key for mutating operations")
    sub = p.add_subparsers(dest="cmd", required=True)

    s_ws = sub.add_parser("wait-spec", help="Wait for a spec to finish rendering")
    s_ws.add_argument("spec_id")
    s_ws.add_argument("--timeout", type=float, default=600.0)
    s_ws.add_argument("--poll-interval", type=float, default=5.0)

    s_wp = sub.add_parser("wait-preview", help="Wait for a preview to finish or fail")
    s_wp.add_argument("preview_id")
    s_wp.add_argument("--timeout", type=float, default=300.0)
    s_wp.add_argument("--poll-interval", type=float, default=5.0)
    s_wp.add_argument("--download-dir")

    sub.add_parser("health", help="Check API health")
    sub.add_parser("capabilities", help="Fetch live capabilities, renderers, QA limits, and preview quota")
    sub.add_parser("openapi", help="Fetch live OpenAPI 3.1 document")
    sub.add_parser("schemas", help="List available spec JSON Schemas")

    s_schema = sub.add_parser("schema", help="Fetch one spec JSON Schema")
    s_schema.add_argument("name", help="Schema name (e.g. shotlist_v1 or a shot type)")

    s_val = sub.add_parser("validate", help="Validate a spec JSON file")
    s_val.add_argument("spec_file", help="Path to spec JSON (or '-' for stdin)")
    s_val.add_argument("--strict", action="store_true", help="Enable strict validation")

    s_sub = sub.add_parser("submit", help="Submit a spec JSON file for rendering")
    s_sub.add_argument("spec_file", help="Path to spec JSON (or '-' for stdin)")

    s_ls = sub.add_parser("specs", help="List specs")
    s_ls.add_argument("--limit", type=int)

    s_st = sub.add_parser("spec-status", help="Get spec render/review status")
    s_st.add_argument("spec_id")

    s_art = sub.add_parser("spec-artifacts", help="Get presigned artifact URLs for a spec")
    s_art.add_argument("spec_id")
    s_art.add_argument("--download-dir", help="Download all artifacts into this directory")

    s_qa = sub.add_parser("spec-qa", help="Get QA report for a spec")
    s_qa.add_argument("spec_id")

    s_wd = sub.add_parser("withdraw", help="Withdraw a spec")
    s_wd.add_argument("spec_id")

    s_rev = sub.add_parser("revise", help="Submit a revised spec")
    s_rev.add_argument("spec_id")
    s_rev.add_argument("spec_file")
    s_rev.add_argument("--reason")

    s_revs = sub.add_parser("revisions", help="List spec revisions")
    s_revs.add_argument("spec_id")

    s_rr = sub.add_parser("rerender", help="Re-render an existing spec")
    s_rr.add_argument("spec_id")
    s_rr.add_argument("--reason")

    s_prv = sub.add_parser("preview", help="Create a preview from a spec file or spec_id")
    s_prv.add_argument("--spec-file", help="Path to spec JSON")
    s_prv.add_argument("--spec-id", help="Existing spec_id to preview")
    s_prv.add_argument("--options", help="JSON object of preview options")

    s_pget = sub.add_parser("preview-status", help="Get preview status and artifact URLs")
    s_pget.add_argument("preview_id")
    s_pget.add_argument("--download-dir", help="Download all preview artifacts into this directory")

    s_pls = sub.add_parser("previews", help="List previews")
    s_pls.add_argument("--spec-id")
    s_pls.add_argument("--limit", type=int)

    s_rpc = sub.add_parser("review-page-create", help="Create a preview review page from JSON")
    s_rpc.add_argument("payload_file", help="JSON file with {title?, items: [...]}")

    s_rpl = sub.add_parser("review-pages", help="List preview review pages")
    s_rpl.add_argument("--limit", type=int)

    s_rpg = sub.add_parser("review-page-get", help="Get a preview review page")
    s_rpg.add_argument("review_page_id")

    s_rpr = sub.add_parser("review-page-revoke", help="Revoke a preview review page")
    s_rpr.add_argument("review_page_id")

    s_up = sub.add_parser("upload-asset", help="Register and upload a local asset file")
    s_up.add_argument("file_path")
    s_up.add_argument("--kind", default="image")
    s_up.add_argument("--content-type")

    s_als = sub.add_parser("assets", help="List assets")
    s_als.add_argument("--kind")
    s_als.add_argument("--limit", type=int)

    s_ag = sub.add_parser("asset", help="Get one asset record")
    s_ag.add_argument("asset_id")

    return p


def main(argv: list[str] | None = None, *, client: LonzoStudioClient | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        cli = client or LonzoStudioClient(base_url=args.base_url, api_key=args.api_key)
        cmd = args.cmd
        if cmd == "wait-spec":
            res = cli.wait_for_spec(args.spec_id, timeout_s=args.timeout, poll_interval_s=args.poll_interval)
        elif cmd == "wait-preview":
            res = cli.wait_for_preview(args.preview_id, timeout_s=args.timeout, poll_interval_s=args.poll_interval)
            if args.download_dir:
                saved = cli.download_artifacts(res, args.download_dir)
                res = dict(res, downloaded={k: str(v) for k, v in saved.items()})
        elif cmd == "health":
            res = cli.health()
        elif cmd == "capabilities":
            res = cli.get_capabilities()
        elif cmd == "openapi":
            res = cli.get_openapi()
        elif cmd == "schemas":
            res = cli.list_schemas()
        elif cmd == "schema":
            res = cli.get_schema(args.name)
        elif cmd == "validate":
            res = cli.validate_spec(_read_json(args.spec_file), strict=args.strict)
        elif cmd == "submit":
            res = cli.submit_spec(_read_json(args.spec_file), idempotency_key=args.idempotency_key)
        elif cmd == "specs":
            res = cli.list_specs(limit=args.limit)
        elif cmd == "spec-status":
            res = cli.get_spec_status(args.spec_id)
        elif cmd == "spec-artifacts":
            res = cli.get_spec_artifacts(args.spec_id)
            if args.download_dir:
                saved = cli.download_artifacts(res, args.download_dir)
                res = dict(res, downloaded={k: str(v) for k, v in saved.items()})
        elif cmd == "spec-qa":
            res = cli.get_spec_qa_report(args.spec_id)
        elif cmd == "withdraw":
            res = cli.withdraw_spec(args.spec_id)
        elif cmd == "revise":
            res = cli.revise_spec(
                args.spec_id,
                _read_json(args.spec_file),
                reason=args.reason,
                idempotency_key=args.idempotency_key,
            )
        elif cmd == "revisions":
            res = cli.list_spec_revisions(args.spec_id)
        elif cmd == "rerender":
            res = cli.rerender_spec(args.spec_id, reason=args.reason, idempotency_key=args.idempotency_key)
        elif cmd == "preview":
            opts = json.loads(args.options) if args.options else None
            spec = _read_json(args.spec_file) if args.spec_file else None
            res = cli.create_preview(
                spec=spec,
                spec_id=args.spec_id,
                options=opts,
                idempotency_key=args.idempotency_key,
            )
        elif cmd == "preview-status":
            res = cli.get_preview(args.preview_id)
            if args.download_dir:
                saved = cli.download_artifacts(res, args.download_dir)
                res = dict(res, downloaded={k: str(v) for k, v in saved.items()})
        elif cmd == "previews":
            res = cli.list_previews(spec_id=args.spec_id, limit=args.limit)
        elif cmd == "review-page-create":
            payload = _read_json(args.payload_file)
            res = cli.create_preview_review_page(
                items=payload.get("items", []),
                title=payload.get("title"),
            )
        elif cmd == "review-pages":
            res = cli.list_preview_review_pages(limit=args.limit)
        elif cmd == "review-page-get":
            res = cli.get_preview_review_page(args.review_page_id)
        elif cmd == "review-page-revoke":
            res = cli.revoke_preview_review_page(args.review_page_id)
        elif cmd == "upload-asset":
            res = cli.upload_asset(args.file_path, kind=args.kind, content_type=args.content_type)
        elif cmd == "assets":
            res = cli.list_assets(kind=args.kind, limit=args.limit)
        elif cmd == "asset":
            res = cli.get_asset(args.asset_id)
        else:
            parser.error(f"Unknown command: {cmd}")
            return 2
        _print_json(res)
        return 0
    except LonzoConfigError as exc:
        print(json.dumps({"ok": False, "error": "config_error", "message": str(exc)}), file=sys.stderr)
        return 2
    except TimeoutError as exc:
        print(json.dumps({"ok": False, "error": "timeout", "message": str(exc)}), file=sys.stderr)
        return 1
    except LonzoAPIError as exc:
        print(json.dumps({"ok": False, **exc.to_dict()}, indent=2), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
