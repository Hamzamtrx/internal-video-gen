"""Comparison Animation generation.

Generates animated product faceoff videos (e.g., PQ bottle vs Vegetables).
Uses kie.ai for images and Kling/Veo for video.
"""

import time
import json
from pathlib import Path
from typing import Optional
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from config import Config
from prompts.comparison_prompts import (
    parse_comparison_script,
    comparison_scene_prompt,
    comparison_video_prompt,
    extract_characters_from_script,
)
from steps.pixar_gen import generate_pixar_image_kie, upload_image_for_reference


# Job tracking
_comparison_jobs = {}

# Track character reference images per job (job_id -> {speaker: [urls]})
_character_references = {}


def parse_comparison_docx(docx_path: Path, use_ai: bool = True) -> dict:
    """Parse a movie animation script from .docx file.

    Args:
        docx_path: Path to .docx file
        use_ai: If True, use Claude AI for smart parsing (recommended)

    Returns structured script data.
    """
    if use_ai:
        from steps.smart_script_parser import parse_docx_with_ai
        return parse_docx_with_ai(docx_path)

    # Fallback to regex-based parsing
    from docx import Document

    doc = Document(docx_path)

    # Collect all text from paragraphs and tables
    all_text = []

    for para in doc.paragraphs:
        if para.text.strip():
            all_text.append(para.text)

    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                if cell.text.strip():
                    all_text.append(cell.text)

    content = "\n".join(all_text)
    return parse_comparison_script(content)


def generate_comparison_scene_image(
    scene: dict,
    characters: list,
    output_dir: Path = None,
    reference_images: list[str] = None,
    all_scenes: list = None,  # All scenes for continuity tracking
) -> Optional[Path]:
    """Generate image for a comparison scene.

    Args:
        scene: Scene dict with visual description
        characters: List of character dicts
        output_dir: Where to save the image
        reference_images: List of URLs to reference images for character consistency
        all_scenes: All scenes for continuity tracking

    Returns:
        Path to generated image or None
    """
    Config.ensure_dirs()

    if output_dir is None:
        output_dir = Config.ANIMATED_DIR / "comparison"
    output_dir.mkdir(parents=True, exist_ok=True)

    prompt = comparison_scene_prompt(scene, characters, all_scenes=all_scenes)
    scene_num = scene.get("scene_number", 1)
    scene_name = scene.get("name", "scene").replace(" ", "_").replace(":", "")

    timestamp = int(time.time())
    output_path = output_dir / f"scene_{scene_num}_{scene_name}_{timestamp}.png"

    print(f"Generating comparison scene {scene_num}: {scene.get('name', 'Unknown')}")
    if reference_images:
        print(f"  → Using reference image for consistency: {reference_images[0][:60]}...")
    else:
        print(f"  ⚠ NO reference image for this scene!")

    result = generate_pixar_image_kie(prompt, output_path, reference_images=reference_images)

    return result


def generate_comparison_scene_video(
    scene: dict,
    characters: list,
    image_path: Path,
    output_dir: Path = None,
    provider: str = "kling",  # "kling" or "veo"
    all_scenes: list = None,  # All scenes for continuity tracking
) -> Optional[Path]:
    """Generate video for a comparison scene.

    Args:
        scene: Scene dict
        characters: List of character dicts
        image_path: Path to scene image
        output_dir: Where to save video
        provider: "kling" (better speech) or "veo" (Veo 3)
        all_scenes: All scenes for continuity tracking

    Returns:
        Path to generated video or None
    """
    from steps.video_gen import generate_clip_fal, generate_clip_kling

    Config.ensure_dirs()

    if output_dir is None:
        output_dir = Config.ANIMATED_DIR / "comparison"
    output_dir.mkdir(parents=True, exist_ok=True)

    prompt = comparison_video_prompt(scene, characters, all_scenes=all_scenes)
    scene_num = scene.get("scene_number", 1)
    # Add +1 second padding for easier editing, Kling 3.0 supports 5-10s
    base_duration = scene.get("duration", 7)
    duration = max(5, min(base_duration + 1, 10))  # +1s padding, capped at 10s

    timestamp = int(time.time())
    output_path = output_dir / f"scene_{scene_num}_video_{timestamp}.mp4"

    print(f"Generating video for scene {scene_num} using {provider}")

    if provider == "kling":
        result = generate_clip_kling(
            prompt=prompt,
            reference_image_path=image_path,
            output_path=output_path,
            duration=duration,
        )
    else:
        result = generate_clip_fal(
            prompt=prompt,
            reference_image_path=image_path,
            output_path=output_path,
        )

    return result


