#!/usr/bin/env python3
"""Generate remaining Grok clips without lip sync and stitch them."""

import sys
import time
import base64
import requests
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import Config

GROK_MODEL = "xai/grok-imagine-video/image-to-video"
AVATAR_PATH = Path("output/avatars/nano_solo_female_mid_30s_2.png")
AUDIO_DIR = Path("output/animated/unknown_parsed_cb16dbff")
OUTPUT_DIR = Path("output/animated/grok_pipeline")
FFMPEG_PATH = str(Path(__file__).parent.parent / "ffmpeg")

TALKING_PROMPT = """A woman talking expressively to camera in a podcast studio setting.
She uses natural hand gestures while speaking, nodding occasionally.
Warm studio lighting, professional setup.
Natural blinking and head movement. Engaging and friendly demeanor.
The woman looks directly at camera while explaining something with enthusiasm."""


def upload_image_to_fal(image_path: Path) -> str:
    """Upload image to fal.ai and return URL."""
    import mimetypes

    mime_type, _ = mimetypes.guess_type(str(image_path))
    if not mime_type:
        mime_type = "image/jpeg"

    headers = {
        "Authorization": f"Key {Config.FAL_API_KEY}",
        "Content-Type": "application/json"
    }

    # Request upload URL
    init_response = requests.post(
        "https://rest.alpha.fal.ai/storage/upload/initiate",
        headers=headers,
        json={"file_name": image_path.name, "content_type": mime_type},
        timeout=30
    )

    if init_response.status_code == 200:
        init_data = init_response.json()
        upload_url = init_data.get("upload_url")
        file_url = init_data.get("file_url")

        if upload_url:
            with open(image_path, "rb") as f:
                upload_response = requests.put(
                    upload_url,
                    data=f.read(),
                    headers={"Content-Type": mime_type},
                    timeout=60
                )

            if upload_response.status_code in [200, 201]:
                print(f"Image uploaded: {file_url}")
                return file_url

    print(f"Upload failed: {init_response.text}")
    return None


def generate_grok_clip(image_url: str, clip_num: int, duration: int = 15) -> Path:
    """Generate a single Grok clip."""
    output_path = OUTPUT_DIR / f"grok_base_{clip_num:02d}.mp4"

    if output_path.exists() and output_path.stat().st_size > 100000:
        print(f"SKIP: {output_path.name} already exists")
        return output_path

    headers = {
        "Authorization": f"Key {Config.FAL_API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "prompt": TALKING_PROMPT,
        "image_url": image_url,
        "duration": duration,
        "aspect_ratio": "9:16",
        "resolution": "720p"
    }

    queue_url = f"https://queue.fal.run/{GROK_MODEL}"
    print(f"\n[Clip {clip_num}] Submitting to Grok Imagine Video ({duration}s)...")

    response = requests.post(queue_url, headers=headers, json=payload, timeout=30)

    if response.status_code != 200:
        print(f"Queue error: {response.status_code} - {response.text}")
        return None

    queue_result = response.json()
    request_id = queue_result.get("request_id")
    status_url = queue_result.get("status_url")
    response_url = queue_result.get("response_url")
    print(f"  Request ID: {request_id}")

    # Poll for completion
    for attempt in range(120):  # 10 minutes max
        time.sleep(5)

        status_response = requests.get(status_url, headers=headers, timeout=30)
        status_data = status_response.json()
        status = status_data.get("status", "")

        print(f"  [{attempt+1}] {status}")

        if status == "COMPLETED":
            result_response = requests.get(response_url, headers=headers, timeout=30)
            result = result_response.json()

            video_url = None
            if result.get("video") and result["video"].get("url"):
                video_url = result["video"]["url"]
            elif result.get("url"):
                video_url = result["url"]

            if video_url:
                video_response = requests.get(video_url, timeout=120)
                with open(output_path, "wb") as f:
                    f.write(video_response.content)
                print(f"  Saved: {output_path}")
                return output_path
            else:
                print(f"  No video URL: {result}")
                return None

        elif status == "FAILED":
            print(f"  Generation failed: {status_data}")
            return None

    print("  Timeout")
    return None


def stitch_clips(clips: list[Path], output_path: Path) -> Path:
    """Stitch clips together with ffmpeg."""
    import subprocess

    # Create file list
    list_path = OUTPUT_DIR / "clips_list.txt"
    with open(list_path, "w") as f:
        for clip in clips:
            f.write(f"file '{clip.absolute()}'\n")

    print(f"\nStitching {len(clips)} clips...")

    cmd = [
        FFMPEG_PATH, "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", str(list_path),
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "23",
        "-c:a", "aac",
        "-b:a", "128k",
        str(output_path)
    ]

    result = subprocess.run(cmd, capture_output=True)

    if output_path.exists() and output_path.stat().st_size > 100000:
        print(f"Final video: {output_path}")
        return output_path
    else:
        print(f"Stitch failed: {result.stderr.decode()}")
        return None


def main():
    Config.ensure_dirs()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Upload avatar once
    print("Uploading avatar...")
    image_url = upload_image_to_fal(AVATAR_PATH)
    if not image_url:
        print("Failed to upload avatar")
        return

    print("=" * 60)
    print("Generating remaining Grok clips (no lip sync)")
    print("=" * 60)

    # Generate clips 03-06
    for clip_num in range(3, 7):
        result = generate_grok_clip(image_url, clip_num, duration=15)
        if result:
            print(f"✓ grok_base_{clip_num:02d} done")
        else:
            print(f"✗ grok_base_{clip_num:02d} failed")

    # Check which clips exist
    print("\n" + "=" * 60)
    print("Checking clips:")
    clips = []
    for i in range(1, 7):
        clip_path = OUTPUT_DIR / f"grok_base_{i:02d}.mp4"
        if clip_path.exists() and clip_path.stat().st_size > 100000:
            size_mb = clip_path.stat().st_size / (1024 * 1024)
            print(f"  ✓ grok_base_{i:02d}.mp4 ({size_mb:.1f}MB)")
            clips.append(clip_path)
        else:
            print(f"  ✗ grok_base_{i:02d}.mp4 MISSING")

    # Stitch available clips
    if clips:
        final_path = OUTPUT_DIR / "grok_final_no_lipsync.mp4"
        stitch_clips(clips, final_path)

        if final_path.exists():
            size_mb = final_path.stat().st_size / (1024 * 1024)
            print(f"\n✓ Final video ready: {final_path} ({size_mb:.1f}MB)")
    else:
        print("\nNo clips to stitch!")


if __name__ == "__main__":
    main()
