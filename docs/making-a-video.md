# Making a Video End to End

## 1. Discover Channel Capabilities & Schema
```python
from lonzo_studio import LonzoStudioClient, LonzoTimeoutError

client = LonzoStudioClient()
caps = client.get_capabilities()
channel_id = caps["channel"]["channel_id"]
print("Usable templates:", caps["channel"]["usable_templates"])
print("QA limits:", caps["channel"]["effective_qa_limits"])
schema = client.get_schema("shotlist_v1")["json_schema"]
```

## 2. Upload Source Assets
Upload images, audio, or fonts before referencing them. The default `shotlist_v1` quality limits require three distinct source images.

```python
asset = client.upload_asset(
    "hero.jpg",
    kind="image",
    metadata={"license": "CC0", "credit": "Your Name"},
)
asset_id = asset["asset_id"]

# Optional: confirm that storage received the file.
check = client.get_asset(asset_id)["asset"]
assert check["uploaded"] is True
```

CLI equivalent:
```bash
lonzo-studio upload-asset hero.jpg --kind image
lonzo-studio asset "$ASSET_ID"
```

If you upload manually, `create_asset_upload` returns an `upload` object:
```json
{
  "method": "PUT",
  "url": "https://uploads.example.com/signed-upload",
  "headers": {"Content-Type": "image/jpeg", "Content-Length": "12345"},
  "expires_in_seconds": 900
}
```
Send the raw file bytes to `upload.url` with `upload.method`, and include every header in `upload.headers`. Use the URL before it expires. Do not attach your channel API key. If you need to confirm the upload, call `get_asset` and check `asset.uploaded`.

## 3. Write & Validate Your Spec
The following complete example is also included as `examples/minimal_spec.json`. Replace `your-channel` with `channel.channel_id`, and replace the three placeholder `asset_id` values in **both** `visual.assets` and `visual.shots` with your uploaded image IDs. Set each image's actual dimensions (`width_px`, `height_px`) and its real licensing information. Channel-specific requirements may require additional fields.

```json
{
  "spec_version": "short-spec-v1",
  "identity": {
    "channel_id": "your-channel",
    "brief_id": "moon-intro",
    "variant_id": "v1",
    "topic": {
      "title": "The Moon"
    }
  },
  "script": {
    "beats": [
      {
        "beat_index": 1,
        "narration": "The Moon travels around the Earth, staying close to our planet."
      },
      {
        "beat_index": 2,
        "narration": "One orbit takes about twenty-seven days relative to the stars."
      },
      {
        "beat_index": 3,
        "narration": "The same side of the Moon always faces the Earth."
      },
      {
        "beat_index": 4,
        "narration": "Earth is the third planet from the Sun in our system."
      },
      {
        "beat_index": 5,
        "narration": "These simple facts help explain how the Moon moves each month."
      },
      {
        "beat_index": 6,
        "narration": "Look up at night and you can see the Moon yourself."
      }
    ]
  },
  "visual": {
    "render_engine_family": "shotlist_v1",
    "caption_style": {
      "burned_in": true
    },
    "assets": [
      {
        "kind": "image",
        "asset_id": "ast_REPLACE_IMAGE_1",
        "width_px": 1080,
        "height_px": 1920,
        "provenance": {
          "source": "Original artwork",
          "license": "CC0",
          "credit": "Your Name"
        }
      },
      {
        "kind": "image",
        "asset_id": "ast_REPLACE_IMAGE_2",
        "width_px": 1080,
        "height_px": 1920,
        "provenance": {
          "source": "Original artwork",
          "license": "CC0",
          "credit": "Your Name"
        }
      },
      {
        "kind": "image",
        "asset_id": "ast_REPLACE_IMAGE_3",
        "width_px": 1080,
        "height_px": 1920,
        "provenance": {
          "source": "Original artwork",
          "license": "CC0",
          "credit": "Your Name"
        }
      }
    ],
    "shots": [
      {
        "shot_id": "s1",
        "shot_type": "image",
        "start": {
          "beat_index": 1
        },
        "asset_id": "ast_REPLACE_IMAGE_1"
      },
      {
        "shot_id": "s2",
        "shot_type": "image",
        "start": {
          "beat_index": 2
        },
        "asset_id": "ast_REPLACE_IMAGE_2"
      },
      {
        "shot_id": "s3",
        "shot_type": "image",
        "start": {
          "beat_index": 3
        },
        "asset_id": "ast_REPLACE_IMAGE_3"
      },
      {
        "shot_id": "s4",
        "shot_type": "card",
        "start": {
          "beat_index": 4
        },
        "fact_ids": [
          "f1"
        ],
        "graphic": {
          "title": "Earth",
          "rows": [
            {
              "key": "Position",
              "value": "Third planet"
            }
          ]
        }
      },
      {
        "shot_id": "s5",
        "shot_type": "counter",
        "start": {
          "beat_index": 5
        },
        "fact_ids": [
          "f1"
        ],
        "graphic": {
          "label": "Days per orbit",
          "start_value": 0,
          "end_value": 27
        }
      },
      {
        "shot_id": "s6",
        "shot_type": "card",
        "start": {
          "beat_index": 6
        },
        "fact_ids": [
          "f1"
        ],
        "graphic": {
          "title": "Look up",
          "rows": [
            {
              "key": "Object",
              "value": "The Moon"
            }
          ]
        }
      }
    ]
  },
  "fact_bank": {
    "facts": [
      {
        "fact_id": "f1",
        "text": "Earth is the third planet from the Sun, and the Moon orbits Earth about every 27 days.",
        "provenance": {
          "source_label": "NASA",
          "source_url": "https://science.nasa.gov/moon/"
        }
      }
    ]
  },
  "publish": {
    "hold_for_approval": true
  }
}
```

