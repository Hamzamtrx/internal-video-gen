"""D-ID API integration for natural talking avatar animation.

D-ID provides natural head movement, blinking, and expressions - similar to HeyGen
but without strict content filtering.

Docs: https://docs.d-id.com/reference/talks-overview
"""

import time
import requests
import base64
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import Config


DID_API_URL = "https://api.d-id.com"


def get_did_headers():
    """Get authorization headers for D-ID API."""
    if not Config.DID_API_KEY:
        raise ValueError("DID_API_KEY not configured")

    return {
        "Authorization": f"Basic {Config.DID_API_KEY}",
        "Content-Type": "application/json",
    }


def upload_image_to_did(image_path: Path) -> str:
    """Upload image to D-ID and get a source URL.

    D-ID requires images to be accessible via URL.
    We'll use their upload endpoint.
    """
    # Read image
    with open(image_path, "rb") as f:
        image_data = f.read()

    # Upload to D-ID
    files = {
        "image": (image_path.name, image_data, "image/png")
    }

    response = requests.post(
        f"{DID_API_URL}/images",
        headers={"Authorization": f"Basic {Config.DID_API_KEY}"},
        files=files,
        timeout=60
    )

    if response.status_code not in [200, 201]:
        print(f"D-ID upload error: {response.status_code} - {response.text}")
        raise Exception(f"Failed to upload image: {response.text}")

    data = response.json()
    return data.get("url")


def upload_audio_to_did(audio_path: Path) -> str:
    """Upload audio to D-ID and get a URL."""
    with open(audio_path, "rb") as f:
        audio_data = f.read()

    # Determine mime type
    suffix = audio_path.suffix.lower()
    mime_type = "audio/mpeg" if suffix == ".mp3" else "audio/wav"

    files = {
        "audio": (audio_path.name, audio_data, mime_type)
    }

    response = requests.post(
        f"{DID_API_URL}/audios",
        headers={"Authorization": f"Basic {Config.DID_API_KEY}"},
        files=files,
        timeout=120
    )

    if response.status_code not in [200, 201]:
        print(f"D-ID audio upload error: {response.status_code} - {response.text}")
        raise Exception(f"Failed to upload audio: {response.text}")

    data = response.json()
    return data.get("url")


def generate_video_did(
    image_path: Path,
    audio_path: Path = None,
    text: str = None,
    voice_id: str = "en-US-JennyNeural",  # Microsoft voice
    output_path: Path = None,
) -> Path:
    """Generate talking head video using D-ID.

    D-ID features:
    - Natural head movement
    - Blinking
    - Facial expressions
    - Multiple voice providers (Microsoft, Amazon, etc.)

    Args:
        image_path: Path to avatar image
        audio_path: Path to audio file (optional, use text instead)
        text: Text to speak (optional, use audio instead)
        voice_id: Voice ID for TTS (if using text)
        output_path: Where to save output video

    Returns:
        Path to generated video
    """
    if not Config.DID_API_KEY:
        raise ValueError("DID_API_KEY not configured")

    if not audio_path and not text:
        raise ValueError("Either audio_path or text must be provided")

    Config.ensure_dirs()

    if output_path is None:
        output_path = Config.ANIMATED_DIR / f"did_{int(time.time())}.mp4"

    print(f"Preparing D-ID generation...")
    print(f"  Image: {image_path}")

    headers = get_did_headers()

    # Upload image to get URL
    print("Uploading image to D-ID...")
    image_url = upload_image_to_did(image_path)
    print(f"  Image URL: {image_url}")

    # Build request payload
    if audio_path:
        # Upload audio to D-ID
        print(f"  Audio: {audio_path}")
        print("Uploading audio to D-ID...")
        audio_url = upload_audio_to_did(audio_path)
        print(f"  Audio URL: {audio_url}")

        payload = {
            "source_url": image_url,
            "script": {
                "type": "audio",
                "audio_url": audio_url,
            },
            "config": {
                "fluent": True,
                "pad_audio": 0,
                "stitch": True,  # Keep full image, don't crop to face
            }
        }
    else:
        # Use text-to-speech
        print(f"  Text: {text[:50]}...")
        payload = {
            "source_url": image_url,
            "script": {
                "type": "text",
                "input": text,
                "provider": {
                    "type": "microsoft",
                    "voice_id": voice_id,
                }
            },
            "config": {
                "fluent": True,
                "stitch": True,  # Keep full image, don't crop to face
            }
        }

    # Create talk
    print("Submitting to D-ID...")
    response = requests.post(
        f"{DID_API_URL}/talks",
        headers=headers,
        json=payload,
        timeout=60
    )

    if response.status_code not in [200, 201]:
        print(f"D-ID error: {response.status_code} - {response.text}")
        raise Exception(f"Failed to create talk: {response.text}")

    talk = response.json()
    talk_id = talk["id"]
    print(f"Talk created: {talk_id}")

    # Poll for completion
    max_attempts = 120  # 10 minutes
    for attempt in range(max_attempts):
        time.sleep(5)

        poll_response = requests.get(
            f"{DID_API_URL}/talks/{talk_id}",
            headers=headers,
            timeout=30
        )

        status_data = poll_response.json()
        status = status_data.get("status")

        print(f"Status: {status} (attempt {attempt + 1}/{max_attempts})")

        if status == "done":
            result_url = status_data.get("result_url")
            if result_url:
                print(f"Downloading video from: {result_url}")
                video_response = requests.get(result_url, timeout=120)
                with open(output_path, "wb") as f:
                    f.write(video_response.content)
                print(f"Video saved to: {output_path}")
                return output_path
            else:
                raise Exception("No result URL in response")

        elif status == "error":
            error = status_data.get("error", {})
            raise Exception(f"D-ID generation failed: {error}")

        elif status == "rejected":
            raise Exception(f"D-ID rejected the request: {status_data}")

    raise Exception("Timeout waiting for D-ID generation")


def test_did_api() -> dict:
    """Test if D-ID API is configured and working."""
    if not Config.DID_API_KEY:
        return {"status": "error", "message": "DID_API_KEY not configured"}

    try:
        headers = get_did_headers()
        response = requests.get(
            f"{DID_API_URL}/credits",
            headers=headers,
            timeout=10
        )

        if response.status_code == 200:
            data = response.json()
            remaining = data.get("remaining", 0)
            return {
                "status": "ok",
                "message": f"D-ID API connected. Credits: {remaining}",
                "credits": remaining
            }
        elif response.status_code == 401:
            return {"status": "error", "message": "Invalid API key"}
        else:
            return {"status": "error", "message": f"API returned {response.status_code}"}
    except Exception as e:
        return {"status": "error", "message": str(e)}


def list_did_voices() -> list:
    """List available D-ID voices."""
    # D-ID supports Microsoft and Amazon voices
    # Common Microsoft Neural voices
    return [
        {"voice_id": "en-US-JennyNeural", "name": "Jenny (US Female)", "provider": "microsoft"},
        {"voice_id": "en-US-GuyNeural", "name": "Guy (US Male)", "provider": "microsoft"},
        {"voice_id": "en-US-AriaNeural", "name": "Aria (US Female)", "provider": "microsoft"},
        {"voice_id": "en-US-DavisNeural", "name": "Davis (US Male)", "provider": "microsoft"},
        {"voice_id": "en-GB-SoniaNeural", "name": "Sonia (UK Female)", "provider": "microsoft"},
        {"voice_id": "en-GB-RyanNeural", "name": "Ryan (UK Male)", "provider": "microsoft"},
        {"voice_id": "en-AU-NatashaNeural", "name": "Natasha (AU Female)", "provider": "microsoft"},
    ]
