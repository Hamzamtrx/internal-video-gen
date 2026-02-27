# MTRX Video Ad Generator

A full-stack application for generating podcast-style video ads using AI.

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        Frontend (React + Vite)                   │
│                      http://localhost:5173                       │
├─────────────────────────────────────────────────────────────────┤
│                        Backend (FastAPI)                         │
│                      http://localhost:8000                       │
├─────────────────────────────────────────────────────────────────┤
│                         External APIs                            │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐        │
│  │  Claude  │  │  Gemini  │  │   Veo    │  │ElevenLabs│        │
│  │  (Script)│  │ (Avatar) │  │ (Video)  │  │ (Voice)  │        │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘        │
└─────────────────────────────────────────────────────────────────┘
```

## Pipeline

| Step | Tool | Purpose |
|------|------|---------|
| 1. Generate Script | Claude API | Creates podcast script from brand brief |
| 2. Generate Avatar | Gemini API | Creates consistent avatar images |
| 3. Generate Video | Veo API | Creates 8-second video clips |
| 4. Generate Voice | ElevenLabs | Creates/fixes voiceovers |
| 5. Stitch | FFmpeg | Combines clips with transitions |
| 6. Add Captions | Whisper + FFmpeg | Auto-transcribes and burns captions |

## Quick Start

### 1. Backend Setup

```bash
cd backend

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Set up API keys
cp .env.example .env
# Edit .env with your API keys

# Start the server
python server.py
```

Backend runs at: http://localhost:8000

### 2. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start dev server
npm run dev
```

Frontend runs at: http://localhost:5173

## API Keys Required

| Service | Purpose | Get Key |
|---------|---------|---------|
| Anthropic Claude | Script generation | https://console.anthropic.com |
| Google Gemini | Avatar images | https://aistudio.google.com |
| Google Veo | Video generation | https://aistudio.google.com |
| ElevenLabs | Voice generation | https://elevenlabs.io |

## Project Structure

```
mtrx-video/
├── backend/
│   ├── server.py           # FastAPI server
│   ├── config.py           # Configuration
│   ├── requirements.txt    # Python dependencies
│   ├── steps/              # Pipeline modules
│   │   ├── script_gen.py   # Claude script generation
│   │   ├── avatar_gen.py   # Gemini avatar generation
│   │   ├── video_gen.py    # Veo video generation
│   │   ├── voice_fix.py    # ElevenLabs voice
│   │   ├── stitcher.py     # FFmpeg stitching
│   │   ├── captions.py     # Whisper captions
│   │   └── broll_gen.py    # B-roll prompts
│   ├── prompts/            # Prompt templates
│   │   ├── podcast_image.py
│   │   └── video_scene.py
│   ├── brands/             # Brand configurations
│   │   └── primal_queen.json
│   └── output/             # Generated assets
│       ├── scripts/
│       ├── avatars/
│       ├── clips/
│       └── final/
│
└── frontend/
    ├── package.json
    ├── vite.config.js
    ├── index.html
    └── src/
        ├── main.jsx
        ├── App.jsx          # Main dashboard
        └── lib/
            └── api.js       # API client
```

## API Endpoints

### Brands
- `GET /api/brands` - List brands
- `GET /api/brands/{id}` - Get brand details
- `POST /api/brands` - Create new brand

### Scripts
- `GET /api/scripts` - List scripts
- `GET /api/scripts/{id}` - Get script
- `POST /api/scripts/generate` - Generate new script

### Avatars
- `GET /api/avatars` - List avatars
- `POST /api/avatars/generate` - Generate avatars
- `POST /api/avatars/upload` - Upload custom avatar

### Video Clips
- `GET /api/clips` - List clips
- `POST /api/clips/generate` - Generate clips
- `GET /api/clips/instructions/{script_id}/{avatar_id}` - Manual instructions

### Voice
- `GET /api/voices` - List voices
- `POST /api/voice/generate` - Generate voiceover

### Finalize
- `POST /api/stitch` - Stitch and export final video
- `GET /api/final` - List final videos
- `GET /api/download/{id}` - Download video

## Development

### Adding a New Brand

Create a JSON file in `backend/brands/`:

```json
{
  "brand": "Your Brand",
  "product_name": "Product Name",
  "website": "https://example.com",
  "price": "$XX.XX",
  "guarantee": "30-day money-back",
  "root_cause": "The problem your product solves...",
  "key_ingredients": ["Ingredient 1", "Ingredient 2"],
  "mechanism": "How it works...",
  "gender": "Female",
  "age_range": "25-45",
  "symptoms": ["Symptom 1", "Symptom 2"],
  "failed_solutions": ["Thing they tried 1", "Thing 2"]
}
```

### System Requirements

- Python 3.10+
- Node.js 18+
- FFmpeg (for video processing)

Install FFmpeg:
```bash
# macOS
brew install ffmpeg

# Ubuntu/Debian
sudo apt install ffmpeg
```

## Troubleshooting

### API Connection Issues
- Ensure backend is running on port 8000
- Check CORS settings in `server.py`
- Verify API keys in `.env`

### Video Generation
- Veo API access may require allowlisting
- Use manual Google Flow as fallback
- Check `GET /api/clips/instructions` for prompts

### Voice Generation
- ElevenLabs voices require valid voice IDs
- Check available voices with `GET /api/voices`
