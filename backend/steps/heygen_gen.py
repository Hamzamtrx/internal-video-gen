"""HeyGen API integration for avatar lip-sync animation.

Generates lip-synced talking head videos with green screen background
for compositing over B-roll footage.
"""

import asyncio
import json
import time
import requests
from pathlib import Path
from typing import Optional
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import Config

# HeyGen API endpoints
HEYGEN_API_URL = "https://api.heygen.com"
HEYGEN_UPLOAD_URL = "https://upload.heygen.com"

# ─── Deduplication: Track clips currently being generated ─────────────────────
_generating_heygen = {}  # {output_path: request_id}
_heygen_lock_file = Path(__file__).parent.parent / "output" / ".generating_heygen.json"


def _load_generating_heygen():
    """Load currently generating clips from disk (survives server restart)."""
    global _generating_heygen
    if _heygen_lock_file.exists():
        try:
            with open(_heygen_lock_file, "r") as f:
                _generating_heygen = json.load(f)
        except:
            _generating_heygen = {}
    return _generating_heygen


def _save_generating_heygen():
    """Save currently generating clips to disk."""
    try:
        _heygen_lock_file.parent.mkdir(parents=True, exist_ok=True)
        with open(_heygen_lock_file, "w") as f:
            json.dump(_generating_heygen, f)
    except Exception as e:
        print(f"Warning: Could not save HeyGen generation lock file: {e}")


def _mark_heygen_generating(output_path: str, video_id: str):
    """Mark a clip as currently being generated."""
    _generating_heygen[str(output_path)] = {
        "video_id": video_id,
        "started_at": time.time()
    }
    _save_generating_heygen()


def _mark_heygen_done(output_path: str):
    """Mark a clip as done generating."""
    _generating_heygen.pop(str(output_path), None)
    _save_generating_heygen()


def _is_heygen_generating(output_path: str) -> bool:
    """Check if a clip is currently being generated (with 30 min timeout)."""
    _load_generating_heygen()
    clip_info = _generating_heygen.get(str(output_path))
    if clip_info:
        # Check if it's been more than 30 mins (stale entry)
        if time.time() - clip_info.get("started_at", 0) > 1800:
            _mark_heygen_done(output_path)
            return False
        return True
    return False


def get_heygen_headers() -> dict:
    """Get headers for HeyGen API requests."""
    return {
        "X-Api-Key": Config.HEYGEN_API_KEY,
        "Content-Type": "application/json"
    }


def test_heygen_api() -> dict:
    """Test HeyGen API connectivity.

    Returns dict with status and any error message.
    """
    if not Config.HEYGEN_API_KEY:
        return {"success": False, "error": "HEYGEN_API_KEY not configured"}

    try:
        # Test by listing voices (lightweight endpoint)
        response = requests.get(
            f"{HEYGEN_API_URL}/v1/voice.list",
            headers=get_heygen_headers(),
            timeout=30
        )

        if response.status_code == 200:
            return {"success": True, "message": "HeyGen API connected successfully"}
        else:
            return {
                "success": False,
                "error": f"API returned {response.status_code}: {response.text}"
            }
    except Exception as e:
        return {"success": False, "error": str(e)}


def list_heygen_voices() -> list[dict]:
    """List available HeyGen voices.

    Returns list of voice objects with id, name, language, gender.
    """
    if not Config.HEYGEN_API_KEY:
        return []

    try:
        response = requests.get(
            f"{HEYGEN_API_URL}/v1/voice.list",
            headers=get_heygen_headers(),
            timeout=30
        )

        if response.status_code == 200:
            data = response.json()
            voices = data.get("data", {}).get("voices", [])
            return voices
        else:
            print(f"Failed to list voices: {response.status_code} - {response.text}")
            return []
    except Exception as e:
        print(f"Error listing voices: {e}")
        return []


def upload_talking_photo(image_path: Path) -> Optional[str]:
    """Upload avatar image to HeyGen as a talking photo.

    POST https://upload.heygen.com/v1/talking_photo

    Args:
        image_path: Path to avatar image (PNG/JPG)

    Returns:
        talking_photo_id if successful, None otherwise
    """
    if not Config.HEYGEN_API_KEY:
        print("HEYGEN_API_KEY not configured")
        return None

    if not image_path.exists():
        print(f"Image not found: {image_path}")
        return None

    try:
        # Read image and determine MIME type
        with open(image_path, "rb") as f:
            image_data = f.read()

        suffix = image_path.suffix.lower()
        mime_type = "image/png" if suffix == ".png" else "image/jpeg"

        # Upload to HeyGen - raw binary body format
        headers = {
            "X-Api-Key": Config.HEYGEN_API_KEY,
            "Content-Type": mime_type,
        }

        print(f"Uploading talking photo to HeyGen: {image_path}")

        # HeyGen expects raw binary data in body, not multipart form
        response = requests.post(
            f"{HEYGEN_UPLOAD_URL}/v1/talking_photo",
            headers=headers,
            data=image_data,
            timeout=60
        )

        if response.status_code == 200:
            data = response.json()
            talking_photo_id = data.get("data", {}).get("talking_photo_id")
            if talking_photo_id:
                print(f"Talking photo uploaded: {talking_photo_id}")
                return talking_photo_id
            else:
                print(f"No talking_photo_id in response: {data}")
                return None
        else:
            print(f"Upload failed: {response.status_code} - {response.text}")
            return None

    except Exception as e:
        print(f"Error uploading talking photo: {e}")
        return None


