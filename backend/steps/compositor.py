"""FFmpeg chroma key compositor for avatar over B-roll compositing.

Composites green-screen avatar videos over background B-roll footage
using FFmpeg's chromakey filter.
"""

import subprocess
import json
from pathlib import Path
from typing import Optional
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import Config

# Path to ffmpeg binary
FFMPEG_PATH = str(Path(__file__).parent.parent / "ffmpeg")


def get_video_duration(video_path: Path) -> float:
    """Get duration of a video file using ffmpeg."""
    try:
        result = subprocess.run(
            [
                FFMPEG_PATH, "-i", str(video_path),
            ],
            capture_output=True, text=True,
        )
        # Parse duration from stderr (ffmpeg outputs info to stderr)
        import re
        match = re.search(r'Duration: (\d+):(\d+):(\d+\.\d+)', result.stderr)
        if match:
            hours, minutes, seconds = match.groups()
            return float(hours) * 3600 + float(minutes) * 60 + float(seconds)
        return 0.0
    except Exception as e:
        print(f"Error getting duration: {e}")
        return 0.0


def get_video_dimensions(video_path: Path) -> tuple[int, int]:
    """Get width and height of a video file using ffmpeg."""
    try:
        result = subprocess.run(
            [
                FFMPEG_PATH, "-i", str(video_path),
            ],
            capture_output=True, text=True,
        )
        # Parse dimensions from stderr
        import re
        match = re.search(r'(\d{3,4})x(\d{3,4})', result.stderr)
        if match:
            return int(match.group(1)), int(match.group(2))
        return 1080, 1920  # Default 9:16
    except Exception as e:
        print(f"Error getting dimensions: {e}")
        return 1080, 1920  # Default 9:16


def chroma_key_composite(
    avatar_video: Path,
    background_video: Path,
    output_path: Path,
    key_color: str = "0x00FF00",
    similarity: float = 0.3,
    blend: float = 0.1,
    avatar_scale: float = 0.6,
    avatar_position: str = "bottom-center",
) -> Optional[Path]:
    """Composite green-screen avatar over background video with chroma key.

    Uses FFmpeg's chromakey filter to remove green screen and overlay
    the avatar onto the background B-roll footage.

    Args:
        avatar_video: Path to green-screen avatar video (from HeyGen)
        background_video: Path to B-roll background video
        output_path: Where to save composited video
        key_color: Chroma key color in hex (default: green 0x00FF00)
        similarity: Color similarity threshold (0.0-1.0, lower = more precise)
        blend: Edge blend amount (0.0-1.0, higher = softer edges)
        avatar_scale: Scale factor for avatar (0.0-1.0 of frame width)
        avatar_position: Position of avatar: "bottom-center", "bottom-left", "bottom-right", "center"

    Returns:
        Path to composited video if successful, None otherwise
    """
    if not avatar_video.exists():
        print(f"Avatar video not found: {avatar_video}")
        return None

    if not background_video.exists():
        print(f"Background video not found: {background_video}")
        return None

    # Get durations
    avatar_duration = get_video_duration(avatar_video)
    bg_duration = get_video_duration(background_video)

    if avatar_duration == 0:
        print(f"Could not determine avatar video duration")
        return None

    # Get dimensions
    bg_width, bg_height = get_video_dimensions(background_video)

    # Calculate avatar scale (relative to background width)
    scaled_width = int(bg_width * avatar_scale)

    # Calculate position
    # Avatar will be scaled, then positioned
    if avatar_position == "left":
        x_pos = "20"  # Small padding from left edge
        y_pos = f"H-h-40"  # Bottom with padding
    elif avatar_position == "bottom-center":
        x_pos = f"(W-w)/2"  # Center horizontally
        y_pos = f"H-h"  # Bottom aligned
    elif avatar_position == "bottom-left":
        x_pos = "0"
        y_pos = f"H-h"
    elif avatar_position == "bottom-right":
        x_pos = f"W-w"
        y_pos = f"H-h"
    elif avatar_position == "center":
        x_pos = f"(W-w)/2"
        y_pos = f"(H-h)/2"
    else:
        # Default to left position
        x_pos = "20"
        y_pos = f"H-h-40"

    # Build FFmpeg filter complex
    # 1. Loop background if shorter than avatar
    # 2. Scale avatar
    # 3. Apply chroma key to avatar
    # 4. Overlay keyed avatar on background
    # 5. Use avatar audio track

    if bg_duration < avatar_duration:
        # Loop background to match avatar duration
        bg_filter = f"[0:v]loop=loop=-1:size={int(bg_duration * 30)}:start=0,setpts=N/FRAME_RATE/TB,trim=duration={avatar_duration}[bg]"
    else:
        # Trim background to avatar duration
        bg_filter = f"[0:v]trim=duration={avatar_duration},setpts=PTS-STARTPTS[bg]"

    # Scale avatar and apply chroma key
    avatar_filter = f"[1:v]scale={scaled_width}:-1,chromakey={key_color}:similarity={similarity}:blend={blend}[fg]"

    # Overlay
    overlay_filter = f"[bg][fg]overlay={x_pos}:{y_pos}:format=auto[out]"

    filter_complex = f"{bg_filter};{avatar_filter};{overlay_filter}"

    try:
        output_path.parent.mkdir(parents=True, exist_ok=True)

        cmd = [
            FFMPEG_PATH, "-y",
            "-i", str(background_video),  # Input 0: background
            "-i", str(avatar_video),       # Input 1: avatar (green screen)
            "-filter_complex", filter_complex,
            "-map", "[out]",               # Use composited video
            "-map", "1:a",                 # Use avatar's audio track
            "-c:v", "libx264",
            "-preset", "medium",
            "-crf", "23",
            "-c:a", "aac",
            "-b:a", "128k",
            "-movflags", "+faststart",
            str(output_path),
        ]

        print(f"Compositing: {avatar_video.name} over {background_video.name}")
        print(f"Filter: {filter_complex}")

        result = subprocess.run(
            cmd,
            capture_output=True,
            timeout=120,
        )

        if output_path.exists() and output_path.stat().st_size > 0:
            print(f"Composited video saved: {output_path}")
            return output_path
        else:
            print(f"Compositing failed: {result.stderr.decode()}")
            return None

    except subprocess.TimeoutExpired:
        print(f"Compositing timed out after 120 seconds")
        return None
    except Exception as e:
        print(f"Compositing error: {e}")
        return None


