"""Configuration and API key management."""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env file
load_dotenv(Path(__file__).parent / ".env")


class Config:
    """Central configuration."""

    # API Keys
    GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")
    ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY", "")
    ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
    KLING_API_KEY = os.getenv("KLING_API_KEY", "")
    KIE_API_KEY = os.getenv("KIE_API_KEY", "")
    FAL_API_KEY = os.getenv("FAL_API_KEY", "")
    HEYGEN_API_KEY = os.getenv("HEYGEN_API_KEY", "")
    REPLICATE_API_TOKEN = os.getenv("REPLICATE_API_TOKEN", "")
    DID_API_KEY = os.getenv("DID_API_KEY", "")

    # Notion Integration
    NOTION_API_KEY = os.getenv("NOTION_API_KEY", "")
    NOTION_DATABASE_ID = os.getenv("NOTION_DATABASE_ID", "")

    # Directories
    BASE_DIR = Path(__file__).parent
    OUTPUT_DIR = BASE_DIR / os.getenv("OUTPUT_DIR", "output")
    AVATARS_DIR = BASE_DIR / "avatars"
    BRANDS_DIR = BASE_DIR / "brands"

    # Output subdirectories
    SCRIPTS_DIR = OUTPUT_DIR / "scripts"
    AVATAR_OUTPUT_DIR = OUTPUT_DIR / "avatars"
    CLIPS_DIR = OUTPUT_DIR / "clips"
    BROLL_DIR = OUTPUT_DIR / "broll"
    FINAL_DIR = OUTPUT_DIR / "final"
    ANIMATED_DIR = OUTPUT_DIR / "animated"

    # Video defaults
    ASPECT_RATIO = os.getenv("DEFAULT_ASPECT_RATIO", "9:16")
    RESOLUTION = os.getenv("DEFAULT_RESOLUTION", "1080p")
    CLIP_DURATION = 6  # seconds per Veo generation (5-7s is optimal, quality degrades after 7s)
    TARGET_AD_LENGTH = 60  # seconds target for final ad

    # Model identifiers
    NANO_BANANA_MODEL = "gemini-2.0-flash"  # Updated from exp which was deprecated
    VEO_MODEL = "veo-2.0-generate-001"
    CLAUDE_MODEL = "claude-sonnet-4-20250514"

    @classmethod
    def ensure_dirs(cls):
        """Create all output directories."""
        for d in [
            cls.OUTPUT_DIR,
            cls.SCRIPTS_DIR,
            cls.AVATAR_OUTPUT_DIR,
            cls.CLIPS_DIR,
            cls.BROLL_DIR,
            cls.FINAL_DIR,
            cls.ANIMATED_DIR,
            cls.AVATARS_DIR,
            cls.BRANDS_DIR,
        ]:
            d.mkdir(parents=True, exist_ok=True)

    @classmethod
    def validate(cls):
        """Check that required API keys are set."""
        missing = []
        if not cls.GOOGLE_API_KEY:
            missing.append("GOOGLE_API_KEY")
        if not cls.ANTHROPIC_API_KEY:
            missing.append("ANTHROPIC_API_KEY")
        return missing
