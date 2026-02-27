"""Pixar-style animated character generation.

Generates anthropomorphic organ characters for supplement education videos.
Uses kie.ai Nano Banana Pro for image generation.
"""

import base64
import time
import json
import requests
from pathlib import Path
from typing import Optional
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import Config
from prompts.pixar_prompts import (
    CHARACTERS,
    character_intro_prompt,
    character_action_prompt,
    squad_shot_prompt,
    capsule_jump_prompt,
    product_hero_prompt,
    get_character_info,
    get_voice_id,
    list_characters,
)


# ─── Image Generation via kie.ai ────────────────────────────────────────────────

def upload_image_for_reference(image_path: Path) -> Optional[str]:
    """Upload image to kie.ai and return URL for use as reference.

    Returns URL string or None on failure.
    """
    import base64
    import mimetypes

    if not Config.KIE_API_KEY:
        return None

    # Read and encode image
    with open(image_path, "rb") as f:
        image_data = f.read()

    mime_type, _ = mimetypes.guess_type(str(image_path))
    if not mime_type:
        mime_type = "image/png"

    base64_data = f"data:{mime_type};base64,{base64.b64encode(image_data).decode()}"

    headers = {
        "Authorization": f"Bearer {Config.KIE_API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "base64Data": base64_data,
        "uploadPath": "references",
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

        # Extract URL from response
        file_url = None
        if result.get("data"):
            if isinstance(result["data"], dict):
                file_url = result["data"].get("downloadUrl") or result["data"].get("fileUrl")
            elif isinstance(result["data"], str):
                file_url = result["data"]

        if file_url:
            print(f"Uploaded reference image: {file_url}")
            return file_url

        print(f"Failed to get URL from upload response: {result}")
        return None

    except Exception as e:
        print(f"Error uploading reference image: {e}")
        return None


def generate_pixar_image_kie(
    prompt: str,
    output_path: Path,
    aspect_ratio: str = "9:16",
    reference_images: list[str] = None,
) -> Optional[Path]:
    """Generate Pixar-style image using kie.ai Nano Banana Pro.

    Args:
        prompt: Image generation prompt
        output_path: Where to save the image
        aspect_ratio: Image aspect ratio (default 9:16)
        reference_images: List of URLs to reference images for consistency

    Returns path to generated image or None on failure.
    """
    import random

    if not Config.KIE_API_KEY:
        print("KIE_API_KEY not configured")
        return None

    headers = {
        "Authorization": f"Bearer {Config.KIE_API_KEY}",
        "Content-Type": "application/json",
    }

    # Use random seed for variety
    seed = random.randint(1, 2**31 - 1)

    input_data = {
        "prompt": prompt,
        "aspect_ratio": aspect_ratio,
        "resolution": "1K",
        "output_format": "png",
        "seed": seed,
    }

    # Reference images - use image_input array for character consistency
    if reference_images:
        # Nano Banana Pro uses image_input (array) for reference images
        # Duplicate reference 4x to give it more weight (max 8 supported)
        ref_array = (reference_images * 4)[:8]
        input_data["image_input"] = ref_array
        print(f"✓ REFERENCE IMAGE(S) x4: {reference_images[0]}")
    else:
        print(f"⚠ NO REFERENCE IMAGE - generating without character consistency!")

    payload = {
        "model": "nano-banana-pro",
        "input": input_data
    }

    try:
        # Submit generation request
        print(f"Submitting Nano Banana Pro generation (seed={seed})...")
        response = requests.post(
            "https://api.kie.ai/api/v1/jobs/createTask",
            headers=headers,
            json=payload,
            timeout=30,
        )
        result = response.json()
        print(f"kie.ai response: {result}")

        if result.get("code") != 200:
            print(f"kie.ai error: {result}")
            return None

        task_id = result.get("data", {}).get("taskId")
        if not task_id:
            print(f"No taskId in response: {result}")
            return None

        print(f"Task created: taskId={task_id}")

        # Poll for completion
        poll_url = f"https://api.kie.ai/api/v1/jobs/recordInfo?taskId={task_id}"
        print(f"Polling at: {poll_url}")

        for attempt in range(60):  # 5 minutes max
            print(f"Polling attempt {attempt + 1}/60...", flush=True)
            time.sleep(5)

            poll_response = requests.get(poll_url, headers=headers, timeout=30)
            poll_result = poll_response.json()

            if poll_result.get("code") == 200:
                data = poll_result.get("data", {})
                state = data.get("state")  # kie.ai uses "state" not "status"
                print(f"State: {state}")

                if state == "success":
                    # Get the image URL from resultJson
                    result_json_str = data.get("resultJson", "{}")
                    try:
                        result_data = json.loads(result_json_str)
                        result_urls = result_data.get("resultUrls", [])
                        if result_urls:
                            image_url = result_urls[0]
                            print(f"Image ready: {image_url}")
                            return _download_image(image_url, output_path)
                    except json.JSONDecodeError:
                        pass

                    print(f"No image URL in resultJson: {result_json_str}")
                    return None

                elif state == "failed":
                    print(f"Generation failed: {data.get('failMsg', 'Unknown error')}")
                    return None

                # Still processing (state is None or "processing"), continue polling

        print("Generation timed out")
        return None

    except Exception as e:
        print(f"Error generating image: {e}")
        import traceback
        traceback.print_exc()
        return None


def _download_image(url: str, output_path: Path) -> Optional[Path]:
    """Download image from URL to local path."""
    try:
        response = requests.get(url, timeout=60)
        if response.status_code == 200:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, "wb") as f:
                f.write(response.content)
            print(f"Saved image to {output_path}")
            return output_path
        else:
            print(f"Failed to download image: {response.status_code}")
            return None
    except Exception as e:
        print(f"Error downloading image: {e}")
        return None


