# HeyRuby Platform Cookbook

Copy-paste examples for the [HeyRuby Platform API](https://platform.heyruby.studio): one API key, one request shape, many video and image models (Seedance 2.5 / 2.0, Veo 3.1, MiniMax Hailuo H3, MAGI-2, and more), plus an MCP server for Claude, Cursor and other AI tools.

- Platform: https://platform.heyruby.studio
- Quickstart: https://platform.heyruby.studio/docs/quickstart
- MCP server docs: https://platform.heyruby.studio/docs/mcp
- Webhooks: https://platform.heyruby.studio/docs/webhooks
- Pricing: https://platform.heyruby.studio/pricing
- Compare with Higgsfield: https://platform.heyruby.studio/compare/higgsfield
- OpenAPI 3.1 spec: https://platform.heyruby.studio/openapi.json
- LLM-friendly reference: https://platform.heyruby.studio/llms.txt

## The API in 30 seconds

- Base URL: `https://platform.heyruby.studio` (no `/v1` prefix)
- Auth header: `Authorization: Key $HEYRUBY_API_KEY` (`Bearer` is also accepted). Keys look like `hr_live_<prefix>_<secret>`; create one at https://platform.heyruby.studio/keys.
- Submit: `POST /models/{model_id}/requests` answers `202` with `request_id`, `status_url`, `result_url`. Send an `Idempotency-Key` header so retries never start a second job.
- Poll: `GET /requests/{request_id}/status` every 5 seconds until `completed`, `failed`, `canceled` or `nsfw`.
- Result: `GET /requests/{request_id}`, the video is `output.video.url` (signed mp4, valid at least 7 days).
- Failed, canceled and nsfw jobs are refunded. `POST /quote` gives an exact price for free.

## Seedance quickstart

Set your key first: `export HEYRUBY_API_KEY=your_key`.

### curl

```bash
BASE=https://platform.heyruby.studio
curl -sS -X POST "$BASE/models/bytedance/seedance-2.5/requests" \
  -H "Authorization: Key $HEYRUBY_API_KEY" -H "Content-Type: application/json" \
  -H "Idempotency-Key: my-first-clip-1" \
  -d '{"prompt":"A slow push in on a lighthouse at dusk, waves crashing on the rocks","resolution":"720p","duration":5,"aspect_ratio":"16:9"}'
# -> {"request_id":"req_...","status":"queued",...}
curl -sS "$BASE/requests/REQUEST_ID/status" -H "Authorization: Key $HEYRUBY_API_KEY"
curl -sS "$BASE/requests/REQUEST_ID" -H "Authorization: Key $HEYRUBY_API_KEY"   # output.video.url
```

### Python

```python
import os, time, uuid, requests  # pip install requests
BASE, H = "https://platform.heyruby.studio", {"Authorization": f"Key {os.environ['HEYRUBY_API_KEY']}"}
r = requests.post(f"{BASE}/models/bytedance/seedance-2.5/requests", headers={**H, "Idempotency-Key": str(uuid.uuid4())},
    json={"prompt": "A slow push in on a lighthouse at dusk", "resolution": "720p", "duration": 5, "aspect_ratio": "16:9"}, timeout=60)
r.raise_for_status(); rid = r.json()["request_id"]
while (s := requests.get(f"{BASE}/requests/{rid}/status", headers=H, timeout=30).json()["status"]) not in ("completed", "failed", "canceled", "nsfw"):
    time.sleep(5)
print(requests.get(f"{BASE}/requests/{rid}", headers=H, timeout=30).json()["output"]["video"]["url"] if s == "completed" else s)
```

### TypeScript / Node 18+

```ts
const BASE = "https://platform.heyruby.studio";
const headers = { Authorization: `Key ${process.env.HEYRUBY_API_KEY}`, "Content-Type": "application/json" };
const res = await fetch(`${BASE}/models/bytedance/seedance-2.5/requests`, { method: "POST",
  headers: { ...headers, "Idempotency-Key": crypto.randomUUID() },
  body: JSON.stringify({ prompt: "A slow push in on a lighthouse at dusk", resolution: "720p", duration: 5, aspect_ratio: "16:9" }) });
const { request_id } = await res.json();
let status = "queued";
while (!["completed", "failed", "canceled", "nsfw"].includes(status)) {
  await new Promise((r) => setTimeout(r, 5000));
  status = (await (await fetch(`${BASE}/requests/${request_id}/status`, { headers })).json()).status;
}
console.log((await (await fetch(`${BASE}/requests/${request_id}`, { headers })).json()).output?.video?.url);
```

The full, error-handling versions are in [`examples/`](examples/).

## Video Upscaler

Upscale any video to 720p, 1080p, 2K or 4K with Topaz Labs models (Proteus, Starlight 2.7, Starlight Fast 3, Starlight Precise 2.6, Astra 2, Theia Detail, Theia Fidelity, Nyx) or the ByteDance Seedance Upscaler (`BytedanceVideoUpscaler`, and its slower pro tier `BytedanceVideoUpscalerPro`; tuned for AI video such as Seedance clips; 1080p, 2k or 4k, default 2k, no prompt, 30 fps output). Audio is kept from the source. It is an app, so it uses `/apps/video-upscaler` instead of `/models/{model_id}/requests`:

- `GET /apps/video-upscaler`: models, limits and rules (no key needed).
- `POST /apps/video-upscaler/quote`: exact price, free. Body: `video_url` (public https mp4, mov or webm, up to 50 MB) **or** `request_id` (one of your own completed video requests), plus `model` (default `TopazProteus`), `resolution` (`720p`, `1080p`, `2k`, `4k`; default `1080p`, or `2k` for the two Seedance Upscaler models, which have no `720p`; never below the source) and, for `TopazAstra2` only, `prompt` (up to 500 characters).
- `POST /apps/video-upscaler/requests`: same body plus optional `max_credits`; answers `202` with `request_id`. Poll `/requests/{request_id}/status`, read `output.video.url` from `/requests/{request_id}` exactly like the other models.
- Limits: 1 to 120 s, source up to 3840x2160 and 30 fps, at least 128 px on the short edge; `TopazNyx` upscales at most 2x.

```bash
BASE=https://platform.heyruby.studio
curl -sS -X POST "$BASE/apps/video-upscaler/quote" \
  -H "Authorization: Key $HEYRUBY_API_KEY" -H "Content-Type: application/json" \
  -d '{"video_url":"https://example.com/clip.mp4","model":"TopazProteus","resolution":"1080p"}'
# -> {"credits":83,"model":"video-upscaler",...}
```

Full examples: [Python](examples/python/video_upscaler.py), [TypeScript](examples/typescript/video_upscaler.ts). In MCP clients call the `upscale_video` tool (see [examples/mcp/README.md](examples/mcp/README.md)). Docs: https://platform.heyruby.studio/docs/video-upscaler

## Models (verified against the live catalog)

Model ids are `vendor/model`. Use `GET /models` for the live catalog (ids, resolutions, durations, aspect ratios, limits). Highlights:

| Model | ID | Notes |
|---|---|---|
| Seedance 2.5 | `bytedance/seedance-2.5` | 480p/720p/1080p, 4-30 s, text/image/reference-to-video, native audio |
| Seedance 2.5 Flash / Draft | `bytedance/seedance-2.5-flash`, `bytedance/seedance-2.5-draft` | faster / cheaper tests |
| Seedance 2.0 (Fast, Mini) | `bytedance/seedance-2.0`, `-fast`, `-mini` | up to 4k on 2.0, 4-15 s |
| Veo 3.1 (Fast, Lite) | `google/veo-3.1`, `-fast`, `-lite` | 720p/1080p, 4-8 s |
| MiniMax Hailuo H3 (Highspeed, Lite) | `minimax/hailuo-h3`, `-highspeed`, `-lite` | the quickstart uses `hailuo-h3-lite` |
| MAGI-2 | `sand-ai/magi-2` | 1080p, 4-30 s |
| Image models | `google/nano-banana-3`, `openai/gpt-image-2.6`, `bytedance/seedream-5.5`, ... | see `GET /models?kind=image` |

Prices change; see https://platform.heyruby.studio/pricing or call `POST /quote`.

## Repository layout

| Path | What it is |
|---|---|
| `examples/python/text_to_video_seedance.py` | Submit, poll and print the video URL (Seedance 2.5) |
| `examples/python/image_to_video.py` | Animate a still image (`first_frame` input) |
| `examples/python/video_upscaler.py` | Upscale a video to 720p, 1080p, 2K or 4K with the Video Upscaler app (quote, submit, poll) |
| `examples/python/webhook_handler.py` | Flask receiver with HeyRuby-Signature (HMAC-SHA256) verification |
| `examples/typescript/` | Node/TypeScript: `text_to_video_seedance.ts`, `poll_result.ts`, `video_upscaler.ts` |
| `examples/mcp/` | MCP config for Claude Desktop and Cursor, plus a README |

## Run the examples

```bash
export HEYRUBY_API_KEY=your_key
pip install -r examples/python/requirements.txt
python examples/python/text_to_video_seedance.py "A paper boat on a rainy street at night"

cd examples/typescript && npm install
npx tsx text_to_video_seedance.ts "A paper boat on a rainy street at night"
```

Every example reads the key from `HEYRUBY_API_KEY`. Never commit keys; never put them in browser code.

## MCP

Connect Claude, Cursor, VS Code and more to `https://platform.heyruby.studio/mcp` (Streamable HTTP, OAuth or `Authorization: Bearer <API key>`). See [examples/mcp/README.md](examples/mcp/README.md).

## License

MIT, see [LICENSE](LICENSE). Copyright (c) 2026 RealGames AI.