def chroma_key_composite_advanced(
    avatar_video: Path,
    background_video: Path,
    output_path: Path,
    key_color: str = "0x00FF00",
    similarity: float = 0.25,
    blend: float = 0.08,
    avatar_scale: float = 0.55,
    avatar_y_offset: int = 0,
    spill_removal: bool = True,
) -> Optional[Path]:
    """Advanced chroma key composite with spill removal and fine-tuned parameters.

    This version uses despill filter to remove green color bleed on edges
    and provides more control over positioning.

    Args:
        avatar_video: Path to green-screen avatar video
        background_video: Path to B-roll background video
        output_path: Where to save composited video
        key_color: Chroma key color in hex
        similarity: Color similarity (lower = more precise keying)
        blend: Edge blend (lower = sharper edges)
        avatar_scale: Scale factor (0.0-1.0)
        avatar_y_offset: Vertical offset in pixels (negative = up)
        spill_removal: Apply green spill removal filter

    Returns:
        Path to composited video if successful
    """
    if not avatar_video.exists() or not background_video.exists():
        print(f"Input videos not found")
        return None

    avatar_duration = get_video_duration(avatar_video)
    bg_duration = get_video_duration(background_video)
    bg_width, bg_height = get_video_dimensions(background_video)

    scaled_width = int(bg_width * avatar_scale)

    # Position: bottom-center with optional offset
    x_pos = "(W-w)/2"
    y_pos = f"H-h+{avatar_y_offset}" if avatar_y_offset else "H-h"

    # Build filter chain
    filters = []

    # Background handling
    if bg_duration < avatar_duration:
        filters.append(f"[0:v]loop=loop=-1:size={int(bg_duration * 30)}:start=0,setpts=N/FRAME_RATE/TB,trim=duration={avatar_duration}[bg]")
    else:
        filters.append(f"[0:v]trim=duration={avatar_duration},setpts=PTS-STARTPTS[bg]")

    # Avatar processing chain
    avatar_chain = f"[1:v]scale={scaled_width}:-1"

    # Chroma key
    avatar_chain += f",chromakey={key_color}:similarity={similarity}:blend={blend}"

    # Spill removal (removes green tint on edges)
    if spill_removal:
        # despill removes color cast from semi-transparent pixels
        avatar_chain += ",despill=green"

    avatar_chain += "[fg]"
    filters.append(avatar_chain)

    # Overlay
    filters.append(f"[bg][fg]overlay={x_pos}:{y_pos}:format=auto[out]")

    filter_complex = ";".join(filters)

    try:
        output_path.parent.mkdir(parents=True, exist_ok=True)

        cmd = [
            FFMPEG_PATH, "-y",
            "-i", str(background_video),
            "-i", str(avatar_video),
            "-filter_complex", filter_complex,
            "-map", "[out]",
            "-map", "1:a",
            "-c:v", "libx264",
            "-preset", "medium",
            "-crf", "22",
            "-c:a", "aac",
            "-b:a", "192k",
            "-movflags", "+faststart",
            str(output_path),
        ]

        print(f"Advanced compositing: {avatar_video.name}")

        result = subprocess.run(cmd, capture_output=True, timeout=180)

        if output_path.exists() and output_path.stat().st_size > 0:
            print(f"Advanced composite saved: {output_path}")
            return output_path
        else:
            print(f"Advanced compositing failed: {result.stderr.decode()}")
            return None

    except Exception as e:
        print(f"Advanced compositing error: {e}")
        return None