# ─── Character Image Generation ─────────────────────────────────────────────────

def generate_character_image(
    character_type: str,
    pose: str = "intro",
    output_dir: Path = None,
    num_variants: int = 1,
) -> list[Path]:
    """Generate Pixar-style character image.

    Args:
        character_type: "heart", "liver", "kidney", "uterus", "fallopian"
        pose: "intro" (neutral) or "action" (signature action)
        output_dir: Where to save images
        num_variants: Number of variants to generate

    Returns:
        List of paths to generated images
    """
    Config.ensure_dirs()

    if output_dir is None:
        output_dir = Config.ANIMATED_DIR / "characters"
    output_dir.mkdir(parents=True, exist_ok=True)

    # Get prompt based on pose
    if pose == "action":
        prompt = character_action_prompt(character_type)
    else:
        prompt = character_intro_prompt(character_type)

    saved = []
    for i in range(num_variants):
        timestamp = int(time.time())
        output_path = output_dir / f"{character_type}_{pose}_{timestamp}_{i+1}.png"
        result = generate_pixar_image_kie(prompt, output_path)
        if result:
            saved.append(result)

    return saved


def generate_squad_image(
    scene_type: str = "squad",
    output_dir: Path = None,
    num_variants: int = 1,
) -> list[Path]:
    """Generate group shot of all 5 characters.

    Args:
        scene_type: "squad" (team shot), "capsule" (jumping into pill), "product_hero"
        output_dir: Where to save images
        num_variants: Number of variants to generate

    Returns:
        List of paths to generated images
    """
    Config.ensure_dirs()

    if output_dir is None:
        output_dir = Config.ANIMATED_DIR / "characters"
    output_dir.mkdir(parents=True, exist_ok=True)

    # Get prompt based on scene type
    if scene_type == "capsule":
        prompt = capsule_jump_prompt()
    elif scene_type == "product_hero":
        prompt = product_hero_prompt()
    else:
        prompt = squad_shot_prompt()

    saved = []
    for i in range(num_variants):
        timestamp = int(time.time())
        output_path = output_dir / f"{scene_type}_{timestamp}_{i+1}.png"
        result = generate_pixar_image_kie(prompt, output_path)
        if result:
            saved.append(result)

    return saved


def generate_all_characters(
    poses: list[str] = None,
    output_dir: Path = None,
) -> dict:
    """Generate images for all 5 characters.

    Args:
        poses: List of poses to generate ("intro", "action")
        output_dir: Where to save images

    Returns:
        Dict mapping character_type -> {pose: [paths]}
    """
    if poses is None:
        poses = ["intro"]

    results = {}
    for char_type in list_characters():
        results[char_type] = {}
        for pose in poses:
            print(f"Generating {char_type} - {pose}...")
            images = generate_character_image(char_type, pose, output_dir)
            results[char_type][pose] = images

    return results