def generate_avatar_video_heygen(
    talking_photo_id: str,
    dialogue: str,
    voice_id: str = "en-US-Neural2-F",
    output_path: Path = None,
    green_screen: bool = True,
    emotion: str = "Friendly",
    use_avatar_iv: bool = True,
    speed: float = 1.0,
) -> Optional[Path]:
    """Generate lip-synced avatar video using HeyGen API.

    POST https://api.heygen.com/v2/video/generate

    Args:
        talking_photo_id: HeyGen talking photo ID from upload
        dialogue: Text for the avatar to speak
        voice_id: HeyGen voice ID (default: Google Neural2 Female)
        output_path: Where to save the generated video
        green_screen: If True, use green screen background for compositing
        emotion: Voice emotion - 'Excited', 'Friendly', 'Serious', 'Soothing', 'Broadcaster'
        use_avatar_iv: If True, use Avatar IV model for better quality lip-sync
        speed: Voice speed multiplier (0.5-1.5)

    Returns:
        Path to generated video if successful, None otherwise
    """
    if not Config.HEYGEN_API_KEY:
        print("HEYGEN_API_KEY not configured")
        return None

    Config.ensure_dirs()

    if output_path is None:
        output_path = Config.ANIMATED_DIR / "heygen_clip.mp4"

    # Check deduplication
    if output_path.exists() and output_path.stat().st_size > 100000:
        print(f"SKIP: HeyGen clip already exists: {output_path}")
        return output_path

    if _is_heygen_generating(output_path):
        print(f"SKIP: HeyGen clip already generating: {output_path}")
        return None

    # Build voice config with emotion
    voice_config = {
        "type": "text",
        "input_text": dialogue,
        "voice_id": voice_id,
        "emotion": emotion,
    }

    # Add speed if not default
    if speed != 1.0:
        voice_config["speed"] = speed

    # Build request payload with Avatar IV for better quality
    payload = {
        "video_inputs": [
            {
                "character": {
                    "type": "talking_photo",
                    "talking_photo_id": talking_photo_id
                },
                "voice": voice_config,
                "background": {
                    "type": "color",
                    "value": "#00FF00" if green_screen else "#FFFFFF"
                }
            }
        ],
        "dimension": {
            "width": 1080,
            "height": 1920
        },
        "aspect_ratio": "9:16"
    }

    # Enable Avatar IV model for higher quality lip-sync
    if use_avatar_iv:
        payload["use_avatar_iv_model"] = True

    try:
        print(f"Submitting HeyGen video generation...")
        print(f"Dialogue: {dialogue[:100]}...")

        # Submit generation request
        response = requests.post(
            f"{HEYGEN_API_URL}/v2/video/generate",
            headers=get_heygen_headers(),
            json=payload,
            timeout=30
        )

        if response.status_code != 200:
            print(f"HeyGen generation error: {response.status_code} - {response.text}")
            return None

        result = response.json()
        video_id = result.get("data", {}).get("video_id")

        if not video_id:
            print(f"No video_id in response: {result}")
            return None

        print(f"HeyGen video queued: {video_id}")
        _mark_heygen_generating(output_path, video_id)

        # Poll for completion
        # GET https://api.heygen.com/v1/video_status.get?video_id={id}
        max_attempts = 120  # 10 minutes max (5 second intervals)

        for attempt in range(max_attempts):
            time.sleep(5)

            status_response = requests.get(
                f"{HEYGEN_API_URL}/v1/video_status.get",
                headers=get_heygen_headers(),
                params={"video_id": video_id},
                timeout=30
            )

            if status_response.status_code != 200:
                print(f"Status check failed: {status_response.text}")
                continue

            status_data = status_response.json()
            status = status_data.get("data", {}).get("status", "")

            print(f"[HeyGen poll {attempt + 1}] status={status}")

            if status == "completed":
                video_url = status_data.get("data", {}).get("video_url")
                if video_url:
                    print(f"Downloading HeyGen video from: {video_url}")

                    video_response = requests.get(video_url, timeout=120)
                    output_path.parent.mkdir(parents=True, exist_ok=True)
                    with open(output_path, "wb") as f:
                        f.write(video_response.content)

                    print(f"HeyGen video saved to: {output_path}")
                    _mark_heygen_done(output_path)
                    return output_path
                else:
                    print(f"No video_url in completed response: {status_data}")
                    _mark_heygen_done(output_path)
                    return None

            elif status == "failed":
                error = status_data.get("data", {}).get("error", "Unknown error")
                print(f"HeyGen generation failed: {error}")
                _mark_heygen_done(output_path)
                return None

        print("HeyGen generation timed out")
        _mark_heygen_done(output_path)
        return None

    except Exception as e:
        print(f"HeyGen video generation error: {e}")
        _mark_heygen_done(output_path)
        return None


