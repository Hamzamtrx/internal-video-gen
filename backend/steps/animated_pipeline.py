"""Animated avatar pipeline orchestration.

Full pipeline for generating animated avatar ads:
1. Generate avatar image via Nano Banana Pro
2. Upload avatar to HeyGen → talking_photo_id
3. Parse script into scenes/clips
4. For each clip in parallel:
   a. Generate HeyGen avatar video (green screen)
   b. Generate B-roll background (Kling)
5. Composite each avatar + B-roll pair
6. Stitch composited clips into final video
"""

import asyncio
import hashlib
import json
import time
from pathlib import Path
from typing import Optional
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import Config

# Pipeline job tracking
_animated_pipelines = {}  # {pipeline_id: pipeline_state}
_pipeline_lock_file = Path(__file__).parent.parent / "output" / ".animated_pipelines.json"


def _load_pipelines():
    """Load pipeline states from disk."""
    global _animated_pipelines
    if _pipeline_lock_file.exists():
        try:
            with open(_pipeline_lock_file, "r") as f:
                _animated_pipelines = json.load(f)
        except:
            _animated_pipelines = {}
    return _animated_pipelines


def _save_pipelines():
    """Save pipeline states to disk."""
    try:
        _pipeline_lock_file.parent.mkdir(parents=True, exist_ok=True)
        with open(_pipeline_lock_file, "w") as f:
            json.dump(_animated_pipelines, f, indent=2, default=str)
    except Exception as e:
        print(f"Warning: Could not save pipeline state: {e}")


def create_animated_pipeline_job(
    script_id: str,
    avatar_spec: dict = None,
    avatar_path: Path = None,
    voice_id: str = "en-US-Neural2-F",
    broll_provider: str = "kling",
) -> str:
    """Create a tracked animated pipeline job.

    Args:
        script_id: ID of the script to use
        avatar_spec: Creator spec for avatar generation (if generating new)
        avatar_path: Path to existing avatar image (if using existing)
        voice_id: HeyGen voice ID
        broll_provider: Provider for B-roll generation

    Returns:
        pipeline_id for tracking
    """
    pipeline_id = hashlib.md5(
        f"{script_id}_{time.time()}".encode()
    ).hexdigest()[:12]

    _animated_pipelines[pipeline_id] = {
        "pipeline_id": pipeline_id,
        "script_id": script_id,
        "avatar_spec": avatar_spec,
        "avatar_path": str(avatar_path) if avatar_path else None,
        "voice_id": voice_id,
        "broll_provider": broll_provider,
        "status": "pending",
        "stage": "initializing",
        "stages_completed": [],
        "total_clips": 0,
        "heygen_clips_completed": 0,
        "broll_clips_completed": 0,
        "composited_clips_completed": 0,
        "talking_photo_id": None,
        "heygen_jobs": [],
        "broll_jobs": [],
        "composite_jobs": [],
        "errors": [],
        "final_video": None,
        "created_at": time.time(),
        "updated_at": time.time(),
    }

    _save_pipelines()
    return pipeline_id


def update_animated_pipeline(pipeline_id: str, **updates):
    """Update pipeline job status."""
    _load_pipelines()
    if pipeline_id in _animated_pipelines:
        _animated_pipelines[pipeline_id].update(updates)
        _animated_pipelines[pipeline_id]["updated_at"] = time.time()
        _save_pipelines()


def get_animated_pipeline_status(pipeline_id: str) -> Optional[dict]:
    """Get current pipeline status."""
    _load_pipelines()
    return _animated_pipelines.get(pipeline_id)


def list_animated_pipelines() -> list[dict]:
    """List all animated pipelines."""
    _load_pipelines()
    return list(_animated_pipelines.values())


