"""FastAPI server for MTRX Video Ad Generator."""

import json
import base64
import shutil
import time
from pathlib import Path
from typing import Optional
from fastapi import FastAPI, HTTPException, UploadFile, File, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from config import Config

# Initialize directories
Config.ensure_dirs()

app = FastAPI(
    title="MTRX Video API",
    description="API for generating podcast-style video ads",
    version="1.0.0",
)

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:5174", "http://localhost:5175", "http://127.0.0.1:5173", "http://127.0.0.1:5174"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files for serving generated assets
app.mount("/output", StaticFiles(directory=str(Config.OUTPUT_DIR)), name="output")
app.mount("/avatars", StaticFiles(directory=str(Config.AVATARS_DIR)), name="avatars")
app.mount("/clips", StaticFiles(directory=str(Config.CLIPS_DIR)), name="clips")
app.mount("/final", StaticFiles(directory=str(Config.FINAL_DIR)), name="final")


# ─── Models ───────────────────────────────────────────────────────────────────

class ScriptRequest(BaseModel):
    brand_id: str
    format_type: str = "solo_authority"
    awareness: str = "problem_aware"
    angle: Optional[dict] = None  # Full angle object from angle generation
    research: Optional[dict] = None  # Research data to use
    variation: Optional[bool] = False


class ParseScriptRequest(BaseModel):
    script: str
    brand_id: str


class AvatarFromSpecRequest(BaseModel):
    creator_spec: dict  # {gender, age, hair, clothing, ethnicity, expression}
    num_variants: int = 2
    prefer_kie: bool = True  # Prefer Nano Banana Pro via kie.ai


class ParallelClipsRequest(BaseModel):
    script_id: str
    avatar_id: str
    max_concurrent: int = 8


class AdGenerateRequest(BaseModel):
    brand_id: str
    max_concurrent: int = 8


class AvatarRequest(BaseModel):
    gender: str = "female"
    age: str = "mid 30s"
    hair: Optional[str] = None
    clothing: Optional[str] = None
    background: str = "warm_studio"
    two_person: bool = False
    num_variants: int = 2
    expression: Optional[str] = None
    video_style: str = "podcast"  # "podcast", "office", or "direct"
    ethnicity: Optional[str] = None
    build: Optional[str] = None  # "athletic", "slim", etc.


class VideoRequest(BaseModel):
    script_id: str
    avatar_id: str  # Person 1 / Guest avatar
    host_avatar_id: Optional[str] = None  # Person 2 / Host avatar (for 2-person podcasts)
    scene_numbers: Optional[list[int]] = None  # Generate specific scenes, or all if None
    clip_ids: Optional[list[str]] = None  # Generate specific clip IDs (e.g., "scene_01", "scene_02a")


class VoiceRequest(BaseModel):
    script_id: str
    voice_id: str = "Rachel"
    full_voiceover: bool = True
    scene_number: Optional[int] = None  # Fix specific scene


class StitchRequest(BaseModel):
    transition: str = "cut"
    add_captions: bool = True
    caption_style: str = "bold"
    script_id: Optional[str] = None
    voiceover_path: Optional[str] = None
    music_path: Optional[str] = None


class BrandCreate(BaseModel):
    brand: str
    product_name: str
    website: str = ""
    price: str = ""
    guarantee: str = ""
    root_cause: str = ""
    key_ingredients: list[str] = []
    mechanism: str = ""
    unique_mechanism: str = ""
    nutrient_comparisons: list[str] = []
    gender: str = "Female"
    age_range: str = "30-55"
    symptoms: list[str] = []
    failed_solutions: list[str] = []
    product_visual: str = ""


# ─── Health & Config ──────────────────────────────────────────────────────────

@app.get("/")
async def root():
    return {"status": "ok", "service": "MTRX Video API"}


@app.get("/api/health")
async def health():
    missing = Config.validate()
    return {
        "status": "ok" if not missing else "missing_keys",
        "missing_keys": missing,
    }


# ─── Brands ───────────────────────────────────────────────────────────────────

@app.get("/api/brands")
async def list_brands():
    """List all available brands."""
    brands = []
    for f in Config.BRANDS_DIR.glob("*.json"):
        with open(f) as fp:
            data = json.load(fp)
            brands.append({
                "id": f.stem,
                "name": data.get("brand", f.stem),
                "product": data.get("product_name", ""),
                "description": data.get("key_differentiator", ""),
            })
    return {"brands": brands}


@app.get("/api/brands/{brand_id}")
async def get_brand(brand_id: str):
    """Get brand details."""
    path = Config.BRANDS_DIR / f"{brand_id}.json"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Brand not found")
    with open(path) as f:
        return json.load(f)


@app.post("/api/brands")
async def create_brand(brand: BrandCreate):
    """Create a new brand."""
    brand_id = brand.brand.lower().replace(" ", "_")
    path = Config.BRANDS_DIR / f"{brand_id}.json"
    with open(path, "w") as f:
        json.dump(brand.model_dump(), f, indent=2)
    return {"id": brand_id, "path": str(path)}


# ─── Angles ──────────────────────────────────────────────────────────────────

class AnglesRequest(BaseModel):
    brand_id: str
    awareness: str = "problem_aware"
    exclude_angles: list[dict] = []
    skip_research: bool = False  # Skip research for faster regeneration


