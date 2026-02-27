"""Step 7: Auto-generate and burn captions using Whisper + FFmpeg."""

import subprocess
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


def transcribe(video_path: Path) -> list[dict]:
    """Transcribe video audio using Whisper with improved accuracy."""

    # Try WhisperX first (best word-level timestamps)
    try:
        import whisperx
        import torch

        device = "cuda" if torch.cuda.is_available() else "cpu"
        compute_type = "float16" if device == "cuda" else "int8"

        # Load model - large-v2 for best accuracy
        model = whisperx.load_model("large-v2", device, compute_type=compute_type)

        # Load audio
        audio = whisperx.load_audio(str(video_path))

        # Transcribe
        result = model.transcribe(audio, batch_size=16, language="en")

        # Align for accurate word timestamps
        model_a, metadata = whisperx.load_align_model(language_code="en", device=device)
        result = whisperx.align(result["segments"], model_a, metadata, audio, device)

        words = []
        for segment in result["segments"]:
            for word_info in segment.get("words", []):
                if "start" in word_info and "end" in word_info:
                    words.append({
                        "word": word_info["word"].strip(),
                        "start": word_info["start"],
                        "end": word_info["end"],
                    })

        print(f"WhisperX transcribed {len(words)} words")
        return words

    except ImportError:
        print("WhisperX not installed, falling back to standard Whisper")
    except Exception as e:
        print(f"WhisperX failed: {e}, falling back to standard Whisper")

    # Fallback to standard Whisper with larger model
    try:
        import whisper
    except ImportError:
        print("whisper not installed")
        return []

    # Use medium model for better accuracy (or large if available)
    try:
        model = whisper.load_model("medium")
        print("Using Whisper medium model")
    except Exception:
        model = whisper.load_model("base")
        print("Falling back to Whisper base model")

    result = model.transcribe(
        str(video_path),
        word_timestamps=True,
        language="en",
        condition_on_previous_text=False,  # Better for short clips
    )

    words = []
    for segment in result["segments"]:
        for word_info in segment.get("words", []):
            words.append({
                "word": word_info["word"].strip(),
                "start": word_info["start"],
                "end": word_info["end"],
            })

    print(f"Whisper transcribed {len(words)} words")
    return words


def words_to_srt(words: list[dict], words_per_line: int = 3) -> str:
    """Convert word-level timestamps to SRT subtitle format."""
    srt_lines = []
    idx = 1

    for i in range(0, len(words), words_per_line):
        group = words[i:i + words_per_line]
        if not group:
            continue

        start = group[0]["start"]
        end = group[-1]["end"]
        text = " ".join(w["word"] for w in group)

        start_ts = _seconds_to_srt_time(start)
        end_ts = _seconds_to_srt_time(end)

        srt_lines.append(f"{idx}")
        srt_lines.append(f"{start_ts} --> {end_ts}")
        srt_lines.append(text.upper())
        srt_lines.append("")
        idx += 1

    return "\n".join(srt_lines)


