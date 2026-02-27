"""Step 3: Generate video clips using Veo 3 API via fal.ai.

Supports both synchronous generation and async parallel generation for Kling 3.0.
"""

import asyncio
import json
import base64
import subprocess
import time
import re
import requests
from pathlib import Path
from typing import Optional
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import Config

# Path to ffmpeg binary
FFMPEG_PATH = str(Path(__file__).parent.parent / "ffmpeg")

# ─── Deduplication: Track clips currently being generated ─────────────────────
# Prevents duplicate API calls when frontend retries or user clicks multiple times
_generating_clips = {}  # {output_path: request_id}
_generation_lock_file = Path(__file__).parent.parent / "output" / ".generating_clips.json"


def _load_generating_clips():
    """Load currently generating clips from disk (survives server restart)."""
    global _generating_clips
    if _generation_lock_file.exists():
        try:
            with open(_generation_lock_file, "r") as f:
                _generating_clips = json.load(f)
        except:
            _generating_clips = {}
    return _generating_clips


def _save_generating_clips():
    """Save currently generating clips to disk."""
    try:
        _generation_lock_file.parent.mkdir(parents=True, exist_ok=True)
        with open(_generation_lock_file, "w") as f:
            json.dump(_generating_clips, f)
    except Exception as e:
        print(f"Warning: Could not save generation lock file: {e}")


def _mark_clip_generating(output_path: str, request_id: str):
    """Mark a clip as currently being generated."""
    _generating_clips[str(output_path)] = {
        "request_id": request_id,
        "started_at": time.time()
    }
    _save_generating_clips()


def _mark_clip_done(output_path: str):
    """Mark a clip as done generating."""
    _generating_clips.pop(str(output_path), None)
    _save_generating_clips()


def _is_clip_generating(output_path: str) -> bool:
    """Check if a clip is currently being generated (with 10 min timeout)."""
    _load_generating_clips()
    clip_info = _generating_clips.get(str(output_path))
    if clip_info:
        # Check if it's been more than 10 mins (stale entry from crashed job)
        if time.time() - clip_info.get("started_at", 0) > 600:
            print(f"Clearing stale generating entry: {output_path}")
            _mark_clip_done(output_path)
            return False
        return True
    return False


def _clear_all_generating():
    """Clear all generating entries (call on server startup to reset stale state)."""
    global _generating_clips
    _generating_clips = {}
    _save_generating_clips()
    print("Cleared all generating clip entries")


def strip_audio_from_clip(input_path: Path, output_path: Path) -> Path:
    """Strip all audio from a video clip using ffmpeg.

    This removes Veo's generated audio so we can add ElevenLabs voiceover later.
    """
    try:
        result = subprocess.run(
            [
                FFMPEG_PATH, "-y",
                "-i", str(input_path),
                "-c:v", "copy",  # Copy video stream as-is (fast)
                "-an",  # Remove all audio streams
                str(output_path),
            ],
            capture_output=True,
            timeout=60,
        )

        if output_path.exists() and output_path.stat().st_size > 0:
            return output_path
        else:
            print(f"Audio strip failed: {result.stderr.decode()}")
            return None

    except Exception as e:
        print(f"Error stripping audio: {e}")
        return None


# ─── Dialogue Splitting ────────────────────────────────────────────────────────

MAX_WORDS_PER_CLIP = 18  # ~6-7 seconds of speech at 2.5-3 words/sec
MIN_WORDS_PER_CLIP = 6   # Minimum to avoid glitchy short clips


def split_dialogue(dialogue: str) -> list[dict]:
    """Split long dialogue into shorter chunks for more reliable video generation.

    Returns list of dicts with 'text' and 'duration' keys.
    Short dialogues (<=15 words) return as single item.
    Recursively splits until each part is under the threshold.
    """
    words = dialogue.split()
    word_count = len(words)

    # Short enough - no split needed
    if word_count <= MAX_WORDS_PER_CLIP:
        # ~2 words per second for natural pace + buffer, min 4s, max 10s
        duration = max(4, min(10, round(word_count / 2) + 1))
        return [{"text": dialogue, "duration": duration}]

    # Split into sentences first for best natural breaks
    sentences = re.split(r'(?<=[.!?])\s+', dialogue)

    # If we have multiple sentences, distribute them into chunks
    if len(sentences) >= 2:
        chunks = []
        current_chunk = []
        current_words = 0

        for sentence in sentences:
            sentence_words = len(sentence.split())
            # If adding this sentence would exceed limit, save current chunk and start new
            if current_words + sentence_words > MAX_WORDS_PER_CLIP and current_chunk:
                chunk_text = ' '.join(current_chunk)
                if len(chunk_text.split()) >= MIN_WORDS_PER_CLIP:
                    chunks.append(chunk_text)
                current_chunk = [sentence]
                current_words = sentence_words
            else:
                current_chunk.append(sentence)
                current_words += sentence_words

        # Don't forget the last chunk
        if current_chunk:
            chunk_text = ' '.join(current_chunk)
            if len(chunk_text.split()) >= MIN_WORDS_PER_CLIP:
                chunks.append(chunk_text)
            elif chunks:
                # Merge too-short final chunk with previous
                chunks[-1] = chunks[-1] + ' ' + chunk_text

        if len(chunks) >= 2:
            results = []
            for chunk in chunks:
                chunk_words = len(chunk.split())
                # Recursively split if still too long
                if chunk_words > MAX_WORDS_PER_CLIP:
                    results.extend(split_dialogue(chunk))
                else:
                    duration = max(4, min(10, round(chunk_words / 2) + 1))
                    results.append({"text": chunk, "duration": duration})
            return results

    # No sentence breaks - try splitting at commas or conjunctions
    # Try conjunction split (and, but, because, so)
    conj_match = re.search(r'\s+(and|but|because|so|then)\s+', dialogue, re.IGNORECASE)
    if conj_match:
        pos = conj_match.start()
        part1 = dialogue[:pos].strip()
        part2 = dialogue[pos:].strip()
        if len(part1.split()) >= MIN_WORDS_PER_CLIP and len(part2.split()) >= MIN_WORDS_PER_CLIP:
            # Recursively split each part if still too long
            results = []
            results.extend(split_dialogue(part1))
            results.extend(split_dialogue(part2))
            return results

    # Fallback: split at midpoint
    mid = word_count // 2
    part1 = ' '.join(words[:mid])
    part2 = ' '.join(words[mid:])

    # If split would create too-short clips, don't split at all
    if len(part1.split()) < MIN_WORDS_PER_CLIP or len(part2.split()) < MIN_WORDS_PER_CLIP:
        return [{"text": dialogue, "duration": 8}]  # Keep as one longer clip

    # Recursively split each part if still too long
    results = []
    results.extend(split_dialogue(part1))
    results.extend(split_dialogue(part2))
    return results