# ─── Character Video Script Generation ──────────────────────────────────────────

def get_character_script(character_type: str) -> dict:
    """Get default script for a character.

    Returns dict with dialogue and voice info.
    """
    char = get_character_info(character_type)
    return {
        "character_type": character_type,
        "name": char["name"],
        "dialogue": char["dialogue_example"],
        "voice_id": get_voice_id(character_type),
        "voice_gender": char["voice_gender"],
        "voice_style": char["voice_style"],
        "action": char["action_description"],
        "duration": 6,  # seconds
    }


def get_full_video_script() -> list[dict]:
    """Get full video script with all characters + squad + product shots.

    Returns list of scene dicts ready for video generation.
    """
    scenes = []

    # Individual character scenes
    for char_type in ["heart", "liver", "kidney", "uterus", "fallopian"]:
        scene = get_character_script(char_type)
        scene["scene_number"] = len(scenes) + 1
        scene["scene_type"] = "character"
        scenes.append(scene)

    # Squad shot
    scenes.append({
        "scene_number": len(scenes) + 1,
        "scene_type": "squad",
        "character_type": "all",
        "name": "All Characters",
        "dialogue": "We're the organs your body's been starving for.",
        "voice_id": None,  # Mixed voices
        "duration": 4,
    })

    # Capsule + Product shot
    scenes.append({
        "scene_number": len(scenes) + 1,
        "scene_type": "product",
        "character_type": "all",
        "name": "Product Reveal",
        "dialogue": "And you can get all five in one capsule. Primal Queen. Real organs. Real results.",
        "voice_id": get_voice_id("heart"),  # Use heart voice for narration
        "duration": 8,
    })

    return scenes


# ─── Utility Functions ──────────────────────────────────────────────────────────

def list_saved_character_images(character_type: str = None) -> list[Path]:
    """List all saved character images.

    Args:
        character_type: Filter by character type, or None for all

    Returns:
        List of image paths
    """
    Config.ensure_dirs()
    char_dir = Config.ANIMATED_DIR / "characters"

    if not char_dir.exists():
        return []

    if character_type:
        pattern = f"{character_type}_*.png"
    else:
        pattern = "*.png"

    return sorted(char_dir.glob(pattern), key=lambda p: p.stat().st_mtime, reverse=True)


def get_latest_character_image(character_type: str, pose: str = "intro") -> Optional[Path]:
    """Get the most recent image for a character and pose.

    Returns path or None if no images exist.
    """
    Config.ensure_dirs()
    char_dir = Config.ANIMATED_DIR / "characters"

    if not char_dir.exists():
        return None

    pattern = f"{character_type}_{pose}_*.png"
    images = sorted(char_dir.glob(pattern), key=lambda p: p.stat().st_mtime, reverse=True)

    return images[0] if images else None


# ─── Job Management ─────────────────────────────────────────────────────────────

_pixar_jobs = {}


def create_pixar_job(job_type: str, **kwargs) -> str:
    """Create a new Pixar generation job.

    Args:
        job_type: "character", "squad", "video"
        **kwargs: Job parameters

    Returns:
        Job ID
    """
    import uuid
    job_id = f"pixar_{uuid.uuid4().hex[:8]}"
    _pixar_jobs[job_id] = {
        "id": job_id,
        "type": job_type,
        "status": "pending",
        "created_at": time.time(),
        "params": kwargs,
        "results": [],
        "errors": [],
    }
    return job_id


def update_pixar_job(job_id: str, **updates):
    """Update job status."""
    if job_id in _pixar_jobs:
        _pixar_jobs[job_id].update(updates)


def get_pixar_job(job_id: str) -> Optional[dict]:
    """Get job status."""
    return _pixar_jobs.get(job_id)


def list_pixar_jobs() -> list[dict]:
    """List all jobs."""
    return list(_pixar_jobs.values())


# ─── Video Generation via Veo 3 ─────────────────────────────────────────────────