async def run_animated_pipeline(
    pipeline_id: str,
    script: dict,
    avatar_spec: dict = None,
    avatar_path: Path = None,
    voice_id: str = "en-US-Neural2-F",
    broll_provider: str = "kling",
    max_concurrent: int = 5,
) -> dict:
    """Execute the full animated avatar pipeline.

    Pipeline stages:
    1. avatar_generation - Generate avatar via Nano Banana (if spec provided)
    2. heygen_upload - Upload avatar to HeyGen
    3. scene_expansion - Parse script into clips
    4. heygen_generation - Generate avatar videos (green screen)
    5. broll_generation - Generate B-roll backgrounds
    6. compositing - Composite avatar over B-roll
    7. stitching - Combine clips into final video

    Args:
        pipeline_id: Pipeline ID for tracking
        script: Parsed script dict with scenes
        avatar_spec: Creator spec for generating new avatar
        avatar_path: Path to existing avatar
        voice_id: HeyGen voice ID
        broll_provider: B-roll provider (kling/veo)
        max_concurrent: Max parallel jobs

    Returns:
        Final pipeline state dict
    """
    from steps.video_gen import expand_scenes_with_splits
    from steps.heygen_gen import (
        upload_talking_photo,
        generate_clips_heygen_parallel,
        run_heygen_parallel,
    )
    from steps.broll_gen import generate_broll_for_scenes
    from steps.compositor import batch_composite_parallel
    from steps.avatar_gen import generate_avatar_from_spec

    Config.ensure_dirs()
    Config.ANIMATED_DIR.mkdir(parents=True, exist_ok=True)

    try:
        # ─── Stage 1: Avatar Generation ────────────────────────────────────────
        if avatar_spec and not avatar_path:
            update_animated_pipeline(
                pipeline_id,
                status="running",
                stage="avatar_generation"
            )

            print(f"[Pipeline {pipeline_id}] Generating avatar...")

            avatar_paths = generate_avatar_from_spec(
                creator_spec=avatar_spec,
                num_variants=1,
                prefer_kie=True,
            )

            if not avatar_paths:
                update_animated_pipeline(
                    pipeline_id,
                    status="failed",
                    stage="avatar_generation",
                    errors=[{"stage": "avatar_generation", "error": "Avatar generation failed"}]
                )
                return get_animated_pipeline_status(pipeline_id)

            avatar_path = avatar_paths[0]
            update_animated_pipeline(
                pipeline_id,
                avatar_path=str(avatar_path),
                stages_completed=["avatar_generation"]
            )

        elif not avatar_path:
            update_animated_pipeline(
                pipeline_id,
                status="failed",
                errors=[{"error": "No avatar_spec or avatar_path provided"}]
            )
            return get_animated_pipeline_status(pipeline_id)

        avatar_path = Path(avatar_path)

        # ─── Stage 2: HeyGen Upload ────────────────────────────────────────────
        update_animated_pipeline(
            pipeline_id,
            status="running",
            stage="heygen_upload"
        )

        print(f"[Pipeline {pipeline_id}] Uploading avatar to HeyGen...")

        talking_photo_id = upload_talking_photo(avatar_path)

        if not talking_photo_id:
            update_animated_pipeline(
                pipeline_id,
                status="failed",
                stage="heygen_upload",
                errors=[{"stage": "heygen_upload", "error": "Failed to upload to HeyGen"}]
            )
            return get_animated_pipeline_status(pipeline_id)

        update_animated_pipeline(
            pipeline_id,
            talking_photo_id=talking_photo_id,
            stages_completed=["avatar_generation", "heygen_upload"]
        )

        # ─── Stage 3: Scene Expansion ──────────────────────────────────────────
        update_animated_pipeline(
            pipeline_id,
            stage="scene_expansion"
        )

        scenes = script.get("scenes", [])
        expanded_clips = expand_scenes_with_splits(scenes)

        update_animated_pipeline(
            pipeline_id,
            total_clips=len(expanded_clips),
            stages_completed=["avatar_generation", "heygen_upload", "scene_expansion"]
        )

        print(f"[Pipeline {pipeline_id}] {len(scenes)} scenes → {len(expanded_clips)} clips")

        # ─── Stage 4 & 5: Parallel HeyGen + B-roll Generation ──────────────────
        # Run HeyGen and B-roll generation in parallel

        update_animated_pipeline(
            pipeline_id,
            stage="parallel_generation"
        )

        print(f"[Pipeline {pipeline_id}] Starting parallel HeyGen + B-roll generation...")

        # Start both generation processes
        heygen_task = asyncio.create_task(
            generate_clips_heygen_parallel(
                clips=expanded_clips,
                talking_photo_id=talking_photo_id,
                voice_id=voice_id,
                max_concurrent=max_concurrent,
            )
        )

        # B-roll runs synchronously for now due to rate limits
        broll_results = generate_broll_for_scenes(
            scenes=expanded_clips,
            output_dir=Config.ANIMATED_DIR / "broll",
            provider=broll_provider,
        )

        # Wait for HeyGen to complete
        heygen_results = await heygen_task

        heygen_completed = len([r for r in heygen_results if r.get("status") in ["completed", "exists"]])
        broll_completed = len([r for r in broll_results if r.get("status") in ["completed", "exists"]])

        update_animated_pipeline(
            pipeline_id,
            heygen_jobs=heygen_results,
            broll_jobs=broll_results,
            heygen_clips_completed=heygen_completed,
            broll_clips_completed=broll_completed,
            stages_completed=[
                "avatar_generation", "heygen_upload", "scene_expansion",
                "heygen_generation", "broll_generation"
            ]
        )

        print(f"[Pipeline {pipeline_id}] HeyGen: {heygen_completed}/{len(expanded_clips)}, B-roll: {broll_completed}/{len(expanded_clips)}")

        # ─── Stage 6: Compositing ──────────────────────────────────────────────
        update_animated_pipeline(
            pipeline_id,
            stage="compositing"
        )

        print(f"[Pipeline {pipeline_id}] Compositing clips...")

        # Build composite jobs from successful HeyGen + B-roll pairs
        composite_jobs = []

        for heygen_job in heygen_results:
            if heygen_job.get("status") not in ["completed", "exists"]:
                continue

            clip_id = heygen_job.get("clip_id")

            # Find matching B-roll
            broll_job = None
            for bj in broll_results:
                if bj.get("clip_id") == f"broll_{clip_id}":
                    broll_job = bj
                    break

            if not broll_job or broll_job.get("status") not in ["completed", "exists"]:
                print(f"No B-roll for {clip_id}, skipping composite")
                continue

            composite_jobs.append({
                "clip_id": clip_id,
                "avatar_path": heygen_job["output_path"],
                "broll_path": broll_job["output_path"],
            })

        if not composite_jobs:
            update_animated_pipeline(
                pipeline_id,
                status="failed",
                stage="compositing",
                errors=[{"stage": "compositing", "error": "No clips available for compositing"}]
            )
            return get_animated_pipeline_status(pipeline_id)

        composite_results = batch_composite_parallel(
            jobs=composite_jobs,
            output_dir=Config.ANIMATED_DIR / "composited",
            avatar_scale=0.6,
        )

        composited_count = len([r for r in composite_results if r.get("status") == "completed"])

        update_animated_pipeline(
            pipeline_id,
            composite_jobs=composite_results,
            composited_clips_completed=composited_count,
            stages_completed=[
                "avatar_generation", "heygen_upload", "scene_expansion",
                "heygen_generation", "broll_generation", "compositing"
            ]
        )

        print(f"[Pipeline {pipeline_id}] Composited: {composited_count}/{len(composite_jobs)} clips")

        # ─── Stage 7: Stitching ────────────────────────────────────────────────
        update_animated_pipeline(
            pipeline_id,
            stage="stitching"
        )

        print(f"[Pipeline {pipeline_id}] Stitching final video...")

        # Get composited clips in order
        composited_paths = []
        for result in composite_results:
            if result.get("status") == "completed":
                composited_paths.append(Path(result["output_path"]))

        composited_paths.sort(key=lambda p: p.stem)

        if composited_paths:
            from steps.stitcher import stitch_clips

            final_path = Config.ANIMATED_DIR / f"animated_{pipeline_id}.mp4"

            final_video = stitch_clips(
                clips=composited_paths,
                output_path=final_path,
                transition="cut",
            )

            if final_video:
                update_animated_pipeline(
                    pipeline_id,
                    status="complete",
                    stage="done",
                    final_video=str(final_video),
                    stages_completed=[
                        "avatar_generation", "heygen_upload", "scene_expansion",
                        "heygen_generation", "broll_generation", "compositing", "stitching"
                    ]
                )
                print(f"[Pipeline {pipeline_id}] Complete: {final_video}")
            else:
                update_animated_pipeline(
                    pipeline_id,
                    status="complete_partial",
                    stage="stitching_failed",
                    errors=[{"stage": "stitching", "error": "Final stitch failed"}]
                )
        else:
            update_animated_pipeline(
                pipeline_id,
                status="failed",
                stage="stitching",
                errors=[{"stage": "stitching", "error": "No composited clips available"}]
            )

        return get_animated_pipeline_status(pipeline_id)

    except Exception as e:
        print(f"[Pipeline {pipeline_id}] Error: {e}")
        update_animated_pipeline(
            pipeline_id,
            status="error",
            errors=[{"error": str(e)}]
        )
        return get_animated_pipeline_status(pipeline_id)