def expand_scenes_with_splits(scenes: list[dict]) -> list[dict]:
    """Expand scenes list by splitting long dialogues.

    Returns new list where long scenes become multiple clips (a, b, c...).
    """
    expanded = []

    for scene in scenes:
        dialogue = scene.get("dialogue", "")
        parts = split_dialogue(dialogue)

        if len(parts) == 1:
            # No split needed
            expanded.append({
                **scene,
                "clip_id": f"scene_{scene['scene_number']:02d}",
                "duration_seconds": parts[0]["duration"],
            })
        else:
            # Split into multiple clips
            suffixes = 'abcdefgh'
            for i, part in enumerate(parts):
                suffix = suffixes[i] if i < len(suffixes) else str(i)
                expanded.append({
                    **scene,
                    "dialogue": part["text"],
                    "clip_id": f"scene_{scene['scene_number']:02d}{suffix}",
                    "duration_seconds": part["duration"],
                    "is_split": True,
                    "split_index": i,
                    "split_total": len(parts),
                })

    return expanded


def upload_image_to_fal(image_path: Path) -> str:
    """Upload image to fal.ai storage and return public URL."""
    import mimetypes

    mime_type, _ = mimetypes.guess_type(str(image_path))
    if not mime_type:
        mime_type = "image/jpeg"

    try:
        # fal.ai uses a storage upload endpoint
        # First get an upload URL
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
                # Upload the actual file
                with open(image_path, "rb") as f:
                    upload_response = requests.put(
                        upload_url,
                        data=f.read(),
                        headers={"Content-Type": mime_type},
                        timeout=60
                    )

                if upload_response.status_code in [200, 201]:
                    print(f"Image uploaded to fal.ai: {file_url}")
                    return file_url

        # Fallback: use Kie.ai upload which we know works
        print(f"fal.ai storage upload failed, trying Kie.ai...")
        return upload_image_to_kie(image_path)

    except Exception as e:
        print(f"Failed to upload image to fal.ai: {e}")
        # Fallback to Kie.ai
        return upload_image_to_kie(image_path)


def generate_clip_fal(
    prompt: str,
    reference_image_path: Path = None,
    output_path: Path = None,
    aspect_ratio: str = "9:16",
) -> Path:
    """Generate a video clip using fal.ai Veo 3 API (faster, no polling)."""
    Config.ensure_dirs()

    if output_path is None:
        output_path = Config.CLIPS_DIR / "clip.mp4"

    headers = {
        "Authorization": f"Key {Config.FAL_API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "prompt": prompt,
        "aspect_ratio": aspect_ratio,
    }

    # Determine endpoint - use image-to-video if we have a reference image
    endpoint = "https://fal.run/fal-ai/veo3"

    if reference_image_path and reference_image_path.exists():
        print(f"Uploading reference image to fal.ai: {reference_image_path}")
        image_url = upload_image_to_fal(reference_image_path)
        if image_url:
            # Use Veo 3.1 image-to-video endpoint
            endpoint = "https://fal.run/fal-ai/veo3.1/fast/image-to-video"
            payload["image_url"] = image_url
            print(f"Using image-to-video endpoint with image: {image_url}")
        else:
            print("Image upload failed, falling back to text-to-video")

    try:
        print(f"Submitting fal.ai Veo 3 video generation...")
        print(f"Full prompt:\n{prompt}\n---END PROMPT---")

        # fal.ai returns video directly - no polling needed
        response = requests.post(
            endpoint,
            headers=headers,
            json=payload,
            timeout=300  # 5 minutes max - fal.ai is usually faster
        )

        if response.status_code != 200:
            print(f"fal.ai error: {response.status_code} - {response.text}")
            return None

        result = response.json()

        # fal.ai returns {"video": {"url": "...", ...}}
        video_url = None
        if result.get("video") and result["video"].get("url"):
            video_url = result["video"]["url"]
        elif result.get("url"):
            video_url = result["url"]

        if not video_url:
            print(f"fal.ai - no video URL in response: {result}")
            return None

        print(f"Video generated! Downloading from: {video_url}")

        # Download the video (keep Veo's audio for lip sync)
        video_response = requests.get(video_url, timeout=120)
        with open(output_path, "wb") as f:
            f.write(video_response.content)

        print(f"Video saved to: {output_path}")
        return output_path

    except requests.exceptions.Timeout:
        print("fal.ai request timed out after 5 minutes")
        return None
    except Exception as e:
        print(f"fal.ai video gen error: {e}")
        return None


def upload_image_to_kie(image_path: Path) -> str:
    """Upload image to Kie.ai and return public URL."""
    import mimetypes

    # Read and encode image as base64
    with open(image_path, "rb") as f:
        image_data = f.read()

    # Determine mime type
    mime_type, _ = mimetypes.guess_type(str(image_path))
    if not mime_type:
        mime_type = "image/jpeg"

    # Create data URL
    base64_data = f"data:{mime_type};base64,{base64.b64encode(image_data).decode()}"

    headers = {
        "Authorization": f"Bearer {Config.KIE_API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "base64Data": base64_data,
        "uploadPath": "avatars",
        "fileName": image_path.name
    }

    try:
        response = requests.post(
            "https://kieai.redpandaai.co/api/file-base64-upload",
            headers=headers,
            json=payload,
            timeout=60
        )
        result = response.json()
        print(f"Kie.ai upload response: {result}")

        # Check various response formats - Kie.ai uses "downloadUrl"
        file_url = None
        if result.get("data"):
            if isinstance(result["data"], dict):
                file_url = result["data"].get("downloadUrl") or result["data"].get("fileUrl") or result["data"].get("url")
            elif isinstance(result["data"], str):
                file_url = result["data"]

        if not file_url and result.get("downloadUrl"):
            file_url = result.get("downloadUrl")
        if not file_url and result.get("url"):
            file_url = result.get("url")

        if file_url:
            print(f"Image uploaded to Kie.ai: {file_url}")
            return file_url
        else:
            print(f"Kie.ai upload - no URL found in response: {result}")
            return None
    except Exception as e:
        print(f"Failed to upload image to Kie.ai: {e}")
        return None