def generate_pixar_video(
    character_type: str,
    dialogue: str = None,
    image_path: Path = None,
    output_path: Path = None,
) -> Optional[Path]:
    """Generate Pixar character video using Veo 3 via fal.ai.

    Args:
        character_type: "heart", "liver", "kidney", "uterus", "fallopian"
        dialogue: What the character says (uses default if not provided)
        image_path: Path to character image (uses latest if not provided)
        output_path: Where to save the video

    Returns:
        Path to generated video or None on failure.
    """
    from steps.video_gen import generate_clip_fal

    Config.ensure_dirs()

    # Get character info
    char_info = get_character_info(character_type)
    if dialogue is None:
        dialogue = char_info["dialogue_example"]

    # Get or find image
    if image_path is None:
        image_path = get_latest_character_image(character_type, "intro")
        if not image_path:
            print(f"No image found for {character_type}. Generate an image first.")
            return None

    # Set output path
    if output_path is None:
        output_dir = Config.ANIMATED_DIR / "pixar_videos"
        output_dir.mkdir(parents=True, exist_ok=True)
        timestamp = int(time.time())
        output_path = output_dir / f"{character_type}_{timestamp}.mp4"

    # Build video prompt
    prompt = f"""This cute Pixar-style {char_info['name']} character speaks directly to camera.
The character says: "{dialogue}"

{char_info['action_description']}
Setting: {char_info.get('setting', 'Inside the body with bioluminescent lighting')}.

Camera: COMPLETELY STATIC, no movement.
Audio: Only the character's voice, {char_info['voice_style']}. NO background music.
Animation: Subtle mouth movement for speech, natural gestures, eye blinks."""

    print(f"Generating {character_type} video...")
    print(f"Image: {image_path}")
    print(f"Dialogue: {dialogue[:50]}...")

    result = generate_clip_fal(
        prompt=prompt,
        reference_image_path=image_path,
        output_path=output_path,
    )

    return result


def generate_pixar_scene(scene: dict, output_dir: Path = None) -> Optional[Path]:
    """Generate a single Pixar scene (image + video).

    Args:
        scene: Scene dict with character_type, dialogue, etc.
        output_dir: Where to save outputs

    Returns:
        Path to generated video or None.
    """
    Config.ensure_dirs()

    if output_dir is None:
        output_dir = Config.ANIMATED_DIR

    char_type = scene.get("character_type")
    dialogue = scene.get("dialogue", "")
    scene_num = scene.get("scene_number", 1)

    print(f"\n=== Scene {scene_num}: {char_type} ===")

    # Step 1: Check for existing image or generate new one
    image_path = get_latest_character_image(char_type, "intro")
    if not image_path:
        print(f"Generating image for {char_type}...")
        images = generate_character_image(char_type, "intro", output_dir / "characters", num_variants=1)
        if images:
            image_path = images[0]
        else:
            print(f"Failed to generate image for {char_type}")
            return None

    # Step 2: Generate video
    video_path = output_dir / "pixar_videos" / f"scene_{scene_num}_{char_type}.mp4"
    video_path.parent.mkdir(parents=True, exist_ok=True)

    result = generate_pixar_video(
        character_type=char_type,
        dialogue=dialogue,
        image_path=image_path,
        output_path=video_path,
    )

    return result


def run_pixar_pipeline(
    scenes: list[dict],
    output_dir: Path = None,
    parallel: bool = False,
) -> dict:
    """Run full Pixar video pipeline for all scenes.

    Args:
        scenes: List of scene dicts from parsed script
        output_dir: Where to save all outputs
        parallel: If True, generate scenes in parallel (not implemented yet)

    Returns:
        Dict with results: {"videos": [paths], "errors": [...]}
    """
    Config.ensure_dirs()

    if output_dir is None:
        output_dir = Config.ANIMATED_DIR

    results = {
        "videos": [],
        "errors": [],
        "total_scenes": len(scenes),
        "completed": 0,
    }

    for scene in scenes:
        try:
            # Skip non-character scenes for now (squad, product)
            scene_type = scene.get("scene_type", "character")
            if scene_type not in ["character"]:
                print(f"Skipping {scene_type} scene (not yet supported)")
                continue

            video_path = generate_pixar_scene(scene, output_dir)
            if video_path:
                results["videos"].append(str(video_path))
                results["completed"] += 1
            else:
                results["errors"].append(f"Scene {scene.get('scene_number')}: Failed to generate")
        except Exception as e:
            results["errors"].append(f"Scene {scene.get('scene_number')}: {str(e)}")

    return results


if __name__ == "__main__":
    # Test character generation
    print("Available characters:", list_characters())

    # Generate heart character
    print("\nGenerating heart intro image...")
    images = generate_character_image("heart", "intro")
    print(f"Generated: {images}")
