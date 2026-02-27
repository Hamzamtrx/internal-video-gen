#!/usr/bin/env python3
"""Generate video clips using Veo 3.1 with native voice generation."""

import sys
import json
import time
import requests
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import Config

VEO_MODEL = "fal-ai/veo3"  # Veo 3 with native voice
AVATAR_PATH = Path("output/avatars/nano_solo_female_mid_30s_2.png")
SCRIPT_PATH = Path("output/scripts/unknown_parsed_cb16dbff.json")
OUTPUT_DIR = Path("output/animated/veo_pipeline")
FFMPEG_PATH = str(Path(__file__).parent.parent / "ffmpeg")

# Batch scenes into ~15 second chunks (roughly 3-4 scenes per batch)
# Based on word count: ~150 words/minute = ~2.5 words/second
# 15 seconds = ~37 words max per batch
WORDS_PER_BATCH = 40


def load_script():
    """Load and parse the script."""
    with open(SCRIPT_PATH) as f:
        data = json.load(f)
    return data["scenes"]


def batch_scenes(scenes: list, max_words: int = WORDS_PER_BATCH) -> list[list]:
    """Group scenes into batches based on word count."""
    batches = []
    current_batch = []
    current_words = 0

    for scene in scenes:
        dialogue = scene.get("dialogue", "")
        word_count = len(dialogue.split())

        if current_words + word_count > max_words and current_batch:
            batches.append(current_batch)
            current_batch = [scene]
            current_words = word_count
        else:
            current_batch.append(scene)
            current_words += word_count

    if current_batch:
        batches.append(current_batch)

    return batches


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


def build_veo_prompt(batch: list, batch_num: int) -> str:
    """Build Veo prompt with dialogue for native voice generation."""
    # Combine dialogue from all scenes in batch
    dialogue_parts = [scene["dialogue"] for scene in batch]
    full_dialogue = " ".join(dialogue_parts)

    # Get emotion from first scene
    emotion = batch[0].get("emotion", "confident")

    prompt = f"""A woman speaking directly to camera against a solid bright green screen background.
She is athletic, mid-30s, with an intense but approachable demeanor.
She speaks with authority and passion about athletic performance.

The woman says: "{full_dialogue}"

Visual style: Clean green screen setup, professional lighting, minimal movement.
She maintains eye contact with camera, using subtle hand gestures.
Emotion: {emotion}, direct, knowledgeable.
Background: Solid chroma green (#00FF00), no props or set elements.
"""
    return prompt


def generate_veo_clip(image_url: str, batch: list, batch_num: int) -> Path:
    """Generate a single Veo clip with native voice."""
    output_path = OUTPUT_DIR / f"veo_clip_{batch_num:02d}.mp4"

    if output_path.exists() and output_path.stat().st_size > 100000:
        print(f"SKIP: {output_path.name} already exists")
        return output_path

    headers = {
        "Authorization": f"Key {Config.FAL_API_KEY}",
        "Content-Type": "application/json"
    }

    prompt = build_veo_prompt(batch, batch_num)

    # Veo 3 with image reference
    payload = {
        "prompt": prompt,
        "image_url": image_url,
        "aspect_ratio": "9:16",
    }

    # Use queue API for Veo
    queue_url = f"https://queue.fal.run/{VEO_MODEL}"
    print(f"\n[Batch {batch_num}] Submitting to Veo 3...")
    print(f"  Dialogue: {' '.join([s['dialogue'][:30] + '...' for s in batch])}")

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
    for attempt in range(180):  # 15 minutes max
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
            error = status_data.get("error", "Unknown")
            print(f"  Generation failed: {error}")
            return None

    print("  Timeout")
    return None


def stitch_clips(clips: list[Path], output_path: Path) -> Path:
    """Stitch clips together with ffmpeg."""
    import subprocess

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

    # Load script
    print("Loading script...")
    scenes = load_script()
    print(f"  {len(scenes)} scenes")

    # Batch scenes
    batches = batch_scenes(scenes)
    print(f"  Grouped into {len(batches)} batches")

    for i, batch in enumerate(batches, 1):
        dialogue = " ".join([s["dialogue"] for s in batch])
        words = len(dialogue.split())
        print(f"    Batch {i}: {len(batch)} scenes, {words} words")

    # Upload avatar
    print("\nUploading avatar...")
    image_url = upload_image_to_fal(AVATAR_PATH)
    if not image_url:
        print("Failed to upload avatar")
        return

    print("=" * 60)
    print("Generating Veo 3.1 clips with native voice")
    print("=" * 60)

    # Generate each batch
    clips = []
    for i, batch in enumerate(batches, 1):
        result = generate_veo_clip(image_url, batch, i)
        if result:
            clips.append(result)
            print(f"✓ Batch {i} done")
        else:
            print(f"✗ Batch {i} failed")

    # Summary
    print("\n" + "=" * 60)
    print(f"Generated {len(clips)}/{len(batches)} clips")

    # Stitch if we have clips
    if clips:
        final_path = OUTPUT_DIR / "veo_final.mp4"
        stitch_clips(clips, final_path)

        if final_path.exists():
            size_mb = final_path.stat().st_size / (1024 * 1024)
            print(f"\n✓ Final video ready: {final_path} ({size_mb:.1f}MB)")
    else:
        print("\nNo clips to stitch!")


if __name__ == "__main__":
    main()
