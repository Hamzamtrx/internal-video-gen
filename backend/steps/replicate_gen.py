"""Replicate API integration for SadTalker/LivePortrait lip-sync generation.

No content filtering - works with any avatar style.
"""

import time
import requests
import base64
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import Config


# Replicate model versions
SADTALKER_MODEL = "cjwbw/sadtalker:a519cc0cfebaaeade068b23899165a11ec76aaa1d2b313d40d214f204ec957a3"
LIVEPORTRAIT_MODEL = "fofr/live-portrait:067dd98cc1a493f0c5e0056f5a0f927bda24dfcf5bf7fcdc86e2c33df8721bde"
# wav2lip model - better lip sync, keeps original image quality
WAV2LIP_MODEL = "devxpy/cog-wav2lip:8d65e3f4f4298520e079198b493c25adfc43c058ffec924f2aefc8010ed25eef"
# video-retalking - lip sync for existing videos (preserves body movement)
VIDEO_RETALKING_MODEL = "chenxwh/video-retalking:db5a650c807b007dc5f9e5abe27c53e1b62880d1f94d218d27ce7fa802711d67"


def upload_to_replicate_hosting(file_path: Path) -> str:
    """Upload a file and get a public URL for Replicate to access.

    For simplicity, we'll use base64 data URLs for images and
    a file hosting approach for audio.
    """
    # Read file and encode as base64 data URL
    suffix = file_path.suffix.lower()

    if suffix in ['.png', '.jpg', '.jpeg']:
        mime_type = "image/png" if suffix == ".png" else "image/jpeg"
    elif suffix in ['.mp3', '.wav', '.m4a']:
        mime_type = "audio/mpeg" if suffix == ".mp3" else "audio/wav"
    else:
        mime_type = "application/octet-stream"

    with open(file_path, "rb") as f:
        data = base64.b64encode(f.read()).decode("utf-8")

    return f"data:{mime_type};base64,{data}"


def generate_video_sadtalker(
    image_path: Path,
    audio_path: Path,
    output_path: Path = None,
    preprocess: str = "full",  # crop, resize, full, extcrop, extfull - "full" shows entire image
    still_mode: bool = True,  # Less motion = more stable eyes
    use_enhancer: bool = True,  # Face enhancement
    pose_style: int = 0,  # 0-45, different head poses
    expression_scale: float = 1.0,  # Expression intensity
) -> Path:
    """Generate talking head video using SadTalker via Replicate.

    Args:
        image_path: Path to avatar image
        audio_path: Path to audio file (mp3/wav)
        output_path: Where to save the output video
        preprocess: How to handle the face (crop is most stable)
        still_mode: If True, less head movement
        use_enhancer: Apply face enhancement
        pose_style: Head pose variation (0-45)

    Returns:
        Path to generated video
    """
    if not Config.REPLICATE_API_TOKEN:
        raise ValueError("REPLICATE_API_TOKEN not configured")

    Config.ensure_dirs()

    if output_path is None:
        output_path = Config.ANIMATED_DIR / f"sadtalker_{int(time.time())}.mp4"

    # Prepare inputs
    print(f"Preparing SadTalker generation...")
    print(f"  Image: {image_path}")
    print(f"  Audio: {audio_path}")

    # Upload files as base64 data URLs
    image_url = upload_to_replicate_hosting(image_path)
    audio_url = upload_to_replicate_hosting(audio_path)

    # Create prediction
    headers = {
        "Authorization": f"Bearer {Config.REPLICATE_API_TOKEN}",
        "Content-Type": "application/json",
    }

    payload = {
        "version": SADTALKER_MODEL.split(":")[1],
        "input": {
            "source_image": image_url,
            "driven_audio": audio_url,
            "preprocess": preprocess,
            "still_mode": still_mode,
            "use_enhancer": use_enhancer,
            "pose_style": pose_style,
            "expression_scale": expression_scale,
            "batch_size": 2,  # Higher quality
        }
    }

    print("Submitting to Replicate SadTalker...")
    response = requests.post(
        "https://api.replicate.com/v1/predictions",
        headers=headers,
        json=payload,
        timeout=60
    )

    if response.status_code != 201:
        print(f"Replicate error: {response.status_code} - {response.text}")
        raise Exception(f"Failed to create prediction: {response.text}")

    prediction = response.json()
    prediction_id = prediction["id"]
    print(f"Prediction created: {prediction_id}")

    # Poll for completion
    max_attempts = 120  # 10 minutes max
    for attempt in range(max_attempts):
        time.sleep(5)

        poll_response = requests.get(
            f"https://api.replicate.com/v1/predictions/{prediction_id}",
            headers=headers,
            timeout=30
        )

        status_data = poll_response.json()
        status = status_data.get("status")

        print(f"Status: {status} (attempt {attempt + 1}/{max_attempts})")

        if status == "succeeded":
            output_url = status_data.get("output")
            if output_url:
                # Download the video
                print(f"Downloading video from: {output_url}")
                video_response = requests.get(output_url, timeout=120)
                with open(output_path, "wb") as f:
                    f.write(video_response.content)
                print(f"Video saved to: {output_path}")
                return output_path
            else:
                raise Exception("No output URL in response")

        elif status == "failed":
            error = status_data.get("error", "Unknown error")
            raise Exception(f"SadTalker generation failed: {error}")

        elif status == "canceled":
            raise Exception("Generation was canceled")

    raise Exception("Timeout waiting for SadTalker generation")