def _seconds_to_srt_time(seconds: float) -> str:
    """Convert seconds to SRT timestamp format."""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds % 1) * 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def burn_captions(
    video_path: Path,
    srt_path: Path = None,
    output_path: Path = None,
    style: str = "bold",
    position: str = "bottom",
) -> Path:
    """Burn SRT captions into video using FFmpeg."""
    Config.ensure_dirs()

    if srt_path is None:
        words = transcribe(video_path)
        if not words:
            return video_path

        srt_content = words_to_srt(words)
        srt_path = video_path.with_suffix(".srt")
        with open(srt_path, "w") as f:
            f.write(srt_content)

    if output_path is None:
        output_path = video_path.parent / f"{video_path.stem}_captioned{video_path.suffix}"

    # Use local ffmpeg
    ffmpeg_bin = str(BACKEND_DIR / "ffmpeg")
    if not Path(ffmpeg_bin).exists():
        ffmpeg_bin = "ffmpeg"  # fallback to system ffmpeg

    # Style settings - ASS format
    # Note: ASS colors are in &HAABBGGRR format (alpha, blue, green, red)
    styles = {
        "bold": {
            "fontsize": "22",
            "fontname": "Arial",
            "primary_color": "&H00FFFFFF",  # white
            "outline_color": "&H00000000",  # black
            "outline": "2",
            "shadow": "1",
            "margin_v": "50",
        },
        "minimal": {
            "fontsize": "20",
            "fontname": "Arial",
            "primary_color": "&H00FFFFFF",
            "outline_color": "&H00000000",
            "outline": "1",
            "shadow": "0",
            "margin_v": "50",
        },
        "highlight": {
            "fontsize": "24",
            "fontname": "Arial",
            "primary_color": "&H0000FFFF",  # yellow (BGR)
            "outline_color": "&H00000000",
            "outline": "2",
            "shadow": "1",
            "margin_v": "50",
        },
    }

    s = styles.get(style, styles["bold"])

    # Convert SRT path to absolute and escape colons for ffmpeg on Windows
    srt_abs = str(srt_path.absolute()).replace("\\", "/").replace(":", "\\:")

    # ASS style: smaller font, positioned at bottom, centered
    # Alignment=2 means bottom-center in ASS
    ass_style = f"FontName={s['fontname']},FontSize={s['fontsize']},PrimaryColour={s['primary_color']},OutlineColour={s['outline_color']},BorderStyle=1,Outline={s['outline']},Shadow={s['shadow']},Alignment=2,MarginV={s['margin_v']}"

    result = subprocess.run(
        [
            ffmpeg_bin, "-y",
            "-i", str(video_path),
            "-vf", f"subtitles='{srt_abs}':force_style='{ass_style}'",
            "-c:v", "libx264", "-preset", "fast",
            "-c:a", "aac",
            str(output_path),
        ],
        capture_output=True,
        text=True,
    )

    if result.returncode != 0:
        print(f"FFmpeg error: {result.stderr[:500]}")
        # Try simpler approach without force_style
        result = subprocess.run(
            [
                ffmpeg_bin, "-y",
                "-i", str(video_path),
                "-vf", f"subtitles='{srt_abs}'",
                "-c:v", "libx264", "-preset", "fast",
                "-c:a", "aac",
                str(output_path),
            ],
            capture_output=True,
            text=True,
        )

    if output_path.exists():
        return output_path
    return None


def remove_filler_words(words: list[dict]) -> list[dict]:
    """Remove filler words (um, uh, er, ah, like, you know, etc.) from transcript."""
    filler_words = {
        "um", "uh", "er", "erm", "ah", "eh", "hm", "hmm", "mm", "mmm",
        "umm", "uhh", "ahh", "ehh", "huh", "mhm", "uh-huh", "mm-hmm",
    }

    filtered = []
    for word in words:
        word_text = word.get("word", "").strip().lower()
        # Remove punctuation for comparison
        clean = ''.join(c for c in word_text if c.isalnum())
        if clean not in filler_words:
            filtered.append(word)

    return filtered


