"""Step 5: Generate B-roll clips.

Generates B-roll video clips for use as backgrounds in animated avatar compositing.
Supports Kling 3.0 via fal.ai and Veo via various providers.
"""

import asyncio
import time
from pathlib import Path
from typing import Optional
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import Config
from prompts.video_scene import broll_scene, product_shot


def generate_broll_prompts(script: dict, brand_config: dict = None) -> list[dict]:
    """Generate B-roll prompts from script suggestions."""
    prompts = []

    for i, suggestion in enumerate(script.get("broll_suggestions", [])):
        prompt = broll_scene(suggestion, mood="warm")
        prompts.append({
            "index": i + 1,
            "type": "broll",
            "description": suggestion,
            "prompt": prompt,
        })

    if brand_config:
        prompt = product_shot(
            product_name=brand_config.get("product_name", ""),
            product_type=brand_config.get("product_type", "supplement bottle"),
            surface=brand_config.get("surface", "marble"),
        )
        prompts.append({
            "index": len(prompts) + 1,
            "type": "product_hero",
            "description": f"Product hero shot - {brand_config.get('product_name', '')}",
            "prompt": prompt,
        })

    return prompts


def generate_broll_video(
    description: str,
    output_path: Path,
    duration: int = 6,
    provider: str = "kling",
    mood: str = "warm",
) -> Optional[Path]:
    """Generate a single B-roll video clip.

    Uses the broll_scene prompt template and routes to the appropriate
    video generation provider (Kling or Veo).

    Args:
        description: Scene description for the B-roll
        output_path: Where to save the generated video
        duration: Video duration in seconds (3-10 for Kling)
        provider: Video generation provider ("kling" or "veo")
        mood: Mood for the scene (warm, clinical, lifestyle, dramatic)

    Returns:
        Path to generated video if successful, None otherwise
    """
    from steps.video_gen import generate_clip_kling, generate_clip_fal, generate_clip_grok

    Config.ensure_dirs()

    # Skip if already exists
    if output_path.exists() and output_path.stat().st_size > 100000:
        print(f"SKIP: B-roll already exists: {output_path}")
        return output_path

    # Build the B-roll prompt
    prompt = broll_scene(description, mood=mood, duration=duration)
    print(f"Generating B-roll ({provider}): {description[:50]}...")

    if provider == "grok":
        return generate_clip_grok(
            prompt=prompt,
            output_path=output_path,
            aspect_ratio=Config.ASPECT_RATIO,
            duration=min(duration, 15),  # Grok supports up to 15s
            resolution="480p",  # Cheaper for B-roll
        )
    elif provider == "kling":
        return generate_clip_kling(
            prompt=prompt,
            output_path=output_path,
            aspect_ratio=Config.ASPECT_RATIO,
            duration=min(duration, 10),
        )
    elif provider == "veo":
        return generate_clip_fal(
            prompt=prompt,
            output_path=output_path,
            aspect_ratio=Config.ASPECT_RATIO,
        )
    else:
        print(f"Unknown provider: {provider}, falling back to Grok")
        return generate_clip_grok(
            prompt=prompt,
            output_path=output_path,
            aspect_ratio=Config.ASPECT_RATIO,
            duration=min(duration, 15),
            resolution="480p",
        )


def generate_broll_for_scene(
    scene: dict,
    output_dir: Path,
    provider: str = "kling",
) -> Optional[Path]:
    """Generate B-roll for a single scene based on its visual direction.

    Uses the scene's visual_direction field or falls back to a generic
    description based on the dialogue content.

    Args:
        scene: Scene dict with visual_direction, dialogue, clip_id
        output_dir: Directory for output files
        provider: Video generation provider

    Returns:
        Path to generated B-roll video
    """
    clip_id = scene.get("clip_id", f"scene_{scene.get('scene_number', 0):02d}")
    output_path = output_dir / f"broll_{clip_id}.mp4"

    # Get description from scene
    description = scene.get("visual_direction", "")
    if not description:
        # Generate a generic description based on scene content
        dialogue = scene.get("dialogue", "")
        emotion = scene.get("emotion", "calm")
        description = f"Abstract visual representing {emotion} mood, subtle movement"

    return generate_broll_video(
        description=description,
        output_path=output_path,
        duration=scene.get("duration_seconds", 6),
        provider=provider,
    )


async def generate_broll_async(
    description: str,
    output_path: Path,
    duration: int = 6,
    provider: str = "kling",
) -> dict:
    """Async wrapper for B-roll generation.

    Returns dict with status and output path for pipeline tracking.
    """
    from steps.video_gen import generate_clip_kling

    Config.ensure_dirs()

    clip_id = output_path.stem

    # Skip if exists
    if output_path.exists() and output_path.stat().st_size > 100000:
        return {
            "clip_id": clip_id,
            "status": "exists",
            "output_path": str(output_path),
        }

    # Generate (this is synchronous but wrapped for pipeline)
    prompt = broll_scene(description, mood="warm", duration=duration)

    result = generate_clip_kling(
        prompt=prompt,
        output_path=output_path,
        aspect_ratio=Config.ASPECT_RATIO,
        duration=min(duration, 10),
    )

    if result:
        return {
            "clip_id": clip_id,
            "status": "completed",
            "output_path": str(result),
        }
    else:
        return {
            "clip_id": clip_id,
            "status": "failed",
            "error": "B-roll generation failed",
        }