def generate_clip_kie(
    prompt: str,
    reference_image_path: Path = None,
    output_path: Path = None,
    aspect_ratio: str = "9:16",
) -> Path:
    """Generate a video clip using Kie.ai Veo API."""
    Config.ensure_dirs()

    if output_path is None:
        output_path = Config.CLIPS_DIR / "clip.mp4"

    headers = {
        "Authorization": f"Bearer {Config.KIE_API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "prompt": prompt,
        "model": "veo3_fast",
        "aspect_ratio": aspect_ratio,
    }

    # Upload image to Kie.ai for image-to-video mode
    if reference_image_path and reference_image_path.exists():
        print(f"Uploading reference image: {reference_image_path}")
        image_url = upload_image_to_kie(reference_image_path)
        if image_url:
            payload["imageUrls"] = [image_url]
            payload["generationType"] = "REFERENCE_2_VIDEO"
            payload["prompt"] = f"Use this person as the main character speaking. {prompt}"
        else:
            print("Image upload failed, falling back to text-to-video")

    try:
        # Submit generation task
        print(f"Submitting Kie.ai video generation task...")
        response = requests.post(
            "https://api.kie.ai/api/v1/veo/generate",
            headers=headers,
            json=payload,
            timeout=30
        )
        result = response.json()

        if result.get("code") != 200:
            print(f"Kie.ai error: {result}")
            return None

        task_id = result["data"]["taskId"]
        print(f"Task created: {task_id}")

        # Poll for completion
        poll_url = f"https://api.kie.ai/api/v1/veo/record-info?taskId={task_id}"
        max_attempts = 120  # 10 minutes max

        for attempt in range(max_attempts):
            time.sleep(5)  # Wait 5 seconds between polls

            poll_response = requests.get(poll_url, headers=headers, timeout=30)
            poll_result = poll_response.json()

            if poll_result.get("code") == 200:
                data = poll_result.get("data", {})
                # successFlag: 0=generating, 1=success, 2=failed, 3=generation failed
                success_flag = data.get("successFlag", 0)

                if success_flag == 1:
                    # Get the video URL
                    result_urls = data.get("resultUrls", [])
                    if isinstance(result_urls, str):
                        result_urls = json.loads(result_urls) if result_urls.startswith("[") else [result_urls]

                    if result_urls:
                        video_url = result_urls[0]
                        print(f"Downloading video from: {video_url}")

                        # Download the video (keep Veo's audio for lip sync)
                        video_response = requests.get(video_url, timeout=120)
                        with open(output_path, "wb") as f:
                            f.write(video_response.content)

                        print(f"Video saved to: {output_path}")
                        return output_path

                elif success_flag in [2, 3]:
                    print(f"Kie.ai generation failed: {data}")
                    return None

                print(f"Generating... (attempt {attempt + 1}/{max_attempts})")
            else:
                print(f"Poll error: {poll_result}")

        print("Timeout waiting for video generation")
        return None

    except Exception as e:
        print(f"Kie.ai video gen error: {e}")
        return None


def generate_clip_kling(
    prompt: str,
    reference_image_path: Path = None,
    output_path: Path = None,
    aspect_ratio: str = "9:16",
    duration: int = 5,
    negative_prompt: str = None,
    silent_mode: bool = False,  # For crowd clips - skip "speaking to camera" enhancement
) -> Path:
    """Generate a video clip using Kling 3.0 via fal.ai queue API (cheaper than Veo 3, has native audio)."""
    Config.ensure_dirs()

    if output_path is None:
        output_path = Config.CLIPS_DIR / "clip.mp4"

    # ─── Deduplication checks ─────────────────────────────────────────────────
    # 1. Check if file already exists
    if output_path.exists() and output_path.stat().st_size > 100000:  # >100KB = valid video
        print(f"SKIP: Clip already exists: {output_path}")
        return output_path

    # 2. Check if already generating
    if _is_clip_generating(output_path):
        print(f"SKIP: Clip already generating: {output_path}")
        return None  # Return None to indicate "in progress" not "failed"

    headers = {
        "Authorization": f"Key {Config.FAL_API_KEY}",
        "Content-Type": "application/json"
    }

    # Build payload for Kling 3.0 via fal.ai
    # Kling 3.0 supports 5-10s for best quality, use 8s default
    clamped_duration = max(5, min(duration, 10))
    default_negative = "blur, distort, low quality, static, frozen"
    input_data = {
        "prompt": prompt,
        "duration": clamped_duration,
        "aspect_ratio": aspect_ratio,
        "generate_audio": True,  # Native audio generation
        "negative_prompt": negative_prompt if negative_prompt else default_negative,
    }

    # Determine model - use image-to-video if we have a reference image
    model_id = "fal-ai/kling-video/v3/pro/text-to-video"

    if reference_image_path and reference_image_path.exists():
        print(f"Uploading reference image for Kling: {reference_image_path}")
        image_url = upload_image_to_fal(reference_image_path)
        if image_url:
            model_id = "fal-ai/kling-video/v3/pro/image-to-video"
            input_data["image_url"] = image_url  # fal.ai Kling uses image_url, not start_image_url
            # Enhance prompt for image-to-video (skip for silent/crowd clips)
            if silent_mode:
                input_data["prompt"] = f"Use this person's face in the video. {prompt}"
            elif "stage" in prompt.lower() or "keynote" in prompt.lower():
                # Stage/keynote - speaking to audience, not directly at camera
                input_data["prompt"] = f"Use EXACTLY this person from the reference image as the speaker. Keep their face, hair, clothing identical. {prompt}"
            else:
                input_data["prompt"] = f"Use this person as the main character speaking directly to camera. {prompt}"
            print(f"Using Kling image-to-video with image: {image_url}")
        else:
            print("Image upload failed, falling back to text-to-video")

    try:
        # Step 1: Submit to queue
        queue_url = f"https://queue.fal.run/{model_id}"
        print(f"Submitting Kling 3.0 to fal.ai queue...")
        print(f"Queue URL: {queue_url}")
        print(f"Kling 3.0 input: {input_data}")

        response = requests.post(
            queue_url,
            headers=headers,
            json=input_data,  # fal.ai queue takes params directly, no "input" wrapper
            timeout=30
        )

        print(f"Kling queue response status: {response.status_code}")

        if response.status_code != 200:
            print(f"Kling 3.0 queue error: {response.status_code} - {response.text}")
            return None

        queue_result = response.json()
        request_id = queue_result.get("request_id")
        status_url = queue_result.get("status_url")  # Use URL from response
        response_url = queue_result.get("response_url")  # Use URL from response
        print(f"Kling 3.0 queued with request_id: {request_id}")
        print(f"Status URL: {status_url}")

        # Mark this clip as generating to prevent duplicates
        _mark_clip_generating(output_path, request_id)

        if not request_id or not status_url:
            print(f"Missing request_id or status_url in queue response: {queue_result}")
            return None

        # Step 2: Poll for completion using the status_url from response
        max_attempts = 300  # 25 minutes max (5 sec intervals) - Kling Pro takes ~17 mins

        for attempt in range(max_attempts):
            time.sleep(5)

            status_response = requests.get(status_url, headers=headers, timeout=30)
            status_data = status_response.json()
            status = status_data.get("status", "")

            print(f"[Kling fal.ai poll {attempt + 1}] status={status}")

            if status == "COMPLETED":
                # Step 3: Get result using response_url from queue response
                result_response = requests.get(response_url, headers=headers, timeout=30)
                result = result_response.json()

                # fal.ai returns {"video": {"url": "...", ...}}
                video_url = None
                if result.get("video") and result["video"].get("url"):
                    video_url = result["video"]["url"]
                elif result.get("url"):
                    video_url = result["url"]

                if video_url:
                    print(f"Downloading Kling video from: {video_url}")

                    video_response = requests.get(video_url, timeout=120)
                    with open(output_path, "wb") as f:
                        f.write(video_response.content)

                    print(f"Kling video saved to: {output_path}")
                    _mark_clip_done(output_path)
                    return output_path
                else:
                    print(f"No video URL in Kling result: {result}")
                    _mark_clip_done(output_path)
                    return None

            elif status == "FAILED":
                error = status_data.get("error", "Unknown error")
                print(f"Kling 3.0 generation failed: {error}")
                _mark_clip_done(output_path)
                return None

            # IN_QUEUE or IN_PROGRESS - keep polling

        print("Timeout waiting for Kling 3.0 video generation")
        _mark_clip_done(output_path)
        return None

    except Exception as e:
        print(f"Kling 3.0 video gen error: {e}")
        _mark_clip_done(output_path)
        return None