def generate_word_highlight_ass(words: list[dict], output_path: Path, words_per_line: int = 2, brand_name: str = None, timing_offset: float = 0.0, caption_position: int = 350, caption_scale: int = 100, highlight_color: str = "#FFFF00", style: str = "viral", remove_fillers: bool = True) -> Path:
    """Generate ASS subtitles with word-by-word highlight effect.

    Features:
    - Word-by-word highlight animation
    - Customizable highlight color based on preset
    - Automatic filler word removal

    Args:
        timing_offset: Seconds to shift captions (positive = later, negative = earlier)
        caption_position: Vertical margin from bottom in pixels (default 350)
        caption_scale: Font scale as percentage (default 100)
        highlight_color: Hex color for highlighted word (default #FFFF00)
        style: Caption style preset
        remove_fillers: Remove filler words like um, uh, er (default True)
    """
    import re

    # Remove filler words if enabled
    if remove_fillers:
        words = remove_filler_words(words)
        print(f"After removing fillers: {len(words)} words")

    # Convert hex color to ASS BGR format
    def hex_to_ass_color(hex_color):
        """Convert #RRGGBB to &H00BBGGRR (ASS format)"""
        hex_color = hex_color.lstrip('#')
        r = hex_color[0:2]
        g = hex_color[2:4]
        b = hex_color[4:6]
        return f"&H00{b}{g}{r}"

    highlight_ass = hex_to_ass_color(highlight_color)

    # Words that indicate emotional/impact moments - these get a pop effect
    impact_words = {"never", "always", "every", "nothing", "everything", "finally", "actually", "really", "exactly", "nobody", "everybody", "impossible", "incredible", "amazing", "shocking", "insane", "crazy", "dead", "died", "dying", "stop", "gone", "failed", "works", "proven", "guaranteed", "free", "now", "today", "secret", "truth", "lie", "wrong", "right", "real", "fake", "hidden", "exposed"}

    # Brand names to highlight in amber (add common product names)
    brand_words = set()
    if brand_name:
        brand_words.update(brand_name.lower().split())
    brand_words.update({"primal", "queen"})  # Default brand

    # ASS header with multiple styles - BIGGER fonts for mobile viewing
    # caption_position controls MarginV (distance from bottom in pixels)
    # caption_scale controls font size (percentage of base size)
    base_font = int(90 * caption_scale / 100)
    number_font = int(100 * caption_scale / 100)
    brand_font = int(95 * caption_scale / 100)
    outline = max(3, int(5 * caption_scale / 100))

    ass_header = f"""[Script Info]
Title: Captions
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial Black,{base_font},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,1,0,0,0,100,100,0,0,1,{outline},3,2,10,10,{caption_position},1
Style: Highlight,Arial Black,{base_font},&H0000FFFF,&H0000FFFF,&H00000000,&H80000000,1,0,0,0,100,100,0,0,1,{outline},3,2,10,10,{caption_position},1
Style: Number,Arial Black,{number_font},&H0000FFFF,&H0000FFFF,&H00000000,&H80000000,1,0,0,0,110,110,0,0,1,{outline + 1},3,2,10,10,{caption_position},1
Style: Brand,Arial Black,{brand_font},&H0080BFFF,&H0080BFFF,&H00000000,&H80000000,1,0,0,0,105,105,0,0,1,{outline},3,2,10,10,{caption_position},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

    def time_to_ass(seconds: float) -> str:
        h = int(seconds // 3600)
        m = int((seconds % 3600) // 60)
        s = int(seconds % 60)
        cs = int((seconds % 1) * 100)
        return f"{h}:{m:02d}:{s:02d}.{cs:02d}"

    def is_number_or_stat(word: str) -> bool:
        """Check if word contains numbers/percentages/stats."""
        return bool(re.search(r'\d+', word)) or word.endswith('%') or word in {"thousand", "million", "billion", "hundred", "dozens", "years", "weeks", "days", "months"}

    def is_brand_word(word: str) -> bool:
        """Check if word is a brand/product name."""
        return word.lower().strip('.,!?') in brand_words

    def is_impact_word(word: str) -> bool:
        """Check if word is an emotional impact word."""
        return word.lower().strip('.,!?') in impact_words

    def style_word(word_text: str) -> str:
        """Apply appropriate styling to a word - white for normal, highlight color for important."""
        import re
        # Keep apostrophes for contractions (you're, it's, etc), remove other punctuation
        clean_word = re.sub(r'[^\w\s\']', '', word_text.strip().upper())

        if is_number_or_stat(word_text):
            # Numbers: bigger, highlighted
            return "{\\fscx115\\fscy115\\c" + highlight_ass + "&}" + clean_word + "{\\fscx100\\fscy100\\c&HFFFFFF&}"

        elif is_brand_word(word_text):
            # Brand names: highlighted
            return "{\\fscx110\\fscy110\\c" + highlight_ass + "&}" + clean_word + "{\\fscx100\\fscy100\\c&HFFFFFF&}"

        elif is_impact_word(word_text):
            # Impact words: highlighted with slight pop
            return "{\\fscx110\\fscy110\\c" + highlight_ass + "&}" + clean_word + "{\\fscx100\\fscy100\\c&HFFFFFF&}"

        else:
            # Normal words: WHITE (no color change needed, default is white)
            return clean_word

    events = []

    # Group words into lines
    for i in range(0, len(words), words_per_line):
        group = words[i:i + words_per_line]
        if not group:
            continue

        # VEED-style word-by-word highlight: current word is yellow, others are white
        for word_idx, current_word in enumerate(group):
            # Use exact word timing from Whisper
            word_start = max(0, current_word["start"] + timing_offset)
            word_end = max(0, current_word["end"] + timing_offset)

            # Build line with current word highlighted yellow, others white
            text_parts = []
            for j, w in enumerate(group):
                word_text = w["word"].strip()
                # Keep apostrophes, remove other punctuation
                clean_word = re.sub(r'[^\w\s\']', '', word_text.upper())

                if j == word_idx:
                    # Current word: HIGHLIGHTED and slightly bigger
                    text_parts.append("{\\c" + highlight_ass + "&\\fscx110\\fscy110}" + clean_word + "{\\c&HFFFFFF&\\fscx100\\fscy100}")
                else:
                    # Other words: WHITE
                    text_parts.append(clean_word)

            full_text = " ".join(text_parts)
            events.append(f"Dialogue: 0,{time_to_ass(word_start)},{time_to_ass(word_end)},Default,,0,0,0,,{full_text}")

    ass_content = ass_header + "\n".join(events)

    with open(output_path, "w") as f:
        f.write(ass_content)

    return output_path


def burn_captions_viral(
    video_path: Path,
    words: list[dict],
    output_path: Path = None,
    words_per_line: int = 2,
    brand_name: str = None,
    timing_offset: float = 0.0,
    caption_position: int = 350,
    caption_scale: int = 100,
    highlight_color: str = "#FFFF00",
    style: str = "viral",
) -> Path:
    """Burn viral-style word-by-word highlight captions into video.

    Features:
    - Word-by-word highlight animation
    - Customizable highlight color
    - Multiple style presets

    Args:
        timing_offset: Seconds to shift captions (positive = later, negative = earlier)
        caption_position: Vertical margin from bottom in pixels (default 350)
        caption_scale: Font scale as percentage (default 100)
        highlight_color: Hex color for highlighted word (default #FFFF00 yellow)
        style: Caption style preset (viral, clean, neon, fire, ice, minimal)
    """
    Config.ensure_dirs()

    if output_path is None:
        output_path = video_path.parent / f"{video_path.stem}_captioned{video_path.suffix}"

    # Generate ASS subtitle file with enhanced styling
    ass_path = video_path.with_suffix(".ass")
    generate_word_highlight_ass(words, ass_path, words_per_line, brand_name, timing_offset, caption_position, caption_scale, highlight_color, style)

    # Use local ffmpeg
    ffmpeg_bin = str(BACKEND_DIR / "ffmpeg")
    if not Path(ffmpeg_bin).exists():
        ffmpeg_bin = "ffmpeg"

    ass_abs = str(ass_path.absolute()).replace("\\", "/").replace(":", "\\:")

    result = subprocess.run(
        [
            ffmpeg_bin, "-y",
            "-i", str(video_path),
            "-vf", f"ass='{ass_abs}'",
            "-c:v", "libx264", "-preset", "fast",
            "-c:a", "aac",
            str(output_path),
        ],
        capture_output=True,
        text=True,
    )

    if result.returncode != 0:
        print(f"FFmpeg error: {result.stderr[:1000]}")
        return None

    if output_path.exists():
        return output_path
    return None


def generate_captions_from_script(
    script: dict,
    output_path: Path = None,
) -> Path:
    """Generate SRT from script data."""
    if output_path is None:
        output_path = Config.FINAL_DIR / "captions.srt"

    srt_lines = []
    idx = 1
    current_time = 0.0

    for scene in script["scenes"]:
        dialogue = scene["dialogue"]
        duration = scene["duration_seconds"]

        words = dialogue.split()
        words_per_chunk = 3
        chunk_duration = duration / max(len(words) / words_per_chunk, 1)

        for i in range(0, len(words), words_per_chunk):
            chunk = " ".join(words[i:i + words_per_chunk])
            start = current_time + (i / words_per_chunk) * chunk_duration
            end = start + chunk_duration

            start_ts = _seconds_to_srt_time(start)
            end_ts = _seconds_to_srt_time(end)

            srt_lines.append(f"{idx}")
            srt_lines.append(f"{start_ts} --> {end_ts}")
            srt_lines.append(chunk.upper())
            srt_lines.append("")
            idx += 1

        current_time += duration

    with open(output_path, "w") as f:
        f.write("\n".join(srt_lines))

    return output_path