# ─── Async Parallel Generation ─────────────────────────────────────────────────

async def submit_single_heygen_job(
    session,
    clip: dict,
    talking_photo_id: str,
    voice_id: str,
    emotion: str = "Friendly",
    use_avatar_iv: bool = True,
) -> dict:
    """Submit a single HeyGen job asynchronously.

    Returns: {clip_id, video_id, output_path, status}
    """
    clip_id = clip["clip_id"]
    output_path = Config.ANIMATED_DIR / f"heygen_{clip_id}.mp4"

    # Skip if already exists
    if output_path.exists() and output_path.stat().st_size > 100000:
        print(f"SKIP: HeyGen clip already exists: {output_path}")
        return {
            "clip_id": clip_id,
            "status": "exists",
            "output_path": str(output_path),
            "url": f"/output/animated/heygen_{clip_id}.mp4",
        }

    # Skip if currently generating
    if _is_heygen_generating(output_path):
        print(f"SKIP: HeyGen clip already generating: {output_path}")
        return {
            "clip_id": clip_id,
            "status": "generating",
            "output_path": str(output_path),
        }

    dialogue = clip.get("dialogue", "")

    # Build voice config with emotion
    voice_config = {
        "type": "text",
        "input_text": dialogue,
        "voice_id": voice_id,
        "emotion": emotion,
    }

    payload = {
        "video_inputs": [
            {
                "character": {
                    "type": "talking_photo",
                    "talking_photo_id": talking_photo_id
                },
                "voice": voice_config,
                "background": {
                    "type": "color",
                    "value": "#00FF00"  # Green screen
                }
            }
        ],
        "dimension": {
            "width": 1080,
            "height": 1920
        },
        "aspect_ratio": "9:16"
    }

    # Enable Avatar IV model for higher quality lip-sync
    if use_avatar_iv:
        payload["use_avatar_iv_model"] = True

    headers = get_heygen_headers()

    try:
        print(f"Submitting HeyGen job for {clip_id}...")

        async with session.post(
            f"{HEYGEN_API_URL}/v2/video/generate",
            headers=headers,
            json=payload,
            timeout=30
        ) as response:
            if response.status != 200:
                error_text = await response.text()
                print(f"HeyGen queue error for {clip_id}: {response.status} - {error_text}")
                return {
                    "clip_id": clip_id,
                    "status": "error",
                    "error": f"Queue submission failed: {response.status}",
                }

            result = await response.json()
            video_id = result.get("data", {}).get("video_id")

            if not video_id:
                return {
                    "clip_id": clip_id,
                    "status": "error",
                    "error": f"No video_id in response: {result}",
                }

            _mark_heygen_generating(output_path, video_id)

            print(f"HeyGen job queued for {clip_id}: {video_id}")

            return {
                "clip_id": clip_id,
                "video_id": video_id,
                "output_path": str(output_path),
                "status": "queued",
            }

    except Exception as e:
        print(f"Error submitting HeyGen job for {clip_id}: {e}")
        return {
            "clip_id": clip_id,
            "status": "error",
            "error": str(e),
        }


