"""Text-to-Speech module supporting TikTok and ElevenLabs TTS."""

import requests
import base64
from pathlib import Path
import subprocess
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import Config

FFMPEG_PATH = str(Path(__file__).parent.parent / "ffmpeg")

# TikTok TTS voices
TIKTOK_VOICES = {
    # English US - Female
    "jessie": "en_us_001",
    "siri": "en_us_002",
    # English US - Male
    "male_1": "en_us_006",
    "male_2": "en_us_007",
    "male_3": "en_us_009",
    "male_4": "en_us_010",
    # English UK
    "uk_male_1": "en_uk_001",
    "uk_male_2": "en_uk_003",
    # English AU
    "au_female": "en_au_001",
    "au_male": "en_au_002",
    # Narrator/Character voices
    "narrator": "en_male_narration",
    "funny": "en_male_funny",
    "peaceful": "en_female_emotional",
    "serious": "en_male_cody",
    "storybook": "en_female_samc",
    "alfred": "en_male_jarvis",
    "war_veteran": "en_male_grinch",
    "magician": "en_male_wizard",
    "optimus_prime": "en_male_optimus",
    "ghostface": "en_male_ghostface",
    "chewbacca": "en_male_chewbacca",
    "c3po": "en_male_c3po",
    "stitch": "en_male_stitch",
    "rocket": "en_male_rocket",
    "singing_female": "en_female_f08_salut_damour",
    "singing_male": "en_male_m03_lobby",
}


def tiktok_tts(text: str, voice: str = "jessie", output_path: Path = None) -> Path:
    """Generate TTS audio using TikTok's voice API.

    Args:
        text: The text to convert to speech
        voice: Voice name from TIKTOK_VOICES or direct voice ID
        output_path: Where to save the audio file

    Returns:
        Path to the generated audio file
    """
    if output_path is None:
        output_path = Config.OUTPUT_DIR / "tts_output.mp3"

    # Get voice ID
    voice_id = TIKTOK_VOICES.get(voice.lower(), voice)

    # TikTok TTS API endpoint (unofficial)
    url = "https://tiktok-tts.weilnet.workers.dev/api/generation"

    # Split text into chunks (TikTok has ~300 char limit)
    max_chars = 280
    chunks = []
    words = text.split()
    current_chunk = ""

    for word in words:
        if len(current_chunk) + len(word) + 1 <= max_chars:
            current_chunk += (" " if current_chunk else "") + word
        else:
            if current_chunk:
                chunks.append(current_chunk)
            current_chunk = word
    if current_chunk:
        chunks.append(current_chunk)

    # Generate audio for each chunk
    audio_parts = []
    for i, chunk in enumerate(chunks):
        try:
            response = requests.post(
                url,
                json={"text": chunk, "voice": voice_id},
                timeout=30
            )

            if response.status_code == 200:
                data = response.json()
                if data.get("success") and data.get("data"):
                    audio_base64 = data["data"]
                    audio_bytes = base64.b64decode(audio_base64)

                    part_path = output_path.with_suffix(f".part{i}.mp3")
                    with open(part_path, "wb") as f:
                        f.write(audio_bytes)
                    audio_parts.append(part_path)
                else:
                    print(f"TikTok TTS chunk {i} failed: {data}")
            else:
                print(f"TikTok TTS error: {response.status_code} - {response.text}")

        except Exception as e:
            print(f"TikTok TTS chunk {i} error: {e}")

    if not audio_parts:
        print("No audio parts generated")
        return None

    # Concatenate all parts if multiple
    if len(audio_parts) == 1:
        audio_parts[0].rename(output_path)
    else:
        # Use ffmpeg to concatenate
        concat_file = output_path.with_suffix(".concat.txt")
        with open(concat_file, "w") as f:
            for part in audio_parts:
                f.write(f"file '{part}'\n")

        subprocess.run([
            FFMPEG_PATH, "-y",
            "-f", "concat",
            "-safe", "0",
            "-i", str(concat_file),
            "-c", "copy",
            str(output_path)
        ], capture_output=True)

        # Clean up
        concat_file.unlink()
        for part in audio_parts:
            part.unlink()

    if output_path.exists():
        print(f"TikTok TTS generated: {output_path}")
        return output_path

    return None


def elevenlabs_tts(text: str, voice_id: str, output_path: Path = None) -> Path:
    """Generate TTS audio using ElevenLabs API.

    Args:
        text: The text to convert to speech
        voice_id: ElevenLabs voice ID
        output_path: Where to save the audio file

    Returns:
        Path to the generated audio file
    """
    if output_path is None:
        output_path = Config.OUTPUT_DIR / "tts_output.mp3"

    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"

    headers = {
        "xi-api-key": Config.ELEVENLABS_API_KEY,
        "Content-Type": "application/json",
    }

    payload = {
        "text": text,
        "model_id": "eleven_monolingual_v1",
        "voice_settings": {
            "stability": 0.5,
            "similarity_boost": 0.75,
        }
    }

    try:
        response = requests.post(url, json=payload, headers=headers, timeout=60)

        if response.status_code == 200:
            with open(output_path, "wb") as f:
                f.write(response.content)
            print(f"ElevenLabs TTS generated: {output_path}")
            return output_path
        else:
            print(f"ElevenLabs TTS error: {response.status_code} - {response.text}")
            return None

    except Exception as e:
        print(f"ElevenLabs TTS error: {e}")
        return None


def replace_video_audio(video_path: Path, audio_path: Path, output_path: Path = None) -> Path:
    """Replace video audio track with new audio.

    Args:
        video_path: Path to the video file
        audio_path: Path to the new audio file
        output_path: Where to save the result

    Returns:
        Path to the output video
    """
    if output_path is None:
        output_path = video_path.with_suffix(".tts.mp4")

    try:
        result = subprocess.run([
            FFMPEG_PATH, "-y",
            "-i", str(video_path),
            "-i", str(audio_path),
            "-c:v", "copy",
            "-map", "0:v:0",
            "-map", "1:a:0",
            "-shortest",
            str(output_path)
        ], capture_output=True, timeout=120)

        if output_path.exists():
            print(f"Audio replaced: {output_path}")
            return output_path
        else:
            print(f"Audio replace failed: {result.stderr.decode()}")
            return None

    except Exception as e:
        print(f"Audio replace error: {e}")
        return None


def list_tiktok_voices() -> list[dict]:
    """Return list of available TikTok TTS voices."""
    return [
        {"id": voice_id, "name": name, "provider": "tiktok"}
        for name, voice_id in TIKTOK_VOICES.items()
    ]