def get_speaker_from_scene(scene: dict, characters: list) -> Optional[str]:
    """Determine which character/speaker is in this scene.

    Returns the speaker name or None if multiple/unclear.
    """
    speaker = scene.get("speaker", "").strip()
    if speaker:
        return speaker

    # Try to detect from visual description
    visual = scene.get("visual_description", "").lower()
    for char in characters:
        name = char.get("name", "").lower()
        if name and name in visual:
            return char.get("name")

    return None


def upload_reference_images(job_id: str, images_by_speaker: dict[str, list[Path]]) -> dict[str, list[str]]:
    """Upload reference images for each speaker.

    Args:
        job_id: Job ID for tracking
        images_by_speaker: Dict of speaker name -> list of image paths

    Returns:
        Dict of speaker name -> list of uploaded URLs
    """
    references = {}

    for speaker, image_paths in images_by_speaker.items():
        urls = []
        for img_path in image_paths[:4]:  # Max 4 per speaker
            url = upload_image_for_reference(img_path)
            if url:
                urls.append(url)
                print(f"Uploaded reference for {speaker}: {url}")
        if urls:
            references[speaker] = urls

    # Store in both global tracking and job data for persistence
    _character_references[job_id] = references

    # Also save to job data for persistence across restarts
    job = get_comparison_job(job_id)
    if job:
        existing_refs = job.get("character_references", {})
        existing_refs.update(references)
        update_comparison_job(job_id, character_references=existing_refs)

    return references


def get_references_for_scene(job_id: str, scene: dict, characters: list) -> list[str]:
    """Get reference image URLs for a scene based on its speaker.

    Returns list of reference URLs or empty list.
    """
    scene_name = scene.get("name", "Unknown")
    scene_num = scene.get("scene_number", "?")

    # Try global cache first
    refs = _character_references.get(job_id, {})

    # If not in cache, try loading from job data
    if not refs:
        job = get_comparison_job(job_id)
        if job:
            refs = job.get("character_references", {})
            if refs:
                _character_references[job_id] = refs  # Cache it
                print(f"[Scene {scene_num}] Loaded references from job: {list(refs.keys())}")

    if not refs:
        print(f"[Scene {scene_num}] ⚠ NO CHARACTER REFERENCES FOUND for job {job_id}")
        return []

    print(f"[Scene {scene_num}] Available refs: {list(refs.keys())}")

    speaker = get_speaker_from_scene(scene, characters)

    # If we have a specific speaker, use their reference
    if speaker:
        # Try exact match first
        if speaker in refs:
            return refs[speaker]

        # Try case-insensitive match
        speaker_lower = speaker.lower()
        for name, urls in refs.items():
            if name.lower() == speaker_lower:
                return urls

    # No speaker detected - check if this is a multi-character scene
    # For multi-character scenes, use the first available reference
    visual = scene.get("visual_description", "").lower()
    scene_name = scene.get("name", "").lower()

    # Detect which characters appear in the scene
    superhero_keywords = ['superhero', 'hero ', 'hero,', 'hero.', 'lands', 'cape', 'powers', 'super']
    woman_keywords = ['woman', 'latina', 'she ', 'her ', 'girl', 'female', 'concerned', 'skeptical']

    has_superhero = any(kw in visual or kw in scene_name for kw in superhero_keywords)
    has_woman = any(kw in visual or kw in scene_name for kw in woman_keywords)

    # If both characters appear, prioritize the superhero reference (more distinctive)
    # This ensures we at least get SOME reference for the scene
    if has_superhero:
        for name, urls in refs.items():
            if 'super' in name.lower() or 'hero' in name.lower():
                print(f"Multi-character scene '{scene.get('name')}' - using Superhero reference")
                return urls

    if has_woman:
        for name, urls in refs.items():
            if 'woman' in name.lower() or 'latina' in name.lower():
                print(f"Multi-character scene '{scene.get('name')}' - using Woman reference")
                return urls

    # Fallback: return the first available reference if we have any
    if refs:
        first_speaker = list(refs.keys())[0]
        print(f"Scene '{scene.get('name')}' - no speaker detected, using fallback reference: {first_speaker}")
        return refs[first_speaker]

    return []