def generate_clip_grok(
    prompt: str,
    output_path: Path = None,
    aspect_ratio: str = "9:16",
    duration: int = 6,
    resolution: str = "480p",
) -> Path:
    """Generate a video clip using Grok Imagine Video (text-to-video) via fal.ai.

    Grok is good for B-roll and abstract visuals.
    Pricing: $0.05/sec (480p), $0.07/sec (720p)

    Args:
        prompt: Text description of the video
        output_path: Where to save the video
        aspect_ratio: 16:9, 9:16, 1:1, etc.
        duration: 1-15 seconds
        resolution: "480p" or "720p"
    """
    Config.ensure_dirs()

    if output_path is None:
        output_path = Config.CLIPS_DIR / "grok_clip.mp4"

    # Skip if exists
    if output_path.exists() and output_path.stat().st_size > 100000:
        print(f"SKIP: Grok clip already exists: {output_path}")
        return output_path

    # Check if already generating
    if _is_clip_generating(output_path):
        print(f"SKIP: Grok clip already generating: {output_path}")
        return None

    headers = {
        "Authorization": f"Key {Config.FAL_API_KEY}",
        "Content-Type": "application/json"
    }

    model_id = "xai/grok-imagine-video/text-to-video"

    input_data = {
        "prompt": prompt,
        "duration": min(max(duration, 1), 15),  # 1-15 seconds
        "aspect_ratio": aspect_ratio,
        "resolution": resolution,
    }

    try:
        # Submit to queue
        queue_url = f"https://queue.fal.run/{model_id}"
        print(f"Submitting to Grok Imagine Video...")
        print(f"Grok input: duration={duration}s, resolution={resolution}")

        response = requests.post(
            queue_url,
            headers=headers,
            json=input_data,
            timeout=30
        )

        if response.status_code != 200:
            print(f"Grok queue error: {response.status_code} - {response.text}")
            return None

        queue_result = response.json()
        request_id = queue_result.get("request_id")
        status_url = queue_result.get("status_url")
        response_url = queue_result.get("response_url")

        print(f"Grok request ID: {request_id}")

        # Poll for completion
        for attempt in range(180):  # 15 minutes max
            time.sleep(5)

            status_response = requests.get(status_url, headers=headers, timeout=30)
            status_data = status_response.json()
            status = status_data.get("status", "")

            if attempt % 6 == 0:  # Log every 30 seconds
                print(f"Grok status [{attempt * 5}s]: {status}")

            if status == "COMPLETED":
                result_response = requests.get(response_url, headers=headers, timeout=30)
                result = result_response.json()

                # Get video URL
                video_url = None
                if result.get("video") and result["video"].get("url"):
                    video_url = result["video"]["url"]
                elif result.get("url"):
                    video_url = result["url"]

                if video_url:
                    print(f"Downloading Grok video...")
                    video_response = requests.get(video_url, timeout=120)
                    with open(output_path, "wb") as f:
                        f.write(video_response.content)
                    print(f"Grok video saved: {output_path}")
                    return output_path
                else:
                    print(f"No video URL in Grok response: {result}")
                    return None

            elif status == "FAILED":
                error = status_data.get("error", "Unknown error")
                print(f"Grok generation failed: {error}")
                return None

        print("Timeout waiting for Grok video generation")
        return None

    except Exception as e:
        print(f"Grok video gen error: {e}")
        return None