Each shot refers to a 1-based `script.beats` entry through `start.beat_index`. Graphic shots refer to `fact_bank.facts` through `fact_ids`. `publish.hold_for_approval` requests approval before publishing.

`visual.caption_style` is an object such as `{"burned_in": true}`. In `shotlist_v1`, only `burned_in` has an effect; every other key produces a non-fatal warning.

```python
import json

with open("examples/minimal_spec.json", encoding="utf-8") as f:
    spec = json.load(f)
spec["identity"]["channel_id"] = channel_id
# ...replace the example asset IDs and metadata with your uploaded assets...
result = client.validate_spec(spec)
print("Warnings:", result.get("warnings", []))
```

CLI: `lonzo-studio validate my_spec.json`. Invalid specs raise `LonzoAPIError`, usually with HTTP 422 and details in `field_errors`.

## 4. Run a Fast Preview (Recommended)
```python
created = client.create_preview(spec=spec, options={"fps": 12, "scale": 0.5, "tts": "synthetic"})
preview = client.wait_for_preview(created["preview_id"], timeout_s=300, poll_interval_s=5)
if preview["state"] != "done":
    raise RuntimeError(preview.get("error_summary") or preview.get("error_class"))
print(client.download_artifacts(preview, "./preview-out"))
print([g for g in preview.get("gates", []) if not g.get("passed")])
```
See [Previews and Review Pages](previews-and-review-pages.md).

## 5. Submit for Production Render
```python
submitted = client.submit_spec(spec, idempotency_key="moon-intro-v1")
spec_id = submitted["spec_id"]
```
CLI: `lonzo-studio --idempotency-key moon-intro-v1 submit my_spec.json`.

## 6. Poll Status & Download Artifacts
Read the lifecycle from `spec.state` in the `get_spec_status` response. The normal sequence is `draft` → `rendering` → `rendered` → `in_review`. The `rendered` state is intermediate; `in_review` means rendering and quality checks have finished and the video is awaiting review.

```python
try:
    status = client.wait_for_spec(spec_id, timeout_s=600, poll_interval_s=5)
except LonzoTimeoutError as exc:
    raise SystemExit(f"Stopped waiting; check {spec_id} later: {exc}")

state = status["spec"]["state"]
if state in ("failed", "dead_letter", "rejected", "withdrawn"):
    raise RuntimeError(f"Spec ended in {state}: {(status.get('render') or {}).get('error_summary')}")

saved = client.download_spec_artifacts(spec_id, "./output")
qa = client.get_spec_qa_report(spec_id)
```

`wait_for_spec` keeps polling while `spec.state` is `draft`, `rendering`, or `rendered`. It returns on `in_review`, `approved`, `rejected`, `withdrawn`, `queued`, `publishing`, `published`, `failed`, or `dead_letter`. A timeout raises `LonzoTimeoutError` and does not cancel the render.

CLI equivalents:
```bash
lonzo-studio wait-spec "$SPEC_ID" --timeout 600
lonzo-studio spec-artifacts "$SPEC_ID" --download-dir ./output
lonzo-studio spec-qa "$SPEC_ID"
```

`get_spec_artifacts` returns `artifacts`, whose entries are objects with `url` and `expires_in_seconds`. Its full response can also contain top-level `covers` and `cover_replacements` lists. `download_artifacts` accepts this full response, downloads each distinct file once, and skips streaming-only preview URLs. Download URLs are short-lived; request them again if they expire.

## 7. Revise, Rerender, or Withdraw
- **Revise**: `client.revise_spec(spec_id, updated_spec, reason="Tighten pacing")` creates and renders a new spec with a new `spec_id`, preserving `identity.brief_id` and `identity.variant_id`. The earlier spec and its pending reviews are withdrawn, and earlier approval links stop working. Wait for a spec that is still rendering, or withdraw it first. Approved, queued, publishing, and published specs cannot be revised unless all their publishing queue items have been cancelled. Use `client.list_spec_revisions(spec_id)` to see the revision history.
- **Rerender**: `client.rerender_spec(spec_id, reason="Retry after asset fix")` creates a new render of the same spec. It is allowed only when the spec is `failed`, `dead_letter`, `withdrawn`, or `rejected`, has no publishing queue items, and has not been superseded by a revision. Otherwise the API returns HTTP 409 `cannot_rerender_in_state`. Use a revision to change a successful render.
- **Withdraw**: `client.withdraw_spec(spec_id)` withdraws a spec in `draft`, `rendering`, `rendered`, `in_review`, or `failed`.