async def poll_single_heygen_job(session, job: dict, headers: dict) -> dict:
    """Poll a single HeyGen job for completion."""
    clip_id = job["clip_id"]
    video_id = job["video_id"]
    output_path = Path(job["output_path"])

    try:
        async with session.get(
            f"{HEYGEN_API_URL}/v1/video_status.get",
            headers=headers,
            params={"video_id": video_id},
            timeout=30
        ) as response:
            status_data = await response.json()
            status = status_data.get("data", {}).get("status", "")

            if status == "completed":
                video_url = status_data.get("data", {}).get("video_url")
                if video_url:
                    # Download video
                    async with session.get(video_url, timeout=120) as video_response:
                        video_data = await video_response.read()
                        output_path.parent.mkdir(parents=True, exist_ok=True)
                        with open(output_path, "wb") as f:
                            f.write(video_data)

                    print(f"Downloaded HeyGen {clip_id}: {output_path}")
                    _mark_heygen_done(output_path)

                    return {
                        **job,
                        "status": "completed",
                        "url": f"/output/animated/heygen_{clip_id}.mp4",
                    }
                else:
                    _mark_heygen_done(output_path)
                    return {**job, "status": "error", "error": "No video URL in result"}

            elif status == "failed":
                error = status_data.get("data", {}).get("error", "Unknown error")
                print(f"HeyGen job failed for {clip_id}: {error}")
                _mark_heygen_done(output_path)
                return {**job, "status": "failed", "error": error}

            else:
                # Still in progress (pending, processing)
                return {**job, "status": "pending", "heygen_status": status}

    except Exception as e:
        print(f"Error polling HeyGen {clip_id}: {e}")
        return {**job, "status": "pending", "poll_error": str(e)}


async def generate_clips_heygen_parallel(
    clips: list[dict],
    talking_photo_id: str,
    voice_id: str = "en-US-Neural2-F",
    emotion: str = "Friendly",
    use_avatar_iv: bool = True,
    max_concurrent: int = 5,
    poll_interval: int = 5,
    max_wait: int = 1800,  # 30 minutes
) -> list[dict]:
    """Generate multiple HeyGen clips in parallel.

    Args:
        clips: List of expanded clip dicts with dialogue
        talking_photo_id: HeyGen talking photo ID
        voice_id: HeyGen voice ID
        emotion: Voice emotion - 'Excited', 'Friendly', 'Serious', 'Soothing', 'Broadcaster'
        use_avatar_iv: If True, use Avatar IV model for better quality
        max_concurrent: Max concurrent submissions
        poll_interval: Seconds between polls
        max_wait: Max wait time in seconds

    Returns: List of job results
    """
    import aiohttp

    headers = get_heygen_headers()

    async with aiohttp.ClientSession() as session:
        # Submit all jobs
        semaphore = asyncio.Semaphore(max_concurrent)

        async def submit_with_limit(clip):
            async with semaphore:
                return await submit_single_heygen_job(
                    session, clip, talking_photo_id, voice_id, emotion, use_avatar_iv
                )

        tasks = [submit_with_limit(clip) for clip in clips]
        jobs = await asyncio.gather(*tasks)

        # Separate already-complete from pending
        pending = [j for j in jobs if j.get("status") == "queued"]
        completed = [j for j in jobs if j.get("status") in ["exists", "completed"]]
        failed = [j for j in jobs if j.get("status") in ["error", "failed", "generating"]]

        print(f"HeyGen: Submitted {len(pending)}, {len(completed)} existing, {len(failed)} errors")

        # Poll until complete
        start_time = time.time()

        while pending and (time.time() - start_time) < max_wait:
            await asyncio.sleep(poll_interval)

            poll_tasks = [poll_single_heygen_job(session, job, headers) for job in pending]
            results = await asyncio.gather(*poll_tasks)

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
            print(f"[HeyGen {elapsed}s] Completed: {len(completed)}, Pending: {len(pending)}, Failed: {len(failed)}")

        # Mark timed-out as failed
        for job in pending:
            job["status"] = "timeout"
            job["error"] = "Exceeded max wait time"
            _mark_heygen_done(Path(job["output_path"]))
            failed.append(job)

        return completed + failed


def run_heygen_parallel(
    clips: list[dict],
    talking_photo_id: str,
    voice_id: str = "en-US-Neural2-F",
    emotion: str = "Friendly",
    use_avatar_iv: bool = True,
    max_concurrent: int = 5,
) -> list[dict]:
    """Synchronous wrapper for async HeyGen parallel generation."""
    return asyncio.run(generate_clips_heygen_parallel(
        clips, talking_photo_id, voice_id, emotion, use_avatar_iv, max_concurrent
    ))


# ─── Two-Person Support ────────────────────────────────────────────────────────