def run_animated_pipeline_sync(
    pipeline_id: str,
    script: dict,
    avatar_spec: dict = None,
    avatar_path: Path = None,
    voice_id: str = "en-US-Neural2-F",
    broll_provider: str = "kling",
    max_concurrent: int = 5,
) -> dict:
    """Synchronous wrapper for the animated pipeline."""
    return asyncio.run(run_animated_pipeline(
        pipeline_id=pipeline_id,
        script=script,
        avatar_spec=avatar_spec,
        avatar_path=avatar_path,
        voice_id=voice_id,
        broll_provider=broll_provider,
        max_concurrent=max_concurrent,
    ))


async def run_animated_pipeline_background(
    pipeline_id: str,
    script: dict,
    avatar_spec: dict = None,
    avatar_path: Path = None,
    voice_id: str = "en-US-Neural2-F",
    broll_provider: str = "kling",
    max_concurrent: int = 5,
):
    """Run pipeline in background (for FastAPI BackgroundTasks)."""
    await run_animated_pipeline(
        pipeline_id=pipeline_id,
        script=script,
        avatar_spec=avatar_spec,
        avatar_path=avatar_path,
        voice_id=voice_id,
        broll_provider=broll_provider,
        max_concurrent=max_concurrent,
    )


# ─── Two-Person Pipeline ───────────────────────────────────────────────────────