def generate_clip_gemini(
    prompt: str,
    reference_image_path: Path = None,
    output_path: Path = None,
    duration: int = 8,
) -> Path:
    """Generate a video clip using Kling 3.0 via fal.ai (forced, no fallback)."""

    # Force Kling 3.0 via fal.ai - cheaper and has native audio
    if Config.FAL_API_KEY:
        return generate_clip_kling(
            prompt=prompt,
            reference_image_path=reference_image_path,
            output_path=output_path,
            aspect_ratio=Config.ASPECT_RATIO,
            duration=min(duration, 10),  # Kling max 10 seconds
        )

    print("Error: Neither FAL_API_KEY nor KIE_API_KEY configured")
    return None


def manual_flow_instructions(
    scenes: list[dict],
    avatar_path: Path,
    output_dir: Path = None,
) -> str:
    """Generate instructions for manual Google Flow workflow (auto-splits long dialogue)."""
    from prompts.video_scene import talking_head_scene, ugc_talking_head_scene

    if output_dir is None:
        output_dir = Config.CLIPS_DIR

    # Auto-split long dialogues
    expanded_clips = expand_scenes_with_splits(scenes)

    instructions = []
    instructions.append("=" * 60)
    instructions.append("GOOGLE FLOW MANUAL WORKFLOW")
    instructions.append("=" * 60)
    instructions.append(f"\nAvatar image: {avatar_path}")
    instructions.append(f"Save clips to: {output_dir}")
    instructions.append(f"\nOriginal scenes: {len(scenes)} → Clips to generate: {len(expanded_clips)}")
    instructions.append(f"\nSteps:")
    instructions.append(f"1. Open https://aitestkitchen.withgoogle.com/tools/video-fx")
    instructions.append(f"2. Select Veo 3 or Veo 3.1")
    instructions.append(f"3. Upload avatar image as reference")
    instructions.append(f"4. Generate each clip below (shorter = fewer glitches)")
    instructions.append(f"5. Use 'Extend' to chain from previous clip's last frame")
    instructions.append(f"6. Save each clip with the filename shown")
    instructions.append("")

    prev_clip_id = None
    for i, clip in enumerate(expanded_clips):
        # Use UGC prompt for UGC-style scenes, podcast prompt otherwise
        is_ugc = clip.get("style") == "ugc" or clip.get("scene_type") == "hook"
        prompt_fn = ugc_talking_head_scene if is_ugc else talking_head_scene

        prompt = prompt_fn(
            dialogue=clip["dialogue"],
            speaker=clip["speaker"],
            emotion=clip.get("emotion", "casual"),
            visual_direction=clip.get("visual_direction", ""),
            is_first_scene=(i == 0),
            duration=clip.get("duration_seconds", 6),
        )

        clip_id = clip["clip_id"]
        duration = clip.get("duration_seconds", 6)

        instructions.append(f"\n{'-'*50}")
        if clip.get("is_split"):
            instructions.append(f"CLIP {clip_id.upper()} (split {clip['split_index']+1}/{clip['split_total']}) - {duration}s")
        else:
            instructions.append(f"CLIP {clip_id.upper()} - {duration}s")
        instructions.append(f"Speaker: {clip['speaker']} | Emotion: {clip.get('emotion', 'casual')}")
        instructions.append(f"Dialogue: \"{clip['dialogue']}\"")
        instructions.append(f"\nVEO PROMPT:")
        instructions.append(prompt)
        instructions.append(f"\nSave as: {output_dir}/{clip_id}.mp4")

        if prev_clip_id:
            instructions.append(f"Use last frame of {prev_clip_id}.mp4 as starting frame")
        prev_clip_id = clip_id

    return "\n".join(instructions)


def list_clips(clips_dir: Path = None) -> list[Path]:
    """List all generated clips in order (handles split clips like scene_01a, scene_01b)."""
    if clips_dir is None:
        clips_dir = Config.CLIPS_DIR

    def sort_key(path):
        """Sort key that handles scene_01.mp4, scene_01a.mp4, scene_01b.mp4 correctly."""
        name = path.stem  # e.g., "scene_01" or "scene_01a"
        # Extract number and optional suffix
        match = re.match(r'scene_(\d+)([a-z])?', name)
        if match:
            num = int(match.group(1))
            suffix = match.group(2) or ''  # empty string if no suffix
            return (num, suffix)
        return (999, name)  # fallback for non-matching files

    clips = sorted(clips_dir.glob("scene_*.mp4"), key=sort_key)
    return clips


def get_clip_duration(clip_path: Path) -> float:
    """Get duration of a video clip using ffprobe."""
    try:
        result = subprocess.run(
            [
                "ffprobe", "-v", "quiet",
                "-print_format", "json",
                "-show_format",
                str(clip_path),
            ],
            capture_output=True, text=True,
        )
        info = json.loads(result.stdout)
        return float(info["format"]["duration"])
    except Exception:
        return 0.0


def review_clips(clips_dir: Path = None) -> dict:
    """Interactive clip review."""
    clips = list_clips(clips_dir)
    if not clips:
        return {}

    statuses = {}
    for clip in clips:
        duration = get_clip_duration(clip)
        size_mb = clip.stat().st_size / (1024 * 1024)
        statuses[clip.name] = {
            "path": str(clip),
            "duration": duration,
            "size_mb": size_mb,
        }

    return statuses


# ─── Async Parallel Kling Generation ───────────────────────────────────────────

# Pipeline job tracking
_pipeline_jobs = {}  # {pipeline_id: {status, clips, errors, ...}}


async def upload_image_to_fal_async(session, image_path: Path) -> Optional[str]:
    """Async upload image to fal.ai storage."""
    import mimetypes

    mime_type, _ = mimetypes.guess_type(str(image_path))
    if not mime_type:
        mime_type = "image/jpeg"

    headers = {
        "Authorization": f"Key {Config.FAL_API_KEY}",
        "Content-Type": "application/json"
    }

    try:
        # Request upload URL
        async with session.post(
            "https://rest.alpha.fal.ai/storage/upload/initiate",
            headers=headers,
            json={"file_name": image_path.name, "content_type": mime_type},
            timeout=30
        ) as response:
            if response.status == 200:
                init_data = await response.json()
                upload_url = init_data.get("upload_url")
                file_url = init_data.get("file_url")

                if upload_url:
                    # Upload the actual file
                    with open(image_path, "rb") as f:
                        image_data = f.read()

                    async with session.put(
                        upload_url,
                        data=image_data,
                        headers={"Content-Type": mime_type},
                        timeout=60
                    ) as upload_response:
                        if upload_response.status in [200, 201]:
                            print(f"Image uploaded to fal.ai: {file_url}")
                            return file_url

        # Fallback to sync upload if async fails
        return upload_image_to_fal(image_path)

    except Exception as e:
        print(f"Async image upload failed: {e}")
        return upload_image_to_fal(image_path)