def generate_all_comparison_images(
    script_data: dict,
    output_dir: Path = None,
    max_concurrent: int = 3,
    job_id: str = None,
    use_references: bool = True,
    force_regenerate: bool = False,
    sequential_mode: bool = False,
) -> list[Path]:
    """Generate images for all scenes in a comparison script.

    Args:
        script_data: Parsed script data
        output_dir: Where to save images
        max_concurrent: Max concurrent generations (default 3)
        job_id: Optional job ID for reference image tracking
        use_references: Whether to use reference images for consistency
        force_regenerate: If True, regenerate all images even if they already exist
        sequential_mode: If True, each scene uses previous scene's output as reference
                        (Scene 1 → Scene 2 → Scene 3) for better consistency

    Returns:
        List of generated image paths
    """
    from concurrent.futures import ThreadPoolExecutor, as_completed

    Config.ensure_dirs()

    if output_dir is None:
        output_dir = Config.ANIMATED_DIR / "comparison"
    output_dir.mkdir(parents=True, exist_ok=True)

    characters = script_data.get("characters", [])
    scenes = script_data.get("scenes", [])
    images = []

    # ===== SEQUENTIAL MODE (CUMULATIVE) =====
    # Each scene uses ALL previous scenes as reference (up to 8 images)
    # This prevents drift by always having the original + full chain
    if sequential_mode:
        print("=== SEQUENTIAL MODE (CUMULATIVE): Each scene uses ALL previous scenes as reference ===")

        # Sort scenes by scene_number to ensure correct order
        sorted_scenes = sorted(scenes, key=lambda s: s.get("scene_number", 0))

        # Get original character references as starting point
        original_refs = []
        if job_id:
            job = get_comparison_job(job_id)
            if job:
                char_refs = job.get("character_references", {})
                # Collect all original character reference URLs
                for speaker, urls in char_refs.items():
                    original_refs.extend(urls)

        # Track all generated scene URLs for cumulative referencing
        generated_scene_urls = []

        for i, scene in enumerate(sorted_scenes):
            scene_num = scene.get("scene_number", i + 1)

            # Build cumulative reference list: original refs + all previous scenes
            # Limit to 8 total (API max)
            if i == 0:
                # First scene: just use original character references
                refs = original_refs[:8]
                print(f"\n[Scene {scene_num}] FIRST SCENE - using {len(refs)} original reference(s)")
            else:
                # Subsequent scenes: original refs + all previous generated scenes
                # Prioritize: originals first, then most recent scenes
                refs = []

                # Add original references (keep character consistency anchor)
                refs.extend(original_refs[:2])  # Max 2 original refs

                # Add previous scene outputs (most recent first, up to remaining slots)
                remaining_slots = 8 - len(refs)
                recent_scenes = generated_scene_urls[-remaining_slots:] if remaining_slots > 0 else []
                refs.extend(recent_scenes)

                print(f"\n[Scene {scene_num}] CUMULATIVE - {len(original_refs[:2])} original + {len(recent_scenes)} previous scenes = {len(refs)} refs")

            # Generate this scene
            image_path = generate_comparison_scene_image(
                scene, characters, output_dir, reference_images=refs, all_scenes=scenes
            )

            if image_path:
                scene["image_path"] = str(image_path)
                images.append(image_path)
                print(f"[Scene {scene_num}] ✓ Generated: {image_path.name}")

                # Upload this image and add to cumulative chain
                url = upload_image_for_reference(image_path)
                if url:
                    generated_scene_urls.append(url)
                    print(f"[Scene {scene_num}] → Added to chain ({len(generated_scene_urls)} total)")
                else:
                    print(f"[Scene {scene_num}] ⚠ Failed to upload for chain")
            else:
                print(f"[Scene {scene_num}] ✗ Failed to generate")

        return images

    # ===== ORIGINAL PARALLEL MODE =====
    # Check if character references already exist (user may have generated them manually)
    existing_refs = {}
    if use_references and job_id:
        job = get_comparison_job(job_id)
        if job:
            existing_refs = job.get("character_references", {})

    # Phase 1: Only generate reference images if they DON'T already exist
    if use_references and job_id and not existing_refs:
        print("=== Phase 1: Generating reference images for each character ===")
        reference_images_by_speaker = {}
        speakers_seen = set()

        # Find first scene for each unique speaker
        for scene in scenes:
            speaker = get_speaker_from_scene(scene, characters)
            if speaker and speaker not in speakers_seen:
                speakers_seen.add(speaker)
                print(f"Generating reference image for: {speaker}")
                image_path = generate_comparison_scene_image(scene, characters, output_dir, all_scenes=scenes)
                if image_path:
                    scene["image_path"] = str(image_path)
                    images.append(image_path)
                    reference_images_by_speaker[speaker] = [image_path]
                    print(f"Reference image for {speaker}: {image_path}")

        # Upload all reference images
        if reference_images_by_speaker:
            print(f"\nUploading {len(reference_images_by_speaker)} character references...")
            upload_reference_images(job_id, reference_images_by_speaker)
            print("Reference images uploaded.\n")
    elif existing_refs:
        print(f"=== Using existing character references: {list(existing_refs.keys())} ===")

        # Phase 2: Generate scenes with references
        if force_regenerate:
            print("=== FORCE REGENERATE: Generating ALL scenes with character references ===")
            remaining_scenes = scenes  # Generate all scenes
        else:
            print("=== Phase 2: Generating remaining scenes with character references ===")
            remaining_scenes = [s for s in scenes if not s.get("image_path")]

        def generate_scene_with_refs(scene):
            """Generate a scene image using character references."""
            try:
                refs = get_references_for_scene(job_id, scene, characters)
                image_path = generate_comparison_scene_image(
                    scene, characters, output_dir, reference_images=refs, all_scenes=scenes
                )
                if image_path:
                    scene["image_path"] = str(image_path)
                    return (scene.get("scene_number"), image_path)
            except Exception as e:
                print(f"Error generating scene {scene.get('scene_number')}: {e}")
            return (scene.get("scene_number"), None)

        if remaining_scenes:
            print(f"Generating {len(remaining_scenes)} remaining scenes...")
            with ThreadPoolExecutor(max_workers=max_concurrent) as executor:
                futures = {executor.submit(generate_scene_with_refs, scene): scene for scene in remaining_scenes}
                for future in as_completed(futures):
                    scene_num, image_path = future.result()
                    if image_path:
                        images.append(image_path)
                        print(f"Scene {scene_num} complete: {image_path}")

    else:
        # Original behavior without references
        def generate_scene(scene):
            """Generate a single scene image."""
            try:
                image_path = generate_comparison_scene_image(scene, characters, output_dir, all_scenes=scenes)
                if image_path:
                    scene["image_path"] = str(image_path)
                    return (scene.get("scene_number"), image_path)
            except Exception as e:
                print(f"Error generating scene {scene.get('scene_number')}: {e}")
            return (scene.get("scene_number"), None)

        print(f"Generating {len(scenes)} images in parallel (max {max_concurrent} concurrent)...")
        with ThreadPoolExecutor(max_workers=max_concurrent) as executor:
            futures = {executor.submit(generate_scene, scene): scene for scene in scenes}
            for future in as_completed(futures):
                scene_num, image_path = future.result()
                if image_path:
                    images.append(image_path)
                    print(f"Scene {scene_num} complete: {image_path}")

    # Sort by scene number
    images.sort(key=lambda p: int(p.stem.split("_")[1]) if "_" in p.stem else 0)
    return images


