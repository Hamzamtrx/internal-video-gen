"""Step 6: Stitch video clips together using FFmpeg."""

import subprocess
import tempfile
import os
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import Config

# Add local ffmpeg to PATH
BACKEND_DIR = Path(__file__).parent.parent
FFMPEG_PATH = BACKEND_DIR / "ffmpeg"
if FFMPEG_PATH.exists():
    os.environ["PATH"] = str(BACKEND_DIR) + ":" + os.environ.get("PATH", "")


def stitch_clips(
    clip_paths: list[Path],
    output_path: Path = None,
    transition: str = "none",
) -> Path:
    """Concatenate video clips into one video."""
    if output_path is None:
        output_path = Config.FINAL_DIR / "stitched.mp4"

    if transition == "none" or transition == "cut":
        return _concat_simple(clip_paths, output_path)
    elif transition == "crossfade":
        return _concat_crossfade(clip_paths, output_path)

    return output_path


def _concat_simple(clip_paths: list[Path], output_path: Path) -> Path:
    """Simple concatenation using FFmpeg concat demuxer."""
    normalized = []
    for i, clip in enumerate(clip_paths):
        norm_path = clip.parent / f"_norm_{i:02d}.mp4"
        subprocess.run(
            [
                str(FFMPEG_PATH), "-y", "-i", str(clip),
                "-c:v", "libx264", "-preset", "fast",
                "-c:a", "aac", "-ar", "44100",
                "-r", "24",
                "-vf", "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2",
                str(norm_path),
            ],
            capture_output=True,
        )
        normalized.append(norm_path)

    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
        for clip in normalized:
            f.write(f"file '{clip}'\n")
        concat_file = f.name

    subprocess.run(
        [
            str(FFMPEG_PATH), "-y",
            "-f", "concat", "-safe", "0",
            "-i", concat_file,
            "-c:v", "libx264", "-preset", "medium",
            "-c:a", "aac",
            str(output_path),
        ],
        capture_output=True,
    )

    for f in normalized:
        f.unlink(missing_ok=True)
    Path(concat_file).unlink(missing_ok=True)

    if output_path.exists():
        return output_path
    return None


def _get_video_duration(clip_path: Path) -> float:
    """Get video duration using ffmpeg."""
    try:
        result = subprocess.run(
            [str(FFMPEG_PATH), "-i", str(clip_path)],
            capture_output=True, text=True
        )
        # Parse duration from stderr (ffmpeg outputs info to stderr)
        import re
        match = re.search(r'Duration: (\d+):(\d+):(\d+\.\d+)', result.stderr)
        if match:
            h, m, s = match.groups()
            return int(h) * 3600 + int(m) * 60 + float(s)
    except:
        pass
    return 8.0  # Default fallback


def _concat_crossfade(
    clip_paths: list[Path],
    output_path: Path,
    fade_duration: float = 0.5,
) -> Path:
    """Concatenation with crossfade transitions (video + audio)."""
    if len(clip_paths) < 2:
        return _concat_simple(clip_paths, output_path)

    inputs = []
    for clip in clip_paths:
        inputs.extend(["-i", str(clip)])

    n = len(clip_paths)
    filter_parts = []

    # Get clip durations for proper offset calculation
    clip_durations = [_get_video_duration(clip) for clip in clip_paths]

    # Scale videos
    for i in range(n):
        filter_parts.append(
            f"[{i}:v]scale=1080:1920:force_original_aspect_ratio=decrease,"
            f"pad=1080:1920:(ow-iw)/2:(oh-ih)/2,setsar=1[v{i}]"
        )

    # Video crossfades
    running_offset = clip_durations[0] - fade_duration
    if n == 2:
        filter_parts.append(
            f"[v0][v1]xfade=transition=fade:duration={fade_duration}:offset={running_offset}[outv]"
        )
    else:
        filter_parts.append(
            f"[v0][v1]xfade=transition=fade:duration={fade_duration}:offset={running_offset}[xf0]"
        )
        for i in range(2, n):
            running_offset += clip_durations[i-1] - fade_duration
            if i == n - 1:
                filter_parts.append(
                    f"[xf{i-2}][v{i}]xfade=transition=fade:duration={fade_duration}:offset={running_offset}[outv]"
                )
            else:
                filter_parts.append(
                    f"[xf{i-2}][v{i}]xfade=transition=fade:duration={fade_duration}:offset={running_offset}[xf{i-1}]"
                )

    # Audio crossfades
    running_offset = clip_durations[0] - fade_duration
    if n == 2:
        filter_parts.append(
            f"[0:a][1:a]acrossfade=d={fade_duration}:c1=tri:c2=tri[outa]"
        )
    else:
        filter_parts.append(
            f"[0:a][1:a]acrossfade=d={fade_duration}:c1=tri:c2=tri[af0]"
        )
        for i in range(2, n):
            if i == n - 1:
                filter_parts.append(
                    f"[af{i-2}][{i}:a]acrossfade=d={fade_duration}:c1=tri:c2=tri[outa]"
                )
            else:
                filter_parts.append(
                    f"[af{i-2}][{i}:a]acrossfade=d={fade_duration}:c1=tri:c2=tri[af{i-1}]"
                )

    filter_graph = ";".join(filter_parts)

    cmd = [
        str(FFMPEG_PATH), "-y",
        *inputs,
        "-filter_complex", filter_graph,
        "-map", "[outv]",
        "-map", "[outa]",
        "-c:v", "libx264", "-preset", "medium",
        "-c:a", "aac",
        str(output_path),
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"Crossfade error: {result.stderr}")
        # Fall back to simple concat if crossfade fails
        return _concat_simple(clip_paths, output_path)

    if output_path.exists():
        return output_path
    return None


def overlay_audio(
    video_path: Path,
    audio_path: Path,
    output_path: Path = None,
    mix_volume: float = 0.3,
) -> Path:
    """Overlay audio (music/voiceover) on top of video."""
    if output_path is None:
        output_path = video_path.parent / f"{video_path.stem}_mixed{video_path.suffix}"

    subprocess.run(
        [
            "ffmpeg", "-y",
            "-i", str(video_path),
            "-i", str(audio_path),
            "-filter_complex",
            f"[0:a]volume=1.0[a0];[1:a]volume={mix_volume}[a1];[a0][a1]amix=inputs=2:duration=first[aout]",
            "-map", "0:v",
            "-map", "[aout]",
            "-c:v", "copy",
            "-c:a", "aac",
            str(output_path),
        ],
        capture_output=True,
    )

    if output_path.exists():
        return output_path
    return None


def replace_full_audio(
    video_path: Path,
    voiceover_path: Path,
    output_path: Path = None,
) -> Path:
    """Replace video audio entirely with voiceover."""
    if output_path is None:
        output_path = video_path.parent / f"{video_path.stem}_voiced{video_path.suffix}"

    subprocess.run(
        [
            "ffmpeg", "-y",
            "-i", str(video_path),
            "-i", str(voiceover_path),
            "-map", "0:v",
            "-map", "1:a",
            "-c:v", "copy",
            "-c:a", "aac",
            "-shortest",
            str(output_path),
        ],
        capture_output=True,
    )

    if output_path.exists():
        return output_path
    return None