async def submit_single_kling_job(
    session,
    clip: dict,
    avatar_url: str,
    is_first: bool = False,
) -> dict:
    """Submit a single Kling job asynchronously.

    Returns: {clip_id, request_id, status_url, response_url, output_path}
    """
    from prompts.video_scene import talking_head_scene, ugc_talking_head_scene

    clip_id = clip["clip_id"]
    output_path = Config.CLIPS_DIR / f"{clip_id}.mp4"

    # Skip if already exists
    if output_path.exists() and output_path.stat().st_size > 100000:
        print(f"SKIP: Clip already exists: {output_path}")
        return {
            "clip_id": clip_id,
            "status": "exists",
            "output_path": str(output_path),
            "url": f"/output/clips/{clip_id}.mp4",
        }

    # Skip if currently generating
    if _is_clip_generating(output_path):
        print(f"SKIP: Clip already generating: {output_path}")
        return {
            "clip_id": clip_id,
            "status": "generating",
            "output_path": str(output_path),
        }

    # Use UGC prompt for UGC-style scenes, podcast prompt otherwise
    is_ugc = clip.get("style") == "ugc" or clip.get("scene_type") == "hook"
    prompt_fn = ugc_talking_head_scene if is_ugc else talking_head_scene

    # Build prompt
    prompt = prompt_fn(
        dialogue=clip["dialogue"],
        speaker=clip["speaker"],
        emotion=clip.get("emotion", "casual"),
        visual_direction=clip.get("visual_direction", ""),
        is_first_scene=is_first,
        duration=clip.get("duration_seconds", 6),
    )

    headers = {
        "Authorization": f"Key {Config.FAL_API_KEY}",
        "Content-Type": "application/json"
    }

    input_data = {
        "prompt": f"Use this person as the main character speaking directly to camera. {prompt}",
        "duration": min(clip.get("duration_seconds", 6), 10),
        "aspect_ratio": Config.ASPECT_RATIO,
        "generate_audio": True,
        "negative_prompt": "blur, distort, low quality, static, frozen",
        "image_url": avatar_url,
    }

    model_id = "fal-ai/kling-video/v3/pro/image-to-video"
    queue_url = f"https://queue.fal.run/{model_id}"

    try:
        print(f"Submitting Kling job for {clip_id}...")

        async with session.post(
            queue_url,
            headers=headers,
            json=input_data,
            timeout=30
        ) as response:
            if response.status != 200:
                error_text = await response.text()
                print(f"Kling queue error for {clip_id}: {response.status} - {error_text}")
                return {
                    "clip_id": clip_id,
                    "status": "error",
                    "error": f"Queue submission failed: {response.status}",
                }

            queue_result = await response.json()
            request_id = queue_result.get("request_id")
            status_url = queue_result.get("status_url")
            response_url = queue_result.get("response_url")

            if not request_id or not status_url:
                return {
                    "clip_id": clip_id,
                    "status": "error",
                    "error": f"Missing request_id or status_url: {queue_result}",
                }

            # Mark as generating
            _mark_clip_generating(output_path, request_id)

            print(f"Kling job queued for {clip_id}: {request_id}")

            return {
                "clip_id": clip_id,
                "request_id": request_id,
                "status_url": status_url,
                "response_url": response_url,
                "output_path": str(output_path),
                "status": "queued",
            }

    except Exception as e:
        print(f"Error submitting Kling job for {clip_id}: {e}")
        return {
            "clip_id": clip_id,
            "status": "error",
            "error": str(e),
        }


async def submit_kling_jobs(
    clips: list[dict],
    avatar_path: Path,
    max_concurrent: int = 8,
) -> list[dict]:
    """Submit all Kling jobs concurrently, return job info immediately.

    Args:
        clips: List of expanded clip dicts
        avatar_path: Path to avatar image
        max_concurrent: Max concurrent submissions

    Returns: List of job info dicts with request_ids
    """
    import aiohttp

    # First, upload the avatar image once (we'll reuse the URL)
    print(f"Uploading avatar for parallel generation: {avatar_path}")

    async with aiohttp.ClientSession() as session:
        avatar_url = await upload_image_to_fal_async(session, avatar_path)

        if not avatar_url:
            return [{"clip_id": c["clip_id"], "status": "error", "error": "Avatar upload failed"} for c in clips]

        print(f"Avatar uploaded: {avatar_url}")

        # Submit all jobs concurrently (with semaphore for rate limiting)
        semaphore = asyncio.Semaphore(max_concurrent)

        async def submit_with_limit(clip, is_first):
            async with semaphore:
                return await submit_single_kling_job(session, clip, avatar_url, is_first)

        tasks = [
            submit_with_limit(clip, i == 0)
            for i, clip in enumerate(clips)
        ]

        results = await asyncio.gather(*tasks)

    return results


async def poll_single_job(session, job: dict, headers: dict) -> dict:
    """Poll a single Kling job for completion."""
    clip_id = job["clip_id"]
    status_url = job["status_url"]
    response_url = job["response_url"]
    output_path = Path(job["output_path"])

    try:
        async with session.get(status_url, headers=headers, timeout=30) as response:
            status_data = await response.json()
            status = status_data.get("status", "")

            if status == "COMPLETED":
                # Fetch result
                async with session.get(response_url, headers=headers, timeout=30) as result_response:
                    result = await result_response.json()

                    video_url = None
                    if result.get("video") and result["video"].get("url"):
                        video_url = result["video"]["url"]
                    elif result.get("url"):
                        video_url = result["url"]

                    if video_url:
                        # Download video
                        async with session.get(video_url, timeout=120) as video_response:
                            video_data = await video_response.read()
                            with open(output_path, "wb") as f:
                                f.write(video_data)

                        print(f"Downloaded {clip_id}: {output_path}")
                        _mark_clip_done(output_path)

                        return {
                            **job,
                            "status": "completed",
                            "url": f"/output/clips/{output_path.name}",
                        }
                    else:
                        _mark_clip_done(output_path)
                        return {**job, "status": "error", "error": "No video URL in result"}

            elif status == "FAILED":
                error = status_data.get("error", "Unknown error")
                print(f"Kling job failed for {clip_id}: {error}")
                _mark_clip_done(output_path)
                return {**job, "status": "failed", "error": error}

            else:
                # Still in progress
                return {**job, "status": "pending", "kling_status": status}

    except Exception as e:
        print(f"Error polling {clip_id}: {e}")
        return {**job, "status": "pending", "poll_error": str(e)}


