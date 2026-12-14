"""Image-to-video with Seedance 2.5: your still image becomes the first frame.

Usage:
    export HEYRUBY_API_KEY=your_key
    python image_to_video.py https://example.com/photo.jpg "Slow dolly in, hair moves in the wind"

The image URL must be public HTTPS (the API downloads and checks it before the job runs).
Docs: https://platform.heyruby.studio/explore/bytedance/seedance-2.5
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
        sys.exit("Set HEYRUBY_API_KEY first")
    if len(sys.argv) < 2:
        sys.exit("Usage: python image_to_video.py <public-https-image-url> [motion prompt]")
    image_url = sys.argv[1]
    prompt = " ".join(sys.argv[2:]) or "Subtle camera push in, natural movement"
    headers = {"Authorization": f"Key {api_key}"}

    body = {
        "prompt": prompt,
        "resolution": "720p",
        "duration": 5,
        # aspect_ratio is optional for image_to_video: the shape follows the first frame.
        "mode": "image_to_video",  # optional check, 422 MODE_MISMATCH if roles disagree
        "inputs": [{"type": "image", "url": image_url, "role": "first_frame"}],
    }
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
        sys.exit(f"Job ended {status}: {result.get('error')}")
    print("Video:", result["output"]["video"]["url"])


if __name__ == "__main__":
    main()