def map_speakers_to_avatars(
    scenes: list[dict],
    avatars: dict,  # {"Host": Path, "Doctor": Path}
    talking_photo_ids: dict,  # {"Host": "id1", "Doctor": "id2"}
) -> list[dict]:
    """Map scene speakers to correct avatar/talking_photo_id.

    Args:
        scenes: List of scene dicts with 'speaker' field
        avatars: Dict mapping speaker names to avatar paths
        talking_photo_ids: Dict mapping speaker names to HeyGen IDs

    Returns:
        Scenes with avatar_path and talking_photo_id fields added
    """
    mapped = []

    for scene in scenes:
        speaker = scene.get("speaker", "")

        # Find matching avatar and ID
        avatar_path = None
        photo_id = None

        for name, path in avatars.items():
            if name.lower() in speaker.lower() or speaker.lower() in name.lower():
                avatar_path = path
                photo_id = talking_photo_ids.get(name)
                break

        # Use first avatar as fallback
        if not avatar_path and avatars:
            first_name = list(avatars.keys())[0]
            avatar_path = avatars[first_name]
            photo_id = talking_photo_ids.get(first_name)

        mapped.append({
            **scene,
            "avatar_path": str(avatar_path) if avatar_path else None,
            "talking_photo_id": photo_id,
        })

    return mapped


# ─── Audio-Driven Generation (ElevenLabs + HeyGen) ─────────────────────────────

def generate_elevenlabs_audio(
    text: str,
    voice_id: str = "FGY2WhTYpPnrIDTdsKH5",  # Laura - Enthusiast
    output_path: Path = None,
    model_id: str = "eleven_multilingual_v2",
    stability: float = 0.5,
    similarity_boost: float = 0.75,
    style: float = 0.5,
    use_speaker_boost: bool = True,
) -> Optional[Path]:
    """Generate expressive audio using ElevenLabs TTS.

    Args:
        text: Text to speak
        voice_id: ElevenLabs voice ID
        output_path: Where to save audio
        model_id: TTS model (eleven_multilingual_v2 for expressiveness)
        stability: Voice stability (0-1, lower = more expressive)
        similarity_boost: Voice clarity (0-1)
        style: Style exaggeration (0-1, higher = more dramatic)
        use_speaker_boost: Enhance voice clarity

    Returns:
        Path to generated audio file
    """
    Config.ensure_dirs()

    if output_path is None:
        output_path = Config.ANIMATED_DIR / "elevenlabs_audio.mp3"

    if output_path.exists() and output_path.stat().st_size > 10000:
        print(f"SKIP: Audio already exists: {output_path}")
        return output_path

    try:
        response = requests.post(
            f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}",
            headers={
                "xi-api-key": Config.ELEVENLABS_API_KEY,
                "Content-Type": "application/json",
            },
            json={
                "text": text,
                "model_id": model_id,
                "voice_settings": {
                    "stability": stability,
                    "similarity_boost": similarity_boost,
                    "style": style,
                    "use_speaker_boost": use_speaker_boost,
                }
            },
            timeout=60
        )

        if response.status_code == 200:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, "wb") as f:
                f.write(response.content)
            print(f"ElevenLabs audio saved: {output_path}")
            return output_path
        else:
            print(f"ElevenLabs error: {response.status_code} - {response.text}")
            return None

    except Exception as e:
        print(f"ElevenLabs generation error: {e}")
        return None


def upload_audio_for_heygen(audio_path: Path) -> Optional[str]:
    """Upload audio file to get a URL for HeyGen.

    Uses HeyGen's asset upload endpoint at upload.heygen.com.

    Returns:
        URL of uploaded audio
    """
    if not audio_path.exists():
        print(f"Audio file not found: {audio_path}")
        return None

    try:
        # Read audio file
        with open(audio_path, "rb") as f:
            audio_data = f.read()

        # Upload directly to HeyGen upload endpoint
        # POST https://upload.heygen.com/v1/asset with raw binary
        response = requests.post(
            f"{HEYGEN_UPLOAD_URL}/v1/asset",
            headers={
                "X-Api-Key": Config.HEYGEN_API_KEY,
                "Content-Type": "audio/mpeg",
            },
            data=audio_data,
            timeout=60
        )

        if response.status_code == 200:
            data = response.json().get("data", {})
            audio_url = data.get("url")
            asset_id = data.get("id")

            if audio_url:
                print(f"Audio uploaded to HeyGen: {audio_url}")
                return audio_url
            else:
                print(f"No URL in response: {data}")
                return None
        else:
            print(f"Audio upload failed: {response.status_code} - {response.text}")
            return None

    except Exception as e:
        print(f"Audio upload error: {e}")
        return None


