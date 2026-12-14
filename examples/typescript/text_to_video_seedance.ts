// Text-to-video with Seedance 2.5 on the HeyRuby Platform API (Node 18+).
//
//   export HEYRUBY_API_KEY=your_key
//   npm install && npx tsx text_to_video_seedance.ts "A slow push in on a lighthouse at dusk"
//
// Docs: https://platform.heyruby.studio/docs/quickstart

export {}; // makes this file a module (top-level await)

const BASE = "https://platform.heyruby.studio";
const MODEL = "bytedance/seedance-2.5";
const FINAL = ["completed", "failed", "canceled", "nsfw"];

const apiKey = process.env.HEYRUBY_API_KEY;
if (!apiKey) throw new Error("Set HEYRUBY_API_KEY first (create one at https://platform.heyruby.studio/keys)");
const headers = { Authorization: `Key ${apiKey}`, "Content-Type": "application/json" };
const sleep = (ms: number) => new Promise<void>((r) => setTimeout(r, ms));

const prompt = process.argv.slice(2).join(" ") || "A slow push in on a lighthouse at dusk, waves crashing on the rocks";

// 1. Submit. Same Idempotency-Key + same body returns the same job, so retries are safe.
const submit = await fetch(`${BASE}/models/${MODEL}/requests`, {
  method: "POST",
  headers: { ...headers, "Idempotency-Key": crypto.randomUUID() },
  body: JSON.stringify({ prompt, resolution: "720p", duration: 5, aspect_ratio: "16:9" }),
});
if (submit.status !== 202) throw new Error(`Submit failed: ${submit.status} ${await submit.text()}`);
const job = (await submit.json()) as { request_id: string; status: string; status_url: string; result_url: string };
console.log("Submitted", job.request_id);

// 2. Poll every 5 s until the job is final.
let status = job.status;
while (!FINAL.includes(status)) {
  await sleep(5000);
  const res = await fetch(job.status_url, { headers });
  if (res.status === 429 || res.status >= 500) {
    await sleep(Number(res.headers.get("retry-after") ?? 5) * 1000);
    continue;
  }
  status = ((await res.json()) as { status: string }).status;
  console.log("Status:", status);
}

// 3. Read the result. output.video.url is a signed mp4 link (valid at least 7 days).
const result = (await (await fetch(job.result_url, { headers })).json()) as {
  status: string;
  output?: { video?: { url: string } };
  error?: { code: string; message: string } | null;
};
if (result.status === "completed") console.log("Video:", result.output?.video?.url);
else console.error("Job ended:", result.status, result.error); // failed / canceled / nsfw are refunded
