"""Step 4: Voice replacement/fixing using ElevenLabs API."""

import subprocess
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import Config

# Use local ffmpeg binary in backend folder
FFMPEG_PATH = str(Path(__file__).parent.parent / "ffmpeg")


def extract_audio(video_path: Path, output_path: Path = None) -> Path:
    """Extract audio track from video file."""
    if output_path is None:
        output_path = video_path.with_suffix(".wav")

    subprocess.run(
        [
            FFMPEG_PATH, "-y", "-i", str(video_path),
            "-vn", "-acodec", "pcm_s16le",
            "-ar", "44100", "-ac", "1",
            str(output_path),
        ],
        capture_output=True,
    )
    return output_path


def generate_voice(
    text: str,
    voice_id: str = "Rachel",
    output_path: Path = None,
) -> Path:
    """Generate speech audio using ElevenLabs TTS."""
    try:
        from elevenlabs import ElevenLabs
    except ImportError:
        print("elevenlabs not installed")
        return None

    client = ElevenLabs(api_key=Config.ELEVENLABS_API_KEY)

    if output_path is None:
        output_path = Config.CLIPS_DIR / "voice_gen.mp3"

    try:
        audio = client.text_to_speech.convert(
            text=text,
            voice_id=voice_id,
            model_id="eleven_multilingual_v2",
            output_format="mp3_44100_128",
        )

        with open(output_path, "wb") as f:
            for chunk in audio:
                f.write(chunk)

        return output_path

    except Exception as e:
        print(f"ElevenLabs error: {e}")
        return None


def generate_full_voiceover(
    scenes: list[dict],
    voice_id: str = "Rachel",
    output_path: Path = None,
) -> Path:
    """Generate a continuous voiceover for all scenes."""
    full_text = ""
    for scene in scenes:
        dialogue = scene["dialogue"]
        full_text += dialogue.strip()
        full_text += " ... "

    if output_path is None:
        output_path = Config.CLIPS_DIR / "full_voiceover.mp3"

    return generate_voice(full_text, voice_id, output_path)


def replace_audio(
    video_path: Path,
    audio_path: Path,
    output_path: Path = None,
) -> Path:
    """Replace a video's audio track with new audio."""
    if output_path is None:
        output_path = video_path.parent / f"{video_path.stem}_voiced{video_path.suffix}"

    subprocess.run(
        [
            FFMPEG_PATH, "-y",
            "-i", str(video_path),
            "-i", str(audio_path),
            "-c:v", "copy",
            "-c:a", "aac",  # Encode audio to AAC for browser compatibility
            "-b:a", "128k",
            "-map", "0:v:0",
            "-map", "1:a:0",
            "-shortest",
            "-movflags", "+faststart",  # Enable progressive playback
            str(output_path),
        ],
        capture_output=True,
    )

    if output_path.exists():
        return output_path
    return None


def voice_change(
    audio_path: Path,
    voice_id: str,
    output_path: Path = None,
) -> Path:
    """Use ElevenLabs voice changer on existing audio."""
    try:
        from elevenlabs import ElevenLabs
    except ImportError:
        print("elevenlabs package not installed")
        return None

    if not Config.ELEVENLABS_API_KEY:
        print("ELEVENLABS_API_KEY not set")
        return None

    print(f"Initializing ElevenLabs client...")
    client = ElevenLabs(api_key=Config.ELEVENLABS_API_KEY)

    if output_path is None:
        output_path = audio_path.parent / f"{audio_path.stem}_changed.mp3"

    print(f"Audio path: {audio_path}, exists: {audio_path.exists()}, size: {audio_path.stat().st_size if audio_path.exists() else 0}")

    try:
        # Read audio bytes first to avoid closed file issues with lazy iterator
        print(f"Reading audio file...")
        audio_bytes = audio_path.read_bytes()

        print(f"Calling ElevenLabs speech_to_speech.convert with voice_id={voice_id}...")
        audio = client.speech_to_speech.convert(
            voice_id=voice_id,
            audio=audio_bytes,
            model_id="eleven_english_sts_v2",
            output_format="mp3_44100_128",
        )

        print(f"Writing converted audio to {output_path}...")
        with open(output_path, "wb") as f:
            for chunk in audio:
                f.write(chunk)

        print(f"Voice conversion complete, output size: {output_path.stat().st_size if output_path.exists() else 0}")
        return output_path

    except Exception as e:
        import traceback
        print(f"Voice change error: {e}")
        print(f"Traceback: {traceback.format_exc()}")
        return None
