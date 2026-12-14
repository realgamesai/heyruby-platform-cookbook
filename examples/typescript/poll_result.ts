// Poll an existing HeyRuby request until it is final, then print the result.
//
//   export HEYRUBY_API_KEY=your_key
//   npx tsx poll_result.ts req_8f2c4e1a9b7d
//
// Status values: queued, in_progress, completed, failed, canceled, nsfw.
// Reads are limited to 60 per minute per key; poll every 5 to 10 seconds.

export {}; // makes this file a module (top-level await)

const BASE = "https://platform.heyruby.studio";
const FINAL = new Set(["completed", "failed", "canceled", "nsfw"]);

const apiKey = process.env.HEYRUBY_API_KEY;
const requestId = process.argv[2];
if (!apiKey) throw new Error("Set HEYRUBY_API_KEY first");
if (!requestId) throw new Error("Usage: tsx poll_result.ts <request_id>");
const headers = { Authorization: `Key ${apiKey}` };
const sleep = (ms: number) => new Promise<void>((r) => setTimeout(r, ms));

interface StatusBody {
  status: string;
  queue_position?: number;
  eta_seconds?: number;
  error?: { code: string; message: string } | null;
}

async function pollUntilFinal(id: string, everyMs = 5000): Promise<StatusBody> {
  for (;;) {
    const res = await fetch(`${BASE}/requests/${id}/status`, { headers });
    if (res.status === 429 || res.status >= 500) {
      await sleep(Number(res.headers.get("retry-after") ?? 5) * 1000);
      continue;
    }
    if (!res.ok) throw new Error(`Status failed: ${res.status} ${await res.text()}`);
    const body = (await res.json()) as StatusBody;
    if (FINAL.has(body.status)) return body;
    const where = body.queue_position ? ` (queue position ${body.queue_position})` : "";
    console.log(`Status: ${body.status}${where}`);
    await sleep(everyMs);
  }
}

const final = await pollUntilFinal(requestId);
const result = (await (await fetch(`${BASE}/requests/${requestId}`, { headers })).json()) as {
  status: string;
  credits_charged?: number;
  output?: { video?: { url: string }; images?: { url: string }[] } | null;
  error?: { code: string; message: string } | null;
};
console.log("Final status:", final.status, "credits charged:", result.credits_charged);
if (result.status === "completed") {
  if (result.output?.video) console.log("Video:", result.output.video.url);
  for (const img of result.output?.images ?? []) console.log("Image:", img.url);
} else {
  console.error("Error:", result.error); // credits are refunded on failed, canceled and nsfw
  process.exitCode = 1;
}