def generate_avatar_video_with_audio(
    talking_photo_id: str,
    audio_url: str,
    output_path: Path = None,
    green_screen: bool = True,
    use_avatar_iv: bool = True,
) -> Optional[Path]:
    """Generate lip-synced avatar video using custom audio.

    Uses HeyGen's audio-driven mode for better expression matching.

    Args:
        talking_photo_id: HeyGen talking photo ID
        audio_url: URL of audio file to lip-sync
        output_path: Where to save video
        green_screen: Use green background
        use_avatar_iv: Use Avatar IV model

    Returns:
        Path to generated video
    """
    if not Config.HEYGEN_API_KEY:
        print("HEYGEN_API_KEY not configured")
        return None

    Config.ensure_dirs()

    if output_path is None:
        output_path = Config.ANIMATED_DIR / "heygen_audio_clip.mp4"

    if output_path.exists() and output_path.stat().st_size > 100000:
        print(f"SKIP: Video already exists: {output_path}")
        return output_path

    if _is_heygen_generating(output_path):
        print(f"SKIP: Already generating: {output_path}")
        return None

    # Build payload with audio input
    # Note: For AI-generated avatars, sometimes disabling Avatar IV gives better results
    payload = {
        "video_inputs": [
            {
                "character": {
                    "type": "talking_photo",
                    "talking_photo_id": talking_photo_id,
                    "talking_style": "stable",  # More stable lip movements
                    "expression": "default",    # Natural expression
                },
                "voice": {
                    "type": "audio",
                    "audio_url": audio_url
                },
                "background": {
                    "type": "color",
                    "value": "#00FF00" if green_screen else "#FFFFFF"
                }
            }
        ],
        "dimension": {
            "width": 1080,
            "height": 1920
        },
        "aspect_ratio": "9:16"
    }

    # Avatar IV can sometimes cause glitching with AI-generated faces
    # Set to False if you see lip artifacts
    if use_avatar_iv:
        payload["video_inputs"][0]["character"]["matting"] = True  # Better edge quality

    try:
        print(f"Submitting HeyGen audio-driven generation...")

        response = requests.post(
            f"{HEYGEN_API_URL}/v2/video/generate",
            headers=get_heygen_headers(),
            json=payload,
            timeout=30
        )

        if response.status_code != 200:
            print(f"HeyGen error: {response.status_code} - {response.text}")
            return None

        result = response.json()
        video_id = result.get("data", {}).get("video_id")

        if not video_id:
            print(f"No video_id: {result}")
            return None

        print(f"HeyGen video queued: {video_id}")
        _mark_heygen_generating(output_path, video_id)

        # Poll for completion
        max_attempts = 120

        for attempt in range(max_attempts):
            time.sleep(5)

            status_response = requests.get(
                f"{HEYGEN_API_URL}/v1/video_status.get",
                headers=get_heygen_headers(),
                params={"video_id": video_id},
                timeout=30
            )

            if status_response.status_code != 200:
                continue

            status_data = status_response.json()
            status = status_data.get("data", {}).get("status", "")

            print(f"[HeyGen poll {attempt + 1}] status={status}")

            if status == "completed":
                video_url = status_data.get("data", {}).get("video_url")
                if video_url:
                    video_response = requests.get(video_url, timeout=120)
                    output_path.parent.mkdir(parents=True, exist_ok=True)
                    with open(output_path, "wb") as f:
                        f.write(video_response.content)

                    print(f"Video saved: {output_path}")
                    _mark_heygen_done(output_path)
                    return output_path

                _mark_heygen_done(output_path)
                return None

            elif status == "failed":
                error = status_data.get("data", {}).get("error", "Unknown")
                print(f"HeyGen failed: {error}")
                _mark_heygen_done(output_path)
                return None

        print("HeyGen timed out")
        _mark_heygen_done(output_path)
        return None

    except Exception as e:
        print(f"HeyGen error: {e}")
        _mark_heygen_done(output_path)
        return None


def generate_expressive_avatar_clip(
    talking_photo_id: str,
    dialogue: str,
    output_path: Path,
    voice_id: str = "FGY2WhTYpPnrIDTdsKH5",  # Laura - Enthusiast
    stability: float = 0.4,  # Lower = more expressive
    style: float = 0.6,  # Higher = more dramatic
) -> Optional[Path]:
    """Generate avatar clip with expressive ElevenLabs voice.

    Full pipeline: ElevenLabs TTS → Upload → HeyGen lip-sync

    Args:
        talking_photo_id: HeyGen talking photo ID
        dialogue: Text to speak
        output_path: Final video output path
        voice_id: ElevenLabs voice ID
        stability: Voice stability (lower = more expressive)
        style: Style exaggeration (higher = more dramatic)

    Returns:
        Path to final video
    """
    # Step 1: Generate ElevenLabs audio
    audio_path = output_path.with_suffix(".mp3")
    audio_result = generate_elevenlabs_audio(
        text=dialogue,
        voice_id=voice_id,
        output_path=audio_path,
        stability=stability,
        style=style,
    )

    if not audio_result:
        print("Failed to generate ElevenLabs audio")
        return None

    # Step 2: Upload audio to HeyGen
    audio_url = upload_audio_for_heygen(audio_path)

    if not audio_url:
        print("Failed to upload audio to HeyGen")
        return None

    # Step 3: Generate HeyGen video with audio
    return generate_avatar_video_with_audio(
        talking_photo_id=talking_photo_id,
        audio_url=audio_url,
        output_path=output_path,
        green_screen=True,
        use_avatar_iv=True,
    )