async def poll_kling_jobs(
    jobs: list[dict],
    poll_interval: int = 10,
    max_wait: int = 1800,  # 30 minutes max
) -> list[dict]:
    """Poll all Kling jobs concurrently until all complete.

    Args:
        jobs: List of job info dicts from submit_kling_jobs
        poll_interval: Seconds between polls
        max_wait: Maximum wait time in seconds

    Returns: Final list of job results
    """
    import aiohttp

    headers = {
        "Authorization": f"Key {Config.FAL_API_KEY}",
        "Content-Type": "application/json"
    }

    # Separate already-complete jobs from pending ones
    pending = [j for j in jobs if j.get("status") == "queued"]
    completed = [j for j in jobs if j.get("status") in ["exists", "completed"]]
    failed = [j for j in jobs if j.get("status") in ["error", "failed", "generating"]]

    print(f"Polling {len(pending)} jobs ({len(completed)} already done, {len(failed)} errors)...")

    start_time = time.time()

    async with aiohttp.ClientSession() as session:
        while pending and (time.time() - start_time) < max_wait:
            await asyncio.sleep(poll_interval)

            # Poll all pending jobs concurrently
            poll_tasks = [poll_single_job(session, job, headers) for job in pending]
            results = await asyncio.gather(*poll_tasks)

            # Categorize results
            new_pending = []
            for result in results:
                status = result.get("status")
                if status == "completed":
                    completed.append(result)
                elif status in ["failed", "error"]:
                    failed.append(result)
                else:
                    new_pending.append(result)

            pending = new_pending

            elapsed = int(time.time() - start_time)
            print(f"[{elapsed}s] Completed: {len(completed)}, Pending: {len(pending)}, Failed: {len(failed)}")

    # Mark timed-out jobs as failed
    for job in pending:
        job["status"] = "timeout"
        job["error"] = "Exceeded max wait time"
        _mark_clip_done(Path(job["output_path"]))
        failed.append(job)

    return completed + failed


async def generate_clips_parallel(
    clips: list[dict],
    avatar_path: Path,
    max_concurrent: int = 8,
    poll_interval: int = 10,
) -> list[dict]:
    """Full async pipeline: submit all jobs, then poll until complete.

    Args:
        clips: List of expanded clip dicts
        avatar_path: Path to avatar image
        max_concurrent: Max concurrent jobs
        poll_interval: Seconds between polls

    Returns: List of final job results
    """
    print(f"Starting parallel generation of {len(clips)} clips...")

    # Step 1: Submit all jobs
    jobs = await submit_kling_jobs(clips, avatar_path, max_concurrent)

    # Check for submission errors
    queued = [j for j in jobs if j.get("status") == "queued"]
    print(f"Submitted {len(queued)}/{len(clips)} jobs successfully")

    # Step 2: Poll until complete
    results = await poll_kling_jobs(jobs, poll_interval)

    # Summary
    completed = [r for r in results if r.get("status") == "completed"]
    failed = [r for r in results if r.get("status") in ["failed", "error", "timeout"]]
    existing = [r for r in results if r.get("status") == "exists"]

    print(f"Generation complete: {len(completed)} new, {len(existing)} existing, {len(failed)} failed")

    return results


def run_parallel_generation(
    clips: list[dict],
    avatar_path: Path,
    max_concurrent: int = 8,
) -> list[dict]:
    """Synchronous wrapper for async parallel generation.

    Use this from non-async code (e.g., FastAPI sync endpoints).
    """
    return asyncio.run(generate_clips_parallel(clips, avatar_path, max_concurrent))


# ─── Pipeline Management ───────────────────────────────────────────────────────

def create_pipeline_job(
    script_id: str,
    avatar_path: Path,
    clips: list[dict],
) -> str:
    """Create a tracked pipeline job for status polling."""
    import hashlib

    pipeline_id = hashlib.md5(
        f"{script_id}_{avatar_path}_{time.time()}".encode()
    ).hexdigest()[:12]

    _pipeline_jobs[pipeline_id] = {
        "pipeline_id": pipeline_id,
        "script_id": script_id,
        "avatar_path": str(avatar_path),
        "total_clips": len(clips),
        "status": "pending",
        "stage": "initializing",
        "clips_submitted": 0,
        "clips_completed": 0,
        "clips_failed": 0,
        "jobs": [],
        "errors": [],
        "created_at": time.time(),
        "updated_at": time.time(),
    }

    return pipeline_id


def update_pipeline_job(pipeline_id: str, **updates):
    """Update pipeline job status."""
    if pipeline_id in _pipeline_jobs:
        _pipeline_jobs[pipeline_id].update(updates)
        _pipeline_jobs[pipeline_id]["updated_at"] = time.time()


def get_pipeline_status(pipeline_id: str) -> Optional[dict]:
    """Get current pipeline status."""
    return _pipeline_jobs.get(pipeline_id)


async def run_pipeline_async(
    pipeline_id: str,
    clips: list[dict],
    avatar_path: Path,
    max_concurrent: int = 8,
):
    """Run the full pipeline asynchronously with status updates."""
    try:
        update_pipeline_job(pipeline_id, status="running", stage="uploading_avatar")

        # Submit jobs
        update_pipeline_job(pipeline_id, stage="submitting_jobs")
        jobs = await submit_kling_jobs(clips, avatar_path, max_concurrent)

        queued = [j for j in jobs if j.get("status") == "queued"]
        update_pipeline_job(
            pipeline_id,
            stage="generating",
            clips_submitted=len(queued),
            jobs=jobs,
        )

        # Poll for completion
        results = await poll_kling_jobs(jobs)

        # Calculate final stats
        completed = len([r for r in results if r.get("status") in ["completed", "exists"]])
        failed = len([r for r in results if r.get("status") in ["failed", "error", "timeout"]])
        errors = [r for r in results if r.get("error")]

        update_pipeline_job(
            pipeline_id,
            status="complete",
            stage="done",
            clips_completed=completed,
            clips_failed=failed,
            jobs=results,
            errors=[{"clip_id": e["clip_id"], "error": e["error"]} for e in errors],
        )

    except Exception as e:
        update_pipeline_job(
            pipeline_id,
            status="error",
            stage="failed",
            errors=[{"error": str(e)}],
        )