def generate_video_liveportrait(
    image_path: Path,
    audio_path: Path,
    output_path: Path = None,
) -> Path:
    """Generate talking head video using LivePortrait via Replicate.

    LivePortrait produces higher quality results but may be slower.
    """
    if not Config.REPLICATE_API_TOKEN:
        raise ValueError("REPLICATE_API_TOKEN not configured")

    Config.ensure_dirs()

    if output_path is None:
        output_path = Config.ANIMATED_DIR / f"liveportrait_{int(time.time())}.mp4"

    print(f"Preparing LivePortrait generation...")
    print(f"  Image: {image_path}")
    print(f"  Audio: {audio_path}")

    # Upload files
    image_url = upload_to_replicate_hosting(image_path)
    audio_url = upload_to_replicate_hosting(audio_path)

    headers = {
        "Authorization": f"Bearer {Config.REPLICATE_API_TOKEN}",
        "Content-Type": "application/json",
    }

    payload = {
        "version": LIVEPORTRAIT_MODEL.split(":")[1],
        "input": {
            "face_image": image_url,
            "driving_audio": audio_url,
        }
    }

    print("Submitting to Replicate LivePortrait...")
    response = requests.post(
        "https://api.replicate.com/v1/predictions",
        headers=headers,
        json=payload,
        timeout=60
    )

    if response.status_code != 201:
        print(f"Replicate error: {response.status_code} - {response.text}")
        raise Exception(f"Failed to create prediction: {response.text}")

    prediction = response.json()
    prediction_id = prediction["id"]
    print(f"Prediction created: {prediction_id}")

    # Poll for completion
    max_attempts = 120
    for attempt in range(max_attempts):
        time.sleep(5)

        poll_response = requests.get(
            f"https://api.replicate.com/v1/predictions/{prediction_id}",
            headers=headers,
            timeout=30
        )

        status_data = poll_response.json()
        status = status_data.get("status")

        print(f"Status: {status} (attempt {attempt + 1}/{max_attempts})")

        if status == "succeeded":
            output_url = status_data.get("output")
            if output_url:
                print(f"Downloading video from: {output_url}")
                video_response = requests.get(output_url, timeout=120)
                with open(output_path, "wb") as f:
                    f.write(video_response.content)
                print(f"Video saved to: {output_path}")
                return output_path
            else:
                raise Exception("No output URL in response")

        elif status == "failed":
            error = status_data.get("error", "Unknown error")
            raise Exception(f"LivePortrait generation failed: {error}")

        elif status == "canceled":
            raise Exception("Generation was canceled")

    raise Exception("Timeout waiting for LivePortrait generation")


def generate_video_wav2lip(
    image_path: Path,
    audio_path: Path,
    output_path: Path = None,
) -> Path:
    """Generate talking head video using Wav2Lip via Replicate.

    Wav2Lip is MUCH better for lip-sync:
    - Keeps original image quality intact
    - Only modifies the mouth/lip area
    - No weird eye or face distortions
    - Works great with cartoon/anime style
    """
    if not Config.REPLICATE_API_TOKEN:
        raise ValueError("REPLICATE_API_TOKEN not configured")

    Config.ensure_dirs()

    if output_path is None:
        output_path = Config.ANIMATED_DIR / f"wav2lip_{int(time.time())}.mp4"

    print(f"Preparing Wav2Lip generation...")
    print(f"  Image: {image_path}")
    print(f"  Audio: {audio_path}")

    # Upload files
    image_url = upload_to_replicate_hosting(image_path)
    audio_url = upload_to_replicate_hosting(audio_path)

    headers = {
        "Authorization": f"Bearer {Config.REPLICATE_API_TOKEN}",
        "Content-Type": "application/json",
    }

    payload = {
        "version": WAV2LIP_MODEL.split(":")[1],
        "input": {
            "face": image_url,
            "audio": audio_url,
        }
    }

    print("Submitting to Replicate Wav2Lip...")
    response = requests.post(
        "https://api.replicate.com/v1/predictions",
        headers=headers,
        json=payload,
        timeout=60
    )

    if response.status_code != 201:
        print(f"Replicate error: {response.status_code} - {response.text}")
        raise Exception(f"Failed to create prediction: {response.text}")

    prediction = response.json()
    prediction_id = prediction["id"]
    print(f"Prediction created: {prediction_id}")

    # Poll for completion
    max_attempts = 120
    for attempt in range(max_attempts):
        time.sleep(5)

        poll_response = requests.get(
            f"https://api.replicate.com/v1/predictions/{prediction_id}",
            headers=headers,
            timeout=30
        )

        status_data = poll_response.json()
        status = status_data.get("status")

        print(f"Status: {status} (attempt {attempt + 1}/{max_attempts})")

        if status == "succeeded":
            output_url = status_data.get("output")
            if output_url:
                print(f"Downloading video from: {output_url}")
                video_response = requests.get(output_url, timeout=120)
                with open(output_path, "wb") as f:
                    f.write(video_response.content)
                print(f"Video saved to: {output_path}")
                return output_path
            else:
                raise Exception("No output URL in response")

        elif status == "failed":
            error = status_data.get("error", "Unknown error")
            raise Exception(f"Wav2Lip generation failed: {error}")

        elif status == "canceled":
            raise Exception("Generation was canceled")

    raise Exception("Timeout waiting for Wav2Lip generation")