# ─── Scene Batching ────────────────────────────────────────────────────────────

def batch_scenes_for_heygen(
    scenes: list[dict],
    target_batches: int = 5,
    max_words_per_batch: int = 100,
) -> list[dict]:
    """Batch scenes together to reduce HeyGen credits.

    Combines consecutive scenes into fewer clips while respecting:
    - Target number of batches (default 5 for ~$5 cost)
    - Maximum words per batch (prevents overly long clips)
    - Natural break points based on emotion changes

    Args:
        scenes: List of scene dicts with dialogue
        target_batches: Target number of output batches
        max_words_per_batch: Max words before forcing a new batch

    Returns:
        List of batched clip dicts with combined dialogue
    """
    if not scenes:
        return []

    # Calculate scenes per batch
    scenes_per_batch = max(1, len(scenes) // target_batches)

    batches = []
    current_batch = {
        "clip_id": "batch_01",
        "scenes": [],
        "dialogue": "",
        "word_count": 0,
        "visual_directions": [],
    }
    batch_num = 1

    for scene in scenes:
        dialogue = scene.get("dialogue", "")
        word_count = len(dialogue.split())

        # Check if we should start a new batch
        should_split = (
            # Reached target batch size
            len(current_batch["scenes"]) >= scenes_per_batch and batch_num < target_batches
            # Or would exceed word limit
            or current_batch["word_count"] + word_count > max_words_per_batch
        )

        if should_split and current_batch["scenes"]:
            # Save current batch
            batches.append(current_batch)
            batch_num += 1
            current_batch = {
                "clip_id": f"batch_{batch_num:02d}",
                "scenes": [],
                "dialogue": "",
                "word_count": 0,
                "visual_directions": [],
            }

        # Add scene to current batch
        current_batch["scenes"].append(scene)
        # Add natural pause between scenes
        if current_batch["dialogue"]:
            current_batch["dialogue"] += " ... "
        current_batch["dialogue"] += dialogue
        current_batch["word_count"] += word_count
        if scene.get("visual_direction"):
            current_batch["visual_directions"].append(scene["visual_direction"])

    # Don't forget the last batch
    if current_batch["scenes"]:
        batches.append(current_batch)

    # Log batching results
    print(f"Batched {len(scenes)} scenes into {len(batches)} clips:")
    for batch in batches:
        scenes_in_batch = [s.get("scene_number", "?") for s in batch["scenes"]]
        print(f"  {batch['clip_id']}: scenes {scenes_in_batch}, {batch['word_count']} words")

    return batches


def add_emphasis_to_dialogue(dialogue: str) -> str:
    """Add natural pauses and emphasis markers to dialogue.

    Improves TTS delivery by:
    - Adding pauses after periods and question marks
    - Ensuring proper spacing for natural delivery

    Args:
        dialogue: Raw dialogue text

    Returns:
        Dialogue with natural pause markers
    """
    import re

    result = dialogue

    # Ensure proper spacing around ellipsis for natural pauses
    result = result.replace("...", " ... ")
    result = result.replace("  ", " ")

    # Key words that should be emphasized (whole word match only)
    emphasis_words = [
        "NEVER", "ALWAYS", "NOBODY", "NOTHING", "EVERYTHING",
        "ENTIRE", "ONLY", "JUST", "ALL", "NONE",
        "CRAZY", "DYING", "HORMONAL", "DEPLETED",
    ]

    # Match whole words only using word boundaries
    for word in emphasis_words:
        # Use regex to match whole words (case insensitive) and replace with uppercase
        pattern = r'\b' + word.lower() + r'\b'
        result = re.sub(pattern, word, result, flags=re.IGNORECASE)

    return result.strip()


def generate_emotional_audio_segments(
    scenes: list[dict],
    output_dir: Path,
    voice_id: str = "FGY2WhTYpPnrIDTdsKH5",  # Laura
) -> list[dict]:
    """Generate audio with varying emotion levels per scene.

    Analyzes scene emotion tags and adjusts ElevenLabs settings:
    - 'empathetic', 'warm' → stability=0.5, style=0.4
    - 'revealing', 'emphatic' → stability=0.3, style=0.7
    - 'serious', 'authoritative' → stability=0.4, style=0.5
    - 'frustrated', 'confident' → stability=0.25, style=0.8

    Args:
        scenes: List of scene dicts with dialogue and emotion
        output_dir: Directory for audio files
        voice_id: ElevenLabs voice ID

    Returns:
        List of dicts with audio paths and metadata
    """
    output_dir.mkdir(parents=True, exist_ok=True)

    # Emotion to ElevenLabs settings mapping
    emotion_settings = {
        # Calm/supportive emotions
        "empathetic": {"stability": 0.5, "style": 0.4},
        "warm": {"stability": 0.5, "style": 0.4},
        "hopeful": {"stability": 0.45, "style": 0.5},
        "thoughtful": {"stability": 0.5, "style": 0.4},
        # Dramatic/revealing emotions
        "revealing": {"stability": 0.3, "style": 0.75},
        "emphatic": {"stability": 0.25, "style": 0.8},
        "serious": {"stability": 0.35, "style": 0.6},
        # High energy emotions
        "authoritative": {"stability": 0.35, "style": 0.65},
        "confident": {"stability": 0.3, "style": 0.7},
        "frustrated": {"stability": 0.25, "style": 0.85},
    }

    results = []

    for scene in scenes:
        scene_num = scene.get("scene_number", 0)
        dialogue = scene.get("dialogue", "")
        emotion = scene.get("emotion", "warm").lower()

        # Get settings for this emotion (default to moderate)
        settings = emotion_settings.get(emotion, {"stability": 0.4, "style": 0.5})

        audio_path = output_dir / f"scene_{scene_num:02d}.mp3"

        print(f"Scene {scene_num} [{emotion}]: stability={settings['stability']}, style={settings['style']}")

        result = generate_elevenlabs_audio(
            text=dialogue,
            voice_id=voice_id,
            output_path=audio_path,
            stability=settings["stability"],
            style=settings["style"],
            similarity_boost=0.75,
        )

        results.append({
            "scene_number": scene_num,
            "emotion": emotion,
            "audio_path": str(result) if result else None,
            "settings": settings,
        })

    return results


def concatenate_audio_files(
    audio_paths: list[Path],
    output_path: Path,
    gap_ms: int = 400,
) -> Optional[Path]:
    """Concatenate multiple audio files with gaps between them.

    Args:
        audio_paths: List of audio file paths
        output_path: Output concatenated file
        gap_ms: Milliseconds of silence between clips

    Returns:
        Path to concatenated audio
    """
    try:
        from pydub import AudioSegment
    except ImportError:
        print("pydub not installed, using ffmpeg fallback")
        return _concatenate_audio_ffmpeg(audio_paths, output_path, gap_ms)

    try:
        combined = AudioSegment.empty()
        silence = AudioSegment.silent(duration=gap_ms)

        for i, path in enumerate(audio_paths):
            if path and Path(path).exists():
                audio = AudioSegment.from_mp3(path)
                if i > 0:
                    combined += silence
                combined += audio

        combined.export(output_path, format="mp3")
        print(f"Concatenated audio saved: {output_path}")
        return output_path

    except Exception as e:
        print(f"Audio concatenation error: {e}")
        return None


def _concatenate_audio_ffmpeg(
    audio_paths: list[Path],
    output_path: Path,
    gap_ms: int = 400,
) -> Optional[Path]:
    """Fallback audio concatenation using ffmpeg."""
    import subprocess
    import tempfile

    valid_paths = [p for p in audio_paths if p and Path(p).exists()]
    if not valid_paths:
        return None

    try:
        # Create file list for ffmpeg
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            for path in valid_paths:
                f.write(f"file '{path}'\n")
            list_file = f.name

        # Use ffmpeg concat
        cmd = [
            "ffmpeg", "-y", "-f", "concat", "-safe", "0",
            "-i", list_file, "-c", "copy", str(output_path)
        ]

        subprocess.run(cmd, capture_output=True, check=True)
        print(f"Concatenated audio (ffmpeg): {output_path}")
        return output_path

    except Exception as e:
        print(f"FFmpeg concat error: {e}")
        return None


def prepare_batched_clips(
    script: dict,
    target_batches: int = 5,
) -> list[dict]:
    """Prepare batched clips from a script for HeyGen generation.

    Main entry point for batched generation workflow.

    Args:
        script: Script dict with 'scenes' array
        target_batches: Target number of HeyGen clips

    Returns:
        List of batched clip dicts ready for HeyGen
    """
    scenes = script.get("scenes", [])

    if not scenes:
        print("No scenes found in script")
        return []

    # Batch the scenes
    batches = batch_scenes_for_heygen(scenes, target_batches)

    # Add emphasis to dialogue
    for batch in batches:
        batch["dialogue"] = add_emphasis_to_dialogue(batch["dialogue"])

    return batches