@app.post("/api/angles/generate")
async def generate_angles(req: AnglesRequest):
    """Generate angle suggestions for a script, with optional research."""
    from steps.script_gen import generate_angles as gen_angles
    from steps.research import research_for_brand

    brand_path = Config.BRANDS_DIR / f"{req.brand_id}.json"
    if not brand_path.exists():
        raise HTTPException(status_code=404, detail=f"Brand not found: {req.brand_id}")

    with open(brand_path) as f:
        brand_config = json.load(f)

    try:
        # Do research first (unless skipped)
        research_data = None
        if not req.skip_research:
            try:
                research_data = research_for_brand(brand_config, req.awareness)
            except Exception as e:
                print(f"Research failed (continuing without): {e}")
                research_data = None

        # Generate angles with research data
        angles = gen_angles(
            brand_config=brand_config,
            awareness=req.awareness,
            exclude_angles=req.exclude_angles if req.exclude_angles else None,
            research_data=research_data,
        )

        return {
            "angles": angles,
            "research": research_data,  # Include research in response for transparency
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ─── Scripts ──────────────────────────────────────────────────────────────────

@app.get("/api/scripts")
async def list_scripts():
    """List all generated scripts."""
    scripts = []
    for f in Config.SCRIPTS_DIR.glob("*.json"):
        with open(f) as fp:
            data = json.load(fp)
            scripts.append({
                "id": f.stem,
                "title": data.get("title", f.stem),
                "format": data.get("format", ""),
                "scenes": len(data.get("scenes", [])),
                "estimated_seconds": data.get("estimated_seconds", 0),
            })
    return {"scripts": scripts}


@app.get("/api/scripts/{script_id}")
async def get_script(script_id: str):
    """Get script details."""
    path = Config.SCRIPTS_DIR / f"{script_id}.json"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Script not found")
    with open(path) as f:
        return json.load(f)


class UpdateScenesRequest(BaseModel):
    scenes: list[dict]


@app.put("/api/scripts/{script_id}/scenes")
async def update_script_scenes(script_id: str, req: UpdateScenesRequest):
    """Update scenes in a stored script (for when user adds hooks, etc)."""
    path = Config.SCRIPTS_DIR / f"{script_id}.json"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Script not found")

    with open(path) as f:
        script = json.load(f)

    # Update scenes
    script["scenes"] = req.scenes

    # Save back
    with open(path, "w") as f:
        json.dump(script, f, indent=2)

    return {"success": True, "scene_count": len(req.scenes)}


@app.get("/api/scripts/{script_id}/clips-preview")
async def get_clips_preview(script_id: str):
    """Get expanded clips preview (shows how scenes will be split)."""
    from steps.video_gen import expand_scenes_with_splits

    path = Config.SCRIPTS_DIR / f"{script_id}.json"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Script not found")

    with open(path) as f:
        script = json.load(f)

    expanded = expand_scenes_with_splits(script["scenes"])
    return {
        "original_scenes": len(script["scenes"]),
        "total_clips": len(expanded),
        "clips": expanded,
    }


@app.post("/api/scripts/generate")
async def generate_script(req: ScriptRequest):
    """Generate a new script using Claude API."""
    from steps.script_gen import generate_script, save_script

    brand_path = Config.BRANDS_DIR / f"{req.brand_id}.json"
    if not brand_path.exists():
        raise HTTPException(status_code=404, detail=f"Brand not found: {req.brand_id}")

    with open(brand_path) as f:
        brand_config = json.load(f)

    # Clear old clips when generating new script to avoid mismatched videos
    for old_clip in Config.CLIPS_DIR.glob("*.mp4"):
        old_clip.unlink()

    try:
        script = generate_script(
            brand_config=brand_config,
            format_type=req.format_type,
            awareness=req.awareness,
            angle=req.angle,
            research_data=req.research,
        )
        path = save_script(script)
        return {
            "id": path.stem,
            "script": script,
            "path": str(path),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/scripts/parse")
async def parse_script(req: ParseScriptRequest):
    """Parse a custom script into scenes with [CREATOR] and [DIALOGUE] markers."""
    from steps.script_gen import save_script
    from steps.script_parser import parse_marked_sections
    import re

    # Try to parse marked sections first
    parsed = parse_marked_sections(req.script)

    # If we got scenes from marked sections, use those
    if parsed.get("scenes"):
        scenes = parsed["scenes"]
        creators = parsed.get("creators", [])
        creator_spec = parsed.get("creator", {})
    else:
        # Fallback: Split script into paragraphs (each paragraph = one scene)
        paragraphs = [p.strip() for p in req.script.strip().split('\n\n') if p.strip()]

        # If no double newlines, try single newlines
        if len(paragraphs) == 1:
            paragraphs = [p.strip() for p in req.script.strip().split('\n') if p.strip()]

        # Create scenes from paragraphs
        scenes = []
        emotions = ["authoritative", "passionate", "empathetic", "confident", "urgent", "revealing"]

        for i, paragraph in enumerate(paragraphs):
            scenes.append({
                "scene_number": i + 1,
                "dialogue": paragraph,
                "speaker": "Expert",
                "emotion": emotions[i % len(emotions)],
                "visual_direction": "",
            })

        creators = []
        creator_spec = {}

    # Generate script ID from brand and first few words
    first_words = re.sub(r'[^a-z0-9\s]', '', req.script[:50].lower()).split()[:4]
    script_id = f"{req.brand_id}_custom_{'_'.join(first_words)}"

    # Build script object
    script = {
        "id": script_id,
        "brand_id": req.brand_id,
        "format_type": "custom",
        "awareness": "custom",
        "scenes": scenes,
        "creators": creators,
        "hook": scenes[0]["dialogue"] if scenes else "",
        "cta": scenes[-1]["dialogue"] if scenes else "",
    }

    # Clear old clips
    for old_clip in Config.CLIPS_DIR.glob("*.mp4"):
        old_clip.unlink()

    # Save script
    path = save_script(script, script_id)

    return {
        "id": script_id,
        "script_id": script_id,
        "scenes": scenes,
        "creators": creators,
        "creator_spec": creator_spec,
        "script": script,
        "path": str(path),
    }


@app.post("/api/scripts/upload")
async def upload_script(
    file: UploadFile = File(...),
    brand_id: str = "unknown",
    format: str = None,  # Optional hint: "pixar", "animated", "debate", etc.
):
    """Upload and parse a Word/PDF script with marked sections.

    Expected format in document:
    [CREATOR]
    Female, mid-30s, warm honey blonde hair...

    [DIALOGUE]
    Scene 1: "Hook line here..."
    Scene 2: "Next line..."

    For Pixar format, expects character dialogues like:
    HEART: "I'm Beef Heart..."
    LIVER: "I'm Beef Liver..."
    """
    from steps.script_parser import parse_script_file, save_parsed_script

    Config.ensure_dirs()

    # Save uploaded file temporarily
    filename = file.filename or "uploaded_script"
    temp_path = Config.OUTPUT_DIR / f"temp_{filename}"

    with open(temp_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    try:
        # Parse the document
        parsed = parse_script_file(temp_path)

        # Save as script
        script_path = save_parsed_script(parsed, brand_id)

        # Load the saved script to return full data
        with open(script_path) as f:
            script = json.load(f)

        # Clear old clips (only for non-pixar formats to avoid affecting pixar pipeline)
        if format != "pixar":
            for old_clip in Config.CLIPS_DIR.glob("*.mp4"):
                old_clip.unlink()

        # Determine the detected format
        detected_format = parsed.get("format", "unknown")
        if format and format != detected_format:
            print(f"Format hint '{format}' differs from detected '{detected_format}'")

        return {
            "script_id": script["id"],
            "creator_spec": parsed.get("creator", {}),
            "creators": parsed.get("creators", []),
            "scenes": parsed.get("scenes", []),
            "script": script,
            "path": str(script_path),
            "format": detected_format,
            "format_hint": format,
        }

    finally:
        # Clean up temp file
        temp_path.unlink(missing_ok=True)


# ─── Avatars ──────────────────────────────────────────────────────────────────

@app.get("/api/avatars")
async def list_avatars():
    """List all avatars (saved + generated), sorted by most recent first."""
    import os
    avatars = []

    # Saved avatars (check multiple extensions)
    for ext in ["*.png", "*.jpg", "*.jpeg", "*.webp"]:
        for f in Config.AVATARS_DIR.glob(ext):
            avatars.append({
                "id": f.stem,
                "type": "saved",
                "path": str(f),
                "url": f"/avatars/{f.name}",
                "mtime": os.path.getmtime(f),
            })

    # Generated avatars
    for ext in ["*.png", "*.jpg", "*.jpeg", "*.webp"]:
        for f in Config.AVATAR_OUTPUT_DIR.glob(ext):
            avatars.append({
                "id": f.stem,
                "type": "generated",
                "path": str(f),
                "url": f"/output/avatars/{f.name}",
                "mtime": os.path.getmtime(f),
            })

    # Sort by modification time (newest first)
    avatars.sort(key=lambda a: a.get("mtime", 0), reverse=True)

    return {"avatars": avatars}


@app.get("/api/avatars/preapproved")
async def list_preapproved_avatars():
    """List pre-approved animated avatars that pass HeyGen validation."""
    import os
    preapproved_dir = Config.AVATAR_OUTPUT_DIR / "preapproved"

    if not preapproved_dir.exists():
        return {"avatars": []}

    avatars = []

    # Load validation results if available
    results_path = preapproved_dir / "validation_results.json"
    heygen_ids = {}
    if results_path.exists():
        with open(results_path) as f:
            results = json.load(f)
            for r in results:
                if r.get("status") == "success":
                    heygen_ids[r["name"]] = r.get("talking_photo_id")

    for ext in ["*.png", "*.jpg", "*.jpeg"]:
        for f in preapproved_dir.glob(ext):
            if f.name == "validation_results.json":
                continue
            avatars.append({
                "id": f.stem,
                "type": "preapproved",
                "path": str(f),
                "url": f"/output/avatars/preapproved/{f.name}",
                "heygen_id": heygen_ids.get(f.stem),
                "mtime": os.path.getmtime(f),
            })

    # Sort by name for consistent ordering
    avatars.sort(key=lambda a: a["id"])

    return {"avatars": avatars}


@app.post("/api/avatars/generate")
async def generate_avatar(req: AvatarRequest):
    """Generate avatar images using kie.ai Nano Banana Pro."""
    from steps.avatar_gen import generate_avatar_from_spec

    try:
        # Build creator spec from request
        creator_spec = {
            "gender": req.gender,
            "age": req.age,
            "hair": req.hair or "",
            "clothing": req.clothing or "",
            "ethnicity": req.ethnicity or "",
            "expression": req.expression or "warm and approachable",
            "video_style": req.video_style,
            "build": req.build or "",
        }

        # Generate using kie.ai (same as podcast endpoint)
        paths = generate_avatar_from_spec(
            creator_spec,
            num_variants=req.num_variants,
            role="solo",
        )

        return {
            "avatars": [{"id": p.stem, "url": f"/output/avatars/{p.name}"} for p in paths]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/avatars/upload")
async def upload_avatar(file: UploadFile = File(...)):
    """Upload a custom avatar image."""
    Config.ensure_dirs()
    filename = file.filename or "uploaded_avatar.png"
    path = Config.AVATARS_DIR / filename
    with open(path, "wb") as f:
        shutil.copyfileobj(file.file, f)
    return {"id": path.stem, "path": str(path), "url": f"/output/avatars/{filename}"}


@app.post("/api/avatars/generate-from-spec")
async def generate_avatar_from_spec_endpoint(req: AvatarFromSpecRequest):
    """Generate avatar via Nano Banana Pro from parsed creator spec.

    Input: creator_spec dict (from parsed script)
    Output: avatar image path via kie.ai Nano Banana Pro
    """
    import asyncio
    from concurrent.futures import ThreadPoolExecutor
    from steps.avatar_gen import generate_avatar_from_spec

    def do_generate():
        return generate_avatar_from_spec(
            creator_spec=req.creator_spec,
            num_variants=req.num_variants,
            prefer_kie=req.prefer_kie,
        )

    try:
        loop = asyncio.get_event_loop()
        with ThreadPoolExecutor() as executor:
            paths = await loop.run_in_executor(executor, do_generate)

        if paths:
            return {
                "avatars": [
                    {"id": p.stem, "path": str(p), "url": f"/output/avatars/{p.name}"}
                    for p in paths
                ]
            }

        raise HTTPException(status_code=500, detail="Avatar generation failed")

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class PodcastAvatarsRequest(BaseModel):
    creators: list  # List of creator spec dicts
    num_variants: int = 1
    format_type: str = "podcast"  # podcast, debate, stage, animated


@app.post("/api/avatars/generate-podcast")
async def generate_podcast_avatars_endpoint(req: PodcastAvatarsRequest):
    """Generate avatars for a podcast with multiple creators.

    For 2-person podcasts:
    - Person 1 = Guest (looking right at host)
    - Person 2 = Host (looking left at guest)

    Input: creators list (from parsed script), format_type for filtering
    Output: Dict mapping person_1, person_2 to avatar paths
    """
    import asyncio
    from concurrent.futures import ThreadPoolExecutor
    from steps.avatar_gen import generate_podcast_avatars

    # Debug: log what we receive (write to file for visibility)
    import json
    debug_log = f"[AVATAR DEBUG] Received {len(req.creators)} creators, format_type={req.format_type}\n"
    for i, c in enumerate(req.creators):
        debug_log += f"[AVATAR DEBUG] Creator {i+1}: name={c.get('name')}, raw_description={c.get('raw_description', 'NOT SET')}\n"
        debug_log += f"[AVATAR DEBUG] Creator {i+1} full: {json.dumps(c, indent=2)}\n"
    with open("/tmp/avatar_debug.log", "a") as f:
        f.write(f"\n{'='*50}\n{debug_log}")
    print(debug_log)

    def do_generate():
        return generate_podcast_avatars(
            creators=req.creators,
            num_variants=req.num_variants,
            format_type=req.format_type,
        )

    try:
        loop = asyncio.get_event_loop()
        with ThreadPoolExecutor() as executor:
            result = await loop.run_in_executor(executor, do_generate)

        # Format response
        avatars = {}
        for person_id, paths in result.items():
            avatars[person_id] = [
                {"id": p.stem, "path": str(p), "url": f"/output/avatars/{p.name}"}
                for p in paths
            ]

        return {"avatars": avatars, "count": len(result)}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class CrowdReactionRequest(BaseModel):
    gender: str = "female"
    age: str = "mid 30s"
    ethnicity: str = ""
    reaction: str = "thinking"  # thinking, nodding, surprised, skeptical, amused
    description: str = ""  # Full description of crowd member
    reference_urls: list[str] = []  # URLs of debate avatars to use as style reference
    num_variants: int = 1


@app.post("/api/avatars/generate-crowd")
async def generate_crowd_reaction(req: CrowdReactionRequest):
    """Generate crowd/audience reaction avatars for debate format."""
    import asyncio
    from concurrent.futures import ThreadPoolExecutor
    from steps.avatar_gen import generate_avatar_from_spec
    import time

    def do_generate():
        timestamp = int(time.time())
        creator_spec = {
            "gender": req.gender,
            "age": req.age,
            "ethnicity": req.ethnicity,
            "video_style": "debate",
            "reaction": req.reaction,
            "raw_description": req.description,
        }
        output_path = Config.AVATAR_OUTPUT_DIR / f"debate_crowd_{req.reaction}_{req.gender}_{timestamp}"

        # Convert relative URLs to full file URLs for kie.ai
        reference_images = None
        if req.reference_urls:
            # reference_urls are like "/output/avatars/debate_host_xyz.png"
            # We need to convert to accessible URLs - for now just use the paths
            reference_images = req.reference_urls

        return generate_avatar_from_spec(
            creator_spec,
            output_path=output_path,
            num_variants=req.num_variants,
            role="crowd",
            reference_images=reference_images
        )

    try:
        loop = asyncio.get_event_loop()
        with ThreadPoolExecutor() as executor:
            paths = await loop.run_in_executor(executor, do_generate)

        avatars = [{"id": p.stem, "path": str(p), "url": f"/output/avatars/{p.name}"} for p in paths]
        return {"avatars": avatars, "count": len(avatars)}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class SingleAvatarRegenerateRequest(BaseModel):
    creator: dict  # Single creator spec
    role: str = "solo"  # guest, host, or solo
    format_type: str = "podcast"
    notes: str = ""  # User feedback to guide regeneration


@app.post("/api/avatars/regenerate-single")
async def regenerate_single_avatar(req: SingleAvatarRegenerateRequest):
    """Regenerate a single avatar with optional user notes/feedback.

    The notes are appended to the prompt to guide the AI.
    """
    import asyncio
    from concurrent.futures import ThreadPoolExecutor
    from steps.avatar_gen import generate_avatar_from_spec
    import time

    def do_generate():
        # Make a copy and add notes to raw_description if provided
        creator = req.creator.copy()
        if req.notes:
            existing_desc = creator.get("raw_description", "")
            creator["raw_description"] = f"{existing_desc}. USER NOTES: {req.notes}"

        # Set video style based on format_type
        # IMPORTANT: Always explicitly set video_style to prevent stale values
        if req.format_type == "debate":
            creator["video_style"] = "debate"
        elif req.format_type == "stage":
            creator["video_style"] = "stage"
        elif req.format_type == "animated":
            creator["video_style"] = "animated"
        else:
            # podcast/real mode - force podcast style (real talking head, not animated)
            creator["video_style"] = "podcast"

        # Generate unique output path
        timestamp = int(time.time())
        gender = creator.get("gender", "person")
        age = creator.get("age", "adult").replace(" ", "_")
        output_path = Config.AVATAR_OUTPUT_DIR / f"{req.format_type}_{req.role}_{gender}_{age}_{timestamp}"

        return generate_avatar_from_spec(
            creator_spec=creator,
            output_path=output_path,
            num_variants=1,
            role=req.role,
        )

    try:
        loop = asyncio.get_event_loop()
        with ThreadPoolExecutor() as executor:
            paths = await loop.run_in_executor(executor, do_generate)

        if paths:
            p = paths[0]
            return {
                "avatar": {"id": p.stem, "path": str(p), "url": f"/output/avatars/{p.name}"},
                "success": True
            }
        else:
            return {"avatar": None, "success": False, "error": "Generation failed"}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ─── Reset/Refresh ─────────────────────────────────────────────────────────────

@app.post("/api/reset")
async def reset_all():
    """Reset all generated content (clips, stitched videos, etc.)."""
    deleted = {"clips": 0, "finals": 0, "avatars": 0}

    # Delete clips
    for f in Config.CLIPS_DIR.glob("*.mp4"):
        f.unlink()
        deleted["clips"] += 1

    # Delete final videos
    for f in Config.FINAL_DIR.glob("*.mp4"):
        f.unlink()
        deleted["finals"] += 1

    # Delete temp files
    for f in Config.FINAL_DIR.glob("*.srt"):
        f.unlink()
    for f in Config.FINAL_DIR.glob("*.json"):
        f.unlink()

    return {"status": "ok", "deleted": deleted}


# ─── Video Clips ──────────────────────────────────────────────────────────────

@app.delete("/api/clips")
async def delete_all_clips():
    """Delete all generated video clips."""
    deleted = 0
    for f in Config.CLIPS_DIR.glob("*.mp4"):
        f.unlink()
        deleted += 1
    return {"deleted": deleted, "status": "ok"}


@app.get("/api/clips")
async def list_clips(script_id: Optional[str] = None):
    """List all generated video clips for a script."""
    from steps.video_gen import get_clip_duration

    # Use script-specific folder if script_id provided
    if script_id:
        clips_dir = Config.CLIPS_DIR / script_id
    else:
        clips_dir = Config.CLIPS_DIR

    clips = []
    if clips_dir.exists():
        for f in sorted(clips_dir.glob("scene_*.mp4")):
            clips.append({
                "id": f.stem,
                "name": f.name,
                "duration": get_clip_duration(f),
                "size_mb": f.stat().st_size / (1024 * 1024),
                "url": f"/output/clips/{script_id + '/' if script_id else ''}{f.name}",
            })
    return {"clips": clips}


@app.get("/api/clips/download")
async def download_all_clips(script_id: Optional[str] = None):
    """Download all clips as a zip file."""
    import zipfile
    import io
    from fastapi.responses import StreamingResponse

    # Use script-specific folder if script_id provided
    if script_id:
        clips_dir = Config.CLIPS_DIR / script_id
        filename = f"clips_{script_id}.zip"
    else:
        clips_dir = Config.CLIPS_DIR
        filename = "clips.zip"

    clip_files = sorted(clips_dir.glob("scene_*.mp4"))

    if not clip_files:
        raise HTTPException(status_code=404, detail="No clips found")

    # Create zip in memory
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zf:
        for clip_path in clip_files:
            zf.write(clip_path, clip_path.name)

    zip_buffer.seek(0)

    return StreamingResponse(
        zip_buffer,
        media_type="application/zip",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@app.post("/api/clips/generate")
async def generate_clips(req: VideoRequest):
    """Generate video clips for script scenes (auto-splits long dialogue)."""
    import asyncio
    from concurrent.futures import ThreadPoolExecutor
    from steps.script_gen import load_script
    from steps.video_gen import generate_clip_gemini, expand_scenes_with_splits
    from prompts.video_scene import talking_head_scene, ugc_talking_head_scene

    script_path = Config.SCRIPTS_DIR / f"{req.script_id}.json"
    if not script_path.exists():
        raise HTTPException(status_code=404, detail="Script not found")

    # Use script-specific clips directory
    script_clips_dir = Config.CLIPS_DIR / req.script_id
    script_clips_dir.mkdir(parents=True, exist_ok=True)

    # Look for avatar with various extensions
    def find_avatar(avatar_id):
        for ext in [".png", ".jpg", ".jpeg", ".webp"]:
            path = Config.AVATAR_OUTPUT_DIR / f"{avatar_id}{ext}"
            if path.exists():
                return path
            path = Config.AVATARS_DIR / f"{avatar_id}{ext}"
            if path.exists():
                return path
        return None

    guest_avatar_path = find_avatar(req.avatar_id)
    if not guest_avatar_path:
        raise HTTPException(status_code=404, detail="Avatar not found")

    # Load host avatar if provided (for 2-person podcasts)
    host_avatar_path = None
    if req.host_avatar_id:
        host_avatar_path = find_avatar(req.host_avatar_id)
        if not host_avatar_path:
            print(f"Warning: Host avatar {req.host_avatar_id} not found, using guest avatar")

    script = load_script(str(script_path))
    scenes = script["scenes"]

    # Build speaker-to-avatar mapping from script creators
    speaker_to_avatar = {}
    creators = script.get("creators", [])
    if len(creators) >= 2 and host_avatar_path:
        creator1_name = creators[0].get("name", creators[0].get("id", "")).upper()
        creator2_name = creators[1].get("name", creators[1].get("id", "")).upper()
        if creator1_name:
            speaker_to_avatar[creator1_name] = guest_avatar_path
        if creator2_name:
            speaker_to_avatar[creator2_name] = host_avatar_path
        print(f"Clips: Mapped speakers: {creator1_name}->guest, {creator2_name}->host")

    # Static speaker mappings as fallback
    static_guest = ["HER", "SHE", "PERSON_1", "PERSON ONE", "PERSON 1", "GUEST", "CHALLENGER"]
    static_host = ["HIM", "HE", "PERSON_2", "PERSON TWO", "PERSON 2", "HOST", "DEFENDER"]

    if req.scene_numbers:
        scenes = [s for s in scenes if s["scene_number"] in req.scene_numbers]

    # Auto-split long dialogues into shorter clips
    expanded_clips = expand_scenes_with_splits(scenes)

    # Filter by specific clip_ids if provided (e.g., "scene_01", "scene_02a")
    if req.clip_ids:
        expanded_clips = [c for c in expanded_clips if c["clip_id"] in req.clip_ids]
        print(f"Filtered to {len(expanded_clips)} specific clips: {req.clip_ids}")
    else:
        print(f"Expanded {len(scenes)} scenes into {len(expanded_clips)} clips")

    def get_avatar_for_clip(clip, index):
        """Select the correct avatar based on speaker."""
        speaker = clip.get("speaker", "").upper()

        # Try mapped speakers first
        if speaker in speaker_to_avatar:
            return speaker_to_avatar[speaker]

        # Try static mappings
        if host_avatar_path:
            if speaker in static_guest:
                return guest_avatar_path
            if speaker in static_host:
                return host_avatar_path

        # Default: alternate by index for 2-person, or always guest for single
        if host_avatar_path:
            return guest_avatar_path if index % 2 == 0 else host_avatar_path
        return guest_avatar_path

    def generate_single_clip(clip, is_first, clip_index):
        """Generate a single clip - runs in thread pool."""
        # Select correct avatar based on speaker
        avatar_path = get_avatar_for_clip(clip, clip_index)

        # Use UGC prompt for UGC-style scenes, podcast prompt otherwise
        is_ugc = clip.get("style") == "ugc" or clip.get("scene_type") == "hook"
        prompt_fn = ugc_talking_head_scene if is_ugc else talking_head_scene

        prompt = prompt_fn(
            dialogue=clip["dialogue"],
            speaker=clip["speaker"],
            emotion=clip.get("emotion", "casual"),
            visual_direction=clip.get("visual_direction", ""),
            is_first_scene=is_first,
            duration=clip.get("duration_seconds", 6),
        )
        clip_id = clip["clip_id"]
        output = script_clips_dir / f"{clip_id}.mp4"

        # Log if this is a split clip
        if clip.get("is_split"):
            print(f"Generating split clip {clip_id} ({clip['split_index']+1}/{clip['split_total']}): \"{clip['dialogue'][:50]}...\"")

        try:
            speaker = clip.get("speaker", "Unknown")
            print(f"[CLIP {clip_id}] Starting generation with {'UGC' if is_ugc else 'Podcast'} prompt")
            print(f"[CLIP {clip_id}] Speaker: {speaker}, Avatar: {avatar_path}")
            print(f"[CLIP {clip_id}] Output: {output}")

            path = generate_clip_gemini(
                prompt=prompt,
                reference_image_path=avatar_path,
                output_path=output,
            )
            if path:
                print(f"[CLIP {clip_id}] SUCCESS: {path}")
                return {
                    "clip_id": clip_id,
                    "scene_number": clip["scene_number"],
                    "is_split": clip.get("is_split", False),
                    "status": "success",
                    "url": f"/output/clips/{req.script_id}/{output.name}",
                }
            else:
                print(f"[CLIP {clip_id}] FAILED: generate_clip_gemini returned None")
                return {
                    "clip_id": clip_id,
                    "scene_number": clip["scene_number"],
                    "status": "failed",
                    "error": "Video generation returned None - check server terminal for Kling API errors",
                }
        except Exception as e:
            import traceback
            print(f"[CLIP {clip_id}] EXCEPTION: {e}")
            traceback.print_exc()
            return {
                "clip_id": clip_id,
                "scene_number": clip["scene_number"],
                "status": "error",
                "error": str(e),
            }

    # Run in thread pool so we don't block the server
    loop = asyncio.get_event_loop()
    with ThreadPoolExecutor(max_workers=10) as executor:
        tasks = [
            loop.run_in_executor(executor, generate_single_clip, clip, i == 0, i)
            for i, clip in enumerate(expanded_clips)
        ]
        results = await asyncio.gather(*tasks)

    return {"results": list(results), "total_clips": len(expanded_clips), "original_scenes": len(scenes)}


# ─── Parallel Clip Generation ──────────────────────────────────────────────────

@app.post("/api/clips/generate-parallel")
async def generate_clips_parallel_endpoint(req: ParallelClipsRequest):
    """Generate video clips in parallel using async Kling 3.0.

    Submits all Kling jobs immediately (async), returns pipeline tracking ID.
    Poll via /api/clips/generate-parallel/status/{pipeline_id}
    """
    import threading
    from steps.script_gen import load_script
    from steps.video_gen import (
        expand_scenes_with_splits,
        create_pipeline_job,
        run_pipeline_async,
    )

    script_path = Config.SCRIPTS_DIR / f"{req.script_id}.json"
    if not script_path.exists():
        raise HTTPException(status_code=404, detail="Script not found")

    # Look for avatar
    avatar_path = None
    for ext in [".png", ".jpg", ".jpeg", ".webp"]:
        path = Config.AVATAR_OUTPUT_DIR / f"{req.avatar_id}{ext}"
        if path.exists():
            avatar_path = path
            break
        path = Config.AVATARS_DIR / f"{req.avatar_id}{ext}"
        if path.exists():
            avatar_path = path
            break
    if not avatar_path:
        raise HTTPException(status_code=404, detail="Avatar not found")

    script = load_script(str(script_path))
    scenes = script["scenes"]

    # Expand scenes into clips
    expanded_clips = expand_scenes_with_splits(scenes)
    print(f"Expanded {len(scenes)} scenes into {len(expanded_clips)} clips")

    # Create pipeline job for tracking
    pipeline_id = create_pipeline_job(req.script_id, avatar_path, expanded_clips)

    # Run pipeline in background thread with its own event loop
    def run_async_pipeline():
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            loop.run_until_complete(
                run_pipeline_async(pipeline_id, expanded_clips, avatar_path, req.max_concurrent)
            )
        finally:
            loop.close()

    thread = threading.Thread(target=run_async_pipeline)
    thread.start()

    return {
        "pipeline_id": pipeline_id,
        "status": "started",
        "total_clips": len(expanded_clips),
        "original_scenes": len(scenes),
        "poll_url": f"/api/clips/generate-parallel/status/{pipeline_id}",
    }


@app.get("/api/clips/generate-parallel/status/{pipeline_id}")
async def get_parallel_generation_status(pipeline_id: str):
    """Get status of a parallel clip generation pipeline."""
    from steps.video_gen import get_pipeline_status

    status = get_pipeline_status(pipeline_id)
    if not status:
        raise HTTPException(status_code=404, detail="Pipeline not found")

    return status


class StitchRequest(BaseModel):
    trim_points: dict = {}  # {clip_id: {in: float, out: float}}
    cleanup: bool = False
    crossfade: float = 0.3  # Crossfade duration in seconds (0 = hard cut)


# Global stitch status tracking
_stitch_status = {"status": "idle", "progress": 0, "error": None, "result": None, "clips_count": 0}


@app.get("/api/clips/stitch/status")
async def get_stitch_status():
    """Get current stitch status for polling."""
    return _stitch_status


def _run_stitch_background(clips, trim_points, crossfade, cleanup):
    """Background task to perform the stitch operation."""
    global _stitch_status

    try:
        from moviepy import VideoFileClip, concatenate_videoclips
        from moviepy.video.fx import CrossFadeIn, CrossFadeOut
        from steps.voice_fix import FFMPEG_PATH

        output_path = Config.FINAL_DIR / "stitched.mp4"
        cleaned_path = Config.FINAL_DIR / "stitched_clean.mp4"

        _stitch_status["status"] = "processing"
        _stitch_status["progress"] = 5
        _stitch_status["clips_count"] = len(clips)

        target_w, target_h = 1080, 1920
        crossfade_duration = crossfade
        video_clips = []

        for idx, clip_path in enumerate(clips):
            clip_id = clip_path.stem
            _stitch_status["progress"] = 5 + int((idx / len(clips)) * 60)  # 5-65%
            print(f"Processing clip {idx+1}/{len(clips)}: {clip_id}")

            clip = VideoFileClip(str(clip_path))

            # Apply trim points if specified
            if clip_id in trim_points:
                trim = trim_points[clip_id]
                in_point = trim.get("in", 0)
                out_point = trim.get("out", clip.duration)
                speed = trim.get("speed", 1.0)
                print(f"Trimming {clip_id}: {in_point:.1f}s - {out_point:.1f}s")
                clip = clip.subclipped(in_point, min(out_point, clip.duration))

                # Apply speed if not 1.0 (pitch-preserved)
                if speed != 1.0:
                    print(f"  Applying {speed}x speed (pitch-preserved)")
                    clip.close()

                    import subprocess
                    import tempfile
                    temp_speed_path = Path(tempfile.gettempdir()) / f"_speed_{clip_id}.mp4"

                    subprocess.run([
                        FFMPEG_PATH, "-y", "-i", str(clip_path),
                        "-ss", str(in_point), "-to", str(out_point),
                        "-filter_complex",
                        f"[0:v]setpts={1/speed}*PTS[v];[0:a]atempo={speed}[a]",
                        "-map", "[v]", "-map", "[a]",
                        "-c:v", "libx264", "-preset", "ultrafast", "-threads", "8",
                        "-c:a", "aac",
                        str(temp_speed_path)
                    ], capture_output=True)

                    clip = VideoFileClip(str(temp_speed_path))

            w, h = clip.size
            scale = max(target_w / w, target_h / h)
            clip = clip.resized(scale)
            w, h = clip.size

            x1 = (w - target_w) // 2
            y1 = (h - target_h) // 2
            clip = clip.cropped(x1=max(0, x1), y1=max(0, y1), width=target_w, height=target_h)
            video_clips.append(clip)

        _stitch_status["progress"] = 70
        print("Concatenating clips...")

        # Apply crossfade if enabled
        if crossfade_duration > 0 and len(video_clips) > 1:
            print(f"Applying {crossfade_duration}s crossfade...")
            faded_clips = []
            for i, clip in enumerate(video_clips):
                if i == 0:
                    clip = clip.with_effects([CrossFadeOut(crossfade_duration)])
                elif i == len(video_clips) - 1:
                    clip = clip.with_effects([CrossFadeIn(crossfade_duration)])
                else:
                    clip = clip.with_effects([CrossFadeIn(crossfade_duration), CrossFadeOut(crossfade_duration)])
                faded_clips.append(clip)
            final = concatenate_videoclips(faded_clips, padding=-crossfade_duration, method="compose")
        else:
            final = concatenate_videoclips(video_clips, method="compose")

        _stitch_status["progress"] = 80
        print("Writing final video...")

        final.write_videofile(str(output_path), codec="libx264", audio_codec="aac", fps=30, preset="ultrafast", threads=8)

        # Cleanup
        for c in video_clips:
            c.close()
        final.close()

        _stitch_status["progress"] = 95

        if cleanup:
            print("Cleaning up video...")
            from steps.video_cleanup import cleanup_video
            cleanup_video(output_path, cleaned_path)

        final_path = cleaned_path if cleanup and cleaned_path.exists() else output_path
        final_url = "/final/stitched_clean.mp4" if cleanup and cleaned_path.exists() else "/final/stitched.mp4"

        _stitch_status["status"] = "complete"
        _stitch_status["progress"] = 100
        _stitch_status["result"] = {
            "status": "success",
            "path": str(final_path),
            "url": final_url,
            "clips_count": len(clips),
            "cleaned": cleanup and cleaned_path.exists()
        }
        print(f"Stitch complete: {final_path}")

    except Exception as e:
        print(f"Stitch error: {e}")
        _stitch_status["status"] = "error"
        _stitch_status["error"] = str(e)


@app.post("/api/clips/stitch")
async def stitch_clips(req: StitchRequest = StitchRequest(), background_tasks: BackgroundTasks = None):
    """Stitch all clips together into one video using moviepy, with optional trim points.

    Returns immediately with status 'processing', poll /api/clips/stitch/status for progress.
    """
    global _stitch_status
    from steps.video_gen import list_clips
    import threading

    clips = list_clips()
    if not clips:
        raise HTTPException(status_code=400, detail="No clips to stitch")

    # Check if already processing
    if _stitch_status["status"] == "processing":
        return {"status": "already_processing", "progress": _stitch_status["progress"]}

    # Reset status
    _stitch_status = {"status": "starting", "progress": 0, "error": None, "result": None, "clips_count": len(clips)}

    # Run stitch in background thread
    thread = threading.Thread(
        target=_run_stitch_background,
        args=(clips, req.trim_points, req.crossfade, req.cleanup)
    )
    thread.start()

    print(f"Started background stitch of {len(clips)} clips with {len(req.trim_points)} trim points")

    return {
        "status": "processing",
        "message": "Stitch started in background",
        "clips_count": len(clips),
        "poll_url": "/api/clips/stitch/status"
    }


@app.get("/api/clips/instructions/{script_id}/{avatar_id}")
async def get_manual_instructions(script_id: str, avatar_id: str):
    """Get manual Google Flow instructions for video generation."""
    from steps.script_gen import load_script
    from steps.video_gen import manual_flow_instructions

    script_path = Config.SCRIPTS_DIR / f"{script_id}.json"
    if not script_path.exists():
        raise HTTPException(status_code=404, detail="Script not found")

    avatar_path = Config.AVATAR_OUTPUT_DIR / f"{avatar_id}.png"
    if not avatar_path.exists():
        avatar_path = Config.AVATARS_DIR / f"{avatar_id}.png"

    script = load_script(str(script_path))
    instructions = manual_flow_instructions(script["scenes"], avatar_path)

    return {"instructions": instructions}


# ─── Voice ────────────────────────────────────────────────────────────────────

@app.get("/api/voices")
async def list_voices():
    """List available ElevenLabs voices from the API."""
    import requests

    try:
        # Direct API call - often works even with limited API key permissions
        response = requests.get(
            "https://api.elevenlabs.io/v1/voices",
            headers={"xi-api-key": Config.ELEVENLABS_API_KEY},
            timeout=10,
        )

        if response.status_code == 200:
            data = response.json()
            voices = []

            for voice in data.get("voices", []):
                labels = voice.get("labels", {})
                accent = labels.get("accent", "")
                description = labels.get("description", "")
                use_case = labels.get("use_case", "")
                gender = labels.get("gender", "")

                style = " & ".join(filter(None, [accent, description, use_case])) or "General"

                voices.append({
                    "id": voice["voice_id"],
                    "name": voice["name"],
                    "gender": gender[:1].upper() if gender else "",
                    "style": style[:50],
                    "category": voice.get("category", "premade"),
                    "preview_url": voice.get("preview_url", ""),
                })

            # Sort: cloned voices first, then by name
            voices.sort(key=lambda v: (0 if v["category"] == "cloned" else 1, v["name"]))

            return {"voices": voices}

        else:
            print(f"ElevenLabs API error: {response.status_code} - {response.text[:200]}")

    except Exception as e:
        print(f"Failed to fetch ElevenLabs voices: {e}")

    # Fallback to default voices
    return {
        "voices": [
            {"id": "21m00Tcm4TlvDq8ikWAM", "name": "Rachel", "gender": "F", "style": "Warm & Conversational"},
            {"id": "EXAVITQu4vr4xnSDxMaL", "name": "Sarah", "gender": "F", "style": "Soft & Authoritative"},
            {"id": "XB0fDUnXU5powFXDhCwa", "name": "Charlotte", "gender": "F", "style": "Seductive & Calm"},
            {"id": "pFZP5JQG7iQjIQuC4Bku", "name": "Lily", "gender": "F", "style": "British & Warm"},
            {"id": "onwK4e9ZLuTAKqWW03F9", "name": "Daniel", "gender": "M", "style": "British & Authoritative"},
            {"id": "N2lVS1w4EtoT3dr4eOWO", "name": "Callum", "gender": "M", "style": "American & Intense"},
            {"id": "jBpfuIE2acCO8z3wKNLl", "name": "Gigi", "gender": "F", "style": "Animated & Expressive"},
            {"id": "ThT5KcBeYPX3keUQqHPh", "name": "Dorothy", "gender": "F", "style": "British & Pleasant"},
            {"id": "AZnzlk1XvdvUeBnXmlld", "name": "Domi", "gender": "F", "style": "Strong & Confident"},
            {"id": "MF3mGyEYCl7XYWbV9V6O", "name": "Elli", "gender": "F", "style": "Emotional & Soft"},
            {"id": "TxGEqnHWrfWFTfGW9XjX", "name": "Josh", "gender": "M", "style": "Deep & Conversational"},
            {"id": "VR6AewLTigWG4xSOukaG", "name": "Arnold", "gender": "M", "style": "Crisp & Bold"},
            {"id": "pNInz6obpgDQGcFmaJgB", "name": "Adam", "gender": "M", "style": "Deep & Narrative"},
            {"id": "yoZ06aMxZJJ28mfd3POQ", "name": "Sam", "gender": "M", "style": "Dynamic & Raspy"},
        ]
    }


@app.get("/api/voice/preview/{voice_id}")
async def preview_voice(voice_id: str):
    """Generate a short TTS preview of an ElevenLabs voice."""
    from steps.voice_fix import generate_voice as gen_voice

    preview_text = "Hi, I'm a health expert. Here's what you need to know about your wellness journey."
    output_path = Config.FINAL_DIR / f"preview_{voice_id[:8]}.mp3"

    # Check if preview already exists
    if output_path.exists():
        return FileResponse(output_path, media_type="audio/mpeg", filename=f"preview_{voice_id[:8]}.mp3")

    result = gen_voice(preview_text, voice_id, output_path)
    if result and result.exists():
        return FileResponse(result, media_type="audio/mpeg", filename=f"preview_{voice_id[:8]}.mp3")

    raise HTTPException(status_code=500, detail="Failed to generate voice preview")


@app.post("/api/voice/generate")
async def generate_voice(req: VoiceRequest):
    """Generate voiceover using ElevenLabs."""
    from steps.script_gen import load_script
    from steps.voice_fix import generate_full_voiceover, generate_voice

    script_path = Config.SCRIPTS_DIR / f"{req.script_id}.json"
    if not script_path.exists():
        raise HTTPException(status_code=404, detail="Script not found")

    script = load_script(str(script_path))

    try:
        if req.full_voiceover:
            path = generate_full_voiceover(script["scenes"], req.voice_id)
            if path:
                return {"path": str(path), "url": f"/output/clips/{path.name}"}
        else:
            # Generate for specific scene
            scene = next(
                (s for s in script["scenes"] if s["scene_number"] == req.scene_number),
                None
            )
            if not scene:
                raise HTTPException(status_code=404, detail="Scene not found")

            path = generate_voice(
                scene["dialogue"],
                req.voice_id,
                Config.CLIPS_DIR / f"voice_scene_{req.scene_number:02d}.mp3"
            )
            if path:
                return {"path": str(path), "url": f"/output/clips/{path.name}"}

        raise HTTPException(status_code=500, detail="Voice generation failed")

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class VoiceConvertRequest(BaseModel):
    video_path: str  # Path to video file (e.g., "/final/stitched.mp4")
    voice_id: str = "21m00Tcm4TlvDq8ikWAM"  # Rachel


@app.post("/api/voice/convert")
async def convert_voice(req: VoiceConvertRequest):
    """Convert video's voice using ElevenLabs speech-to-speech.

    This extracts the audio, runs it through ElevenLabs voice conversion,
    and replaces the video's audio with the converted version.
    Preserves lip sync timing while making voice more consistent and natural.
    """
    import asyncio
    from concurrent.futures import ThreadPoolExecutor
    from steps.voice_fix import extract_audio, voice_change, replace_audio

    # Strip query string (e.g., ?t=12345 cache buster)
    video_path_clean = req.video_path.split('?')[0]

    # Resolve path
    if video_path_clean.startswith("/final/"):
        video_path = Config.FINAL_DIR / video_path_clean.replace("/final/", "")
    elif video_path_clean.startswith("/output/"):
        video_path = Config.OUTPUT_DIR / video_path_clean.replace("/output/", "")
    else:
        video_path = Path(video_path_clean)

    if not video_path.exists():
        raise HTTPException(status_code=404, detail=f"Video not found: {video_path}")

    def do_convert():
        # 1. Extract audio from video
        audio_path = Config.FINAL_DIR / "temp_audio.wav"
        print(f"Extracting audio from {video_path}...")
        extract_audio(video_path, audio_path)

        if not audio_path.exists():
            return None, "Failed to extract audio"

        # 2. Convert voice using ElevenLabs speech-to-speech
        converted_path = Config.FINAL_DIR / "converted_voice.mp3"
        print(f"Converting voice with ElevenLabs (voice_id: {req.voice_id})...")
        result = voice_change(audio_path, req.voice_id, converted_path)

        if not result or not converted_path.exists():
            return None, "Voice conversion failed - check ElevenLabs API key"

        # 3. Replace audio in video
        output_path = Config.FINAL_DIR / f"{video_path.stem}_voiced.mp4"
        print(f"Replacing audio in video...")
        final = replace_audio(video_path, converted_path, output_path)

        # Cleanup temp files
        audio_path.unlink(missing_ok=True)
        converted_path.unlink(missing_ok=True)

        if final and final.exists():
            return final, None
        return None, "Failed to replace audio"

    loop = asyncio.get_event_loop()
    with ThreadPoolExecutor() as executor:
        result_path, error = await loop.run_in_executor(executor, do_convert)

    if error:
        raise HTTPException(status_code=500, detail=error)

    return {
        "status": "success",
        "path": str(result_path),
        "url": f"/final/{result_path.name}",
    }


class SpeedRequest(BaseModel):
    video_path: str
    speed: float = 1.25  # Default 1.25x speed


@app.post("/api/video/speed")
async def speed_up_video(req: SpeedRequest):
    """Speed up video while maintaining audio pitch."""
    import asyncio
    from concurrent.futures import ThreadPoolExecutor
    from steps.voice_fix import FFMPEG_PATH

    # Resolve path
    if req.video_path.startswith("/final/"):
        video_path = Config.FINAL_DIR / req.video_path.replace("/final/", "")
    elif req.video_path.startswith("/output/"):
        video_path = Config.OUTPUT_DIR / req.video_path.replace("/output/", "")
    else:
        video_path = Path(req.video_path)

    if not video_path.exists():
        raise HTTPException(status_code=404, detail=f"Video not found: {video_path}")

    def do_speed():
        import subprocess
        output_path = Config.FINAL_DIR / f"{video_path.stem}_{req.speed}x.mp4"

        # Speed up video and audio with pitch correction
        # atempo filter only accepts 0.5-2.0, so we use it directly for 1.25x
        result = subprocess.run(
            [
                FFMPEG_PATH, "-y",
                "-i", str(video_path),
                "-filter_complex",
                f"[0:v]setpts={1/req.speed}*PTS[v];[0:a]atempo={req.speed}[a]",
                "-map", "[v]",
                "-map", "[a]",
                "-c:v", "libx264",
                "-preset", "fast",
                "-crf", "23",
                "-c:a", "aac",
                "-b:a", "128k",
                "-movflags", "+faststart",
                str(output_path),
            ],
            capture_output=True,
        )

        if output_path.exists():
            return output_path, None
        return None, f"Failed to speed up video: {result.stderr.decode()}"

    loop = asyncio.get_event_loop()
    with ThreadPoolExecutor() as executor:
        result_path, error = await loop.run_in_executor(executor, do_speed)

    if error:
        raise HTTPException(status_code=500, detail=error)

    return {
        "status": "success",
        "path": str(result_path),
        "url": f"/final/{result_path.name}",
        "speed": req.speed,
    }


# ─── Stitch & Finalize ────────────────────────────────────────────────────────

@app.post("/api/stitch")
async def stitch_video(req: StitchRequest):
    """Stitch clips and finalize video."""
    from steps.video_gen import list_clips
    from steps.stitcher import stitch_clips, replace_full_audio, overlay_audio
    from steps.captions import burn_captions, generate_captions_from_script

    clips = list_clips()
    if not clips:
        raise HTTPException(status_code=400, detail="No clips to stitch")

    try:
        # Stitch clips
        stitched = stitch_clips(clips, transition=req.transition)

        # Add voiceover if provided
        if req.voiceover_path:
            voiceover = Path(req.voiceover_path)
            if voiceover.exists():
                stitched = replace_full_audio(stitched, voiceover)

        # Add music if provided
        if req.music_path:
            music = Path(req.music_path)
            if music.exists():
                stitched = overlay_audio(stitched, music, mix_volume=0.15)

        # Add captions
        if req.add_captions and req.script_id:
            script_path = Config.SCRIPTS_DIR / f"{req.script_id}.json"
            if script_path.exists():
                from steps.script_gen import load_script
                script = load_script(str(script_path))
                srt = generate_captions_from_script(script)
                stitched = burn_captions(stitched, srt_path=srt, style=req.caption_style)

        # Copy to final
        final_path = Config.FINAL_DIR / "final_ad.mp4"
        if stitched and Path(stitched).exists():
            shutil.copy2(stitched, final_path)
            return {
                "path": str(final_path),
                "url": f"/output/final/{final_path.name}",
                "size_mb": final_path.stat().st_size / (1024 * 1024),
            }

        raise HTTPException(status_code=500, detail="Stitching failed")

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/final")
async def list_final():
    """List final videos."""
    finals = []
    for f in Config.FINAL_DIR.glob("*.mp4"):
        finals.append({
            "id": f.stem,
            "name": f.name,
            "size_mb": f.stat().st_size / (1024 * 1024),
            "url": f"/output/final/{f.name}",
        })
    return {"finals": finals}


@app.get("/api/download/{video_id}")
async def download_video(video_id: str):
    """Download final video."""
    path = Config.FINAL_DIR / f"{video_id}.mp4"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Video not found")
    return FileResponse(path, media_type="video/mp4", filename=path.name)


# ─── B-Roll ───────────────────────────────────────────────────────────────────

@app.get("/api/broll/prompts/{script_id}")
async def get_broll_prompts(script_id: str, brand_id: Optional[str] = None):
    """Get B-roll generation prompts."""
    from steps.script_gen import load_script
    from steps.broll_gen import generate_broll_prompts

    script_path = Config.SCRIPTS_DIR / f"{script_id}.json"
    if not script_path.exists():
        raise HTTPException(status_code=404, detail="Script not found")

    script = load_script(str(script_path))

    brand_config = None
    if brand_id:
        brand_path = Config.BRANDS_DIR / f"{brand_id}.json"
        if brand_path.exists():
            with open(brand_path) as f:
                brand_config = json.load(f)

    prompts = generate_broll_prompts(script, brand_config)
    return {"prompts": prompts}


# ─── Video Trimming ──────────────────────────────────────────────────────────

class TrimRequest(BaseModel):
    video_path: str  # Path to source video (e.g., "stitched.mp4")
    cuts: list[tuple[float, float]]  # List of (start, end) times to REMOVE


@app.post("/api/video/trim")
async def trim_video(request: TrimRequest):
    """
    Remove specific time ranges from a video.

    Example: To remove zooms at 6-7s, 23-24s, and 38-39s:
    {
        "video_path": "stitched.mp4",
        "cuts": [[6.0, 7.0], [23.0, 24.0], [38.0, 39.0]]
    }
    """
    from moviepy import VideoFileClip, concatenate_videoclips

    # Find the source video
    source = Config.FINAL_DIR / request.video_path
    if not source.exists():
        raise HTTPException(status_code=404, detail=f"Video not found: {request.video_path}")

    try:
        video = VideoFileClip(str(source))
        duration = video.duration

        # Sort cuts by start time
        cuts = sorted(request.cuts, key=lambda x: x[0])

        # Build list of segments to KEEP
        segments = []
        current_time = 0.0

        for cut_start, cut_end in cuts:
            # Validate cut times
            cut_start = max(0, min(cut_start, duration))
            cut_end = max(cut_start, min(cut_end, duration))

            # Keep the segment before this cut
            if current_time < cut_start:
                segments.append((current_time, cut_start))

            current_time = cut_end

        # Keep the segment after the last cut
        if current_time < duration:
            segments.append((current_time, duration))

        if not segments:
            video.close()
            raise HTTPException(status_code=400, detail="No video remaining after cuts")

        # Extract and concatenate kept segments
        clips = []
        for start, end in segments:
            clips.append(video.subclipped(start, end))

        final = concatenate_videoclips(clips, method="compose")

        # Generate output filename
        output_name = f"trimmed_{source.stem}.mp4"
        output_path = Config.FINAL_DIR / output_name

        final.write_videofile(
            str(output_path),
            codec="libx264",
            audio_codec="aac",
            fps=30,
            logger=None
        )

        # Cleanup
        for clip in clips:
            clip.close()
        final.close()
        video.close()

        return {
            "success": True,
            "output": output_name,
            "url": f"/final/{output_name}",
            "original_duration": duration,
            "new_duration": sum(end - start for start, end in segments),
            "segments_kept": segments,
            "cuts_removed": cuts
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ─── Captions ─────────────────────────────────────────────────────────────────

class TranscribeRequest(BaseModel):
    video_path: str  # e.g., "stitched.mp4" or "trimmed_stitched.mp4"


class CaptionSegment(BaseModel):
    index: int
    start: float
    end: float
    text: str


class SaveCaptionsRequest(BaseModel):
    video_path: str
    captions: list[CaptionSegment]
    style: str = "bold"  # bold, minimal, highlight


@app.post("/api/captions/transcribe")
async def transcribe_video(request: TranscribeRequest):
    """Transcribe video audio using Whisper and return word-level timestamps."""
    import asyncio
    from concurrent.futures import ThreadPoolExecutor

    source = Config.FINAL_DIR / request.video_path
    if not source.exists():
        raise HTTPException(status_code=404, detail=f"Video not found: {request.video_path}")

    def do_transcribe():
        from steps.captions import transcribe, words_to_srt
        import json

        # Get word-level transcription
        words = transcribe(source)
        if not words:
            return None, None, None

        # Convert numpy types to Python types for JSON serialization
        clean_words = []
        for w in words:
            clean_words.append({
                "word": w["word"],
                "start": float(w["start"]),
                "end": float(w["end"]),
            })

        # Group into caption segments (3 words per segment)
        segments = []
        words_per_segment = 3
        for i in range(0, len(clean_words), words_per_segment):
            group = clean_words[i:i + words_per_segment]
            if group:
                segments.append({
                    "index": len(segments),
                    "start": group[0]["start"],
                    "end": group[-1]["end"],
                    "text": " ".join(w["word"] for w in group).strip().upper(),
                })

        # Save words JSON for viral style
        words_path = source.with_suffix(".words.json")
        with open(words_path, "w") as f:
            json.dump(clean_words, f)

        # Also save SRT for reference
        srt_content = words_to_srt(clean_words)
        srt_path = source.with_suffix(".srt")
        with open(srt_path, "w") as f:
            f.write(srt_content)

        return segments, str(srt_path), clean_words

    try:
        loop = asyncio.get_event_loop()
        with ThreadPoolExecutor() as executor:
            segments, srt_path, words = await loop.run_in_executor(executor, do_transcribe)

        if segments is None:
            raise HTTPException(status_code=500, detail="Transcription failed - Whisper not installed or no audio")

        return {
            "success": True,
            "segments": segments,
            "words": words,  # Raw word-level data for viral style
            "srt_path": srt_path,
            "total_segments": len(segments),
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/captions/save")
async def save_captions(request: SaveCaptionsRequest):
    """Save edited captions as SRT file."""
    source = Config.FINAL_DIR / request.video_path
    if not source.exists():
        raise HTTPException(status_code=404, detail=f"Video not found: {request.video_path}")

    def seconds_to_srt_time(seconds: float) -> str:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millis = int((seconds % 1) * 1000)
        return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"

    # Build SRT content from captions
    srt_lines = []
    for i, cap in enumerate(request.captions):
        srt_lines.append(str(i + 1))
        srt_lines.append(f"{seconds_to_srt_time(cap.start)} --> {seconds_to_srt_time(cap.end)}")
        srt_lines.append(cap.text.upper())
        srt_lines.append("")

    srt_content = "\n".join(srt_lines)
    srt_path = source.with_suffix(".srt")

    with open(srt_path, "w") as f:
        f.write(srt_content)

    return {
        "success": True,
        "srt_path": str(srt_path),
        "captions_count": len(request.captions),
    }


@app.post("/api/captions/burn")
async def burn_captions_endpoint(request: SaveCaptionsRequest):
    """Save captions and burn them into the video."""
    import asyncio
    import json
    from concurrent.futures import ThreadPoolExecutor

    source = Config.FINAL_DIR / request.video_path
    if not source.exists():
        raise HTTPException(status_code=404, detail=f"Video not found: {request.video_path}")

    def do_burn():
        from steps.captions import burn_captions as burn_captions_fn, burn_captions_viral

        output_path = Config.FINAL_DIR / f"{source.stem}_captioned.mp4"

        # Viral style uses word-level highlighting
        if request.style == "viral":
            words_path = source.with_suffix(".words.json")
            if words_path.exists():
                with open(words_path) as f:
                    words = json.load(f)
                result = burn_captions_viral(
                    video_path=source,
                    words=words,
                    output_path=output_path,
                    words_per_line=3,
                )
                return result
            else:
                # Fallback to regular if no words file
                pass

        # Regular SRT-based captions
        # Save captions as SRT first
        def seconds_to_srt_time(seconds: float) -> str:
            hours = int(seconds // 3600)
            minutes = int((seconds % 3600) // 60)
            secs = int(seconds % 60)
            millis = int((seconds % 1) * 1000)
            return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"

        srt_lines = []
        for i, cap in enumerate(request.captions):
            srt_lines.append(str(i + 1))
            srt_lines.append(f"{seconds_to_srt_time(cap.start)} --> {seconds_to_srt_time(cap.end)}")
            srt_lines.append(cap.text.upper())
            srt_lines.append("")

        srt_path = source.with_suffix(".srt")
        with open(srt_path, "w") as f:
            f.write("\n".join(srt_lines))

        result = burn_captions_fn(
            video_path=source,
            srt_path=srt_path,
            output_path=output_path,
            style=request.style,
        )
        return result

    try:
        loop = asyncio.get_event_loop()
        with ThreadPoolExecutor() as executor:
            output_path = await loop.run_in_executor(executor, do_burn)

        if output_path and output_path.exists():
            return {
                "success": True,
                "output": output_path.name,
                "url": f"/final/{output_path.name}",
                "style": request.style,
            }

        raise HTTPException(status_code=500, detail="Failed to burn captions")

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ─── Music ────────────────────────────────────────────────────────────────────

class AddMusicRequest(BaseModel):
    video_path: str
    music_path: str
    volume: float = 0.2  # Music volume (0.0 - 1.0)


@app.post("/api/video/add-music")
async def add_music_to_video(request: AddMusicRequest):
    """Add background music to a video."""
    import asyncio
    from concurrent.futures import ThreadPoolExecutor

    video = Config.FINAL_DIR / request.video_path
    if not video.exists():
        raise HTTPException(status_code=404, detail=f"Video not found: {request.video_path}")

    music = Path(request.music_path)
    if not music.exists():
        raise HTTPException(status_code=404, detail=f"Music not found: {request.music_path}")

    def do_add_music():
        from steps.stitcher import overlay_audio

        output_path = Config.FINAL_DIR / f"{video.stem}_with_music.mp4"
        result = overlay_audio(
            video_path=video,
            audio_path=music,
            output_path=output_path,
            mix_volume=request.volume,
        )
        return result

    try:
        loop = asyncio.get_event_loop()
        with ThreadPoolExecutor() as executor:
            output_path = await loop.run_in_executor(executor, do_add_music)

        if output_path and output_path.exists():
            return {
                "success": True,
                "output": output_path.name,
                "url": f"/final/{output_path.name}",
            }

        raise HTTPException(status_code=500, detail="Failed to add music")

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/music/upload")
async def upload_music(file: UploadFile = File(...)):
    """Upload a music file."""
    Config.ensure_dirs()
    filename = file.filename or "music.mp3"
    music_dir = Config.OUTPUT_DIR / "music"
    music_dir.mkdir(exist_ok=True)
    path = music_dir / filename
    with open(path, "wb") as f:
        shutil.copyfileobj(file.file, f)
    return {"path": str(path), "name": filename}


@app.post("/api/video/upload")
async def upload_video(file: UploadFile = File(...)):
    """Upload a video file for finalization."""
    Config.ensure_dirs()
    filename = file.filename or "uploaded.mp4"
    # Save to final directory
    path = Config.FINAL_DIR / filename
    with open(path, "wb") as f:
        shutil.copyfileobj(file.file, f)
    return {
        "path": str(path),
        "name": filename,
        "url": f"/final/{filename}",
    }


@app.post("/api/logo/upload")
async def upload_logo(file: UploadFile = File(...)):
    """Upload a logo image for overlay."""
    Config.ensure_dirs()
    logo_dir = Config.OUTPUT_DIR / "logos"
    logo_dir.mkdir(exist_ok=True)

    filename = file.filename or "logo.png"
    path = logo_dir / filename
    with open(path, "wb") as f:
        shutil.copyfileobj(file.file, f)
    return {
        "path": str(path),
        "name": filename,
        "url": f"/output/logos/{filename}",
    }


@app.get("/api/logos")
async def list_logos():
    """List uploaded logos."""
    logo_dir = Config.OUTPUT_DIR / "logos"
    if not logo_dir.exists():
        return {"logos": []}

    logos = []
    for ext in ["*.png", "*.jpg", "*.jpeg", "*.webp"]:
        for f in logo_dir.glob(ext):
            logos.append({
                "name": f.name,
                "path": str(f),
                "url": f"/output/logos/{f.name}",
            })
    return {"logos": logos}


class LogoOverlayRequest(BaseModel):
    video_path: str
    logo_path: str
    position: str = "top-right"  # top-left, top-right, bottom-left, bottom-right
    size: int = 80  # Logo width in pixels
    margin: int = 20  # Margin from edge


@app.post("/api/video/add-logo")
async def add_logo_to_video(req: LogoOverlayRequest):
    """Add a logo overlay to video."""
    import asyncio
    from concurrent.futures import ThreadPoolExecutor
    from steps.voice_fix import FFMPEG_PATH

    # Resolve video path
    video_path = Config.FINAL_DIR / req.video_path
    if not video_path.exists():
        raise HTTPException(status_code=404, detail=f"Video not found: {req.video_path}")

    logo_path = Path(req.logo_path)
    if not logo_path.exists():
        raise HTTPException(status_code=404, detail=f"Logo not found: {req.logo_path}")

    def do_overlay():
        import subprocess
        output_path = Config.FINAL_DIR / f"{video_path.stem}_logo.mp4"

        # Position mapping for ffmpeg overlay filter
        # Format: overlay=x:y
        position_map = {
            "top-left": f"overlay={req.margin}:{req.margin}",
            "top-right": f"overlay=main_w-overlay_w-{req.margin}:{req.margin}",
            "bottom-left": f"overlay={req.margin}:main_h-overlay_h-{req.margin}",
            "bottom-right": f"overlay=main_w-overlay_w-{req.margin}:main_h-overlay_h-{req.margin}",
        }

        overlay_pos = position_map.get(req.position, position_map["top-right"])

        result = subprocess.run(
            [
                FFMPEG_PATH, "-y",
                "-i", str(video_path),
                "-i", str(logo_path),
                "-filter_complex",
                f"[1:v]scale={req.size}:-1[logo];[0:v][logo]{overlay_pos}",
                "-c:a", "copy",
                "-c:v", "libx264",
                "-preset", "fast",
                "-crf", "23",
                "-movflags", "+faststart",
                str(output_path),
            ],
            capture_output=True,
        )

        if output_path.exists():
            return output_path, None
        return None, f"Failed to add logo: {result.stderr.decode()}"

    loop = asyncio.get_event_loop()
    with ThreadPoolExecutor() as executor:
        result_path, error = await loop.run_in_executor(executor, do_overlay)

    if error:
        raise HTTPException(status_code=500, detail=error)

    return {
        "status": "success",
        "path": str(result_path),
        "url": f"/final/{result_path.name}",
        "output": result_path.name,
    }


# ─── Full Ad Generation Pipeline ───────────────────────────────────────────────

# Track full ad generation pipelines
_ad_pipelines = {}


@app.post("/api/ads/generate")
async def generate_ad_pipeline(
    file: UploadFile = File(...),
    brand_id: str = "unknown",
    max_concurrent: int = 8,
):
    """Full ad generation pipeline from script upload to video clips.

    Steps:
    1. Parse script (Word/PDF) -> extract creator + scenes
    2. Generate avatar via Nano Banana Pro
    3. Split scenes -> expanded clips
    4. Submit all Kling jobs in parallel (5-8)
    5. Return pipeline tracking ID

    Poll via /api/ads/status/{pipeline_id}
    """
    import threading
    import hashlib
    import time as time_module
    from steps.script_parser import parse_script_file, save_parsed_script
    from steps.avatar_gen import generate_avatar_from_spec
    from steps.video_gen import (
        expand_scenes_with_splits,
        create_pipeline_job,
        run_pipeline_async,
    )

    Config.ensure_dirs()

    # Generate pipeline ID
    pipeline_id = hashlib.md5(
        f"{brand_id}_{file.filename}_{time_module.time()}".encode()
    ).hexdigest()[:12]

    # Initialize pipeline status
    _ad_pipelines[pipeline_id] = {
        "pipeline_id": pipeline_id,
        "brand_id": brand_id,
        "status": "started",
        "stage": "uploading",
        "progress": 0,
        "script_id": None,
        "creator_spec": None,
        "avatar_id": None,
        "clips_pipeline_id": None,
        "total_clips": 0,
        "clips_completed": 0,
        "errors": [],
        "created_at": time_module.time(),
    }

    # Save uploaded file
    filename = file.filename or "uploaded_script"
    temp_path = Config.OUTPUT_DIR / f"temp_{filename}"
    with open(temp_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    def run_full_pipeline():
        try:
            # Stage 1: Parse script
            _ad_pipelines[pipeline_id]["stage"] = "parsing_script"
            _ad_pipelines[pipeline_id]["progress"] = 10

            parsed = parse_script_file(temp_path)
            script_path = save_parsed_script(parsed, brand_id)

            with open(script_path) as f:
                script = json.load(f)

            _ad_pipelines[pipeline_id]["script_id"] = script["id"]
            _ad_pipelines[pipeline_id]["creator_spec"] = parsed.get("creator", {})
            _ad_pipelines[pipeline_id]["progress"] = 20

            # Clear old clips
            for old_clip in Config.CLIPS_DIR.glob("*.mp4"):
                old_clip.unlink()

            # Stage 2: Generate avatar
            _ad_pipelines[pipeline_id]["stage"] = "generating_avatar"
            _ad_pipelines[pipeline_id]["progress"] = 30

            creator_spec = parsed.get("creator", {})
            avatar_paths = generate_avatar_from_spec(
                creator_spec=creator_spec,
                num_variants=1,  # Just one for pipeline
                prefer_kie=True,
            )

            if not avatar_paths:
                raise Exception("Avatar generation failed")

            avatar_path = avatar_paths[0]
            _ad_pipelines[pipeline_id]["avatar_id"] = avatar_path.stem
            _ad_pipelines[pipeline_id]["progress"] = 50

            # Stage 3: Expand scenes
            _ad_pipelines[pipeline_id]["stage"] = "preparing_clips"
            scenes = script["scenes"]
            expanded_clips = expand_scenes_with_splits(scenes)
            _ad_pipelines[pipeline_id]["total_clips"] = len(expanded_clips)
            _ad_pipelines[pipeline_id]["progress"] = 55

            # Stage 4: Generate clips in parallel
            _ad_pipelines[pipeline_id]["stage"] = "generating_clips"

            clips_pipeline_id = create_pipeline_job(script["id"], avatar_path, expanded_clips)
            _ad_pipelines[pipeline_id]["clips_pipeline_id"] = clips_pipeline_id

            # Run async clip generation
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                loop.run_until_complete(
                    run_pipeline_async(clips_pipeline_id, expanded_clips, avatar_path, max_concurrent)
                )
            finally:
                loop.close()

            # Get final clip status
            from steps.video_gen import get_pipeline_status
            clips_status = get_pipeline_status(clips_pipeline_id)

            if clips_status:
                _ad_pipelines[pipeline_id]["clips_completed"] = clips_status.get("clips_completed", 0)
                if clips_status.get("errors"):
                    _ad_pipelines[pipeline_id]["errors"].extend(clips_status["errors"])

            _ad_pipelines[pipeline_id]["stage"] = "complete"
            _ad_pipelines[pipeline_id]["status"] = "complete"
            _ad_pipelines[pipeline_id]["progress"] = 100

        except Exception as e:
            _ad_pipelines[pipeline_id]["status"] = "error"
            _ad_pipelines[pipeline_id]["errors"].append({"error": str(e)})

        finally:
            # Cleanup temp file
            temp_path.unlink(missing_ok=True)

    # Run in background thread
    thread = threading.Thread(target=run_full_pipeline)
    thread.start()

    return {
        "pipeline_id": pipeline_id,
        "status": "started",
        "poll_url": f"/api/ads/status/{pipeline_id}",
    }


@app.get("/api/ads/status/{pipeline_id}")
async def get_ad_pipeline_status(pipeline_id: str):
    """Get status of a full ad generation pipeline.

    Returns: {stage, progress, clips_completed, errors}
    """
    if pipeline_id not in _ad_pipelines:
        raise HTTPException(status_code=404, detail="Pipeline not found")

    status = _ad_pipelines[pipeline_id].copy()

    # If clips are generating, get detailed status
    if status.get("clips_pipeline_id"):
        from steps.video_gen import get_pipeline_status
        clips_status = get_pipeline_status(status["clips_pipeline_id"])
        if clips_status:
            status["clips_status"] = clips_status
            status["clips_completed"] = clips_status.get("clips_completed", 0)
            status["clips_failed"] = clips_status.get("clips_failed", 0)

            # Update progress based on clips
            if status["stage"] == "generating_clips" and status["total_clips"] > 0:
                clip_progress = (status["clips_completed"] / status["total_clips"]) * 45
                status["progress"] = 55 + int(clip_progress)

    return status


# ─── Animated Avatar Pipeline ──────────────────────────────────────────────────

class AnimatedPipelineRequest(BaseModel):
    script_id: str
    avatar_id: Optional[str] = None  # Use existing avatar
    avatar_spec: Optional[dict] = None  # Or generate new avatar
    voice_id: str = "en-US-Neural2-F"
    broll_provider: str = "kling"
    max_concurrent: int = 5


class TwoPersonPipelineRequest(BaseModel):
    script_id: str
    avatars: dict  # {"Host": {"spec": {...}}, "Doctor": {"spec": {...}}}
    voice_ids: Optional[dict] = None  # {"Host": "voice1", "Doctor": "voice2"}
    broll_provider: str = "kling"
    max_concurrent: int = 5


@app.post("/api/animated/generate")
async def generate_animated_avatar_video(
    req: AnimatedPipelineRequest,
    background_tasks: BackgroundTasks,
):
    """Start animated avatar pipeline.

    Generates lip-synced avatar video with B-roll backgrounds using:
    1. Nano Banana Pro for avatar generation (if spec provided)
    2. HeyGen for lip-sync animation (green screen)
    3. Kling for B-roll background generation
    4. FFmpeg for chroma key compositing
    """
    from steps.animated_pipeline import (
        create_animated_pipeline_job,
        run_animated_pipeline_background,
    )
    from steps.avatar_gen import use_saved_avatar

    # Load script
    script_path = Config.SCRIPTS_DIR / f"{req.script_id}.json"
    if not script_path.exists():
        raise HTTPException(status_code=404, detail=f"Script not found: {req.script_id}")

    with open(script_path) as f:
        script = json.load(f)

    # Resolve avatar
    avatar_path = None
    if req.avatar_id:
        try:
            avatar_path = use_saved_avatar(req.avatar_id)
        except FileNotFoundError:
            # Check output avatars
            for ext in [".png", ".jpg"]:
                p = Config.AVATAR_OUTPUT_DIR / f"{req.avatar_id}{ext}"
                if p.exists():
                    avatar_path = p
                    break
            # Check preapproved avatars
            if not avatar_path:
                for ext in [".png", ".jpg"]:
                    p = Config.AVATAR_OUTPUT_DIR / "preapproved" / f"{req.avatar_id}{ext}"
                    if p.exists():
                        avatar_path = p
                        break
            if not avatar_path:
                raise HTTPException(status_code=404, detail=f"Avatar not found: {req.avatar_id}")

    # Create pipeline job
    pipeline_id = create_animated_pipeline_job(
        script_id=req.script_id,
        avatar_spec=req.avatar_spec,
        avatar_path=avatar_path,
        voice_id=req.voice_id,
        broll_provider=req.broll_provider,
    )

    # Run in background
    background_tasks.add_task(
        run_animated_pipeline_background,
        pipeline_id=pipeline_id,
        script=script,
        avatar_spec=req.avatar_spec,
        avatar_path=avatar_path,
        voice_id=req.voice_id,
        broll_provider=req.broll_provider,
        max_concurrent=req.max_concurrent,
    )

    return {
        "status": "started",
        "pipeline_id": pipeline_id,
        "message": "Animated avatar pipeline started",
    }


@app.get("/api/animated/status/{pipeline_id}")
async def get_animated_status(pipeline_id: str):
    """Poll animated pipeline status."""
    from steps.animated_pipeline import get_animated_pipeline_status

    status = get_animated_pipeline_status(pipeline_id)
    if not status:
        raise HTTPException(status_code=404, detail=f"Pipeline not found: {pipeline_id}")

    return status


@app.get("/api/animated/list")
async def list_animated_pipelines():
    """List all animated pipelines."""
    from steps.animated_pipeline import list_animated_pipelines

    pipelines = list_animated_pipelines()
    return {"pipelines": pipelines}


@app.post("/api/animated/upload-avatar")
async def upload_avatar_to_heygen(avatar_id: str):
    """Upload an existing avatar to HeyGen and cache the talking_photo_id."""
    from steps.heygen_gen import upload_talking_photo
    from steps.avatar_gen import use_saved_avatar

    # Find avatar
    avatar_path = None
    try:
        avatar_path = use_saved_avatar(avatar_id)
    except FileNotFoundError:
        for ext in [".png", ".jpg"]:
            p = Config.AVATAR_OUTPUT_DIR / f"{avatar_id}{ext}"
            if p.exists():
                avatar_path = p
                break
        # Check preapproved avatars
        if not avatar_path:
            for ext in [".png", ".jpg"]:
                p = Config.AVATAR_OUTPUT_DIR / "preapproved" / f"{avatar_id}{ext}"
                if p.exists():
                    avatar_path = p
                    break

    if not avatar_path:
        raise HTTPException(status_code=404, detail=f"Avatar not found: {avatar_id}")

    # Upload to HeyGen
    talking_photo_id = upload_talking_photo(avatar_path)

    if not talking_photo_id:
        raise HTTPException(status_code=500, detail="Failed to upload to HeyGen")

    return {
        "success": True,
        "avatar_id": avatar_id,
        "avatar_path": str(avatar_path),
        "talking_photo_id": talking_photo_id,
    }


@app.post("/api/animated/upload-video")
async def upload_heygen_video(
    file: UploadFile = File(...),
    script_id: str = "uploaded",
):
    """Upload a HeyGen video (or any avatar video) for B-roll compositing.

    Use this when you've generated the avatar video on HeyGen's website
    and want to add B-roll and composite it here.
    """
    Config.ensure_dirs()

    # Create output directory for this script
    output_dir = Config.ANIMATED_DIR / script_id
    output_dir.mkdir(parents=True, exist_ok=True)

    # Save the uploaded video as heygen_full.mp4
    filename = "heygen_full.mp4"
    video_path = output_dir / filename

    with open(video_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    # Get video duration
    from steps.compositor import get_video_duration
    duration = get_video_duration(video_path)

    return {
        "success": True,
        "script_id": script_id,
        "video_path": str(video_path),
        "video_url": f"/animated/{script_id}/{filename}",
        "duration": duration,
        "message": f"Video uploaded ({duration:.1f}s). Ready for B-roll generation.",
    }


@app.get("/api/heygen/voices")
async def list_heygen_voices():
    """List available HeyGen voices."""
    from steps.heygen_gen import list_heygen_voices

    voices = list_heygen_voices()
    return {"voices": voices}


@app.post("/api/heygen/test")
async def test_heygen_api():
    """Test HeyGen API connectivity."""
    from steps.heygen_gen import test_heygen_api

    result = test_heygen_api()
    return result


# ─── Step-by-Step Animated Pipeline ────────────────────────────────────────────

class HeygenVideoRequest(BaseModel):
    script_id: str
    avatar_id: str
    voice_id: str = "pFZP5JQG7iQjIQuC4Bku"  # ElevenLabs Laura


_heygen_jobs = {}


@app.post("/api/animated/heygen-video")
async def generate_heygen_video_step(
    req: HeygenVideoRequest,
    background_tasks: BackgroundTasks,
):
    """Step 1: Generate HeyGen talking video with ElevenLabs voice.

    1. Upload avatar to HeyGen
    2. Generate ElevenLabs audio for all scenes
    3. Generate HeyGen lip-synced video
    4. Returns video path for review
    """
    import hashlib
    import time as time_module
    from steps.heygen_gen import (
        upload_talking_photo,
        generate_elevenlabs_audio,
        upload_audio_for_heygen,
        generate_avatar_video_with_audio,
        batch_scenes_for_heygen,
    )
    from steps.avatar_gen import use_saved_avatar

    # Generate job ID
    job_id = hashlib.md5(f"{req.script_id}_{req.avatar_id}_{time_module.time()}".encode()).hexdigest()[:12]

    # Initialize job status
    _heygen_jobs[job_id] = {
        "job_id": job_id,
        "status": "starting",
        "stage": "loading",
        "progress": 0,
        "script_id": req.script_id,
        "avatar_id": req.avatar_id,
        "talking_photo_id": None,
        "video_path": None,
        "audio_paths": [],
        "errors": [],
    }

    def run_heygen_generation():
        try:
            # Check if HeyGen video already exists - skip regeneration
            output_dir = Config.ANIMATED_DIR / req.script_id
            existing_video = output_dir / "heygen_full.mp4"
            if existing_video.exists() and existing_video.stat().st_size > 1000000:  # >1MB
                print(f"HeyGen video already exists: {existing_video}")
                _heygen_jobs[job_id]["status"] = "complete"
                _heygen_jobs[job_id]["stage"] = "complete"
                _heygen_jobs[job_id]["progress"] = 100
                _heygen_jobs[job_id]["video_path"] = str(existing_video)
                _heygen_jobs[job_id]["video_url"] = f"/animated/{req.script_id}/heygen_full.mp4"
                return

            # Load script
            script_path = Config.SCRIPTS_DIR / f"{req.script_id}.json"
            if not script_path.exists():
                _heygen_jobs[job_id]["status"] = "error"
                _heygen_jobs[job_id]["errors"].append(f"Script not found: {req.script_id}")
                return

            with open(script_path) as f:
                script = json.load(f)

            scenes = script.get("scenes", [])
            if not scenes:
                _heygen_jobs[job_id]["status"] = "error"
                _heygen_jobs[job_id]["errors"].append("No scenes in script")
                return

            # Find avatar
            _heygen_jobs[job_id]["stage"] = "uploading_avatar"
            _heygen_jobs[job_id]["progress"] = 10

            avatar_path = None
            try:
                avatar_path = use_saved_avatar(req.avatar_id)
            except FileNotFoundError:
                for ext in [".png", ".jpg", ".webp"]:
                    p = Config.AVATAR_OUTPUT_DIR / f"{req.avatar_id}{ext}"
                    if p.exists():
                        avatar_path = p
                        break
                # Check preapproved avatars
                if not avatar_path:
                    for ext in [".png", ".jpg", ".webp"]:
                        p = Config.AVATAR_OUTPUT_DIR / "preapproved" / f"{req.avatar_id}{ext}"
                        if p.exists():
                            avatar_path = p
                            break

            if not avatar_path:
                _heygen_jobs[job_id]["status"] = "error"
                _heygen_jobs[job_id]["errors"].append(f"Avatar not found: {req.avatar_id}")
                return

            # Upload to HeyGen
            talking_photo_id = upload_talking_photo(avatar_path)
            if not talking_photo_id:
                _heygen_jobs[job_id]["status"] = "error"
                _heygen_jobs[job_id]["errors"].append("Failed to upload to HeyGen")
                return

            _heygen_jobs[job_id]["talking_photo_id"] = talking_photo_id
            _heygen_jobs[job_id]["progress"] = 20

            # Batch scenes (to reduce HeyGen cost)
            batches = batch_scenes_for_heygen(scenes, target_batches=5)

            # Create output directory
            output_dir = Config.ANIMATED_DIR / req.script_id
            output_dir.mkdir(parents=True, exist_ok=True)

            # Generate video for each batch
            _heygen_jobs[job_id]["stage"] = "generating_video"
            video_paths = []

            for i, batch in enumerate(batches):
                _heygen_jobs[job_id]["progress"] = 20 + int((i / len(batches)) * 70)
                _heygen_jobs[job_id]["stage"] = f"generating_batch_{i+1}_of_{len(batches)}"

                dialogue = batch["dialogue"]
                # Include voice_id in filenames to avoid caching issues when changing voice
                voice_short = req.voice_id[:8]
                output_path = output_dir / f"heygen_batch_{i+1:02d}_{voice_short}.mp4"
                audio_path = output_dir / f"audio_batch_{i+1:02d}_{voice_short}.mp3"

                # Generate ElevenLabs audio
                audio_result = generate_elevenlabs_audio(
                    text=dialogue,
                    voice_id=req.voice_id,
                    output_path=audio_path,
                )

                if not audio_result:
                    _heygen_jobs[job_id]["errors"].append(f"Failed to generate audio for batch {i+1}")
                    continue

                _heygen_jobs[job_id]["audio_paths"].append(str(audio_path))

                # Upload audio to HeyGen
                audio_url = upload_audio_for_heygen(audio_path)
                if not audio_url:
                    _heygen_jobs[job_id]["errors"].append(f"Failed to upload audio for batch {i+1}")
                    continue

                # Generate HeyGen video
                video_result = generate_avatar_video_with_audio(
                    talking_photo_id=talking_photo_id,
                    audio_url=audio_url,
                    output_path=output_path,
                    green_screen=True,
                    use_avatar_iv=True,
                )

                if video_result and video_result.exists():
                    video_paths.append(str(video_result))

            # Stitch batches together if multiple
            if len(video_paths) > 1:
                _heygen_jobs[job_id]["stage"] = "stitching"
                from steps.stitcher import stitch_clips
                final_path = output_dir / "heygen_full.mp4"
                stitch_clips([Path(p) for p in video_paths], final_path)
                _heygen_jobs[job_id]["video_path"] = str(final_path)
            elif video_paths:
                _heygen_jobs[job_id]["video_path"] = video_paths[0]

            _heygen_jobs[job_id]["status"] = "complete"
            _heygen_jobs[job_id]["progress"] = 100

        except Exception as e:
            _heygen_jobs[job_id]["status"] = "error"
            _heygen_jobs[job_id]["errors"].append(str(e))

    background_tasks.add_task(run_heygen_generation)

    return {
        "job_id": job_id,
        "status": "started",
        "message": "HeyGen video generation started",
    }


@app.get("/api/animated/heygen-video/{job_id}")
async def get_heygen_video_status(job_id: str):
    """Get status of HeyGen video generation job."""
    if job_id not in _heygen_jobs:
        raise HTTPException(status_code=404, detail=f"Job not found: {job_id}")

    job = _heygen_jobs[job_id]

    # Add video URL if complete
    result = dict(job)
    if job.get("video_path"):
        video_name = Path(job["video_path"]).name
        script_id = job.get("script_id", "")
        result["video_url"] = f"/animated/{script_id}/{video_name}"

    return result


# ─── Replicate/SadTalker Video Generation ──────────────────────────────────────

class ReplicateVideoRequest(BaseModel):
    script_id: str
    avatar_id: str
    voice_id: str = "pFZP5JQG7iQjIQuC4Bku"  # ElevenLabs Laura
    model: str = "wav2lip"  # "sadtalker", "liveportrait", or "wav2lip" (recommended)


_replicate_jobs = {}


@app.post("/api/animated/replicate-video")
async def generate_replicate_video_step(
    req: ReplicateVideoRequest,
    background_tasks: BackgroundTasks,
):
    """Generate talking video using Replicate (SadTalker/LivePortrait).

    NO content filtering - works with any avatar style.

    1. Generate ElevenLabs audio for all scenes
    2. Generate lip-synced video via Replicate
    3. Returns video path for review
    """
    import hashlib
    import time as time_module
    from steps.replicate_gen import generate_talking_video
    from steps.heygen_gen import generate_elevenlabs_audio, batch_scenes_for_heygen
    from steps.avatar_gen import use_saved_avatar

    # Generate job ID
    job_id = hashlib.md5(f"replicate_{req.script_id}_{req.avatar_id}_{time_module.time()}".encode()).hexdigest()[:12]

    # Initialize job status
    _replicate_jobs[job_id] = {
        "job_id": job_id,
        "status": "starting",
        "stage": "loading",
        "progress": 0,
        "script_id": req.script_id,
        "avatar_id": req.avatar_id,
        "model": req.model,
        "video_path": None,
        "audio_paths": [],
        "errors": [],
    }

    def run_replicate_generation():
        try:
            # Load script
            script_path = Config.SCRIPTS_DIR / f"{req.script_id}.json"
            if not script_path.exists():
                _replicate_jobs[job_id]["status"] = "error"
                _replicate_jobs[job_id]["errors"].append(f"Script not found: {req.script_id}")
                return

            with open(script_path) as f:
                script = json.load(f)

            scenes = script.get("scenes", [])
            if not scenes:
                _replicate_jobs[job_id]["status"] = "error"
                _replicate_jobs[job_id]["errors"].append("No scenes in script")
                return

            # Find avatar
            _replicate_jobs[job_id]["stage"] = "finding_avatar"
            _replicate_jobs[job_id]["progress"] = 10

            avatar_path = None
            try:
                avatar_path = use_saved_avatar(req.avatar_id)
            except FileNotFoundError:
                for ext in [".png", ".jpg", ".webp"]:
                    p = Config.AVATAR_OUTPUT_DIR / f"{req.avatar_id}{ext}"
                    if p.exists():
                        avatar_path = p
                        break
                # Check preapproved avatars
                if not avatar_path:
                    for ext in [".png", ".jpg", ".webp"]:
                        p = Config.AVATAR_OUTPUT_DIR / "preapproved" / f"{req.avatar_id}{ext}"
                        if p.exists():
                            avatar_path = p
                            break

            if not avatar_path:
                _replicate_jobs[job_id]["status"] = "error"
                _replicate_jobs[job_id]["errors"].append(f"Avatar not found: {req.avatar_id}")
                return

            # Create output directory
            output_dir = Config.ANIMATED_DIR / req.script_id
            output_dir.mkdir(parents=True, exist_ok=True)

            # Batch scenes (to reduce API calls)
            batches = batch_scenes_for_heygen(scenes, target_batches=5)

            # Generate video for each batch
            _replicate_jobs[job_id]["stage"] = "generating_video"
            video_paths = []

            for i, batch in enumerate(batches):
                _replicate_jobs[job_id]["progress"] = 10 + int((i / len(batches)) * 80)
                _replicate_jobs[job_id]["stage"] = f"generating_batch_{i+1}_of_{len(batches)}"

                dialogue = batch["dialogue"]
                voice_short = req.voice_id[:8]
                model_short = req.model[:4]
                output_path = output_dir / f"{model_short}_batch_{i+1:02d}_{voice_short}.mp4"
                audio_path = output_dir / f"audio_batch_{i+1:02d}_{voice_short}.mp3"

                # Generate ElevenLabs audio
                audio_result = generate_elevenlabs_audio(
                    text=dialogue,
                    voice_id=req.voice_id,
                    output_path=audio_path,
                )

                if not audio_result:
                    _replicate_jobs[job_id]["errors"].append(f"Failed to generate audio for batch {i+1}")
                    continue

                _replicate_jobs[job_id]["audio_paths"].append(str(audio_path))

                # Generate video via Replicate
                try:
                    video_result = generate_talking_video(
                        image_path=avatar_path,
                        audio_path=audio_path,
                        output_path=output_path,
                        model=req.model,
                    )

                    if video_result and video_result.exists():
                        video_paths.append(str(video_result))
                except Exception as e:
                    _replicate_jobs[job_id]["errors"].append(f"Batch {i+1} failed: {str(e)}")
                    continue

            # Stitch batches together if multiple
            if len(video_paths) > 1:
                _replicate_jobs[job_id]["stage"] = "stitching"
                from steps.stitcher import stitch_clips
                final_path = output_dir / f"{req.model}_full.mp4"
                stitch_clips([Path(p) for p in video_paths], final_path)
                _replicate_jobs[job_id]["video_path"] = str(final_path)
            elif video_paths:
                _replicate_jobs[job_id]["video_path"] = video_paths[0]

            _replicate_jobs[job_id]["status"] = "complete"
            _replicate_jobs[job_id]["progress"] = 100

        except Exception as e:
            _replicate_jobs[job_id]["status"] = "error"
            _replicate_jobs[job_id]["errors"].append(str(e))

    background_tasks.add_task(run_replicate_generation)

    return {
        "job_id": job_id,
        "status": "started",
        "message": f"Replicate {req.model} video generation started",
    }


@app.get("/api/animated/replicate-video/{job_id}")
async def get_replicate_video_status(job_id: str):
    """Get status of Replicate video generation job."""
    if job_id not in _replicate_jobs:
        raise HTTPException(status_code=404, detail=f"Job not found: {job_id}")

    job = _replicate_jobs[job_id]

    # Add video URL if complete
    result = dict(job)
    if job.get("video_path"):
        video_name = Path(job["video_path"]).name
        script_id = job.get("script_id", "")
        result["video_url"] = f"/animated/{script_id}/{video_name}"

    return result


@app.post("/api/replicate/test")
async def test_replicate_api():
    """Test Replicate API connectivity."""
    from steps.replicate_gen import test_replicate_api
    return test_replicate_api()


# ─── B-roll Generation Step ────────────────────────────────────────────────────

class BrollGenerationRequest(BaseModel):
    script_id: str
    video_path: str  # Path to HeyGen video for timestamp extraction
    provider: str = "kling"  # or "grok"


_broll_jobs = {}


@app.post("/api/animated/broll")
async def generate_broll_step(
    req: BrollGenerationRequest,
    background_tasks: BackgroundTasks,
):
    """Step 2: Generate B-roll backgrounds synced to HeyGen video.

    1. Transcribe HeyGen video for word-level timestamps
    2. Analyze script for visual direction / B-roll opportunities
    3. Generate B-roll clips using Kling
    4. Returns B-roll clips for review
    """
    import hashlib
    import time as time_module

    # Generate job ID
    job_id = hashlib.md5(f"{req.script_id}_{time_module.time()}".encode()).hexdigest()[:12]

    # Initialize job status
    _broll_jobs[job_id] = {
        "job_id": job_id,
        "status": "starting",
        "stage": "loading",
        "progress": 0,
        "script_id": req.script_id,
        "video_path": req.video_path,
        "broll_clips": [],
        "errors": [],
    }

    def run_broll_generation():
        try:
            from steps.captions import transcribe
            from steps.broll_gen import generate_broll_for_scenes
            from prompts.video_scene import broll_scene

            # Load script
            script_path = Config.SCRIPTS_DIR / f"{req.script_id}.json"
            if not script_path.exists():
                _broll_jobs[job_id]["status"] = "error"
                _broll_jobs[job_id]["errors"].append(f"Script not found: {req.script_id}")
                return

            with open(script_path) as f:
                script = json.load(f)

            scenes = script.get("scenes", [])
            if not scenes:
                _broll_jobs[job_id]["status"] = "error"
                _broll_jobs[job_id]["errors"].append("No scenes in script")
                return

            _broll_jobs[job_id]["stage"] = "transcribing"
            _broll_jobs[job_id]["progress"] = 10

            # Get video path - handle both relative and full paths
            video_path_str = req.video_path
            if video_path_str.startswith("/animated/"):
                # Convert URL path to filesystem path
                video_path = Config.ANIMATED_DIR / video_path_str.replace("/animated/", "")
            else:
                video_path = Path(video_path_str)

            # Transcribe for timestamps
            words = []
            if video_path.exists():
                words = transcribe(video_path)
                _broll_jobs[job_id]["progress"] = 20

            # Create output directory
            output_dir = Config.ANIMATED_DIR / req.script_id / "broll"
            output_dir.mkdir(parents=True, exist_ok=True)

            # Build B-roll scenes from script visual directions
            _broll_jobs[job_id]["stage"] = "analyzing"
            _broll_jobs[job_id]["progress"] = 25

            def generate_broll_description_from_dialogue(dialogue: str, emotion: str, scene_num: int) -> str:
                """Generate contextual B-roll description - 3D Pixar-style animated visuals."""
                dialogue_lower = dialogue.lower()

                # Base style prefix for all B-roll
                STYLE = "3D Pixar Disney animated style, stylized cartoon render, smooth animation"

                # ── VERY SPECIFIC phrases first ──
                if "triple threat" in dialogue_lower or ("bleeding" in dialogue_lower and "smashing" in dialogue_lower and "sweating" in dialogue_lower):
                    return f"{STYLE}, split screen showing three animated icons: blood drop, foot impact, sweat droplet, glowing red accents"

                if "maasai" in dialogue_lower or "tarahumara" in dialogue_lower:
                    return f"{STYLE}, animated tribal warrior running through savanna, stylized landscape, warm earth tones, dynamic pose"

                if "primal queen" in dialogue_lower or "shelby" in dialogue_lower or "freeze-dried" in dialogue_lower:
                    return f"{STYLE}, premium supplement bottle with glowing capsules floating around it, magical sparkle effects, elegant lighting"

                if "365-day guarantee" in dialogue_lower:
                    return f"{STYLE}, animated calendar with checkmark and golden shield badge, trust and confidence visual"

                if "in conclusion" in dialogue_lower:
                    return f"{STYLE}, animated athletic woman with arms raised in victory, glowing energy aura, triumphant pose"

                if "didn't expect" in dialogue_lower or "didn't expect" in dialogue_lower:
                    return f"{STYLE}, animated woman with playful wink expression, confident knowing smile, sparkle effect"

                # ── The THREE WAYS (menstruation, foot-strike, sweat) ──
                if "way number one" in dialogue_lower or ("menstruation" in dialogue_lower and "obvious" in dialogue_lower):
                    return f"{STYLE}, abstract flowing red ribbons transforming into blood cells, artistic feminine wellness imagery"
                if "way number two" in dialogue_lower or "foot-strike" in dialogue_lower or "hemolysis" in dialogue_lower:
                    return f"{STYLE}, animated running shoe hitting ground with red blood cells bursting on impact, slow motion effect"
                if "way number three" in dialogue_lower or ("sweat" in dialogue_lower and "through your skin" in dialogue_lower):
                    return f"{STYLE}, cross-section of animated skin showing sweat glands with glowing iron particles escaping"

                # ── Product/supplement scenes ──
                if "ferrous sulfate" in dialogue_lower or "2-10% absorption" in dialogue_lower:
                    return f"{STYLE}, animated pill dissolving poorly in stomach, low absorption visualization, dull gray tones"
                if "two capsules" in dialogue_lower:
                    return f"{STYLE}, two glowing premium capsules floating with magical sparkle trail, clean background"

                # ── Heme iron vs regular iron ──
                if "35% absorption" in dialogue_lower or "different league" in dialogue_lower:
                    return f"{STYLE}, animated comparison showing bright glowing heme iron vs dull regular iron, dramatic contrast"
                if "heme iron" in dialogue_lower or ("liver" in dialogue_lower and "animal" in dialogue_lower):
                    return f"{STYLE}, animated glowing liver organ with iron particles flowing into bloodstream, warm red glow"
                if any(word in dialogue_lower for word in ["organ meat", "beef organs"]):
                    return f"{STYLE}, animated arrangement of stylized organ meats with glowing nutrients emanating"

                # ── Athletic performance/results ──
                if any(word in dialogue_lower for word in ["ferritin", "mile time", "pr", "recovery"]):
                    return f"{STYLE}, animated female athlete with energy meter filling up, performance graph rising, victory moment"
                if any(word in dialogue_lower for word in ["50 miles", "running"]) and scene_num <= 2:
                    return f"{STYLE}, animated athletic woman running with tired expression, energy depleting visualization"
                if any(word in dialogue_lower for word in ["coach", "push harder"]):
                    return f"{STYLE}, animated coach character with whistle pointing forward, motivational pose"
                if "what are the options" in dialogue_lower:
                    return f"{STYLE}, animated woman with thought bubble showing multiple choice options, contemplative expression"

                # ── Science/medical ──
                if any(word in dialogue_lower for word in ["science", "study", "research", "data"]):
                    return f"{STYLE}, animated laboratory with glowing test tubes and DNA helix, scientific visualization"

                # ── Generic iron/blood - varied visuals ──
                if any(word in dialogue_lower for word in ["iron", "blood", "hemoglobin"]):
                    iron_visuals = [
                        f"{STYLE}, animated red blood cells flowing through glowing blood vessel, medical visualization",
                        f"{STYLE}, animated iron molecule with electrons orbiting, scientific 3D render, warm metallic glow",
                        f"{STYLE}, animated woman with x-ray view showing healthy blood flow, glowing circulatory system",
                        f"{STYLE}, animated blood drop with sparkling iron particles inside, macro view",
                    ]
                    return iron_visuals[scene_num % len(iron_visuals)]

                # ── Default based on emotion ──
                emotion_visuals = {
                    "urgent": f"{STYLE}, animated warning symbol with pulsing red glow, urgent energy",
                    "empathetic": f"{STYLE}, animated woman with soft caring expression, warm glowing background",
                    "confident": f"{STYLE}, animated strong pose with golden aura, confident energy",
                    "passionate": f"{STYLE}, animated heart with flames, passionate energy visualization",
                    "sarcastic": f"{STYLE}, animated eye roll expression, minimal background, subtle humor",
                    "revealing": f"{STYLE}, animated lightbulb moment with sparkle effects, revelation visualization",
                    "intense": f"{STYLE}, animated focused expression with dramatic lighting, intense energy",
                    "direct": f"{STYLE}, animated pointing gesture, clear direct communication visual",
                }
                return emotion_visuals.get(emotion, f"{STYLE}, animated abstract wellness visualization, soft glowing particles")

            # Generate 2 B-roll clips per scene for variety (cutting every 2 seconds)
            BROLL_VARIATIONS = [
                "",      # Main clip - based on dialogue content
                "_alt",  # Alternative angle/style for variety
            ]

            def get_variation_description(base_desc: str, variation_idx: int, scene_num: int) -> str:
                """Add variety to B-roll description for rapid cutting."""
                if variation_idx == 0:
                    return base_desc  # Keep original

                # Angle/style variations
                angle_mods = [
                    "extreme close-up, macro detail",
                    "wide establishing shot, environmental context",
                    "Dutch angle, dynamic tension",
                    "overhead top-down view, graphic composition",
                    "tracking shot, smooth camera movement",
                ]

                style_mods = [
                    "high contrast, dramatic shadows",
                    "soft ethereal glow, dreamy atmosphere",
                    "crisp clean lines, modern minimal",
                    "warm golden tones, cinematic grading",
                ]

                # Add variation
                angle = angle_mods[(scene_num + variation_idx) % len(angle_mods)]
                style = style_mods[(scene_num * variation_idx) % len(style_mods)]

                # Keep first part of original description, add variation
                base_part = base_desc.split(",")[0] if "," in base_desc else base_desc
                return f"{base_part}, {angle}, {style}"

            broll_scenes = []
            for i, scene in enumerate(scenes):
                visual_direction = scene.get("visual_direction", "")
                dialogue = scene.get("dialogue", "")
                emotion = scene.get("emotion", "warm")

                # Generate base description from visual direction or dialogue
                if visual_direction:
                    base_description = visual_direction
                else:
                    # Generate contextual B-roll from dialogue
                    base_description = generate_broll_description_from_dialogue(dialogue, emotion, i)

                # Generate multiple B-roll clips per scene for rapid cutting (every 2 seconds)
                for var_idx, var_suffix in enumerate(BROLL_VARIATIONS):
                    description = get_variation_description(base_description, var_idx, i)
                    broll_scenes.append({
                        "clip_id": f"broll_{i+1:02d}{var_suffix}",
                        "scene_number": i + 1,
                        "visual_direction": description,
                        "duration_seconds": 3,  # 3 second clips, cut every 2 seconds
                        "variation_index": var_idx,
                    })

            # Generate B-roll clips IN PARALLEL using Grok
            from concurrent.futures import ThreadPoolExecutor, as_completed
            from steps.video_gen import generate_clip_grok
            from prompts.video_scene import broll_scene as broll_prompt

            _broll_jobs[job_id]["stage"] = "generating_broll"
            total_scenes = len(broll_scenes)
            completed_count = 0

            def generate_single_broll(scene):
                """Generate a single B-roll clip using Grok."""
                clip_id = scene["clip_id"]
                clip_output_path = output_dir / f"{clip_id}.mp4"

                # Skip if exists
                if clip_output_path.exists() and clip_output_path.stat().st_size > 100000:
                    return {
                        "clip_id": clip_id,
                        "status": "exists",
                        "output_path": str(clip_output_path),
                        "url": f"/animated/{req.script_id}/broll/{clip_id}.mp4",
                    }

                # Generate using Grok Imagine Video
                prompt = broll_prompt(
                    scene["visual_direction"],
                    mood="warm",
                    duration=scene["duration_seconds"]
                )

                result = generate_clip_grok(
                    prompt=prompt,
                    output_path=clip_output_path,
                    aspect_ratio="9:16",
                    duration=min(scene["duration_seconds"], 15),  # Grok supports up to 15s
                    resolution="720p",  # Higher quality B-roll
                )

                if result and result.exists():
                    return {
                        "clip_id": clip_id,
                        "status": "completed",
                        "output_path": str(result),
                        "url": f"/animated/{req.script_id}/broll/{clip_id}.mp4",
                    }
                else:
                    return {
                        "clip_id": clip_id,
                        "status": "failed",
                        "error": "Generation failed",
                    }

            # Run up to 5 B-roll generations in parallel
            results = []
            max_workers = min(5, total_scenes)
            with ThreadPoolExecutor(max_workers=max_workers) as executor:
                future_to_scene = {executor.submit(generate_single_broll, scene): scene for scene in broll_scenes}

                for future in as_completed(future_to_scene):
                    result = future.result()
                    results.append(result)
                    completed_count += 1
                    _broll_jobs[job_id]["progress"] = 25 + int((completed_count / total_scenes) * 70)
                    _broll_jobs[job_id]["stage"] = f"generating_broll_{completed_count}_of_{total_scenes}"

                    if result["status"] == "failed":
                        _broll_jobs[job_id]["errors"].append(f"Failed to generate {result['clip_id']}")

            _broll_jobs[job_id]["broll_clips"] = results
            _broll_jobs[job_id]["status"] = "complete"
            _broll_jobs[job_id]["progress"] = 100

        except Exception as e:
            import traceback
            _broll_jobs[job_id]["status"] = "error"
            _broll_jobs[job_id]["errors"].append(str(e))
            print(f"B-roll generation error: {traceback.format_exc()}")

    background_tasks.add_task(run_broll_generation)

    return {
        "job_id": job_id,
        "status": "started",
        "message": "B-roll generation started",
    }


@app.get("/api/animated/broll/{job_id}")
async def get_broll_status(job_id: str):
    """Get status of B-roll generation job."""
    if job_id not in _broll_jobs:
        raise HTTPException(status_code=404, detail=f"Job not found: {job_id}")

    return _broll_jobs[job_id]


# ─── Composite Step ────────────────────────────────────────────────────────────

class CompositeRequest(BaseModel):
    script_id: str
    heygen_video_path: str  # Path to HeyGen video (green screen)
    broll_clips: list[dict]  # List of {clip_id, url, output_path}


_composite_jobs = {}


@app.post("/api/animated/composite")
async def composite_step(
    req: CompositeRequest,
    background_tasks: BackgroundTasks,
):
    """Step 3: Composite avatar over B-roll backgrounds.

    1. Stitch all B-roll clips together
    2. Chroma key avatar video (remove green screen)
    3. Composite avatar over stitched B-roll
    4. Return final video
    """
    import hashlib
    import time as time_module

    # Generate job ID
    job_id = hashlib.md5(f"{req.script_id}_composite_{time_module.time()}".encode()).hexdigest()[:12]

    # Initialize job status
    _composite_jobs[job_id] = {
        "job_id": job_id,
        "status": "starting",
        "stage": "loading",
        "progress": 0,
        "script_id": req.script_id,
        "video_url": None,
        "errors": [],
    }

    def run_composite():
        try:
            from steps.compositor import chroma_key_composite
            from steps.stitcher import stitch_clips

            # Get HeyGen video path
            video_path_str = req.heygen_video_path
            if video_path_str.startswith("/animated/"):
                heygen_path = Config.ANIMATED_DIR / video_path_str.replace("/animated/", "")
            else:
                heygen_path = Path(video_path_str)

            if not heygen_path.exists():
                _composite_jobs[job_id]["status"] = "error"
                _composite_jobs[job_id]["errors"].append(f"HeyGen video not found: {heygen_path}")
                return

            # Get B-roll clip paths
            broll_paths = []
            for clip in req.broll_clips:
                if clip.get("output_path"):
                    broll_paths.append(Path(clip["output_path"]))
                elif clip.get("url"):
                    # Convert URL to path
                    url = clip["url"]
                    if url.startswith("/animated/"):
                        broll_paths.append(Config.ANIMATED_DIR / url.replace("/animated/", ""))

            if not broll_paths:
                _composite_jobs[job_id]["status"] = "error"
                _composite_jobs[job_id]["errors"].append("No B-roll clips provided")
                return

            # Filter to existing files
            broll_paths = [p for p in broll_paths if p.exists()]
            if not broll_paths:
                _composite_jobs[job_id]["status"] = "error"
                _composite_jobs[job_id]["errors"].append("No B-roll clips found on disk")
                return

            _composite_jobs[job_id]["stage"] = "syncing_broll"
            _composite_jobs[job_id]["progress"] = 20

            # Create output directory
            output_dir = Config.ANIMATED_DIR / req.script_id
            output_dir.mkdir(parents=True, exist_ok=True)

            # Get avatar duration for timing
            from steps.compositor import get_video_duration
            avatar_duration = get_video_duration(heygen_path)

            if avatar_duration == 0:
                _composite_jobs[job_id]["status"] = "error"
                _composite_jobs[job_id]["errors"].append("Could not determine avatar video duration")
                return

            # Sort B-roll by clip number (broll_01, broll_02, etc.)
            broll_paths = sorted(broll_paths, key=lambda p: p.name)

            # Filter to main clips only (not _alt) for cleaner timing
            main_broll = [p for p in broll_paths if "_alt" not in p.name]
            if not main_broll:
                main_broll = broll_paths  # Fallback to all if no main clips

            _composite_jobs[job_id]["stage"] = "compositing"
            _composite_jobs[job_id]["progress"] = 50

            # Calculate duration per B-roll clip (evenly distributed)
            duration_per_clip = avatar_duration / len(main_broll)
            print(f"Compositing: {len(main_broll)} B-roll clips, {duration_per_clip:.2f}s each over {avatar_duration:.1f}s avatar")

            # Build FFmpeg command for synced composite with avatar on LEFT
            import subprocess
            FFMPEG = str(Path(__file__).parent / "ffmpeg")

            filter_parts = []
            inputs = []

            # Add all B-roll clips as inputs
            for i, clip in enumerate(main_broll):
                inputs.extend(["-i", str(clip)])
                # Trim each clip to required duration, scale to 1080x1920
                filter_parts.append(
                    f"[{i}:v]trim=duration={duration_per_clip},setpts=PTS-STARTPTS,"
                    f"scale=1080:1920:force_original_aspect_ratio=decrease,"
                    f"pad=1080:1920:(ow-iw)/2:(oh-ih)/2[v{i}]"
                )

            # Concat all trimmed B-roll clips
            concat_inputs = "".join([f"[v{i}]" for i in range(len(main_broll))])
            filter_parts.append(f"{concat_inputs}concat=n={len(main_broll)}:v=1:a=0[broll]")

            # Add avatar as last input
            inputs.extend(["-i", str(heygen_path)])
            avatar_idx = len(main_broll)

            # Chroma key avatar and position on LEFT side
            filter_parts.append(
                f"[{avatar_idx}:v]scale=432:-1,chromakey=0x00FF00:similarity=0.3:blend=0.1[fg]"
            )
            filter_parts.append(f"[broll][fg]overlay=20:H-h-40[out]")

            filter_complex = ";".join(filter_parts)
            final_output = output_dir / "composited_final.mp4"

            cmd = [
                FFMPEG, "-y",
                *inputs,
                "-filter_complex", filter_complex,
                "-map", "[out]",
                "-map", f"{avatar_idx}:a",  # Use avatar audio
                "-c:v", "libx264",
                "-preset", "fast",
                "-crf", "23",
                "-c:a", "aac",
                "-b:a", "192k",
                str(final_output),
            ]

            result = subprocess.run(cmd, capture_output=True, timeout=300)

            # Check if output exists
            if final_output.exists() and final_output.stat().st_size > 0:
                result = final_output
            else:
                print(f"Composite failed: {result.stderr.decode()[:500]}")
                result = None

            if result and result.exists():
                _composite_jobs[job_id]["video_path"] = str(result)
                _composite_jobs[job_id]["video_url"] = f"/animated/{req.script_id}/composited_final.mp4"
                _composite_jobs[job_id]["status"] = "complete"
                _composite_jobs[job_id]["progress"] = 100
            else:
                _composite_jobs[job_id]["status"] = "error"
                _composite_jobs[job_id]["errors"].append("Compositing failed")

        except Exception as e:
            import traceback
            _composite_jobs[job_id]["status"] = "error"
            _composite_jobs[job_id]["errors"].append(str(e))
            print(f"Composite error: {traceback.format_exc()}")

    background_tasks.add_task(run_composite)

    return {
        "job_id": job_id,
        "status": "started",
        "message": "Compositing started",
    }


@app.get("/api/animated/composite/{job_id}")
async def get_composite_status(job_id: str):
    """Get status of composite job."""
    if job_id not in _composite_jobs:
        raise HTTPException(status_code=404, detail=f"Job not found: {job_id}")

    return _composite_jobs[job_id]


@app.post("/api/animated/two-person")
async def generate_two_person_animated(
    req: TwoPersonPipelineRequest,
    background_tasks: BackgroundTasks,
):
    """Start two-person animated avatar pipeline.

    Handles multiple speakers with separate avatars.
    """
    from steps.animated_pipeline import (
        create_animated_pipeline_job,
        run_two_person_pipeline,
    )

    # Load script
    script_path = Config.SCRIPTS_DIR / f"{req.script_id}.json"
    if not script_path.exists():
        raise HTTPException(status_code=404, detail=f"Script not found: {req.script_id}")

    with open(script_path) as f:
        script = json.load(f)

    # Create pipeline
    pipeline_id = create_animated_pipeline_job(
        script_id=req.script_id,
        avatar_spec=None,  # Multiple avatars handled separately
        voice_id=list(req.voice_ids.values())[0] if req.voice_ids else "en-US-Neural2-F",
        broll_provider=req.broll_provider,
    )

    # Run in background
    import asyncio
    background_tasks.add_task(
        lambda: asyncio.run(run_two_person_pipeline(
            pipeline_id=pipeline_id,
            script=script,
            avatars=req.avatars,
            voice_ids=req.voice_ids,
            broll_provider=req.broll_provider,
            max_concurrent=req.max_concurrent,
        ))
    )

    return {
        "status": "started",
        "pipeline_id": pipeline_id,
        "message": "Two-person animated pipeline started",
    }


# Mount animated output directory
app.mount("/animated", StaticFiles(directory=str(Config.ANIMATED_DIR)), name="animated")


# ─── File Download Endpoint ─────────────────────────────────────────────────────

from fastapi.responses import FileResponse

@app.get("/api/download")
async def download_file(path: str, filename: str = None):
    """Download a file with proper headers for browser download."""
    # Security: Only allow downloads from output directory
    full_path = Config.OUTPUT_DIR / path.lstrip("/output/").lstrip("/")

    # Also check animated directory
    if not full_path.exists():
        full_path = Config.ANIMATED_DIR / path.lstrip("/animated/").lstrip("/")

    # Also check if path is relative to OUTPUT_DIR parent
    if not full_path.exists() and path.startswith("/output/"):
        full_path = Path(path)

    if not full_path.exists():
        raise HTTPException(status_code=404, detail=f"File not found: {path}")

    # Use provided filename or extract from path
    download_name = filename or full_path.name

    return FileResponse(
        path=str(full_path),
        filename=download_name,
        media_type="video/mp4",
        headers={
            "Content-Disposition": f'attachment; filename="{download_name}"',
            "Access-Control-Allow-Origin": "*",
        }
    )


# ─── Stage VSL Pipeline ─────────────────────────────────────────────────────────

class StageVSLRequest(BaseModel):
    script_id: str
    avatar_spec: Optional[dict] = None  # Creator spec for stage speaker
    avatar_id: Optional[str] = None  # Or use existing avatar (Person 1 / Guest)
    host_avatar_id: Optional[str] = None  # Second speaker avatar (Person 2 / Host)
    voice_id: str = "pFZP5JQG7iQjIQuC4Bku"  # ElevenLabs Laura default
    camera_angles: list[str] = ["medium"]  # Options: wide, medium, close
    with_broll: bool = False  # Pure talking head by default, no B-roll
    broll_provider: str = "grok"  # grok or kling
    clip_limit: Optional[int] = None  # Optional: limit number of clips (for testing)
    scene_number: Optional[int] = None  # Optional: generate only this specific scene
    clip_id: Optional[str] = None  # Optional: generate specific clip by ID (e.g., "scene_07a")
    creators: Optional[list[dict]] = None  # Creator names for speaker matching


_stage_vsl_jobs = {}


@app.post("/api/stage-vsl/generate")
async def generate_stage_vsl_video(
    req: StageVSLRequest,
    background_tasks: BackgroundTasks,
):
    """Start Stage VSL pipeline.

    Generates TED-talk style keynote video:
    1. Generate stage speaker images with Nano Banana (multiple camera angles)
    2. Animate with Kling (realistic lip-sync)
    3. Generate B-roll cutaways
    4. Composite final video with angle cuts
    """
    import hashlib
    import time as time_module
    from steps.avatar_gen import generate_avatar_kie, use_saved_avatar

    # Generate job ID
    job_id = hashlib.md5(f"stage_{req.script_id}_{time_module.time()}".encode()).hexdigest()[:12]

    # Load script
    script_path = Config.SCRIPTS_DIR / f"{req.script_id}.json"
    if not script_path.exists():
        raise HTTPException(status_code=404, detail=f"Script not found: {req.script_id}")

    with open(script_path) as f:
        script = json.load(f)

    scenes = script.get("scenes", [])
    if not scenes:
        raise HTTPException(status_code=400, detail="No scenes in script")

    # Initialize job status
    _stage_vsl_jobs[job_id] = {
        "job_id": job_id,
        "status": "starting",
        "stage": "initializing",
        "progress": 0,
        "script_id": req.script_id,
        "camera_angles": req.camera_angles,
        "avatar_images": {},
        "video_clips": [],
        "broll_clips": [],
        "errors": [],
    }

    def run_stage_vsl():
        try:
            output_dir = Config.ANIMATED_DIR / f"stage_{req.script_id}"
            output_dir.mkdir(parents=True, exist_ok=True)

            _stage_vsl_jobs[job_id]["stage"] = "generating_avatars"
            _stage_vsl_jobs[job_id]["progress"] = 5

            # Generate or load stage speaker images for each camera angle
            # Support two speakers: avatar_id (Person 1) and host_avatar_id (Person 2)
            avatar_images = {}
            host_avatar_images = {}
            speaker_names = []  # Track creator names for speaker matching

            # Extract speaker names from creators list or script
            if req.creators:
                speaker_names = [c.get("name", f"Person {i+1}") for i, c in enumerate(req.creators)]
            elif script.get("creators"):
                speaker_names = [c.get("name", f"Person {i+1}") for i, c in enumerate(script["creators"])]

            print(f"Stage VSL: Speaker names: {speaker_names}")
            print(f"Stage VSL: Avatar IDs - Person 1: {req.avatar_id}, Person 2: {req.host_avatar_id}")

            if req.avatar_id:
                # Use existing avatar as base for Person 1
                try:
                    base_avatar = use_saved_avatar(req.avatar_id)
                    for angle in req.camera_angles:
                        avatar_images[angle] = str(base_avatar)
                except FileNotFoundError:
                    _stage_vsl_jobs[job_id]["errors"].append(f"Avatar not found: {req.avatar_id}")
                    _stage_vsl_jobs[job_id]["status"] = "error"
                    return

            if req.host_avatar_id:
                # Use existing avatar for Person 2
                try:
                    host_avatar = use_saved_avatar(req.host_avatar_id)
                    for angle in req.camera_angles:
                        host_avatar_images[angle] = str(host_avatar)
                except FileNotFoundError:
                    _stage_vsl_jobs[job_id]["errors"].append(f"Host avatar not found: {req.host_avatar_id}")
                    # Continue with just one avatar if host not found

            if not req.avatar_id and req.avatar_spec:
                # Generate new stage speaker images for each camera angle
                for i, angle in enumerate(req.camera_angles):
                    _stage_vsl_jobs[job_id]["stage"] = f"generating_avatar_{angle}"
                    _stage_vsl_jobs[job_id]["progress"] = 5 + int((i / len(req.camera_angles)) * 20)

                    # Modify spec for stage style with this angle
                    stage_spec = {
                        **req.avatar_spec,
                        "video_style": f"stage_{angle}",
                    }

                    # Generate avatar image
                    output_path = output_dir / f"stage_speaker_{angle}"
                    images = generate_avatar_kie(
                        creator_spec=stage_spec,
                        output_path=output_path,
                        num_variants=1,
                    )

                    if images:
                        avatar_images[angle] = str(images[0])
                    else:
                        _stage_vsl_jobs[job_id]["errors"].append(f"Failed to generate {angle} avatar")
            elif not req.avatar_id and not req.avatar_spec:
                # No avatar provided at all
                _stage_vsl_jobs[job_id]["status"] = "error"
                _stage_vsl_jobs[job_id]["errors"].append("No avatar_id or avatar_spec provided")
                return

            _stage_vsl_jobs[job_id]["avatar_images"] = avatar_images
            _stage_vsl_jobs[job_id]["progress"] = 25

            # Generate video clips with Kling for each scene - IN PARALLEL
            _stage_vsl_jobs[job_id]["stage"] = "generating_video_clips"
            from steps.video_gen import generate_clip_kling, expand_scenes_with_splits
            from prompts.video_scene import stage_speaker_scene
            from concurrent.futures import ThreadPoolExecutor, as_completed

            # Expand scenes into clips (split long dialogues)
            expanded_clips = expand_scenes_with_splits(scenes)
            print(f"Stage VSL: Expanded {len(scenes)} scenes into {len(expanded_clips)} clips")

            # Filter to specific clip if requested
            if req.clip_id:
                # Match exact clip_id OR clips that start with the provided id (e.g., scene_01 matches scene_01a, scene_01b)
                expanded_clips = [c for c in expanded_clips if c.get("clip_id") == req.clip_id or c.get("clip_id", "").startswith(req.clip_id)]
                print(f"Stage VSL: Filtered to clip_id={req.clip_id}, {len(expanded_clips)} clips to generate")
            elif req.scene_number:
                expanded_clips = [c for c in expanded_clips if c.get("scene_number") == req.scene_number]
                print(f"Stage VSL: Filtered to scene_number={req.scene_number}, {len(expanded_clips)} clips to generate")
            elif req.clip_limit:
                expanded_clips = expanded_clips[:req.clip_limit]
                print(f"Stage VSL: Limited to first {req.clip_limit} clips")

            _stage_vsl_jobs[job_id]["total_clips"] = len(expanded_clips)

            total_clips = len(expanded_clips)
            max_concurrent = 5  # Generate up to 5 clips in parallel

            # Simple speaker-to-avatar mapping:
            # Creator 0 (id) → Avatar 1 (main), Creator 1 (id) → Avatar 2 (host)
            creators = script.get("creators", [])
            creator_ids = [c.get("id", "").upper() for c in creators]
            print(f"Stage VSL: Creator IDs: {creator_ids}")

            def generate_single_clip(i, clip):
                """Generate a single clip - called in parallel."""
                angle = req.camera_angles[i % len(req.camera_angles)]
                clip_id = clip.get("clip_id", f"scene_{i+1:02d}")

                # Simple: match speaker to creator ID → use corresponding avatar
                clip_speaker = clip.get("speaker", "").upper()

                # Creator 0 → Avatar 1 (main), Creator 1 → Avatar 2 (host)
                if len(creator_ids) >= 2 and clip_speaker == creator_ids[1] and host_avatar_images:
                    avatar_image = host_avatar_images.get(angle) or list(host_avatar_images.values())[0]
                    print(f"Stage VSL clip {clip_id}: Speaker '{clip_speaker}' = Creator 2 → HOST avatar")
                else:
                    avatar_image = avatar_images.get(angle) or list(avatar_images.values())[0]
                    print(f"Stage VSL clip {clip_id}: Speaker '{clip_speaker}' = Creator 1 → MAIN avatar")

                prompt = stage_speaker_scene(
                    dialogue=clip.get("dialogue", ""),
                    speaker=clip.get("speaker", "Speaker"),
                    emotion=clip.get("emotion", "confident"),
                    camera_angle=angle,
                    is_first_scene=(i == 0),
                    duration=clip.get("duration_seconds", 6),
                )

                output_path = output_dir / f"stage_{clip_id}_{angle}.mp4"

                # Delete existing file for redo functionality
                if output_path.exists():
                    output_path.unlink()
                    print(f"Stage VSL: Deleted existing clip for redo: {output_path.name}")

                # Negative prompt to prevent common issues
                negative = "background changing, backdrop morphing, color shifting, audience appearing, crowd noise, camera movement, zooming, panning, face morphing, different person, wrong face, blur, distortion"

                video = generate_clip_kling(
                    prompt=prompt,
                    reference_image_path=Path(avatar_image),
                    output_path=output_path,
                    duration=clip.get("duration_seconds", 6),
                    negative_prompt=negative,
                )

                if video and video.exists():
                    return {
                        "clip_id": clip_id,
                        "scene": clip.get("scene_number", i + 1),
                        "angle": angle,
                        "path": str(video),
                        "url": f"/animated/stage_{req.script_id}/{video.name}",
                        "is_split": clip.get("is_split", False),
                        "index": i,
                    }
                return None

            # Generate clips in parallel
            video_clips = []
            completed = 0
            print(f"Stage VSL: Starting parallel generation of {total_clips} clips (max {max_concurrent} concurrent)")

            with ThreadPoolExecutor(max_workers=max_concurrent) as executor:
                futures = {executor.submit(generate_single_clip, i, clip): i for i, clip in enumerate(expanded_clips)}

                for future in as_completed(futures):
                    completed += 1
                    _stage_vsl_jobs[job_id]["stage"] = f"generating_clips_{completed}/{total_clips}"
                    _stage_vsl_jobs[job_id]["progress"] = 25 + int((completed / total_clips) * 50)

                    result = future.result()
                    if result:
                        video_clips.append(result)
                        print(f"Stage VSL: Completed clip {completed}/{total_clips}: {result['clip_id']}")

            # Sort by original index to maintain order
            video_clips.sort(key=lambda x: x.get("index", 0))
            for clip in video_clips:
                clip.pop("index", None)

            _stage_vsl_jobs[job_id]["video_clips"] = video_clips
            print(f"Stage VSL: Generated {len(video_clips)}/{total_clips} clips successfully")

            # Generate B-roll if requested - IN PARALLEL
            if req.with_broll:
                _stage_vsl_jobs[job_id]["stage"] = "generating_broll"
                _stage_vsl_jobs[job_id]["progress"] = 75

                from steps.video_gen import generate_clip_grok

                broll_scenes = scenes[::2]  # Every other scene gets B-roll
                total_broll = len(broll_scenes)
                print(f"Stage VSL: Starting parallel generation of {total_broll} B-roll clips")

                def generate_single_broll(i, scene):
                    dialogue = scene.get("dialogue", "")
                    broll_desc = f"Cinematic B-roll, realistic style, dramatic lighting. Visual relating to: {dialogue[:100]}..."
                    broll_output = output_dir / f"broll_{i+1:02d}.mp4"

                    broll_video = generate_clip_grok(
                        prompt=broll_desc,
                        output_path=broll_output,
                        duration=3,
                        resolution="720p",
                    )

                    if broll_video and broll_video.exists():
                        return {
                            "index": i,
                            "path": str(broll_video),
                            "url": f"/animated/stage_{req.script_id}/{broll_video.name}",
                        }
                    return None

                broll_clips = []
                broll_completed = 0

                with ThreadPoolExecutor(max_workers=3) as executor:
                    futures = {executor.submit(generate_single_broll, i, scene): i for i, scene in enumerate(broll_scenes)}

                    for future in as_completed(futures):
                        broll_completed += 1
                        _stage_vsl_jobs[job_id]["stage"] = f"generating_broll_{broll_completed}/{total_broll}"
                        _stage_vsl_jobs[job_id]["progress"] = 75 + int((broll_completed / total_broll) * 20)

                        result = future.result()
                        if result:
                            broll_clips.append(result)

                broll_clips.sort(key=lambda x: x["index"])
                _stage_vsl_jobs[job_id]["broll_clips"] = broll_clips
                print(f"Stage VSL: Generated {len(broll_clips)}/{total_broll} B-roll clips")

            _stage_vsl_jobs[job_id]["status"] = "complete"
            _stage_vsl_jobs[job_id]["stage"] = "complete"
            _stage_vsl_jobs[job_id]["progress"] = 100

        except Exception as e:
            _stage_vsl_jobs[job_id]["status"] = "error"
            _stage_vsl_jobs[job_id]["errors"].append(str(e))
            import traceback
            traceback.print_exc()

    background_tasks.add_task(run_stage_vsl)

    return {
        "status": "started",
        "job_id": job_id,
        "message": "Stage VSL pipeline started",
        "camera_angles": req.camera_angles,
    }


@app.get("/api/stage-vsl/status/{job_id}")
async def get_stage_vsl_status(job_id: str):
    """Poll Stage VSL job status."""
    if job_id not in _stage_vsl_jobs:
        raise HTTPException(status_code=404, detail=f"Job not found: {job_id}")

    return _stage_vsl_jobs[job_id]


@app.get("/api/videos/all")
async def list_all_saved_videos():
    """List ALL saved videos from all pipelines."""
    all_videos = []

    # Stage VSL videos
    for stage_dir in Config.ANIMATED_DIR.glob("stage_*"):
        if stage_dir.is_dir():
            script_id = stage_dir.name.replace("stage_", "")
            for f in sorted(stage_dir.glob("*.mp4")):
                all_videos.append({
                    "name": f.stem,
                    "url": f"/animated/{stage_dir.name}/{f.name}",
                    "size_mb": round(f.stat().st_size / 1024 / 1024, 1),
                    "mtime": f.stat().st_mtime,
                    "pipeline": "stage",
                    "script_id": script_id,
                })

    # Debate videos
    for debate_dir in Config.ANIMATED_DIR.glob("debate_*"):
        if debate_dir.is_dir():
            script_id = debate_dir.name.replace("debate_", "")
            for f in sorted(debate_dir.glob("*.mp4")):
                all_videos.append({
                    "name": f.stem,
                    "url": f"/animated/{debate_dir.name}/{f.name}",
                    "size_mb": round(f.stat().st_size / 1024 / 1024, 1),
                    "mtime": f.stat().st_mtime,
                    "pipeline": "debate",
                    "script_id": script_id,
                })

    # Animated pipeline videos (not in stage_ or debate_ folders)
    for f in Config.ANIMATED_DIR.glob("*.mp4"):
        all_videos.append({
            "name": f.stem,
            "url": f"/animated/{f.name}",
            "size_mb": round(f.stat().st_size / 1024 / 1024, 1),
            "mtime": f.stat().st_mtime,
            "pipeline": "animated",
            "script_id": None,
        })

    # Real clips
    if Config.CLIPS_DIR.exists():
        for f in sorted(Config.CLIPS_DIR.glob("*.mp4")):
            all_videos.append({
                "name": f.stem,
                "url": f"/clips/{f.name}",
                "size_mb": round(f.stat().st_size / 1024 / 1024, 1),
                "mtime": f.stat().st_mtime,
                "pipeline": "real",
                "script_id": None,
            })

    # Final stitched videos
    if Config.FINAL_DIR.exists():
        for f in sorted(Config.FINAL_DIR.glob("*.mp4")):
            all_videos.append({
                "name": f.stem,
                "url": f"/final/{f.name}",
                "size_mb": round(f.stat().st_size / 1024 / 1024, 1),
                "mtime": f.stat().st_mtime,
                "pipeline": "final",
                "script_id": None,
            })

    # Sort by modification time (newest first)
    all_videos.sort(key=lambda x: x["mtime"], reverse=True)

    # Group videos by project
    projects = {}
    for video in all_videos:
        # Determine project key
        if video["script_id"]:
            project_key = f"{video['pipeline']}_{video['script_id']}"
        elif video["name"].startswith("batch_"):
            # Group batch videos together
            batch_num = video["name"].split("_")[1] if "_" in video["name"] else "misc"
            project_key = f"animated_batch_{batch_num}"
        else:
            project_key = f"{video['pipeline']}_misc"

        if project_key not in projects:
            # Try to get a nice name from script metadata
            script_name = None
            if video["script_id"]:
                script_path = Config.SCRIPTS_DIR / f"{video['script_id']}.json"
                if script_path.exists():
                    try:
                        import json
                        with open(script_path) as f:
                            script_data = json.load(f)
                            script_name = script_data.get("name") or script_data.get("title")
                    except:
                        pass

            projects[project_key] = {
                "id": project_key,
                "name": script_name or project_key.replace("_", " ").title(),
                "pipeline": video["pipeline"],
                "script_id": video["script_id"],
                "videos": [],
                "total_size_mb": 0,
                "newest": video["mtime"],
            }

        projects[project_key]["videos"].append(video)
        projects[project_key]["total_size_mb"] += video["size_mb"]
        projects[project_key]["newest"] = max(projects[project_key]["newest"], video["mtime"])

    # Sort projects by newest video
    sorted_projects = sorted(projects.values(), key=lambda x: x["newest"], reverse=True)

    return {
        "videos": all_videos,
        "projects": sorted_projects,
        "count": len(all_videos),
        "project_count": len(sorted_projects),
        "by_pipeline": {
            "stage": len([v for v in all_videos if v["pipeline"] == "stage"]),
            "debate": len([v for v in all_videos if v["pipeline"] == "debate"]),
            "animated": len([v for v in all_videos if v["pipeline"] == "animated"]),
            "real": len([v for v in all_videos if v["pipeline"] == "real"]),
            "final": len([v for v in all_videos if v["pipeline"] == "final"]),
        }
    }


@app.get("/api/stage-vsl/videos/{script_id}")
async def list_stage_vsl_videos(script_id: str):
    """List saved Stage VSL videos for a script."""
    output_dir = Config.ANIMATED_DIR / f"stage_{script_id}"
    if not output_dir.exists():
        return {"videos": [], "count": 0}

    videos = []
    for f in sorted(output_dir.glob("*.mp4")):
        videos.append({
            "name": f.stem,
            "url": f"/animated/stage_{script_id}/{f.name}",
            "size_mb": round(f.stat().st_size / 1024 / 1024, 1),
            "mtime": f.stat().st_mtime,
        })

    return {"videos": videos, "count": len(videos), "script_id": script_id}


@app.get("/api/stage-vsl/download/{script_id}")
async def download_stage_vsl_videos(script_id: str):
    """Download all Stage VSL videos as a zip file."""
    import io
    import zipfile
    from fastapi.responses import StreamingResponse

    output_dir = Config.ANIMATED_DIR / f"stage_{script_id}"
    if not output_dir.exists():
        raise HTTPException(status_code=404, detail="No videos found")

    video_files = list(output_dir.glob("*.mp4"))
    if not video_files:
        raise HTTPException(status_code=404, detail="No videos found")

    # Create zip in memory
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zf:
        for video_path in sorted(video_files):
            zf.write(video_path, video_path.name)

    zip_buffer.seek(0)
    filename = f"stage_vsl_{script_id}.zip"

    return StreamingResponse(
        zip_buffer,
        media_type="application/zip",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@app.get("/api/debate/videos/{script_id}")
async def list_debate_videos(script_id: str):
    """List saved Debate videos for a script."""
    output_dir = Config.ANIMATED_DIR / f"debate_{script_id}"
    if not output_dir.exists():
        return {"videos": [], "count": 0}

    videos = []
    for f in sorted(output_dir.glob("*.mp4")):
        # Extract scene number and optional letter suffix from filename like "debate_scene_07a.mp4"
        import re
        match = re.search(r'scene_(\d+)([a-z]?)', f.stem)
        scene_num = int(match.group(1)) if match else None
        suffix = match.group(2) if match else ""
        # clip_id is the full identifier like "scene_07a"
        clip_id = f"scene_{scene_num:02d}{suffix}" if scene_num else f.stem.replace("debate_", "")

        videos.append({
            "name": f.stem,
            "clip_id": clip_id,
            "scene_number": scene_num,
            "suffix": suffix,  # "a", "b", "c" or "" for non-split clips
            "url": f"/animated/debate_{script_id}/{f.name}",
            "size_mb": round(f.stat().st_size / 1024 / 1024, 1),
            "mtime": f.stat().st_mtime,
        })

    return {"videos": videos, "count": len(videos), "script_id": script_id}


@app.get("/api/debate/download/{script_id}")
async def download_debate_clips(script_id: str):
    """Download all debate clips as a zip file."""
    import zipfile
    import io
    from fastapi.responses import StreamingResponse

    output_dir = Config.ANIMATED_DIR / f"debate_{script_id}"
    if not output_dir.exists():
        raise HTTPException(status_code=404, detail="No clips found")

    clips = sorted(output_dir.glob("*.mp4"))
    if not clips:
        raise HTTPException(status_code=404, detail="No clips found")

    # Create zip in memory
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zf:
        for clip in clips:
            zf.write(clip, clip.name)

    zip_buffer.seek(0)

    return StreamingResponse(
        zip_buffer,
        media_type="application/zip",
        headers={"Content-Disposition": f"attachment; filename=debate_{script_id}_clips.zip"}
    )


@app.get("/api/debate/crowd-avatars")
async def list_crowd_avatars():
    """List available crowd reaction avatars."""
    import re
    avatars = []
    for f in sorted(Config.AVATAR_OUTPUT_DIR.glob("debate_crowd_*.png")):
        # Parse filename like "debate_crowd_nodding_female_1772115947_1.png"
        match = re.search(r'debate_crowd_(\w+)_(\w+)_(\d+)', f.stem)
        if match:
            reaction = match.group(1)  # nodding, skeptical, surprised
            gender = match.group(2)    # male, female
            avatars.append({
                "id": f.stem,
                "path": str(f),
                "url": f"/output/avatars/{f.name}",
                "reaction": reaction,
                "gender": gender,
            })
    return {"avatars": avatars, "count": len(avatars)}


class CrowdClipRequest(BaseModel):
    avatar_id: str
    script_id: str
    reaction_type: str = "nodding"  # "oooo", "nodding", "surprised", "skeptical"

_crowd_jobs = {}

@app.post("/api/debate/generate-crowd-clip")
async def generate_crowd_reaction_clip(req: CrowdClipRequest, background_tasks: BackgroundTasks):
    """Generate a short crowd reaction clip from avatar (async)."""
    import uuid
    from steps.avatar_gen import use_saved_avatar

    avatar_path = use_saved_avatar(req.avatar_id)
    if not avatar_path:
        raise HTTPException(404, "Avatar not found")

    job_id = uuid.uuid4().hex[:8]
    timestamp = int(time.time())
    clip_id = f"crowd_{req.reaction_type}_{timestamp}"

    output_dir = Config.ANIMATED_DIR / f"debate_{req.script_id}"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"{clip_id}.mp4"

    _crowd_jobs[job_id] = {
        "status": "generating",
        "clip_id": clip_id,
        "reaction": req.reaction_type,
        "script_id": req.script_id,
        "output_path": str(output_path),
    }

    def run_generation():
        from steps.video_gen import generate_clip_kling
        import subprocess
        import traceback

        try:
            # Prompts emphasize NO speaking - silent reactions only, looking at speakers not camera
            reaction_prompts = {
                "oooo": "Black woman in audience with impressed 'wow' expression, eyes wide, eyebrows raised. Looking sideways at the speaker. NOT speaking, mouth closed or slightly open in awe. Silent reaction, no talking. Subtle head movement. Natural silent audience reaction at a debate.",
                "nodding": "Black woman in audience nodding head slowly in agreement, slight knowing smile. Looking sideways at the speaker. NOT speaking, mouth closed. Silent approval, no talking. Subtle head nod up and down. Natural silent audience reaction at a debate.",
                "surprised": "Black woman in audience looking surprised, raised eyebrows, eyes widening. Looking sideways at the speaker. NOT speaking, mouth closed. Silent shock reaction, no talking. Natural silent audience reaction at a debate.",
                "skeptical": "Black woman in audience looking skeptical and unconvinced, one eyebrow raised, slight frown. Looking sideways at the speaker. NOT speaking, mouth closed. Silent disapproval, no talking. Slight head tilt. Natural silent audience reaction at a debate.",
            }
            prompt = reaction_prompts.get(req.reaction_type, reaction_prompts["nodding"])

            # Negative prompt to prevent looking at camera
            negative = "looking at camera, eye contact with camera, facing camera, staring at viewer, speaking, talking, moving lips, blur, distort, low quality"

            print(f"[CROWD] Starting generation for {clip_id} with avatar: {avatar_path}")
            video = generate_clip_kling(
                prompt=prompt,
                reference_image_path=avatar_path,
                output_path=output_path,
                duration=3,
                negative_prompt=negative,
                silent_mode=True,  # Skip "speaking to camera" enhancement
            )

            print(f"[CROWD] generate_clip_kling returned: {video}")

            if video and video.exists():
                # Strip audio from the clip
                silent_path = output_path.with_stem(output_path.stem + "_silent")
                try:
                    subprocess.run([
                        "ffmpeg", "-y", "-i", str(output_path),
                        "-c:v", "copy", "-an",  # Copy video, remove audio
                        str(silent_path)
                    ], capture_output=True, timeout=30)
                    if silent_path.exists():
                        output_path.unlink()  # Remove original with audio
                        silent_path.rename(output_path)  # Rename silent to original name
                except Exception as e:
                    print(f"[CROWD] Warning: Could not strip audio: {e}")

                _crowd_jobs[job_id]["status"] = "complete"
                _crowd_jobs[job_id]["url"] = f"/animated/debate_{req.script_id}/{output_path.name}"
                print(f"[CROWD] Complete: {output_path}")
            else:
                _crowd_jobs[job_id]["status"] = "error"
                _crowd_jobs[job_id]["error"] = "Video generation returned None or file doesn't exist"
                print(f"[CROWD] Error: Video generation failed for {clip_id}")
        except Exception as e:
            error_msg = f"{str(e)}\n{traceback.format_exc()}"
            print(f"[CROWD] Exception during generation: {error_msg}")
            _crowd_jobs[job_id]["status"] = "error"
            _crowd_jobs[job_id]["error"] = str(e)

    import threading
    thread = threading.Thread(target=run_generation)
    thread.start()

    return {
        "success": True,
        "job_id": job_id,
        "clip_id": clip_id,
        "status": "generating",
    }


@app.get("/api/debate/crowd-job/{job_id}")
async def get_crowd_job_status(job_id: str):
    """Check crowd clip generation status."""
    if job_id not in _crowd_jobs:
        raise HTTPException(404, "Job not found")
    return _crowd_jobs[job_id]


@app.get("/api/debate/crowd-clips/{script_id}")
async def list_crowd_clips(script_id: str):
    """List generated crowd reaction clips."""
    output_dir = Config.ANIMATED_DIR / f"debate_{script_id}"
    if not output_dir.exists():
        return {"clips": [], "count": 0}

    clips = []
    for f in sorted(output_dir.glob("crowd_*.mp4")):
        clips.append({
            "name": f.stem,
            "url": f"/animated/debate_{script_id}/{f.name}",
            "size_mb": round(f.stat().st_size / 1024 / 1024, 1),
        })
    return {"clips": clips, "count": len(clips)}


@app.post("/api/stage-vsl/generate-avatar")
async def generate_stage_avatar(
    creator_spec: dict,
    camera_angles: list[str] = ["medium"],
):
    """Generate stage speaker avatar images for given camera angles.

    Returns avatar image URLs for each angle.
    """
    from steps.avatar_gen import generate_avatar_kie

    output_dir = Config.AVATAR_OUTPUT_DIR / "stage"
    output_dir.mkdir(parents=True, exist_ok=True)

    results = {}

    for angle in camera_angles:
        stage_spec = {
            **creator_spec,
            "video_style": f"stage_{angle}",
        }

        output_path = output_dir / f"stage_{angle}_{creator_spec.get('gender', 'person')}"
        images = generate_avatar_kie(
            creator_spec=stage_spec,
            output_path=output_path,
            num_variants=1,
        )

        if images:
            results[angle] = {
                "path": str(images[0]),
                "url": f"/output/avatars/stage/{images[0].name}",
            }

    return {
        "success": True,
        "avatars": results,
    }


# ─── Debate Ad Pipeline ──────────────────────────────────────────────────────────

class DebateAdRequest(BaseModel):
    script_id: str
    avatar_id: str  # Guest/challenger avatar
    host_avatar_id: str  # Host/defender avatar
    voice_id: str = "pFZP5JQG7iQjIQuC4Bku"
    clip_limit: Optional[int] = None  # Optional: limit number of clips (for testing)
    scene_number: Optional[int] = None  # Optional: generate only this specific scene
    clip_id: Optional[str] = None  # Optional: generate specific clip by ID (e.g., "scene_07a")

_debate_jobs = {}

@app.post("/api/debate/generate")
async def generate_debate_ad(
    req: DebateAdRequest,
    background_tasks: BackgroundTasks,
):
    """Start Debate Ad pipeline - two speakers with live audience."""
    import uuid
    import threading
    from steps.script_gen import load_script

    job_id = uuid.uuid4().hex[:12]

    script_path = Config.SCRIPTS_DIR / f"{req.script_id}.json"
    if not script_path.exists():
        raise HTTPException(status_code=404, detail="Script not found")

    script = load_script(str(script_path))
    scenes = script["scenes"]

    output_dir = Config.ANIMATED_DIR / f"debate_{req.script_id}"
    output_dir.mkdir(parents=True, exist_ok=True)

    _debate_jobs[job_id] = {
        "status": "starting",
        "script_id": req.script_id,
        "stage": "initializing",
        "progress": 0,
        "avatar_id": req.avatar_id,
        "host_avatar_id": req.host_avatar_id,
        "total_scenes": len(scenes),
        "video_clips": [],
        "errors": [],
    }

    def run_debate():
        try:
            from steps.video_gen import generate_clip_kling, expand_scenes_with_splits
            from steps.avatar_gen import use_saved_avatar
            from prompts.video_scene import debate_speaker_scene

            _debate_jobs[job_id]["stage"] = "loading_avatars"
            _debate_jobs[job_id]["progress"] = 5

            # Load both avatars
            guest_avatar = use_saved_avatar(req.avatar_id)
            host_avatar = use_saved_avatar(req.host_avatar_id)

            _debate_jobs[job_id]["stage"] = "expanding_clips"
            _debate_jobs[job_id]["progress"] = 10

            # Expand scenes into clips
            expanded_clips = expand_scenes_with_splits(scenes)
            print(f"Debate: Expanded {len(scenes)} scenes into {len(expanded_clips)} clips")

            # Filter to specific clip_id if requested (e.g., "scene_07a" for split clips)
            if req.clip_id:
                expanded_clips = [c for c in expanded_clips if c.get("clip_id") == req.clip_id]
                print(f"Debate: Filtered to clip_id {req.clip_id} ({len(expanded_clips)} clips)")
            # Filter to specific scene if requested (all clips for that scene, e.g., 07a, 07b, 07c)
            elif req.scene_number and req.scene_number > 0:
                expanded_clips = [c for c in expanded_clips if c.get("scene_number") == req.scene_number]
                print(f"Debate: Filtered to scene {req.scene_number} ({len(expanded_clips)} clips)")
            # Apply clip limit if specified (for testing)
            elif req.clip_limit and req.clip_limit > 0:
                expanded_clips = expanded_clips[:req.clip_limit]
                print(f"Debate: Limited to {len(expanded_clips)} clips for testing")

            _debate_jobs[job_id]["total_clips"] = len(expanded_clips)

            _debate_jobs[job_id]["stage"] = "generating_video_clips"
            video_clips = []
            total_clips = len(expanded_clips)

            # Build speaker-to-avatar mapping from script creators
            # First creator -> guest avatar, second creator -> host avatar
            speaker_to_avatar = {}
            creators = script.get("creators", [])
            if len(creators) >= 2:
                # Map creator names to avatars
                creator1_name = creators[0].get("name", creators[0].get("id", "")).upper()
                creator2_name = creators[1].get("name", creators[1].get("id", "")).upper()
                if creator1_name:
                    speaker_to_avatar[creator1_name] = ("guest", guest_avatar)
                if creator2_name:
                    speaker_to_avatar[creator2_name] = ("host", host_avatar)
                print(f"Debate: Mapped speakers: {creator1_name}->guest, {creator2_name}->host")

            # Static mappings as fallback
            static_guest = ["HER", "SHE", "CHALLENGER", "PERSON_1", "PERSON ONE", "GUEST", "PERSON 1"]
            static_host = ["HIM", "HE", "DEFENDER", "PERSON_2", "PERSON TWO", "HOST", "PERSON 2"]

            # Prepare all clip tasks
            clip_tasks = []
            for i, clip in enumerate(expanded_clips):
                clip_id = clip.get("clip_id", f"scene_{i+1:02d}")
                speaker = clip.get("speaker", "").upper()

                # Determine which avatar to use based on speaker
                if speaker in speaker_to_avatar:
                    role, avatar_path = speaker_to_avatar[speaker]
                elif speaker in static_guest:
                    role, avatar_path = "guest", guest_avatar
                elif speaker in static_host:
                    role, avatar_path = "host", host_avatar
                else:
                    role = "guest" if i % 2 == 0 else "host"
                    avatar_path = guest_avatar if role == "guest" else host_avatar

                prompt = debate_speaker_scene(
                    dialogue=clip.get("dialogue", ""),
                    speaker=speaker,
                    emotion=clip.get("emotion", "passionate"),
                    role=role,
                    duration=clip.get("duration_seconds", 6),
                )

                output_path = output_dir / f"debate_{clip_id}.mp4"

                clip_tasks.append({
                    "index": i,
                    "clip_id": clip_id,
                    "scene_number": clip.get("scene_number", i + 1),
                    "speaker": speaker,
                    "role": role,
                    "prompt": prompt,
                    "avatar_path": avatar_path,
                    "output_path": output_path,
                    "duration": clip.get("duration_seconds", 6),
                })

            # Generate all clips in parallel
            from concurrent.futures import ThreadPoolExecutor, as_completed

            completed_count = [0]  # Use list to allow mutation in closure

            def generate_single_clip(task):
                # Delete existing file before regenerating (for Redo functionality)
                if task["output_path"].exists():
                    task["output_path"].unlink()
                    print(f"Deleted existing clip for regeneration: {task['output_path'].name}")

                video = generate_clip_kling(
                    prompt=task["prompt"],
                    reference_image_path=task["avatar_path"],
                    output_path=task["output_path"],
                    duration=task["duration"],
                )
                completed_count[0] += 1
                _debate_jobs[job_id]["stage"] = f"generating_clips ({completed_count[0]}/{total_clips} done)"
                _debate_jobs[job_id]["progress"] = 10 + int((completed_count[0] / total_clips) * 80)

                if video and video.exists():
                    return {
                        "clip_id": task["clip_id"],
                        "scene_number": task["scene_number"],
                        "speaker": task["speaker"],
                        "role": task["role"],
                        "path": str(video),
                        "url": f"/animated/debate_{req.script_id}/{video.name}",
                    }
                return None

            _debate_jobs[job_id]["stage"] = f"generating_clips (0/{total_clips} done)"

            # Run all clips in parallel with max 5 concurrent
            max_parallel = min(5, total_clips)
            print(f"Debate: Generating {total_clips} clips in parallel (max {max_parallel} concurrent)")

            with ThreadPoolExecutor(max_workers=max_parallel) as executor:
                futures = {executor.submit(generate_single_clip, task): task for task in clip_tasks}
                for future in as_completed(futures):
                    result = future.result()
                    if result:
                        video_clips.append(result)

            # Sort by clip_id to maintain order
            video_clips.sort(key=lambda x: x["clip_id"])

            _debate_jobs[job_id]["video_clips"] = video_clips
            _debate_jobs[job_id]["status"] = "complete"
            _debate_jobs[job_id]["progress"] = 100

        except Exception as e:
            print(f"Debate error: {e}")
            import traceback
            traceback.print_exc()
            _debate_jobs[job_id]["status"] = "error"
            _debate_jobs[job_id]["errors"].append(str(e))

    thread = threading.Thread(target=run_debate)
    thread.start()

    return {
        "job_id": job_id,
        "status": "started",
        "total_scenes": len(scenes),
    }


@app.get("/api/debate/status/{job_id}")
async def get_debate_status(job_id: str):
    """Get debate generation status."""
    if job_id not in _debate_jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    return _debate_jobs[job_id]


# ─── Pixar Animated Characters Pipeline ──────────────────────────────────────────

class PixarCharacterRequest(BaseModel):
    character_type: str  # "heart", "liver", "kidney", "uterus", "fallopian"
    pose: str = "intro"  # "intro" or "action"
    num_variants: int = 1


class PixarSquadRequest(BaseModel):
    scene_type: str = "squad"  # "squad", "capsule", "product_hero"
    num_variants: int = 1


class PixarVideoRequest(BaseModel):
    character_type: str
    dialogue: str = None  # If None, uses default dialogue
    voice_id: str = None  # If None, uses character's default voice


_pixar_jobs = {}


@app.get("/api/pixar/characters")
async def list_pixar_characters():
    """List available Pixar characters and their info."""
    from prompts.pixar_prompts import CHARACTERS, VOICE_IDS

    characters = []
    for char_type, char_info in CHARACTERS.items():
        characters.append({
            "type": char_type,
            "name": char_info["name"],
            "color": char_info["color"],
            "personality": char_info["personality"],
            "voice_gender": char_info["voice_gender"],
            "voice_id": VOICE_IDS.get(char_type),
            "dialogue_example": char_info["dialogue_example"],
        })

    return {"characters": characters}


@app.post("/api/pixar/generate-image")
async def generate_pixar_character_image(
    req: PixarCharacterRequest,
    background_tasks: BackgroundTasks,
):
    """Generate Pixar-style character image."""
    from steps.pixar_gen import generate_character_image, create_pixar_job, update_pixar_job
    import threading

    job_id = create_pixar_job(
        "character_image",
        character_type=req.character_type,
        pose=req.pose,
        num_variants=req.num_variants,
    )

    def run_generation():
        try:
            update_pixar_job(job_id, status="generating", stage=f"Generating {req.character_type} {req.pose}")

            images = generate_character_image(
                character_type=req.character_type,
                pose=req.pose,
                num_variants=req.num_variants,
            )

            results = []
            for img_path in images:
                results.append({
                    "path": str(img_path),
                    "url": f"/animated/characters/{img_path.name}",
                })

            update_pixar_job(job_id, status="completed", results=results)

        except Exception as e:
            update_pixar_job(job_id, status="failed", errors=[str(e)])

    thread = threading.Thread(target=run_generation)
    thread.start()

    return {
        "job_id": job_id,
        "status": "started",
        "character": req.character_type,
        "pose": req.pose,
    }


@app.post("/api/pixar/generate-squad")
async def generate_pixar_squad_image(
    req: PixarSquadRequest,
    background_tasks: BackgroundTasks,
):
    """Generate squad/group shot of all 5 characters."""
    from steps.pixar_gen import generate_squad_image, create_pixar_job, update_pixar_job
    import threading

    job_id = create_pixar_job(
        "squad_image",
        scene_type=req.scene_type,
        num_variants=req.num_variants,
    )

    def run_generation():
        try:
            update_pixar_job(job_id, status="generating", stage=f"Generating {req.scene_type} shot")

            images = generate_squad_image(
                scene_type=req.scene_type,
                num_variants=req.num_variants,
            )

            results = []
            for img_path in images:
                results.append({
                    "path": str(img_path),
                    "url": f"/animated/characters/{img_path.name}",
                })

            update_pixar_job(job_id, status="completed", results=results)

        except Exception as e:
            update_pixar_job(job_id, status="failed", errors=[str(e)])

    thread = threading.Thread(target=run_generation)
    thread.start()

    return {
        "job_id": job_id,
        "status": "started",
        "scene_type": req.scene_type,
    }


@app.post("/api/pixar/generate-video")
async def generate_pixar_video(
    req: PixarVideoRequest,
    background_tasks: BackgroundTasks,
):
    """Generate Pixar character video with dialogue."""
    from steps.pixar_gen import (
        get_character_script,
        get_latest_character_image,
        create_pixar_job,
        update_pixar_job,
    )
    from steps.video_gen import generate_clip_kling
    from prompts.video_scene import pixar_character_scene
    from prompts.pixar_prompts import get_character_info, get_voice_id
    import threading

    # Get character info
    char_info = get_character_info(req.character_type)
    dialogue = req.dialogue or char_info["dialogue_example"]
    voice_id = req.voice_id or get_voice_id(req.character_type)

    # Check for character image
    char_image = get_latest_character_image(req.character_type, "intro")
    if not char_image:
        raise HTTPException(
            status_code=400,
            detail=f"No image found for {req.character_type}. Generate an image first."
        )

    job_id = create_pixar_job(
        "character_video",
        character_type=req.character_type,
        dialogue=dialogue,
        voice_id=voice_id,
        image_path=str(char_image),
    )

    def run_video_generation():
        try:
            update_pixar_job(job_id, status="generating", stage="Building video prompt")

            # Build video prompt
            prompt = pixar_character_scene(
                dialogue=dialogue,
                character_type=req.character_type,
                action=char_info.get("action_description"),
                duration=6,
            )

            update_pixar_job(job_id, stage="Generating video with Kling")

            # Generate video
            output_dir = Config.ANIMATED_DIR / "pixar_videos"
            output_dir.mkdir(parents=True, exist_ok=True)

            import time
            timestamp = int(time.time())
            output_path = output_dir / f"{req.character_type}_{timestamp}.mp4"

            result = generate_clip_kling(
                prompt=prompt,
                reference_image_path=char_image,
                output_path=output_path,
                duration=6,
            )

            if result:
                update_pixar_job(
                    job_id,
                    status="completed",
                    results=[{
                        "path": str(result),
                        "url": f"/animated/pixar_videos/{result.name}",
                    }],
                )
            else:
                update_pixar_job(job_id, status="failed", errors=["Video generation failed"])

        except Exception as e:
            update_pixar_job(job_id, status="failed", errors=[str(e)])

    thread = threading.Thread(target=run_video_generation)
    thread.start()

    return {
        "job_id": job_id,
        "status": "started",
        "character": req.character_type,
        "dialogue": dialogue[:50] + "..." if len(dialogue) > 50 else dialogue,
    }


@app.get("/api/pixar/status/{job_id}")
async def get_pixar_status(job_id: str):
    """Get Pixar generation job status."""
    from steps.pixar_gen import get_pixar_job

    job = get_pixar_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@app.get("/api/pixar/images")
async def list_pixar_images(character_type: str = None):
    """List saved Pixar character images."""
    from steps.pixar_gen import list_saved_character_images

    images = list_saved_character_images(character_type)

    return {
        "images": [
            {
                "name": img.stem,
                "path": str(img),
                "url": f"/animated/characters/{img.name}",
                "mtime": img.stat().st_mtime,
            }
            for img in images
        ],
        "count": len(images),
    }


@app.get("/api/pixar/videos")
async def list_pixar_videos():
    """List saved Pixar character videos."""
    video_dir = Config.ANIMATED_DIR / "pixar_videos"
    if not video_dir.exists():
        return {"videos": [], "count": 0}

    videos = []
    for f in sorted(video_dir.glob("*.mp4"), key=lambda p: p.stat().st_mtime, reverse=True):
        videos.append({
            "name": f.stem,
            "path": str(f),
            "url": f"/animated/pixar_videos/{f.name}",
            "size_mb": round(f.stat().st_size / 1024 / 1024, 1),
            "mtime": f.stat().st_mtime,
        })

    return {"videos": videos, "count": len(videos)}


@app.get("/api/pixar/script")
async def get_pixar_full_script():
    """Get full video script with all characters."""
    from steps.pixar_gen import get_full_video_script

    return {"scenes": get_full_video_script()}


class PixarPipelineRequest(BaseModel):
    script_id: str = None  # If provided, load script from file
    scenes: list = None  # Or provide scenes directly
    generate_images: bool = True  # Generate new images or use existing


@app.post("/api/pixar/pipeline")
async def run_pixar_pipeline_endpoint(
    req: PixarPipelineRequest,
    background_tasks: BackgroundTasks,
):
    """Run full Pixar video pipeline.

    Either provide script_id to load a parsed script, or scenes directly.
    Returns job_id to poll for status.
    """
    from steps.pixar_gen import (
        run_pixar_pipeline,
        create_pixar_job,
        update_pixar_job,
        get_full_video_script,
    )
    import threading

    # Get scenes
    scenes = req.scenes
    if not scenes and req.script_id:
        # Load from script file
        script_path = Config.SCRIPTS_DIR / f"{req.script_id}.json"
        if script_path.exists():
            with open(script_path) as f:
                script_data = json.load(f)
                scenes = script_data.get("scenes", [])

    if not scenes:
        # Use default full script
        scenes = get_full_video_script()

    job_id = create_pixar_job(
        "pipeline",
        scenes=scenes,
        total_scenes=len(scenes),
    )

    def run_pipeline():
        try:
            update_pixar_job(job_id, status="generating", stage="Starting pipeline")

            results = run_pixar_pipeline(scenes)

            update_pixar_job(
                job_id,
                status="completed",
                results=results["videos"],
                errors=results["errors"],
                completed=results["completed"],
                total=results["total_scenes"],
            )
        except Exception as e:
            update_pixar_job(job_id, status="failed", errors=[str(e)])

    thread = threading.Thread(target=run_pipeline)
    thread.start()

    return {
        "job_id": job_id,
        "status": "started",
        "total_scenes": len(scenes),
    }


@app.post("/api/pixar/generate-scene")
async def generate_pixar_scene_endpoint(
    character_type: str,
    dialogue: str = None,
    background_tasks: BackgroundTasks = None,
):
    """Generate a single Pixar scene (image + video).

    Simpler endpoint for generating one character at a time.
    """
    from steps.pixar_gen import (
        generate_character_image,
        generate_pixar_video,
        get_latest_character_image,
        create_pixar_job,
        update_pixar_job,
        get_character_info,
    )
    import threading

    char_info = get_character_info(character_type)
    if dialogue is None:
        dialogue = char_info["dialogue_example"]

    job_id = create_pixar_job(
        "scene",
        character_type=character_type,
        dialogue=dialogue,
    )

    def run_scene_generation():
        try:
            # Step 1: Generate image if needed
            update_pixar_job(job_id, status="generating", stage="Generating image")
            image_path = get_latest_character_image(character_type, "intro")

            if not image_path:
                images = generate_character_image(character_type, "intro", num_variants=1)
                if images:
                    image_path = images[0]
                else:
                    update_pixar_job(job_id, status="failed", errors=["Failed to generate image"])
                    return

            # Step 2: Generate video
            update_pixar_job(job_id, stage="Generating video")
            video_path = generate_pixar_video(
                character_type=character_type,
                dialogue=dialogue,
                image_path=image_path,
            )

            if video_path:
                update_pixar_job(
                    job_id,
                    status="completed",
                    results=[{
                        "image": str(image_path),
                        "video": str(video_path),
                        "video_url": f"/animated/pixar_videos/{video_path.name}",
                    }],
                )
            else:
                update_pixar_job(job_id, status="failed", errors=["Failed to generate video"])

        except Exception as e:
            update_pixar_job(job_id, status="failed", errors=[str(e)])

    thread = threading.Thread(target=run_scene_generation)
    thread.start()

    return {
        "job_id": job_id,
        "status": "started",
        "character_type": character_type,
    }


# ─── Comparison Animation Pipeline ─────────────────────────────────────────────

class ComparisonSceneRequest(BaseModel):
    scene_number: int
    job_id: Optional[str] = None


class AnswerQuestionsRequest(BaseModel):
    job_id: str
    answers: dict  # question -> answer mapping


@app.post("/api/comparison/upload")
async def upload_comparison_script(
    file: UploadFile = File(...),
    background_tasks: BackgroundTasks = None,
):
    """Upload and parse a movie animation script (.docx) using AI."""
    from steps.comparison_gen import parse_comparison_docx, create_comparison_job

    if not file.filename.endswith(".docx"):
        raise HTTPException(400, "Only .docx files are supported")

    # Save uploaded file
    upload_dir = Config.OUTPUT_DIR / "comparison_uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)

    import uuid
    file_id = uuid.uuid4().hex[:8]
    file_path = upload_dir / f"{file_id}_{file.filename}"

    with open(file_path, "wb") as f:
        content = await file.read()
        f.write(content)

    # Parse the script using AI
    try:
        script_data = parse_comparison_docx(file_path, use_ai=True)
    except Exception as e:
        raise HTTPException(400, f"Failed to parse script: {str(e)}")

    # Check if parsing was successful
    if not script_data.get("success", True):
        return {
            "success": False,
            "error": script_data.get("error", "Unknown parsing error"),
            "questions": script_data.get("questions", []),
            "file_path": str(file_path),
        }

    # Create job
    job_id = create_comparison_job(script_data)

    # Store file path in job for potential re-parsing
    from steps.comparison_gen import update_comparison_job
    update_comparison_job(job_id, file_path=str(file_path))

    return {
        "success": True,
        "job_id": job_id,
        "title": script_data.get("title", "Movie Animation"),
        "format_detected": script_data.get("format_detected", "unknown"),
        "scenes": script_data.get("scenes", []),
        "characters": script_data.get("characters", []),
        "total_scenes": len(script_data.get("scenes", [])),
        "questions": script_data.get("questions", []),  # Questions for user if any
    }


@app.post("/api/comparison/answer-questions")
async def answer_script_questions(req: AnswerQuestionsRequest):
    """Re-parse script with user's answers to clarifying questions."""
    from steps.comparison_gen import get_comparison_job, update_comparison_job
    from steps.smart_script_parser import answer_parser_questions
    from docx import Document

    job = get_comparison_job(req.job_id)
    if not job:
        raise HTTPException(404, "Job not found")

    file_path = job.get("file_path")
    if not file_path:
        raise HTTPException(400, "No file path stored for this job")

    # Read original content
    doc = Document(file_path)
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

    # Re-parse with answers
    script_data = answer_parser_questions(
        job.get("script_data", {}),
        req.answers,
        content,
    )

    # Update job with new data
    update_comparison_job(
        req.job_id,
        script_data=script_data,
        status="parsed",
    )

    return {
        "success": script_data.get("success", False),
        "job_id": req.job_id,
        "title": script_data.get("title", "Movie Animation"),
        "scenes": script_data.get("scenes", []),
        "characters": script_data.get("characters", []),
        "total_scenes": len(script_data.get("scenes", [])),
        "questions": script_data.get("questions", []),
    }


@app.post("/api/comparison/generate-images")
async def generate_comparison_images(
    job_id: str,
    background_tasks: BackgroundTasks = None,
    use_references: bool = True,
    force_regenerate: bool = False,
    sequential_mode: bool = False,
):
    """Generate images for all scenes in a comparison job.

    Args:
        job_id: Job ID
        use_references: If True, generate character references first for consistency
        force_regenerate: If True, regenerate all images even if they already exist
        sequential_mode: If True, each scene uses previous scene's output as reference
                        (Scene 1 → Scene 2 → Scene 3) for better character consistency
    """
    from steps.comparison_gen import (
        get_comparison_job,
        update_comparison_job,
        generate_all_comparison_images,
    )
    import threading

    job = get_comparison_job(job_id)
    if not job:
        raise HTTPException(404, "Job not found")

    def run_image_generation():
        try:
            update_comparison_job(job_id, status="generating_images")
            output_dir = Config.ANIMATED_DIR / job_id
            # Pass job_id for reference tracking and use_references flag
            images = generate_all_comparison_images(
                job["script_data"],
                output_dir,
                job_id=job_id,
                use_references=use_references,
                force_regenerate=force_regenerate,
                sequential_mode=sequential_mode,
            )
            update_comparison_job(
                job_id,
                status="images_complete",
                images=[str(p) for p in images],
            )
        except Exception as e:
            update_comparison_job(job_id, status="failed", errors=[str(e)])

    thread = threading.Thread(target=run_image_generation)
    thread.start()

    return {"job_id": job_id, "status": "generating_images", "use_references": use_references, "force_regenerate": force_regenerate, "sequential_mode": sequential_mode}


@app.post("/api/comparison/generate-scene-image")
async def generate_single_comparison_image(
    job_id: str,
    scene_number: int,
    background_tasks: BackgroundTasks,
    use_references: bool = True,
):
    """Generate image for a single scene (async - returns immediately).

    Args:
        job_id: Job ID
        scene_number: Scene number to generate
        use_references: If True, use character reference images for consistency
    """
    from steps.comparison_gen import (
        get_comparison_job,
        generate_comparison_scene_image,
        update_comparison_job,
        get_references_for_scene,
    )

    job = get_comparison_job(job_id)
    if not job:
        raise HTTPException(404, "Job not found")

    script_data = job["script_data"]
    scenes = script_data.get("scenes", [])
    characters = script_data.get("characters", [])

    scene = next((s for s in scenes if s.get("scene_number") == scene_number), None)
    if not scene:
        raise HTTPException(404, f"Scene {scene_number} not found")

    output_dir = Config.ANIMATED_DIR / job_id

    def generate_in_background():
        """Run generation in background thread."""
        try:
            # Get reference images if enabled
            refs = get_references_for_scene(job_id, scene, characters) if use_references else None
            print(f"=== GENERATING SCENE {scene_number}: {scene.get('name')} ===")
            print(f"    Reference URLs: {refs if refs else 'NONE!'}")
            image_path = generate_comparison_scene_image(scene, characters, output_dir, reference_images=refs, all_scenes=scenes)
            if image_path:
                scene["image_path"] = str(image_path)
                update_comparison_job(job_id, script_data=script_data)
                print(f"Scene {scene_number} image complete: {image_path}")
        except Exception as e:
            print(f"Error generating scene {scene_number}: {e}")

    background_tasks.add_task(generate_in_background)

    return {
        "status": "generating",
        "scene_number": scene_number,
        "use_references": use_references,
        "message": f"Scene {scene_number} generation started. Poll /api/comparison/images/{job_id} for completion.",
    }


@app.post("/api/comparison/generate-scene-video")
async def generate_single_comparison_video(
    job_id: str,
    scene_number: int,
    background_tasks: BackgroundTasks,
    provider: str = "kling",  # "kling" (better speech) or "veo"
):
    """Generate video for a single scene (async - returns immediately)."""
    from steps.comparison_gen import (
        get_comparison_job,
        generate_comparison_scene_video,
        update_comparison_job,
    )
    from pathlib import Path

    job = get_comparison_job(job_id)
    if not job:
        raise HTTPException(404, "Job not found")

    script_data = job["script_data"]
    scenes = script_data.get("scenes", [])
    characters = script_data.get("characters", [])

    scene = next((s for s in scenes if s.get("scene_number") == scene_number), None)
    if not scene:
        raise HTTPException(404, f"Scene {scene_number} not found")

    image_path = scene.get("image_path")

    # If image_path not in job data, try to find it on disk
    if not image_path or not Path(image_path).exists():
        output_dir = Config.ANIMATED_DIR / job_id
        # Look for image file matching scene number
        matching_images = list(output_dir.glob(f"scene_{scene_number}_*.png"))
        if matching_images:
            image_path = str(matching_images[0])
            scene["image_path"] = image_path
            update_comparison_job(job_id, script_data=script_data)
        else:
            raise HTTPException(400, f"Scene {scene_number} has no image. Generate image first.")

    output_dir = Config.ANIMATED_DIR / job_id

    def generate_in_background():
        """Run video generation in background thread."""
        try:
            video_path = generate_comparison_scene_video(
                scene, characters, Path(image_path), output_dir, provider=provider,
                all_scenes=scenes  # Pass all scenes for continuity tracking
            )
            if video_path:
                scene["video_path"] = str(video_path)
                update_comparison_job(job_id, script_data=script_data)
                print(f"Scene {scene_number} video complete: {video_path}")
        except Exception as e:
            print(f"Error generating video for scene {scene_number}: {e}")

    background_tasks.add_task(generate_in_background)

    return {
        "status": "generating",
        "scene_number": scene_number,
        "message": f"Scene {scene_number} video generation started. Poll /api/comparison/videos/{job_id} for completion.",
    }


@app.post("/api/comparison/generate-videos")
async def generate_comparison_videos(
    job_id: str,
    background_tasks: BackgroundTasks = None,
):
    """Generate videos for all scenes (requires images first)."""
    from steps.comparison_gen import (
        get_comparison_job,
        update_comparison_job,
        generate_all_comparison_videos,
    )
    import threading

    job = get_comparison_job(job_id)
    if not job:
        raise HTTPException(404, "Job not found")

    if not job.get("images"):
        raise HTTPException(400, "Generate images first")

    def run_video_generation():
        try:
            update_comparison_job(job_id, status="generating_videos")
            output_dir = Config.ANIMATED_DIR / job_id
            videos = generate_all_comparison_videos(job["script_data"], output_dir)
            update_comparison_job(
                job_id,
                status="completed",
                videos=[str(p) for p in videos],
            )
        except Exception as e:
            update_comparison_job(job_id, status="failed", errors=[str(e)])

    thread = threading.Thread(target=run_video_generation)
    thread.start()

    return {"job_id": job_id, "status": "generating_videos"}


@app.get("/api/comparison/status/{job_id}")
async def get_comparison_status(job_id: str):
    """Get comparison job status."""
    from steps.comparison_gen import get_comparison_job

    job = get_comparison_job(job_id)
    if not job:
        raise HTTPException(404, "Job not found")

    return job


@app.get("/api/comparison/images/{job_id}")
async def list_comparison_job_images(job_id: str):
    """List images for a comparison job."""
    from steps.comparison_gen import list_comparison_images

    images = list_comparison_images(job_id)
    return {"images": images}


@app.get("/api/comparison/videos/{job_id}")
async def list_comparison_job_videos(job_id: str):
    """List videos for a comparison job."""
    from steps.comparison_gen import list_comparison_videos

    videos = list_comparison_videos(job_id)
    return {"videos": videos}


@app.post("/api/comparison/stitch/{job_id}")
async def stitch_comparison_videos(
    job_id: str,
    crossfade: float = 0.3,
):
    """Stitch all comparison videos into final video."""
    from steps.comparison_gen import list_comparison_videos
    from steps.stitcher import stitch_clips
    from pathlib import Path
    import re

    videos = list_comparison_videos(job_id)
    if not videos:
        raise HTTPException(400, "No videos to stitch")

    # Sort by scene number
    def get_scene_num(v):
        match = re.search(r'scene_(\d+)', v['name'])
        return int(match.group(1)) if match else 999

    videos_sorted = sorted(videos, key=get_scene_num)
    video_paths = [Path(v['path']) for v in videos_sorted]

    # Check all files exist
    missing = [str(p) for p in video_paths if not p.exists()]
    if missing:
        raise HTTPException(400, f"Missing video files: {missing}")

    output_dir = Config.ANIMATED_DIR / job_id
    output_path = output_dir / "final_stitched.mp4"

    transition = "crossfade" if crossfade > 0 else "none"
    result = stitch_clips(video_paths, output_path, transition=transition)

    if result and result.exists():
        return {
            "status": "success",
            "path": str(result),
            "url": f"/output/animated/{job_id}/{result.name}",
            "clips_count": len(video_paths),
            "size_mb": round(result.stat().st_size / (1024 * 1024), 2),
        }
    else:
        raise HTTPException(500, "Stitching failed")


@app.post("/api/comparison/upscale/{job_id}")
async def upscale_comparison_video(
    job_id: str,
    method: str = "ffmpeg",  # "ffmpeg" (local, fast) or "fal" (AI upscaler)
    target_height: int = 1920,  # For FFmpeg: target height (1920 = 4K for 9:16)
    scale: int = 2,  # For FAL: 2x or 4x
):
    """Upscale the stitched video.

    Methods:
    - ffmpeg: Local FFmpeg upscaling with lanczos (fast, free)
    - fal: AI upscaling via fal.ai (slower, paid, better quality)
    """
    from steps.video_gen import upscale_video_ffmpeg, upscale_video_fal
    from pathlib import Path

    output_dir = Config.ANIMATED_DIR / job_id
    stitched_path = output_dir / "final_stitched.mp4"

    if not stitched_path.exists():
        raise HTTPException(400, "No stitched video found. Stitch first.")

    upscaled_path = output_dir / "final_upscaled.mp4"

    if method == "fal":
        result = upscale_video_fal(stitched_path, upscaled_path, scale=scale)
    else:
        result = upscale_video_ffmpeg(stitched_path, upscaled_path, target_height=target_height)

    if result and result.exists():
        return {
            "status": "success",
            "path": str(result),
            "url": f"/output/animated/{job_id}/{result.name}",
            "size_mb": round(result.stat().st_size / (1024 * 1024), 2),
            "method": method,
        }
    else:
        raise HTTPException(500, f"Upscaling failed ({method})")


@app.post("/api/comparison/generate-character-reference")
async def generate_character_reference(
    job_id: str,
    character_name: str,
    background_tasks: BackgroundTasks,
):
    """Generate a reference image for a character.

    Generates a standalone character image and uploads it as a reference.
    This should be done before generating scene images for consistency.
    """
    from steps.comparison_gen import (
        get_comparison_job,
        update_comparison_job,
    )
    from steps.pixar_gen import generate_pixar_image_kie, upload_image_for_reference
    from prompts.comparison_prompts import character_reference_prompt
    from pathlib import Path
    import time

    job = get_comparison_job(job_id)
    if not job:
        raise HTTPException(404, "Job not found")

    script_data = job.get("script_data", {})
    characters = script_data.get("characters", [])

    # Find the character
    char = next((c for c in characters if c.get("name", "").lower() == character_name.lower()), None)
    if not char:
        # Try partial match
        char = next((c for c in characters if character_name.lower() in c.get("name", "").lower()), None)

    if not char:
        raise HTTPException(404, f"Character not found: {character_name}")

    def generate_in_background():
        """Generate character reference in background."""
        try:
            # Generate the character reference image
            output_dir = Config.ANIMATED_DIR / job_id / "characters"
            output_dir.mkdir(parents=True, exist_ok=True)
            timestamp = int(time.time())
            output_path = output_dir / f"{character_name.replace(' ', '_')}_{timestamp}.png"

            # Build character reference prompt
            prompt = character_reference_prompt(char)

            print(f"Generating character reference for: {character_name}")
            print(f"Prompt: {prompt[:200]}...")

            image_path = generate_pixar_image_kie(prompt, output_path)

            if image_path and image_path.exists():
                # Upload as reference
                url = upload_image_for_reference(image_path)
                if url:
                    # Store in job
                    refs = job.get("character_references", {})
                    refs[character_name] = [url]  # Replace any existing
                    update_comparison_job(job_id, character_references=refs)
                    print(f"Character reference ready: {character_name} -> {url}")
                else:
                    print(f"Failed to upload reference for {character_name}")
            else:
                print(f"Failed to generate image for {character_name}")

        except Exception as e:
            print(f"Error generating character reference: {e}")
            import traceback
            traceback.print_exc()

    background_tasks.add_task(generate_in_background)

    return {
        "status": "generating",
        "character_name": character_name,
        "message": f"Character reference generation started for {character_name}",
    }


@app.post("/api/comparison/set-reference/{job_id}")
async def set_character_reference(
    job_id: str,
    speaker: str,
    image_path: str,
):
    """Set a reference image for a character/speaker.

    This allows manually approving an image as the reference for a character,
    which will be used for all subsequent scenes with that speaker.
    """
    from steps.comparison_gen import (
        get_comparison_job,
        update_comparison_job,
    )
    from steps.pixar_gen import upload_image_for_reference
    from pathlib import Path

    job = get_comparison_job(job_id)
    if not job:
        raise HTTPException(404, "Job not found")

    img_path = Path(image_path)
    if not img_path.exists():
        raise HTTPException(404, f"Image not found: {image_path}")

    # Upload image to kie.ai
    url = upload_image_for_reference(img_path)
    if not url:
        raise HTTPException(500, "Failed to upload reference image")

    # Update job's character references
    refs = job.get("character_references", {})
    if speaker not in refs:
        refs[speaker] = []
    refs[speaker].append(url)
    update_comparison_job(job_id, character_references=refs)

    return {
        "status": "success",
        "speaker": speaker,
        "reference_url": url,
        "total_references": len(refs.get(speaker, [])),
    }


@app.get("/api/comparison/references/{job_id}")
async def get_character_references(job_id: str):
    """Get all character reference images for a job."""
    from steps.comparison_gen import get_comparison_job

    job = get_comparison_job(job_id)
    if not job:
        raise HTTPException(404, "Job not found")

    refs = job.get("character_references", {})
    return {
        "job_id": job_id,
        "character_references": refs,
        "characters": list(refs.keys()),
    }


@app.delete("/api/comparison/references/{job_id}")
async def clear_character_references(job_id: str, speaker: str = None):
    """Clear character reference images for a job.

    Args:
        job_id: Job ID
        speaker: Optional speaker name. If provided, only clears that speaker's refs.
                 If not provided, clears all references.
    """
    from steps.comparison_gen import get_comparison_job, update_comparison_job

    job = get_comparison_job(job_id)
    if not job:
        raise HTTPException(404, "Job not found")

    refs = job.get("character_references", {})

    if speaker:
        if speaker in refs:
            del refs[speaker]
    else:
        refs = {}

    update_comparison_job(job_id, character_references=refs)

    return {
        "status": "success",
        "cleared": speaker or "all",
        "remaining_references": refs,
    }


# ─── Notion Integration ────────────────────────────────────────────────────────

from steps.notion_integration import (
    test_connection as notion_test_connection,
    get_ready_videos as notion_get_ready_videos,
    fetch_google_doc_content,
    update_notion_status as notion_update_status,
    fetch_and_parse_video,
    get_all_ready_with_scripts,
)


class NotionStatusUpdateRequest(BaseModel):
    page_id: str
    status: str  # 'Processing', 'Review', 'Complete'


class NotionFetchScriptRequest(BaseModel):
    page_id: str
    google_doc_url: str


class NotionBatchGenerateRequest(BaseModel):
    items: list[dict]  # [{notion_page_id, script_id, avatar_id, technique}]


@app.get("/api/notion/test")
async def test_notion_connection():
    """Test Notion API connectivity and database access."""
    result = notion_test_connection()
    if not result.get("success"):
        raise HTTPException(status_code=500, detail=result.get("error", "Connection failed"))
    return result


@app.get("/api/notion/queue")
async def get_notion_queue(auto_fetch: bool = True):
    """Get all videos ready for editing from Notion.

    By default, auto-fetches and parses scripts from Google Docs.
    Set auto_fetch=false to skip script fetching.
    """
    from steps.script_gen import save_script
    from steps.script_parser import parse_marked_sections

    items = notion_get_ready_videos()

    if not auto_fetch:
        return {"items": items, "count": len(items)}

    # Auto-fetch and parse scripts
    for item in items:
        doc_url = item.get("google_doc_url", "")
        if not doc_url:
            item["script"] = None
            item["script_error"] = "No Google Doc URL"
            continue

        try:
            content = fetch_google_doc_content(doc_url)
            if not content:
                item["script"] = None
                item["script_error"] = "Failed to fetch Google Doc"
                continue

            # Parse the script
            parsed = parse_marked_sections(content)

            if parsed.get("scenes"):
                scenes = parsed["scenes"]
                creators = parsed.get("creators", [])
            else:
                paragraphs = [p.strip() for p in content.strip().split('\n\n') if p.strip()]
                if len(paragraphs) == 1:
                    paragraphs = [p.strip() for p in content.strip().split('\n') if p.strip()]

                scenes = []
                for i, para in enumerate(paragraphs):
                    if para and len(para) > 10:
                        scenes.append({
                            "scene_number": i + 1,
                            "dialogue": para,
                            "speaker": "Solo",
                            "emotion": "confident",
                            "style": "ugc",
                        })
                creators = []

            if scenes:
                page_id = item.get("notion_page_id", "unknown")
                result = {
                    "scenes": scenes,
                    "creators": creators,
                    "title": item.get("title") or f"notion_{page_id[:8]}",
                    "format": "solo_authority",
                }
                script_path = save_script(result)
                script_id = script_path.stem if hasattr(script_path, 'stem') else str(script_path).split('/')[-1].replace('.json', '')
                result["id"] = script_id
                result["notion_page_id"] = page_id
                item["script"] = result
            else:
                item["script"] = None
                item["script_error"] = "No scenes found"

        except Exception as e:
            print(f"Error fetching script for {item.get('title')}: {e}")
            item["script"] = None
            item["script_error"] = str(e)

    return {
        "items": items,
        "count": len(items),
        "scripts_loaded": sum(1 for i in items if i.get("script")),
    }


@app.post("/api/notion/fetch-script")
async def fetch_notion_script(req: NotionFetchScriptRequest):
    """Fetch and parse script from a single Notion item's Google Doc.

    Returns parsed script in standard format.
    """
    # First, fetch the Google Doc content
    content = fetch_google_doc_content(req.google_doc_url)
    if not content:
        raise HTTPException(status_code=400, detail="Failed to fetch Google Doc. Make sure it's shared with 'Anyone with link'.")

    # Parse using the existing script parser (same as /api/scripts/parse)
    try:
        from steps.script_gen import save_script
        from steps.script_parser import parse_marked_sections

        # Try to parse marked sections first
        parsed = parse_marked_sections(content)

        if parsed.get("scenes"):
            scenes = parsed["scenes"]
            creators = parsed.get("creators", [])
        else:
            # Fallback: Split script into paragraphs
            paragraphs = [p.strip() for p in content.strip().split('\n\n') if p.strip()]
            if len(paragraphs) == 1:
                paragraphs = [p.strip() for p in content.strip().split('\n') if p.strip()]

            scenes = []
            for i, para in enumerate(paragraphs):
                if para and len(para) > 10:
                    scenes.append({
                        "scene_number": i + 1,
                        "dialogue": para,
                        "speaker": "Solo",
                        "emotion": "confident",
                        "style": "ugc",
                    })
            creators = []

        if not scenes:
            raise HTTPException(status_code=400, detail="No scenes found in script")

        result = {
            "scenes": scenes,
            "creators": creators,
            "title": f"notion_{req.page_id[:8]}",
            "format": "solo_authority",
        }

        # Save the script
        script_path = save_script(result)
        script_id = script_path.stem if hasattr(script_path, 'stem') else str(script_path).split('/')[-1].replace('.json', '')
        result["id"] = script_id
        result["notion_page_id"] = req.page_id
        return result

    except HTTPException:
        raise
    except Exception as e:
        print(f"Error parsing Notion script: {e}")
        raise HTTPException(status_code=500, detail=f"Script parsing error: {str(e)}")


@app.post("/api/notion/fetch-all")
async def fetch_all_notion_scripts():
    """Fetch and parse all ready scripts in parallel.

    Returns list of items with parsed scripts attached.
    """
    from steps.script_gen import save_script
    from steps.script_parser import parse_marked_sections

    def parse_and_save(content: str, page_id: str) -> Optional[dict]:
        """Parse content and save script."""
        try:
            parsed = parse_marked_sections(content)

            if parsed.get("scenes"):
                scenes = parsed["scenes"]
                creators = parsed.get("creators", [])
            else:
                paragraphs = [p.strip() for p in content.strip().split('\n\n') if p.strip()]
                if len(paragraphs) == 1:
                    paragraphs = [p.strip() for p in content.strip().split('\n') if p.strip()]

                scenes = []
                for i, para in enumerate(paragraphs):
                    if para and len(para) > 10:
                        scenes.append({
                            "scene_number": i + 1,
                            "dialogue": para,
                            "speaker": "Solo",
                            "emotion": "confident",
                            "style": "ugc",
                        })
                creators = []

            if not scenes:
                return None

            result = {
                "scenes": scenes,
                "creators": creators,
                "title": f"notion_{page_id[:8]}",
                "format": "solo_authority",
            }

            script_path = save_script(result)
            script_id = script_path.stem if hasattr(script_path, 'stem') else str(script_path).split('/')[-1].replace('.json', '')
            result["id"] = script_id
            return result
        except Exception as e:
            print(f"Parse error: {e}")
        return None

    # Get all ready items with their scripts
    items = notion_get_ready_videos()
    results = []

    for item in items:
        doc_url = item.get("google_doc_url", "")
        if not doc_url:
            item["script"] = None
            item["script_error"] = "No Google Doc URL"
            results.append(item)
            continue

        content = fetch_google_doc_content(doc_url)
        if not content:
            item["script"] = None
            item["script_error"] = "Failed to fetch Google Doc"
            results.append(item)
            continue

        script = parse_and_save(content, item.get("notion_page_id", "unknown"))
        if script:
            script["notion_page_id"] = item.get("notion_page_id")
            item["script"] = script
        else:
            item["script"] = None
            item["script_error"] = "Failed to parse script"

        results.append(item)

    return {
        "items": results,
        "count": len(results),
        "success_count": sum(1 for r in results if r.get("script")),
    }


@app.post("/api/notion/update-status")
async def update_notion_page_status(req: NotionStatusUpdateRequest):
    """Update a Notion page's status.

    Valid statuses: 'Processing', 'Review', 'Complete'
    """
    valid_statuses = ['Processing', 'Review', 'Complete', 'Ready for Editing']
    if req.status not in valid_statuses:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid status. Must be one of: {valid_statuses}"
        )

    success = notion_update_status(req.page_id, req.status)
    if not success:
        raise HTTPException(status_code=500, detail="Failed to update Notion status")

    return {"success": True, "page_id": req.page_id, "new_status": req.status}


# Store batch job status
_notion_batch_jobs: dict[str, dict] = {}


@app.post("/api/notion/generate-batch")
async def generate_notion_batch(req: NotionBatchGenerateRequest, background_tasks: BackgroundTasks):
    """Generate videos for multiple Notion items.

    Each item should have:
    - notion_page_id: Notion page ID
    - script_id: Saved script ID
    - avatar_id: Avatar to use
    - technique: 'stage_vsl', 'animated', or 'debate'
    - host_avatar_id: (optional) Second avatar for debates

    Updates Notion status to 'Processing' at start,
    'Review' when complete.
    """
    import uuid

    job_id = str(uuid.uuid4())[:8]

    _notion_batch_jobs[job_id] = {
        "status": "starting",
        "total": len(req.items),
        "completed": 0,
        "failed": 0,
        "current_item": None,
        "results": [],
        "errors": [],
    }

    async def run_batch():
        """Process all items in the batch."""
        for i, item in enumerate(req.items):
            page_id = item.get("notion_page_id")
            script_id = item.get("script_id")
            avatar_id = item.get("avatar_id")
            technique = item.get("technique", "stage_vsl")
            host_avatar_id = item.get("host_avatar_id")

            _notion_batch_jobs[job_id]["current_item"] = {
                "index": i,
                "title": item.get("title", script_id),
                "technique": technique,
            }
            _notion_batch_jobs[job_id]["status"] = "processing"

            # Update Notion to 'Processing'
            if page_id:
                notion_update_status(page_id, "Processing")

            try:
                # Route to appropriate pipeline based on technique
                if technique == "stage_vsl":
                    # Use Stage VSL pipeline
                    from steps.video_gen import generate_clips_parallel_kling

                    # Load script
                    script_path = Config.SCRIPTS_DIR / f"{script_id}.json"
                    if not script_path.exists():
                        raise ValueError(f"Script not found: {script_id}")

                    with open(script_path) as f:
                        script = json.load(f)

                    # Generate clips
                    result = await generate_clips_parallel_kling(
                        script=script,
                        avatar_id=avatar_id,
                        host_avatar_id=host_avatar_id,
                        max_concurrent=5,
                    )

                    _notion_batch_jobs[job_id]["results"].append({
                        "page_id": page_id,
                        "script_id": script_id,
                        "technique": technique,
                        "status": "complete",
                        "clips": result.get("clips_generated", 0),
                    })

                elif technique == "animated":
                    # Use Animated pipeline (HeyGen)
                    _notion_batch_jobs[job_id]["results"].append({
                        "page_id": page_id,
                        "script_id": script_id,
                        "technique": technique,
                        "status": "skipped",
                        "message": "Animated pipeline not fully integrated yet",
                    })

                elif technique == "debate":
                    # Use Debate pipeline
                    _notion_batch_jobs[job_id]["results"].append({
                        "page_id": page_id,
                        "script_id": script_id,
                        "technique": technique,
                        "status": "skipped",
                        "message": "Use debate endpoint directly",
                    })

                # Update Notion to 'Review' on success
                if page_id:
                    notion_update_status(page_id, "Review")

                _notion_batch_jobs[job_id]["completed"] += 1

            except Exception as e:
                print(f"Batch item error: {e}")
                _notion_batch_jobs[job_id]["failed"] += 1
                _notion_batch_jobs[job_id]["errors"].append({
                    "page_id": page_id,
                    "script_id": script_id,
                    "error": str(e),
                })

        _notion_batch_jobs[job_id]["status"] = "complete"
        _notion_batch_jobs[job_id]["current_item"] = None

    background_tasks.add_task(run_batch)

    return {
        "job_id": job_id,
        "status": "started",
        "total_items": len(req.items),
    }


@app.get("/api/notion/batch-status/{job_id}")
async def get_notion_batch_status(job_id: str):
    """Get status of a batch generation job."""
    if job_id not in _notion_batch_jobs:
        raise HTTPException(status_code=404, detail="Job not found")

    return _notion_batch_jobs[job_id]


# ─── Project Status ───────────────────────────────────────────────────────────

@app.get("/api/status")
async def project_status():
    """Get overall project status."""
    from steps.video_gen import list_clips

    return {
        "brands": len(list(Config.BRANDS_DIR.glob("*.json"))),
        "scripts": len(list(Config.SCRIPTS_DIR.glob("*.json"))),
        "avatars": len(list(Config.AVATAR_OUTPUT_DIR.glob("*.png"))) + len(list(Config.AVATARS_DIR.glob("*.png"))),
        "clips": len(list_clips()),
        "broll": len(list(Config.BROLL_DIR.glob("*.mp4"))),
        "finals": len(list(Config.FINAL_DIR.glob("*.mp4"))),
        "animated": len(list(Config.ANIMATED_DIR.glob("*.mp4"))) if Config.ANIMATED_DIR.exists() else 0,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