def generate_all_comparison_videos(
    script_data: dict,
    output_dir: Path = None,
    max_concurrent: int = 2,
) -> list[Path]:
    """Generate videos for all scenes (requires images first).

    Args:
        script_data: Parsed script data with image_path in each scene
        output_dir: Where to save videos
        max_concurrent: Max concurrent generations (default 2 for video)

    Returns:
        List of generated video paths
    """
    from concurrent.futures import ThreadPoolExecutor, as_completed

    Config.ensure_dirs()

    if output_dir is None:
        output_dir = Config.ANIMATED_DIR / "comparison"
    output_dir.mkdir(parents=True, exist_ok=True)

    characters = script_data.get("characters", [])
    scenes = script_data.get("scenes", [])
    videos = []

    # Filter scenes that have images
    scenes_with_images = [
        s for s in scenes
        if s.get("image_path") and Path(s["image_path"]).exists()
    ]

    def generate_video(scene):
        """Generate video for a single scene."""
        try:
            video_path = generate_comparison_scene_video(
                scene, characters, Path(scene["image_path"]), output_dir,
                all_scenes=scenes  # Pass all scenes for continuity tracking
            )
            if video_path:
                scene["video_path"] = str(video_path)
                return (scene.get("scene_number"), video_path)
        except Exception as e:
            print(f"Error generating video for scene {scene.get('scene_number')}: {e}")
        return (scene.get("scene_number"), None)

    if not scenes_with_images:
        print("No scenes with images found. Generate images first.")
        return []

    print(f"Generating {len(scenes_with_images)} videos in parallel (max {max_concurrent} concurrent)...")
    with ThreadPoolExecutor(max_workers=max_concurrent) as executor:
        futures = {executor.submit(generate_video, scene): scene for scene in scenes_with_images}
        for future in as_completed(futures):
            scene_num, video_path = future.result()
            if video_path:
                videos.append(video_path)
                print(f"Scene {scene_num} video complete: {video_path}")

    # Sort by scene number
    videos.sort(key=lambda p: int(p.stem.split("_")[1]) if "_" in p.stem else 0)
    return videos


