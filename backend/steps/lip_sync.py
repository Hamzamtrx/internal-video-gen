"""Lip sync module using Sync Labs API."""

import os
import time
import requests
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import Config

# Sync Labs API key (add to .env)
SYNCLABS_API_KEY = os.getenv("SYNCLABS_API_KEY", "")


def sync_lip_to_audio(
    video_path: Path,
    audio_path: Path,
    output_path: Path = None,
    model: str = "sync-1.6.0"
) -> Path:
    """Sync video lips to new audio using Sync Labs API.

    Args:
        video_path: Path to the source video
        audio_path: Path to the audio to sync to
        output_path: Where to save the result
        model: Sync Labs model version

    Returns:
        Path to the lip-synced video
    """
    if not SYNCLABS_API_KEY:
        print("SYNCLABS_API_KEY not configured")
        return None

    if output_path is None:
        output_path = video_path.with_suffix(".synced.mp4")

    headers = {
        "x-api-key": SYNCLABS_API_KEY,
    }

    try:
        # Step 1: Upload video
        print("Uploading video to Sync Labs...")
        with open(video_path, "rb") as f:
            video_response = requests.post(
                "https://api.synclabs.so/video",
                headers=headers,
                files={"file": f},
                timeout=120
            )

        if video_response.status_code != 200:
            print(f"Video upload failed: {video_response.text}")
            return None

        video_url = video_response.json().get("url")
        print(f"Video uploaded: {video_url}")

        # Step 2: Upload audio
        print("Uploading audio to Sync Labs...")
        with open(audio_path, "rb") as f:
            audio_response = requests.post(
                "https://api.synclabs.so/audio",
                headers=headers,
                files={"file": f},
                timeout=120
            )

        if audio_response.status_code != 200:
            print(f"Audio upload failed: {audio_response.text}")
            return None

        audio_url = audio_response.json().get("url")
        print(f"Audio uploaded: {audio_url}")

        # Step 3: Create lip sync job
        print("Starting lip sync job...")
        sync_response = requests.post(
            "https://api.synclabs.so/lipsync",
            headers={**headers, "Content-Type": "application/json"},
            json={
                "videoUrl": video_url,
                "audioUrl": audio_url,
                "model": model,
                "synergize": True,  # Better quality
            },
            timeout=30
        )

        if sync_response.status_code not in [200, 201]:
            print(f"Lip sync job failed: {sync_response.text}")
            return None

        job_id = sync_response.json().get("id")
        print(f"Lip sync job started: {job_id}")

        # Step 4: Poll for completion
        max_wait = 300  # 5 minutes
        waited = 0
        poll_interval = 5

        while waited < max_wait:
            status_response = requests.get(
                f"https://api.synclabs.so/lipsync/{job_id}",
                headers=headers,
                timeout=30
            )

            if status_response.status_code == 200:
                data = status_response.json()
                status = data.get("status")

                if status == "COMPLETED":
                    result_url = data.get("videoUrl")
                    print(f"Lip sync complete! Downloading...")

                    # Download result
                    video_result = requests.get(result_url, timeout=120)
                    with open(output_path, "wb") as f:
                        f.write(video_result.content)

                    print(f"Lip synced video saved: {output_path}")
                    return output_path

                elif status == "FAILED":
                    print(f"Lip sync failed: {data.get('error')}")
                    return None

                elif status in ["PENDING", "PROCESSING"]:
                    print(f"Lip sync {status}... ({waited}s)")

            time.sleep(poll_interval)
            waited += poll_interval

        print("Lip sync timed out")
        return None

    except Exception as e:
        print(f"Lip sync error: {e}")
        return None


def check_synclabs_available() -> bool:
    """Check if Sync Labs API is configured and available."""
    return bool(SYNCLABS_API_KEY)
