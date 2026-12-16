// Upscale a video to 720p, 1080p, 2k or 4k with the HeyRuby Video Upscaler app (Topaz models or the ByteDance Seedance Upscaler).
//
//   export HEYRUBY_API_KEY=your_key
//   npx tsx video_upscaler.ts https://example.com/clip.mp4
//   npx tsx video_upscaler.ts req_8f2c4e1a9b7d TopazStarlight27 2k
//   npx tsx video_upscaler.ts https://example.com/clip.mp4 TopazAstra2 1080p "Keep faces natural"
//   npx tsx video_upscaler.ts https://example.com/clip.mp4 BytedanceVideoUpscaler   (2k by default)
//
// Arguments: <public https video URL or your own req_ id> [model] [resolution] [prompt].
// Models: TopazProteus (default), TopazStarlight27, TopazStarlightFast3, TopazStarlightPrecise26,
// TopazAstra2 (the only one that takes a prompt, max 500 characters), TopazTheiaDetail,
// TopazTheiaFidelity, TopazNyx (at most 2x the source short edge), BytedanceVideoUpscaler and
// BytedanceVideoUpscalerPro (the ByteDance Seedance Upscaler and its slower pro tier: 1080p, 2k or 4k,
// default 2k, no prompt, 30 fps output). Resolutions: 720p, 1080p, 2k, 4k (default 1080p).
// Audio is kept from the source. The example quotes first (free) and submits with max_credits set to
// the quote, so it never charges more than it showed. Set HEYRUBY_BASE_URL to use another environment.

export {}; // makes this file a module (top-level await)

const BASE = (process.env.HEYRUBY_BASE_URL ?? "https://platform.heyruby.studio").replace(/\/$/, "");
const FINAL = new Set(["completed", "failed", "canceled", "nsfw"]);

const apiKey = process.env.HEYRUBY_API_KEY;
const [source, model = "TopazProteus", resolutionArg, prompt] = process.argv.slice(2);
const isSeedanceUpscaler = model === "BytedanceVideoUpscaler" || model === "BytedanceVideoUpscalerPro";
const resolution = resolutionArg ?? (isSeedanceUpscaler ? "2k" : "1080p");
if (isSeedanceUpscaler && (resolution === "720p" || prompt)) throw new Error("The Seedance Upscaler offers 1080p, 2k or 4k and takes no prompt");
if (!apiKey) throw new Error("Set HEYRUBY_API_KEY first");
if (!source) throw new Error("Usage: tsx video_upscaler.ts <https video url | req_ id> [model] [resolution] [prompt]");
const headers = { Authorization: `Key ${apiKey}`, "Content-Type": "application/json" };
const sleep = (ms: number) => new Promise<void>((r) => setTimeout(r, ms));

// Send exactly one of video_url or request_id.
const body: Record<string, unknown> = {
  ...(source.startsWith("req_") ? { request_id: source } : { video_url: source }),
  model,
  resolution,
  ...(prompt ? { prompt } : {}),
};

// Free: checks the source and settings and returns the exact price in credits.
const quoteRes = await fetch(`${BASE}/apps/video-upscaler/quote`, { method: "POST", headers, body: JSON.stringify(body) });
if (!quoteRes.ok) throw new Error(`Quote failed: ${quoteRes.status} ${await quoteRes.text()}`);
const { credits } = (await quoteRes.json()) as { credits: number };
console.log("Quote (credits):", credits);

// Submit. max_credits refuses (nothing charged) if the price ever rises above the quote.
const submit = await fetch(`${BASE}/apps/video-upscaler/requests`, {
  method: "POST",
  headers: { ...headers, "Idempotency-Key": crypto.randomUUID() },
  body: JSON.stringify({ ...body, max_credits: credits }),
});
if (submit.status !== 202) throw new Error(`Submit failed: ${submit.status} ${await submit.text()}`);
const { request_id } = (await submit.json()) as { request_id: string };
console.log("Submitted", request_id);

// Poll every 5 s until the job is final (about a minute for a short clip).
let status = "queued";
while (!FINAL.has(status)) {
  await sleep(5000);
  const res = await fetch(`${BASE}/requests/${request_id}/status`, { headers });
  if (res.status === 429 || res.status >= 500) {
    await sleep(Number(res.headers.get("retry-after") ?? 5) * 1000);
    continue;
  }
  status = ((await res.json()) as { status: string }).status;
  if (!FINAL.has(status)) console.log("Status:", status);
}

const result = (await (await fetch(`${BASE}/requests/${request_id}`, { headers })).json()) as {
  status: string;
  credits_charged?: number;
  output?: { video?: { url: string } } | null;
  error?: { code: string; message: string } | null;
};
if (result.status === "completed") {
  console.log("Credits charged:", result.credits_charged);
  console.log("Video:", result.output?.video?.url); // signed mp4, valid at least 7 days
} else {
  console.error("Error:", result.error); // credits are refunded on failed, canceled and nsfw
  process.exitCode = 1;
}