def generate_talking_video(
    image_path: Path,
    audio_path: Path,
    output_path: Path = None,
    model: str = "sadtalker",  # "sadtalker", "liveportrait", or "wav2lip"
    **kwargs
) -> Path:
    """Generate talking head video using Replicate.

    This is the main entry point - choose your model.
    No content filtering, works with any avatar.

    Models:
    - sadtalker: Full head animation, may have eye issues
    - liveportrait: Higher quality, video-driven
    - wav2lip: BEST for lip-sync - keeps original image quality, only animates mouth
    """
    if model == "liveportrait":
        return generate_video_liveportrait(image_path, audio_path, output_path)
    elif model == "wav2lip":
        return generate_video_wav2lip(image_path, audio_path, output_path)
    else:
        return generate_video_sadtalker(image_path, audio_path, output_path, **kwargs)


def apply_lip_sync_to_video(
    video_path: Path,
    audio_path: Path,
    output_path: Path = None,
) -> Path:
    """Apply lip sync to an existing video using video-retalking.

    This is perfect for:
    - Videos generated with Kling/Veo that have body movement
    - Preserves all original movement (hands, body, head)
    - Only replaces the lip sync to match new audio

    Args:
        video_path: Path to base video (with body movement)
        audio_path: Path to audio file
        output_path: Where to save output video

    Returns:
        Path to lip-synced video
    """
    if not Config.REPLICATE_API_TOKEN:
        raise ValueError("REPLICATE_API_TOKEN not configured")

    Config.ensure_dirs()

    if output_path is None:
        output_path = Config.ANIMATED_DIR / f"retalking_{int(time.time())}.mp4"

    print(f"Applying lip sync to video...")
    print(f"  Video: {video_path}")
    print(f"  Audio: {audio_path}")

    # Upload files as base64 data URLs
    video_url = upload_to_replicate_hosting(video_path)
    audio_url = upload_to_replicate_hosting(audio_path)

    headers = {
        "Authorization": f"Bearer {Config.REPLICATE_API_TOKEN}",
        "Content-Type": "application/json",
    }

    payload = {
        "version": VIDEO_RETALKING_MODEL.split(":")[1],
        "input": {
            "face": video_url,
            "input_audio": audio_url,
        }
    }

    print("Submitting to video-retalking...")
    response = requests.post(
        "https://api.replicate.com/v1/predictions",
        headers=headers,
        json=payload,
        timeout=60
    )

    if response.status_code != 201:
        print(f"Replicate error: {response.status_code} - {response.text}")
        raise Exception(f"Failed to create prediction: {response.text}")

    prediction = response.json()
    prediction_id = prediction["id"]
    print(f"Prediction created: {prediction_id}")

    # Poll for completion
    max_attempts = 180  # 15 minutes for video processing
    for attempt in range(max_attempts):
        time.sleep(5)

        poll_response = requests.get(
            f"https://api.replicate.com/v1/predictions/{prediction_id}",
            headers=headers,
            timeout=30
        )

        status_data = poll_response.json()
        status = status_data.get("status")

        print(f"Status: {status} (attempt {attempt + 1}/{max_attempts})")

        if status == "succeeded":
            output_url = status_data.get("output")
            if output_url:
                print(f"Downloading video from: {output_url}")
                video_response = requests.get(output_url, timeout=120)
                with open(output_path, "wb") as f:
                    f.write(video_response.content)
                print(f"Video saved to: {output_path}")
                return output_path
            else:
                raise Exception("No output URL in response")

        elif status == "failed":
            error = status_data.get("error", "Unknown error")
            raise Exception(f"video-retalking failed: {error}")

        elif status == "canceled":
            raise Exception("Generation was canceled")

    raise Exception("Timeout waiting for video-retalking")


def test_replicate_api() -> dict:
    """Test if Replicate API is configured and working."""
    if not Config.REPLICATE_API_TOKEN:
        return {"status": "error", "message": "REPLICATE_API_TOKEN not configured"}

    try:
        headers = {
            "Authorization": f"Bearer {Config.REPLICATE_API_TOKEN}",
        }
        response = requests.get(
            "https://api.replicate.com/v1/models/cjwbw/sadtalker",
            headers=headers,
            timeout=10
        )

        if response.status_code == 200:
            return {"status": "ok", "message": "Replicate API connected"}
        else:
            return {"status": "error", "message": f"API returned {response.status_code}"}
    except Exception as e:
        return {"status": "error", "message": str(e)}
