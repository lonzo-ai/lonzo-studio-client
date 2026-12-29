# Errors, Retries, and Idempotency

## Structured Error Shape
```json
{
  "ok": false,
  "error": "validation_error",
  "message": "visual.caption_style must be an object",
  "errors": ["visual.caption_style must be an object"],
  "error_detail": {
    "code": "validation_error",
    "message": "visual.caption_style must be an object",
    "field": "visual.caption_style",
    "allowed_values": null,
    "retryable": false
  },
  "field_errors": [
    {
      "code": "validation_error",
      "message": "visual.caption_style must be an object",
      "field": "visual.caption_style",
      "allowed_values": null,
      "retryable": false
    }
  ]
}
```

The Python client raises `LonzoAPIError`, with `status_code`, `code`, `message`, `field`, `allowed_values`, `retryable`, `retry_after_s`, `field_errors`, and the original response body in `raw`.

## Retry Policy
The client makes up to `max_retries=3` retries by default, totaling at most four attempts.

- **HTTP errors**: retried only when the response indicates `retryable: true`. If an error response has no structured retry flag, the client treats HTTP 429, 502, 503, and 504 as retryable.
- **Transport errors**: connection failures, timeouts, and interrupted responses can also be retried by the client.
- **Which requests can be retried**: read requests (GET), the read-only validation request (`POST /v1/specs/validate`), and `submit_spec`, `create_preview`, `revise_spec`, and `rerender_spec` when sent with an `Idempotency-Key`. Reused keys prevent duplicate jobs.
- **Other writes**: `create_asset_upload`, `create_preview_review_page`, `withdraw_spec`, and `revoke_preview_review_page` are not automatically retried, even if the server marks the error retryable or the connection fails. Check the current state before deciding whether to repeat the operation.
- **Fix invalid requests**: HTTP 400, 401, 403, 404, 409, and 422 normally require correcting the input or resolving a conflict. Inspect `field_errors` and change the request.
- **Delays**: the client uses exponential backoff, or `Retry-After` when provided (seconds or an HTTP date). The default maximum delay is `max_retry_delay_s=30` seconds. If the server requests a longer `Retry-After`, the client raises the error immediately with `retry_after_s` set, so you can wait and try again later.

The presigned file upload and download requests themselves are single attempts. If an upload is interrupted, call `get_asset` to check whether the file arrived.

## Idempotency Keys
`submit_spec`, `create_preview`, `revise_spec`, and `rerender_spec` accept `idempotency_key`, sent as the REST `Idempotency-Key` header. The server requires one for `revise_spec` and `rerender_spec`.

- Pass a stable key for each logical operation, such as `"moon-intro-v1"`, to safely repeat a call across separate client calls. Reusing a key with a different payload returns HTTP 409 `idempotency_key_conflict`.
- If you omit the key, the client generates one and reuses it for automatic retries within that same call.
- In the CLI, place `--idempotency-key KEY` before the subcommand.
