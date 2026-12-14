"""Text-to-video with Seedance 2.5 on the HeyRuby Platform API.

Usage:
    export HEYRUBY_API_KEY=your_key
    pip install -r requirements.txt
    python text_to_video_seedance.py "A slow push in on a lighthouse at dusk"

Docs: https://platform.heyruby.studio/docs/quickstart
"""
import os
import sys
import time
import uuid

import requests

BASE = "https://platform.heyruby.studio"
MODEL = "bytedance/seedance-2.5"
FINAL = ("completed", "failed", "canceled", "nsfw")


def main() -> None:
    api_key = os.environ.get("HEYRUBY_API_KEY")
    if not api_key:
        sys.exit("Set HEYRUBY_API_KEY first (create a key at https://platform.heyruby.studio/keys)")
    headers = {"Authorization": f"Key {api_key}"}
    prompt = " ".join(sys.argv[1:]) or "A slow push in on a lighthouse at dusk, waves crashing on the rocks"
    body = {"prompt": prompt, "resolution": "720p", "duration": 5, "aspect_ratio": "16:9"}

    # Optional and free: the exact price for this body.
    quote = requests.post(f"{BASE}/quote", headers=headers, json={"model": MODEL, **body}, timeout=30)
    if quote.ok:
        print("Quote (credits):", quote.json().get("credits"))

    # Submit. Same Idempotency-Key + same body returns the same job, so retries are safe.
    r = requests.post(
        f"{BASE}/models/{MODEL}/requests",
        headers={**headers, "Idempotency-Key": str(uuid.uuid4())},
        json=body,
        timeout=60,
    )
    if r.status_code != 202:
        sys.exit(f"Submit failed: {r.status_code} {r.text}")
    request_id = r.json()["request_id"]
    print("Submitted", request_id)

    # Poll every 5 s until the job is final.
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
    print("Video:", result["output"]["video"]["url"])  # signed mp4, valid at least 7 days


if __name__ == "__main__":
    main()