def batch_composite(
    avatar_clips: list[Path],
    broll_clips: list[Path],
    output_dir: Path,
    avatar_scale: float = 0.6,
    avatar_position: str = "bottom-center",
) -> list[Path]:
    """Composite multiple avatar clips over corresponding B-roll clips.

    Pairs avatar clips with B-roll clips by index and composites each pair.

    Args:
        avatar_clips: List of avatar video paths (green screen)
        broll_clips: List of B-roll video paths (backgrounds)
        output_dir: Directory for composited outputs
        avatar_scale: Scale factor for avatars
        avatar_position: Position of avatars

    Returns:
        List of successfully composited video paths
    """
    output_dir.mkdir(parents=True, exist_ok=True)

    composited = []

    # Pair up clips
    for i, (avatar, broll) in enumerate(zip(avatar_clips, broll_clips)):
        output_path = output_dir / f"composited_{i:02d}.mp4"

        result = chroma_key_composite(
            avatar_video=avatar,
            background_video=broll,
            output_path=output_path,
            avatar_scale=avatar_scale,
            avatar_position=avatar_position,
        )

        if result:
            composited.append(result)
        else:
            print(f"Failed to composite clip {i}")

    print(f"Batch composite complete: {len(composited)}/{len(avatar_clips)} clips")
    return composited


def batch_composite_parallel(
    jobs: list[dict],
    output_dir: Path,
    avatar_scale: float = 0.6,
    max_workers: int = 4,
) -> list[dict]:
    """Composite multiple clips in parallel using thread pool.

    Args:
        jobs: List of dicts with 'avatar_path', 'broll_path', 'clip_id'
        output_dir: Directory for outputs
        avatar_scale: Scale factor
        max_workers: Max parallel compositing jobs

    Returns:
        List of result dicts with status and output path
    """
    from concurrent.futures import ThreadPoolExecutor, as_completed

    output_dir.mkdir(parents=True, exist_ok=True)
    results = []

    def composite_job(job: dict) -> dict:
        clip_id = job.get("clip_id", "unknown")
        avatar_path = Path(job["avatar_path"])
        broll_path = Path(job["broll_path"])
        output_path = output_dir / f"composited_{clip_id}.mp4"

        result = chroma_key_composite_advanced(
            avatar_video=avatar_path,
            background_video=broll_path,
            output_path=output_path,
            avatar_scale=avatar_scale,
        )

        if result:
            return {
                "clip_id": clip_id,
                "status": "completed",
                "output_path": str(result),
                "url": f"/output/animated/{output_path.name}",
            }
        else:
            return {
                "clip_id": clip_id,
                "status": "failed",
                "error": "Compositing failed",
            }

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(composite_job, job): job for job in jobs}

        for future in as_completed(futures):
            try:
                result = future.result()
                results.append(result)
                print(f"Composited: {result['clip_id']} - {result['status']}")
            except Exception as e:
                job = futures[future]
                results.append({
                    "clip_id": job.get("clip_id", "unknown"),
                    "status": "error",
                    "error": str(e),
                })

    return results


def composite_with_fallback(
    avatar_video: Path,
    background_video: Path,
    output_path: Path,
    avatar_scale: float = 0.6,
) -> Optional[Path]:
    """Composite with automatic fallback if advanced mode fails.

    Tries advanced compositing first, falls back to basic if it fails.
    """
    # Try advanced first
    result = chroma_key_composite_advanced(
        avatar_video=avatar_video,
        background_video=background_video,
        output_path=output_path,
        avatar_scale=avatar_scale,
    )

    if result:
        return result

    # Fallback to basic
    print("Advanced compositing failed, trying basic mode...")
    return chroma_key_composite(
        avatar_video=avatar_video,
        background_video=background_video,
        output_path=output_path,
        avatar_scale=avatar_scale,
    )