# ─── Job Management with File Persistence ────────────────────────────────────

def _get_jobs_file() -> Path:
    """Get path to jobs persistence file."""
    Config.ensure_dirs()
    return Config.ANIMATED_DIR / "comparison_jobs.json"


def _load_jobs():
    """Load jobs from disk."""
    global _comparison_jobs
    jobs_file = _get_jobs_file()
    if jobs_file.exists():
        try:
            with open(jobs_file, "r") as f:
                _comparison_jobs = json.load(f)
            print(f"Loaded {len(_comparison_jobs)} jobs from disk")
        except Exception as e:
            print(f"Error loading jobs: {e}")
            _comparison_jobs = {}


def _save_jobs():
    """Save jobs to disk."""
    jobs_file = _get_jobs_file()
    try:
        with open(jobs_file, "w") as f:
            json.dump(_comparison_jobs, f, indent=2)
    except Exception as e:
        print(f"Error saving jobs: {e}")


# Load jobs on module import
_load_jobs()


def create_comparison_job(script_data: dict) -> str:
    """Create a new comparison generation job.

    Returns job_id.
    """
    import uuid
    job_id = f"comparison_{uuid.uuid4().hex[:8]}"

    _comparison_jobs[job_id] = {
        "id": job_id,
        "status": "pending",
        "created_at": time.time(),
        "script_data": script_data,
        "images": [],
        "videos": [],
        "errors": [],
        "current_scene": 0,
        "total_scenes": len(script_data.get("scenes", [])),
        "character_references": {},  # {speaker: [urls]} for consistency
    }

    _save_jobs()
    return job_id


def get_comparison_job(job_id: str) -> Optional[dict]:
    """Get job status."""
    # Try memory first, then reload from disk
    if job_id not in _comparison_jobs:
        _load_jobs()
    return _comparison_jobs.get(job_id)


