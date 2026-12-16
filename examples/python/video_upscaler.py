"""Upscale a video to 720p, 1080p, 2K or 4K with the HeyRuby Video Upscaler app (Topaz models or the ByteDance Seedance Upscaler).

Usage:
    export HEYRUBY_API_KEY=your_key
    pip install -r requirements.txt
    python video_upscaler.py https://example.com/clip.mp4
    python video_upscaler.py req_8f2c4e1a9b7d --model TopazStarlight27 --resolution 2k
    python video_upscaler.py https://example.com/clip.mp4 --model TopazAstra2 --prompt "Keep faces natural"
    python video_upscaler.py https://example.com/clip.mp4 --model BytedanceVideoUpscaler  # 2k by default

The source is a public HTTPS video link (mp4, mov or webm, up to 50 MB) or the request_id of one
of your own completed video requests. Audio is kept from the source. Price depends on the source
length, the model and the output size; the example asks for the free quote first and then submits
with max_credits set to that quote, so it can never charge more than it showed you.

Set HEYRUBY_BASE_URL to point at another environment (default: https://platform.heyruby.studio).
Docs: https://platform.heyruby.studio/docs/video-upscaler
"""
import argparse
import os
import sys
import time
import uuid

import requests

BASE = os.environ.get("HEYRUBY_BASE_URL", "https://platform.heyruby.studio").rstrip("/")
FINAL = ("completed", "failed", "canceled", "nsfw")
MODELS = (
    "TopazProteus",  # default: fast, faithful upscale for most footage
    "TopazStarlight27",  # generative, newest Starlight
    "TopazStarlightFast3",  # generative, faster
    "TopazStarlightPrecise26",  # generative, legacy
    "TopazAstra2",  # creative, accepts a prompt (up to 500 characters)
    "TopazTheiaDetail",  # sharpens fine detail on clean footage
    "TopazTheiaFidelity",  # faithful, no over-sharpening
    "TopazNyx",  # denoise-focused, at most 2x the source short edge
    "BytedanceVideoUpscaler",  # Seedance Upscaler by ByteDance, tuned for AI video; 1080p/2k/4k, default 2k, no prompt
    "BytedanceVideoUpscalerPro",  # its slower pro tier (large-model restoration); 1080p/2k/4k, default 2k, no prompt
)
RESOLUTIONS = ("720p", "1080p", "2k", "4k")  # never below the source
SEEDANCE_UPSCALERS = ("BytedanceVideoUpscaler", "BytedanceVideoUpscalerPro")  # no 720p, default 2k, 30 fps output


def main() -> None:
    parser = argparse.ArgumentParser(description="Upscale a video with the HeyRuby Video Upscaler")
    parser.add_argument("source", help="public https video URL, or the request_id (req_...) of one of your videos")
    parser.add_argument("--model", default="TopazProteus", choices=MODELS)
    parser.add_argument("--resolution", choices=RESOLUTIONS, help="default 1080p (2k for the Seedance Upscaler models)")
    parser.add_argument("--prompt", help="optional guidance, TopazAstra2 only (max 500 characters)")
    args = parser.parse_args()

    api_key = os.environ.get("HEYRUBY_API_KEY")
    if not api_key:
        sys.exit("Set HEYRUBY_API_KEY first (create a key at https://platform.heyruby.studio/keys)")
    if args.resolution is None:
        args.resolution = "2k" if args.model in SEEDANCE_UPSCALERS else "1080p"
    if args.model in SEEDANCE_UPSCALERS and (args.resolution == "720p" or args.prompt):
        sys.exit("The Seedance Upscaler offers 1080p, 2k or 4k and takes no prompt")
    headers = {"Authorization": f"Key {api_key}"}

    # Send exactly one of video_url or request_id.
    body = {"request_id": args.source} if args.source.startswith("req_") else {"video_url": args.source}
    body.update({"model": args.model, "resolution": args.resolution})
    if args.prompt:
        body["prompt"] = args.prompt

    # Free: checks the source and settings and returns the exact price in credits.
    quote = requests.post(f"{BASE}/apps/video-upscaler/quote", headers=headers, json=body, timeout=60)
    if not quote.ok:
        sys.exit(f"Quote failed: {quote.status_code} {quote.text}")  # error.code and error.fix_hint say what to change
    credits = quote.json()["credits"]
    print("Quote (credits):", credits)

    # Submit. max_credits refuses (nothing charged) if the price ever rises above the quote.
    # Same Idempotency-Key + same body returns the same job, so retries are safe.
    r = requests.post(
        f"{BASE}/apps/video-upscaler/requests",
        headers={**headers, "Idempotency-Key": str(uuid.uuid4())},
        json={**body, "max_credits": credits},
        timeout=60,
    )
    if r.status_code != 202:
        sys.exit(f"Submit failed: {r.status_code} {r.text}")
    request_id = r.json()["request_id"]
    print("Submitted", request_id)

    # Poll every 5 s until the job is final (an upscale takes about a minute for a short clip).
    while True:
        s = requests.get(f"{BASE}/requests/{request_id}/status", headers=headers, timeout=30)
        if s.status_code == 429 or s.status_code >= 500:
            time.sleep(int(s.headers.get("Retry-After", "5")))
            continue
        status = s.json()["status"]
        if status in FINAL:
            break
        print("Status:", status)
        time.sleep(5)

    result = requests.get(f"{BASE}/requests/{request_id}", headers=headers, timeout=30).json()
    if status != "completed":
        sys.exit(f"Job ended {status}: {result.get('error')}")  # failed/canceled/nsfw are refunded
    print("Credits charged:", result.get("credits_charged"))
    print("Video:", result["output"]["video"]["url"])  # signed mp4, valid at least 7 days


if __name__ == "__main__":
    main()