def generate_broll_for_scenes(
    scenes: list[dict],
    output_dir: Path,
    provider: str = "kling",
    max_concurrent: int = 3,
) -> list[dict]:
    """Generate B-roll videos for all scenes.

    Generates B-roll clips sequentially (Kling API doesn't support high concurrency).

    Args:
        scenes: List of scene dicts with visual_direction
        output_dir: Directory for output B-roll videos
        provider: Video generation provider
        max_concurrent: Max parallel generations (limited for API rate limits)

    Returns:
        List of result dicts with status and paths
    """
    from steps.video_gen import generate_clip_kling

    Config.ensure_dirs()
    output_dir.mkdir(parents=True, exist_ok=True)

    results = []

    for scene in scenes:
        clip_id = scene.get("clip_id", f"scene_{scene.get('scene_number', 0):02d}")
        output_path = output_dir / f"broll_{clip_id}.mp4"

        # Skip if exists
        if output_path.exists() and output_path.stat().st_size > 100000:
            results.append({
                "clip_id": clip_id,
                "status": "exists",
                "output_path": str(output_path),
            })
            continue

        # Get description
        description = scene.get("visual_direction", "")
        if not description:
            emotion = scene.get("emotion", "calm")
            description = f"Abstract cinematic visual, {emotion} atmosphere, gentle movement"

        duration = scene.get("duration_seconds", 6)
        prompt = broll_scene(description, mood="warm", duration=duration)

        print(f"Generating B-roll for {clip_id}: {description[:40]}...")

        result = generate_clip_kling(
            prompt=prompt,
            output_path=output_path,
            aspect_ratio=Config.ASPECT_RATIO,
            duration=min(duration, 10),
        )

        if result:
            results.append({
                "clip_id": clip_id,
                "status": "completed",
                "output_path": str(result),
            })
        else:
            results.append({
                "clip_id": clip_id,
                "status": "failed",
                "error": "Generation failed",
            })

    completed = len([r for r in results if r["status"] in ["completed", "exists"]])
    print(f"B-roll generation complete: {completed}/{len(scenes)} clips")

    return results


async def generate_broll_parallel(
    scenes: list[dict],
    output_dir: Path,
    provider: str = "kling",
    max_concurrent: int = 5,
) -> list[dict]:
    """Generate B-roll videos in parallel using async queue pattern.

    Similar to Kling clip generation but for B-roll backgrounds.

    Args:
        scenes: List of scene dicts
        output_dir: Output directory
        provider: Video provider
        max_concurrent: Max parallel jobs

    Returns:
        List of result dicts
    """
    from steps.video_gen import submit_kling_jobs, poll_kling_jobs, upload_image_to_fal
    import aiohttp

    Config.ensure_dirs()
    output_dir.mkdir(parents=True, exist_ok=True)

    # Build jobs for Kling
    jobs = []

    for scene in scenes:
        clip_id = scene.get("clip_id", f"scene_{scene.get('scene_number', 0):02d}")
        output_path = output_dir / f"broll_{clip_id}.mp4"

        # Skip existing
        if output_path.exists() and output_path.stat().st_size > 100000:
            jobs.append({
                "clip_id": f"broll_{clip_id}",
                "status": "exists",
                "output_path": str(output_path),
            })
            continue

        description = scene.get("visual_direction", "")
        if not description:
            emotion = scene.get("emotion", "calm")
            description = f"Cinematic B-roll, {emotion} mood"

        duration = scene.get("duration_seconds", 6)
        prompt = broll_scene(description, mood="warm", duration=duration)

        jobs.append({
            "clip_id": f"broll_{clip_id}",
            "prompt": prompt,
            "duration": min(duration, 10),
            "output_path": str(output_path),
            "status": "pending",
        })

    # Submit and poll using existing Kling infrastructure
    # (This uses text-to-video, no image reference needed for B-roll)
    pending_jobs = [j for j in jobs if j.get("status") == "pending"]

    if not pending_jobs:
        return jobs

    # For now, run sequentially since B-roll doesn't need image upload
    # and Kling has rate limits
    for job in pending_jobs:
        from steps.video_gen import generate_clip_kling

        result = generate_clip_kling(
            prompt=job["prompt"],
            output_path=Path(job["output_path"]),
            aspect_ratio=Config.ASPECT_RATIO,
            duration=job["duration"],
        )

        if result:
            job["status"] = "completed"
        else:
            job["status"] = "failed"
            job["error"] = "Kling generation failed"

    return jobs


def run_broll_generation(
    scenes: list[dict],
    output_dir: Path,
    provider: str = "kling",
) -> list[dict]:
    """Synchronous wrapper for B-roll generation."""
    return generate_broll_for_scenes(scenes, output_dir, provider)