def update_comparison_job(job_id: str, **updates):
    """Update job status."""
    if job_id not in _comparison_jobs:
        _load_jobs()
    if job_id in _comparison_jobs:
        _comparison_jobs[job_id].update(updates)
        _save_jobs()


def run_comparison_pipeline(
    job_id: str,
    generate_videos: bool = True,
    use_references: bool = True,
    sequential_mode: bool = False,
) -> dict:
    """Run full comparison pipeline for a job.

    Args:
        job_id: Job ID
        generate_videos: Whether to generate videos (or just images)
        use_references: Whether to use reference images for character consistency
        sequential_mode: If True, each scene uses previous scene's output as reference

    Returns:
        Job status dict
    """
    job = get_comparison_job(job_id)
    if not job:
        return {"error": "Job not found"}

    script_data = job["script_data"]
    output_dir = Config.ANIMATED_DIR / job_id
    output_dir.mkdir(parents=True, exist_ok=True)

    try:
        # Phase 1: Generate images (with character reference consistency)
        update_comparison_job(job_id, status="generating_images")
        images = generate_all_comparison_images(
            script_data, output_dir, job_id=job_id, use_references=use_references,
            sequential_mode=sequential_mode
        )
        update_comparison_job(job_id, images=[str(p) for p in images])

        if generate_videos:
            # Phase 2: Generate videos
            update_comparison_job(job_id, status="generating_videos")
            videos = generate_all_comparison_videos(script_data, output_dir)
            update_comparison_job(job_id, videos=[str(p) for p in videos])

        update_comparison_job(job_id, status="completed")

    except Exception as e:
        update_comparison_job(job_id, status="failed", errors=[str(e)])
        import traceback
        traceback.print_exc()

    return get_comparison_job(job_id)


def list_comparison_images(job_id: str = None) -> list[dict]:
    """List generated comparison images.

    Args:
        job_id: Optional job ID to filter by

    Returns:
        List of image info dicts
    """
    Config.ensure_dirs()
    comparison_dir = Config.ANIMATED_DIR / "comparison"

    if job_id:
        comparison_dir = Config.ANIMATED_DIR / job_id

    if not comparison_dir.exists():
        return []

    images = []
    for img_path in sorted(comparison_dir.glob("*.png"), key=lambda p: p.stat().st_mtime, reverse=True):
        images.append({
            "name": img_path.name,
            "path": str(img_path),
            "url": f"/output/animated/{img_path.parent.name}/{img_path.name}" if job_id else f"/output/animated/comparison/{img_path.name}",
            "created_at": img_path.stat().st_mtime,
        })

    return images


def list_comparison_videos(job_id: str = None) -> list[dict]:
    """List generated comparison videos.

    Args:
        job_id: Optional job ID to filter by

    Returns:
        List of video info dicts
    """
    Config.ensure_dirs()
    comparison_dir = Config.ANIMATED_DIR / "comparison"

    if job_id:
        comparison_dir = Config.ANIMATED_DIR / job_id

    if not comparison_dir.exists():
        return []

    videos = []
    for vid_path in sorted(comparison_dir.glob("*.mp4"), key=lambda p: p.stat().st_mtime, reverse=True):
        videos.append({
            "name": vid_path.name,
            "path": str(vid_path),
            "url": f"/output/animated/{vid_path.parent.name}/{vid_path.name}" if job_id else f"/output/animated/comparison/{vid_path.name}",
            "created_at": vid_path.stat().st_mtime,
        })

    return videos


if __name__ == "__main__":
    # Test parsing
    test_path = Path("/Users/hss/Downloads/Primal Queen UGC (2).docx")
    if test_path.exists():
        print("Parsing comparison script...")
        script_data = parse_comparison_docx(test_path)
        print(f"Title: {script_data.get('title')}")
        print(f"Characters: {len(script_data.get('characters', []))}")
        print(f"Scenes: {len(script_data.get('scenes', []))}")
        for scene in script_data.get("scenes", []):
            print(f"  - Scene {scene['scene_number']}: {scene['name']} ({scene['timestamp']})")
            print(f"    Text overlays: {scene.get('text_overlays', [])[:2]}")
