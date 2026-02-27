# Movie-Style Animation Pipeline

## Overview

Generates consistent Pixar-style animated scenes from a script with:
- **Character consistency** across all scenes (cumulative reference approach)
- **Spatial continuity** (camera lock - characters stay in fixed positions)
- **Cinematic framing** (over-the-shoulder shots, characters face each other not camera)

## Key Features

### 1. Sequential Mode (Cumulative References)
Each scene uses ALL previous scenes as reference (up to 8 images):
- Scene 1: Original character references
- Scene 2: Original + Scene 1 output
- Scene 3: Original + Scene 1 + Scene 2
- etc.

This prevents character drift across scenes.

### 2. Spatial Blocking (Camera Lock)
Prompts include explicit positioning:
- `CAMERA LOCK: Do NOT change camera angle or character positions`
- `Woman on LEFT at desk - SHE NEVER MOVES`
- `Superhero on RIGHT near wall - HE STAYS HERE`
- `EXACT SAME POSITIONS EVERY SCENE`

### 3. Cinematic Shot Types
Based on who's speaking:
- **Woman speaking**: Over-the-shoulder from behind superhero
- **Superhero speaking**: Over-the-shoulder from behind woman
- **Action scenes**: Wide shot showing both characters
- Characters look at EACH OTHER, not at camera

## Frontend Usage

1. Go to **Movie** tab
2. Upload script (`.docx`)
3. Generate character references
4. Check **Sequential Mode** toggle (green = enabled)
5. Click **Generate All Images** or **Regenerate All**
6. Generate videos when images are ready
7. Stitch final video

## API Endpoints

### Generate Images (Movie Style)
```bash
POST /api/comparison/generate-images?job_id={id}&sequential_mode=true&force_regenerate=true
```

### Generate Videos
```bash
POST /api/comparison/generate-videos?job_id={id}
```

## Key Files

| File | Purpose |
|------|---------|
| `steps/comparison_gen.py` | Pipeline with sequential mode |
| `prompts/comparison_prompts.py` | Prompts with camera lock |
| `steps/pixar_gen.py` | kie.ai image generation |
| `frontend/src/lib/api.js` | API with sequential mode |
| `frontend/src/App.jsx` | UI with toggle |

## Key Learnings

### Correct API Parameter (kie.ai)
- ✅ `image_input` - Array of up to 8 reference URLs
- ❌ `ip_adapter_image` - NOT supported

### Character Consistency
- Use cumulative references (all previous scenes)
- Include 2 original + recent outputs
- Max 8 images in array

### Spatial Continuity
- Explicit position instructions in EVERY prompt
- "CAMERA LOCK" as first instruction
- Fixed blocking: "Woman LEFT, Superhero RIGHT"