async def run_two_person_pipeline(
    pipeline_id: str,
    script: dict,
    avatars: dict,  # {"Host": {"spec": {...}}, "Doctor": {"spec": {...}}}
    voice_ids: dict = None,  # {"Host": "voice1", "Doctor": "voice2"}
    broll_provider: str = "kling",
    max_concurrent: int = 5,
) -> dict:
    """Run animated pipeline for two-person podcast format.

    Handles multiple speakers by generating separate avatars and
    mapping each scene to the correct speaker.

    Args:
        pipeline_id: Pipeline ID
        script: Parsed script with scenes
        avatars: Dict of speaker name to avatar config (spec or path)
        voice_ids: Dict of speaker name to HeyGen voice ID
        broll_provider: B-roll provider
        max_concurrent: Max concurrent jobs

    Returns:
        Pipeline status
    """
    from steps.video_gen import expand_scenes_with_splits
    from steps.heygen_gen import (
        upload_talking_photo,
        generate_clips_heygen_parallel,
        map_speakers_to_avatars,
    )
    from steps.broll_gen import generate_broll_for_scenes
    from steps.compositor import batch_composite_parallel
    from steps.avatar_gen import generate_avatar_from_spec

    Config.ensure_dirs()
    Config.ANIMATED_DIR.mkdir(parents=True, exist_ok=True)

    voice_ids = voice_ids or {}
    default_voice = "en-US-Neural2-F"

    try:
        # Generate avatars for each speaker
        update_animated_pipeline(pipeline_id, stage="avatar_generation", status="running")

        avatar_paths = {}
        talking_photo_ids = {}

        for speaker_name, avatar_config in avatars.items():
            if avatar_config.get("path"):
                avatar_paths[speaker_name] = Path(avatar_config["path"])
            elif avatar_config.get("spec"):
                print(f"Generating avatar for {speaker_name}...")
                paths = generate_avatar_from_spec(
                    creator_spec=avatar_config["spec"],
                    num_variants=1,
                    prefer_kie=True,
                )
                if paths:
                    avatar_paths[speaker_name] = paths[0]
                else:
                    update_animated_pipeline(
                        pipeline_id,
                        status="failed",
                        errors=[{"error": f"Failed to generate avatar for {speaker_name}"}]
                    )
                    return get_animated_pipeline_status(pipeline_id)

        # Upload all avatars to HeyGen
        update_animated_pipeline(pipeline_id, stage="heygen_upload")

        for speaker_name, avatar_path in avatar_paths.items():
            print(f"Uploading {speaker_name} avatar to HeyGen...")
            photo_id = upload_talking_photo(avatar_path)
            if photo_id:
                talking_photo_ids[speaker_name] = photo_id
            else:
                update_animated_pipeline(
                    pipeline_id,
                    status="failed",
                    errors=[{"error": f"Failed to upload {speaker_name} avatar"}]
                )
                return get_animated_pipeline_status(pipeline_id)

        # Expand scenes
        scenes = script.get("scenes", [])
        expanded_clips = expand_scenes_with_splits(scenes)

        # Map scenes to speakers
        mapped_clips = map_speakers_to_avatars(
            scenes=expanded_clips,
            avatars=avatar_paths,
            talking_photo_ids=talking_photo_ids,
        )

        update_animated_pipeline(
            pipeline_id,
            total_clips=len(mapped_clips),
            stage="parallel_generation"
        )

        # Generate HeyGen clips (grouped by speaker for efficiency)
        all_heygen_results = []

        for speaker_name, photo_id in talking_photo_ids.items():
            speaker_clips = [c for c in mapped_clips if c.get("talking_photo_id") == photo_id]
            if not speaker_clips:
                continue

            voice_id = voice_ids.get(speaker_name, default_voice)

            results = await generate_clips_heygen_parallel(
                clips=speaker_clips,
                talking_photo_id=photo_id,
                voice_id=voice_id,
                max_concurrent=max_concurrent,
            )
            all_heygen_results.extend(results)

        # Generate B-roll
        broll_results = generate_broll_for_scenes(
            scenes=mapped_clips,
            output_dir=Config.ANIMATED_DIR / "broll",
            provider=broll_provider,
        )

        # Composite
        update_animated_pipeline(pipeline_id, stage="compositing")

        composite_jobs = []
        for heygen_job in all_heygen_results:
            if heygen_job.get("status") not in ["completed", "exists"]:
                continue

            clip_id = heygen_job.get("clip_id")
            broll_job = next(
                (bj for bj in broll_results if bj.get("clip_id") == f"broll_{clip_id}"),
                None
            )

            if broll_job and broll_job.get("status") in ["completed", "exists"]:
                composite_jobs.append({
                    "clip_id": clip_id,
                    "avatar_path": heygen_job["output_path"],
                    "broll_path": broll_job["output_path"],
                })

        composite_results = batch_composite_parallel(
            jobs=composite_jobs,
            output_dir=Config.ANIMATED_DIR / "composited",
            avatar_scale=0.6,
        )

        # Stitch
        update_animated_pipeline(pipeline_id, stage="stitching")

        composited_paths = [
            Path(r["output_path"]) for r in composite_results
            if r.get("status") == "completed"
        ]
        composited_paths.sort(key=lambda p: p.stem)

        if composited_paths:
            from steps.stitcher import stitch_clips

            final_path = Config.ANIMATED_DIR / f"animated_{pipeline_id}.mp4"
            final_video = stitch_clips(composited_paths, final_path, "cut")

            if final_video:
                update_animated_pipeline(
                    pipeline_id,
                    status="complete",
                    stage="done",
                    final_video=str(final_video)
                )
            else:
                update_animated_pipeline(
                    pipeline_id,
                    status="complete_partial",
                    errors=[{"error": "Stitching failed"}]
                )
        else:
            update_animated_pipeline(
                pipeline_id,
                status="failed",
                errors=[{"error": "No clips to stitch"}]
            )

        return get_animated_pipeline_status(pipeline_id)

    except Exception as e:
        update_animated_pipeline(
            pipeline_id,
            status="error",
            errors=[{"error": str(e)}]
        )
        return get_animated_pipeline_status(pipeline_id)