# ─── Video Upscaling ────────────────────────────────────────────────────────────

def upscale_video_fal(
    input_path: Path,
    output_path: Path = None,
    scale: int = 2,  # 2x or 4x upscale
) -> Optional[Path]:
    """Upscale a video using fal.ai video upscaler.

    Args:
        input_path: Path to input video
        output_path: Path for output (defaults to input_upscaled.mp4)
        scale: Upscale factor (2 or 4)

    Returns:
        Path to upscaled video or None on failure
    """
    if not output_path:
        output_path = input_path.parent / f"{input_path.stem}_upscaled{input_path.suffix}"

    print(f"Upscaling video: {input_path.name} ({scale}x)")

    # Upload video to fal.ai storage
    video_url = upload_video_to_fal(input_path)
    if not video_url:
        print("Failed to upload video for upscaling")
        return None

    # Use fal.ai video upscaler queue endpoint
    model_id = "fal-ai/video-upscaler"
    queue_url = f"https://queue.fal.run/{model_id}"

    headers = {
        "Authorization": f"Key {Config.FAL_KEY}",
        "Content-Type": "application/json",
    }

    payload = {
        "video_url": video_url,
        "scale": scale,
    }

    try:
        # Submit to queue
        response = requests.post(queue_url, headers=headers, json=payload, timeout=30)
        if response.status_code != 200:
            print(f"Upscale queue submit failed: {response.status_code} - {response.text}")
            return None

        result = response.json()
        request_id = result.get("request_id")
        status_url = result.get("status_url") or f"https://queue.fal.run/{model_id}/requests/{request_id}/status"

        print(f"Upscale job submitted: {request_id}")

        # Poll for completion (up to 10 minutes for upscaling)
        max_attempts = 60
        for attempt in range(max_attempts):
            time.sleep(10)  # Poll every 10 seconds

            status_response = requests.get(status_url, headers=headers, timeout=30)
            if status_response.status_code != 200:
                continue

            status_data = status_response.json()
            status = status_data.get("status")

            print(f"[Upscale poll {attempt + 1}] status={status}")

            if status == "COMPLETED":
                # Get the result
                result_url = f"https://queue.fal.run/{model_id}/requests/{request_id}"
                result_response = requests.get(result_url, headers=headers, timeout=30)

                if result_response.status_code == 200:
                    result_data = result_response.json()
                    upscaled_url = result_data.get("video", {}).get("url")

                    if upscaled_url:
                        # Download the upscaled video
                        video_response = requests.get(upscaled_url, timeout=300)
                        if video_response.status_code == 200:
                            output_path.parent.mkdir(parents=True, exist_ok=True)
                            with open(output_path, "wb") as f:
                                f.write(video_response.content)
                            print(f"Upscaled video saved: {output_path}")
                            return output_path

                print("Failed to get upscaled video URL")
                return None

            elif status == "FAILED":
                error = status_data.get("error", "Unknown error")
                print(f"Upscale failed: {error}")
                return None

        print("Upscale timed out")
        return None

    except Exception as e:
        print(f"Upscale error: {e}")
        return None


def upload_video_to_fal(video_path: Path) -> Optional[str]:
    """Upload a video to fal.ai storage and return the URL."""
    headers = {
        "Authorization": f"Key {Config.FAL_KEY}",
        "Content-Type": "application/json",
    }

    try:
        # Initiate upload
        init_response = requests.post(
            "https://rest.alpha.fal.ai/storage/upload/initiate",
            headers=headers,
            json={
                "file_name": video_path.name,
                "content_type": "video/mp4",
            },
            timeout=30,
        )

        if init_response.status_code != 200:
            print(f"Failed to initiate video upload: {init_response.text}")
            return None

        init_data = init_response.json()
        upload_url = init_data.get("upload_url")
        file_url = init_data.get("file_url")

        if not upload_url or not file_url:
            return None

        # Upload the video
        with open(video_path, "rb") as f:
            video_data = f.read()

        upload_response = requests.put(
            upload_url,
            data=video_data,
            headers={"Content-Type": "video/mp4"},
            timeout=120,  # Videos can be large
        )

        if upload_response.status_code in [200, 201]:
            print(f"Video uploaded to fal.ai: {file_url}")
            return file_url

        print(f"Video upload failed: {upload_response.status_code}")
        return None

    except Exception as e:
        print(f"Video upload error: {e}")
        return None


def upscale_video_ffmpeg(
    input_path: Path,
    output_path: Path = None,
    target_height: int = 1920,  # 1080p → 4K (1920 height for 9:16)
) -> Optional[Path]:
    """Upscale video using FFmpeg (local, fast, free).

    Uses lanczos scaling for high quality.
    For 9:16 aspect ratio: 1080x1920 → 2160x3840 (4K)
    """
    if not output_path:
        output_path = input_path.parent / f"{input_path.stem}_upscaled{input_path.suffix}"

    print(f"Upscaling video with FFmpeg: {input_path.name} → {target_height}p")

    try:
        # Use lanczos scaling for high quality
        cmd = [
            FFMPEG_PATH, "-y",
            "-i", str(input_path),
            "-vf", f"scale=-2:{target_height}:flags=lanczos",
            "-c:v", "libx264",
            "-preset", "slow",  # Better quality
            "-crf", "18",  # High quality
            "-c:a", "copy",  # Keep audio as-is
            str(output_path),
        ]

        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)

        if result.returncode == 0 and output_path.exists():
            print(f"FFmpeg upscale complete: {output_path}")
            return output_path
        else:
            print(f"FFmpeg upscale failed: {result.stderr}")
            return None

    except Exception as e:
        print(f"FFmpeg upscale error: {e}")
        return None
