# MTRX Video Pipeline - Lessons Learned

## Overview

This document captures all lessons learned across video formats: Solo Authority, Debate, Stage VSL, and Animated Characters.

---

## Video Formats Supported

| Format | Description | Speakers | Style |
|--------|-------------|----------|-------|
| `solo_authority` | Single expert talking head | 1 | Podcast interview |
| `debate` | Two-person debate with audience | 2 | Heated podcast debate |
| `stage` | TED-talk style speaker on stage | 1 | Keynote presentation |
| `animated` | 3D animated person (HeyGen) | 1-2 | Green screen composite |
| `pixar` | Pixar-style organ characters | 1-5 | 3D animated characters |

---

## Script Writing Guidelines

### General Rules
- Write dialogue exactly as it should be spoken
- Include pauses with "..." or "-" for natural breaks
- Keep individual lines short (under 15 words) to avoid splitting issues
- Use punctuation to convey emotion: "?" for curiosity, "!" for emphasis
- DO NOT use ALL CAPS - AI voice reads them as spelled letters

### Speaker Format
- Speaker names should be UPPERCASE followed by colon: `JADA: "text here"`
- For solo: Use "Expert" as speaker name
- For debate: Use distinct names like "JADA" and "LAKEISHA"
- For stage: Use "Speaker" or character name

### Emotion Detection (Auto)
Emotions are now **auto-detected** from dialogue content. The system analyzes:
- Punctuation patterns (?, !, ...)
- Keywords and phrases
- Role context (guest vs host)

**Detection Examples:**
| Pattern | Detected Emotion |
|---------|------------------|
| "Can't believe", "seriously?", "ridiculous" | `frustrated` |
| "Studies show", "research proves", statistics | `authoritative` |
| "Secret", "what they don't tell you" | `revealing` |
| "Right now", "immediately", "before it's too late" | `urgent` |
| "Amazing", "incredible", "changed my life" | `passionate` |
| "I know", "trust me", "100%" | `confident` |
| Questions with skeptical keywords | `skeptical` |
| "Wait, what?", "No way!" | `surprised` |

**Available Emotions:** passionate, skeptical, confident, frustrated, curious, surprised, authoritative, urgent, serious, revealing, defensive, aggressive

### Manual Override
Add explicit emotion tags if auto-detection isn't right:
- `[skeptical]`, `[passionate]`, `[frustrated]` etc. before dialogue

---

## Avatar/Character Generation

### Creator Descriptions (Debate/Stage)
- Be explicit about visual differences between creators
- Include skin features directly: "Jada: clear skin" vs "Lakeisha: subtle hyperpigmentation"
- Include clothing colors if you want them distinct (burgundy vs navy)
- Include hairstyle differences (curly vs straight, long vs short)

### Prompt Tips for Avatars
```
FRAMING: VERTICAL 9:16 portrait orientation (tall and narrow like phone screen)
Content must extend to all edges - NO BLACK BARS, NO LETTERBOXING

CRITICAL: NO TEXT, NO CAPTIONS, NO WATERMARKS, NO LOGOS anywhere in the image
```

### What Works for Differentiation
1. **Clothing colors** - Easiest for AI to render (burgundy vs navy)
2. **Hairstyles** - Curly vs straight, long vs short
3. **Accessories** - Glasses, earrings, headwear
4. **Skin features** - Must be emphatic, not subtle

### What Doesn't Work
- Subtle skin tone differences
- Minor feature variations
- Relying on AI to "figure it out"

---

## Video Generation

### Kling API (via fal.ai)
- **Minimum duration is 3 seconds** (not 2)
- Audio generation can include unwanted crowd noise
- Generation takes 2-10 minutes per clip depending on queue
- Use parallel generation for speed (max 5 concurrent)

### Duration Calculation
```python
word_count = len(dialogue.split())
duration = max(3, min(6, round(word_count / 3)))  # 3-6 seconds
```

### Avoiding Crowd Noise
```
CRITICAL AUDIO REQUIREMENTS - MUST FOLLOW:
- ONLY the speaker's voice should be audible
- COMPLETE SILENCE from audience - they are watching quietly, mouths closed
- NO crowd reactions whatsoever: no murmuring, no gasps, no "ooh", no "ahh"
- NO applause, NO laughter, NO cheering, NO background chatter
- Audio should sound like a SOUNDPROOFED RECORDING STUDIO
- The audience is MUTED - as if behind soundproof glass
```

### Camera Stability
```
Camera: ABSOLUTE ZERO camera movement. NO zoom in. NO zoom out. NO pan. NO tilt.
COMPLETELY FROZEN FRAME like a photograph. Tripod locked.
The framing at second 0 must be IDENTICAL to the framing at second {duration}.
```

### What to FORBID
```
FORBIDDEN: Camera zooming, camera movement, background color shifting, crowd sounds,
audience noise, applause, laughter, audience reactions, backdrop changing,
any visual transition effects, smiling if emotion is serious/urgent/frustrated.
```

---

## Animated Characters (Pixar-Style)

### Character Design Principles
- Pixar/Disney 3D animation quality
- Cute anthropomorphic characters with expressive faces
- Big eyes, small arms and legs
- Friendly and approachable, NOT realistic gore
- Each character has signature energy/glow effects
- Inside body environments with bioluminescent lighting

### Character Differentiation
| Character | Shape | Color | Personality | Signature Effect |
|-----------|-------|-------|-------------|------------------|
| Beef Heart | Heart-shaped | Deep red/maroon | Leader, confident | Blue electricity |
| Beef Liver | Large rounded lobes | Golden-brown | Smart, nerdy (glasses) | Golden B12 particles |
| Beef Kidney | Bean-shaped | Reddish-brown | Determined | Blue detox swirl |
| Beef Uterus | Triangular with tubes | Pink | Confident boss | Hormone orbs |
| Beef Fallopian Tubes | Rounded with tube arms | Peach/coral | Gentle, nurturing | Golden egg/warmth |

### Group Shot Tips
1. Reference all characters when generating group shots
2. Explicitly list differences between similar characters
3. Assign positions clearly (left, right, center)
4. State "NO DUPLICATES" in prompt
5. Use "EXACTLY 5 DIFFERENT characters"

### Video Tips
1. Keep clips short — 5-7 seconds each
2. End on dialogue end — Prevents weird behavior
3. Stable background — Use "COMPLETELY STATIC" language
4. Natural movement — Include blinks, gestures

---

## Job Management

### State Persistence
- Jobs are stored in memory - **server restart loses job state**
- Generating clip state is persisted to JSON but can become stale
- Stale entries cleared after **10 minutes** (reduced from 30)
- Always check if output file actually exists, not just "generating" flag

### Frontend Error Handling
- Detect "Job not found" errors (server may have restarted)
- Show clear error messages, not silent failures
- Provide "Try Again" button for recovery
- Poll with reasonable intervals (2-3 seconds)

### Parallel Generation
```python
with ThreadPoolExecutor(max_workers=5) as executor:
    futures = {executor.submit(generate_clip, task): task for task in tasks}
    for future in as_completed(futures):
        result = future.result()
```

---

## API Integration

### HeyGen (Animated Avatars)
- Upload avatar image → get `talking_photo_id`
- Generate with green screen background (`#00FF00`)
- Poll `/v1/video_status.get?video_id={id}` for completion
- Statuses: pending → processing → completed | failed

### Kling (via fal.ai)
- Model: `kling-video/v1.6/pro/image-to-video`
- Requires: image_url, prompt, duration
- Returns: video_url when complete

### FFmpeg Compositing
```bash
# Chroma key avatar over background
ffmpeg -i background.mp4 -i avatar.mp4 \
  -filter_complex "[1:v]chromakey=0x00FF00:similarity=0.3:blend=0.1[fg];[0:v][fg]overlay=(W-w)/2:H-h[out]" \
  -map "[out]" -map "1:a" output.mp4
```

---

## Pixar Characters Pipeline

### API Endpoints
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/pixar/characters` | List all character types |
| POST | `/api/pixar/generate-image` | Generate character image |
| POST | `/api/pixar/generate-squad` | Generate group shot |
| POST | `/api/pixar/generate-video` | Generate character video |
| GET | `/api/pixar/status/{job_id}` | Check job status |
| GET | `/api/pixar/images` | List saved images |
| GET | `/api/pixar/videos` | List saved videos |
| GET | `/api/pixar/script` | Get full video script |

### Character Types
| Character | Color | Personality | Voice |
|-----------|-------|-------------|-------|
| heart | Deep red/maroon | Leader, confident | Male |
| liver | Golden-brown | Smart, nerdy (glasses) | Male |
| kidney | Reddish-brown | Determined, no-nonsense | Male |
| uterus | Pink | Confident boss, calm | Female |
| fallopian | Peach/coral | Gentle, nurturing | Female |

### Image Generation via kie.ai Nano Banana Pro

**API Endpoint:** `https://api.kie.ai/api/v1/jobs/createTask`

**Request:**
```python
headers = {
    "Authorization": f"Bearer {KIE_API_KEY}",
    "Content-Type": "application/json"
}

payload = {
    "model": "nano-banana-pro",
    "input": {
        "prompt": prompt,
        "aspect_ratio": "9:16",
        "resolution": "1K",
        "output_format": "png",
        "seed": random_seed,  # For variety
    }
}

response = requests.post(
    "https://api.kie.ai/api/v1/jobs/createTask",
    headers=headers,
    json=payload
)
# Returns: {"code": 200, "data": {"taskId": "...", "recordId": "..."}}
```

**Polling:**
```python
poll_url = f"https://api.kie.ai/api/v1/jobs/recordInfo?taskId={task_id}"
# Poll every 5 seconds until state == "success"
# Response contains: data.state ("waiting", "success", "failed")
# Image URL in: data.resultJson -> {"resultUrls": ["https://..."]}
```

### Server Endpoints
```python
# Generate single character
POST /api/pixar/generate-image
{
    "character_type": "heart",
    "pose": "intro",  # or "action"
    "num_variants": 1
}

# Generate squad shot
POST /api/pixar/generate-squad
{
    "scene_type": "squad",  # or "capsule", "product_hero"
    "num_variants": 1
}
```

### Video Generation Flow
1. Generate character image first (`/api/pixar/generate-image`)
2. Then generate video with dialogue (`/api/pixar/generate-video`)
3. Uses Veo 3 via fal.ai for image-to-video

**Full Pipeline:**
```
Character Type → kie.ai Nano Banana Pro → Character Image (PNG)
                                             ↓
Character Image + Dialogue → Veo 3 → Animated Video (MP4)
```

**Video Generation Request:**
```python
POST /api/pixar/generate-video
{
    "character_type": "heart",
    "dialogue": "I'm Beef Heart. I give your body CoQ10..."  # Optional
}

# Or generate a full scene (image + video):
POST /api/pixar/generate-scene
{
    "character_type": "heart",
    "dialogue": "Custom dialogue here"
}
```

**Veo 3 Settings:**
- Provider: fal.ai
- Model: `fal-ai/veo3`
- Duration: 5-8 seconds
- Uses reference image for character consistency

**Cost Breakdown:**
- Image generation (kie.ai): ~$0.02 per image
- Video generation (Veo 3): ~$0.50-0.70 per 6-second clip
- Full 5-character video: ~$3-5 total

### Files
- `prompts/pixar_prompts.py` - Character definitions and prompts
- `prompts/animated_characters.md` - Full reference document
- `steps/pixar_gen.py` - Image & video generation logic
- `steps/pixar_gen.py` - Image/video generation
- `prompts/video_scene.py` - Video scene prompts (`pixar_character_scene`, `pixar_squad_scene`)

---

## Common Issues & Fixes

| Issue | Cause | Fix |
|-------|-------|-----|
| Same images after regeneration | Cached/wrong prompt order | Fixed prompt building order |
| Letterboxing/cropping | Missing 9:16 emphasis | Added emphatic framing instructions |
| Text/watermarks in images | Not explicitly forbidden | Added NO TEXT/WATERMARKS to prompt |
| Crowd noise in audio | Kling adds audience sounds | Strict SILENT AUDIENCE prompts |
| Clip marked "generating" forever | Crashed job, stale state | Reduced timeout to 10 minutes |
| 2-second clips rejected | Kling minimum is 3s | Changed min from 2 to 3 seconds |
| Same emotion for all scenes | Static emotion cycling | Added dialogue-based emotion detection |
| Silent frontend errors | No error handling | Added error detection and UI feedback |
| Pydantic validation error | `int = None` not optional | Use `Optional[int] = None` |

---

## File Structure

```
backend/
├── steps/
│   ├── script_gen.py      # Script generation with Claude
│   ├── script_parser.py   # Parse scripts, detect emotions
│   ├── avatar_gen.py      # Avatar image generation
│   ├── video_gen.py       # Kling video generation
│   ├── heygen_gen.py      # HeyGen API integration
│   ├── compositor.py      # FFmpeg chroma key compositing
│   ├── broll_gen.py       # B-roll video generation
│   └── captions.py        # Caption/subtitle generation
├── prompts/
│   ├── video_scene.py     # Prompt templates for video
│   ├── solo_authority.md  # Solo Authority format rules
│   ├── animated_characters.md  # Pixar character prompts
│   ├── DEBATE_LESSONS.md  # Debate-specific lessons
│   └── LESSONS_LEARNED.md # This file
├── server.py              # FastAPI endpoints
└── config.py              # Configuration and API keys
```

---

## Environment Variables

```bash
ANTHROPIC_API_KEY=sk-...     # Claude API
FAL_KEY=...                   # fal.ai (Kling)
KIE_API_KEY=...              # kie.ai (avatar images)
HEYGEN_API_KEY=sk_V2_...     # HeyGen API
ELEVENLABS_API_KEY=...       # ElevenLabs TTS
```

---

## Quick Reference

### Emotion Detection Function
```python
from steps.script_parser import detect_emotion_from_dialogue

emotion = detect_emotion_from_dialogue(
    dialogue="Can you believe they said that? Seriously!",
    speaker="Jada",
    role="guest"  # Optional: "guest" or "host" for debate
)
# Returns: "frustrated"
```

### Video Style Options
- `solo_authority` - Single expert
- `debate` - Two-person debate
- `debate_guest` - Challenger role
- `debate_host` - Defender role
- `stage` - TED-talk style
- `animated` - Pixar characters

### Duration Limits
- Minimum: 3 seconds (Kling requirement)
- Maximum: 6 seconds (quality)
- Typical: 4-5 seconds per scene

---

## CRITICAL BUG FIXES

### 2026-02-26: clip_ids Parameter Ignored - $60 Wasted

**Bug**: When clicking individual "Generate" button on a single scene, ALL clips were generated instead of just one.

**Root Cause**: 
1. Frontend sent `clip_ids: ["scene_01"]` to filter to one clip
2. Backend `VideoRequest` model didn't have `clip_ids` field
3. Backend only checked `scene_numbers`, completely ignored `clip_ids`
4. Result: Generated ALL clips ($2.75 × ~22 clips = ~$60)

**Fix Applied**:
1. Added `clip_ids: Optional[list[str]]` to `VideoRequest` model in `server.py`
2. Added filter logic: `if req.clip_ids: expanded_clips = [c for c in expanded_clips if c["clip_id"] in req.clip_ids]`

**LESSON**: 
- ALWAYS verify backend actually handles ALL parameters the frontend sends
- Test individual generate before batch generate
- Check server logs to confirm only expected clips are being processed
- When user asks "will this only generate one?", actually trace the full code path

### Per-Scene Avatar Selection Not Supported

**Issue**: Backend uses ONE avatar_id for entire batch. Cannot mix UGC and Podcast avatars in one generation.

**Workaround**: 
- Generate UGC clips separately (select UGC avatar first)
- Then generate Podcast clips separately (select Podcast avatar)
- Or use individual "Generate" buttons which now work correctly

**Future Fix Needed**: Modify backend to accept per-clip avatar IDs or generate clips sequentially with different avatars.

### 2026-02-26: UGC Videos Showing Microphone

**Bug**: UGC-style clips generated with microphone visible, even though UGC should be selfie-style without any mic.

**Root Cause**:
1. `video_gen.py` used the same `talking_head_scene` prompt for ALL clips
2. The `talking_head_scene` prompt always includes "Shure SM7B microphone on boom arm"
3. No separate prompt existed for UGC-style (TikTok/Instagram selfie) videos

**Fix Applied**:
1. Created `ugc_talking_head_scene()` in `prompts/video_scene.py` - NO microphone, direct eye contact, iPhone selfie style
2. Updated `video_gen.py` to check `clip.get("style") == "ugc"` or `clip.get("scene_type") == "hook"`
3. UGC scenes now use UGC prompt, podcast scenes use podcast prompt

**LESSON**:
- UGC style = selfie, direct eye contact, NO microphone, casual background
- Podcast style = interview, looking off-camera, WITH microphone, studio setting
- Always check `style` and `scene_type` fields when selecting video prompts
- Different visual styles need DIFFERENT prompt templates

---

## PRE-GENERATION CHECKLIST

**BEFORE generating ANY video clips, verify:**

1. **Backend parameter handling**:
   - [ ] Does `VideoRequest` model have ALL fields the frontend sends?
   - [ ] Is `clip_ids` filtering actually applied if provided?
   - [ ] Check server logs to confirm ONLY expected clips will generate

2. **Avatar selection**:
   - [ ] Backend uses ONE avatar per batch - cannot mix UGC + Podcast
   - [ ] For mixed content: generate UGC clips first, then podcast clips separately
   - [ ] Verify the correct avatar is selected before clicking Generate

3. **Prompt selection**:
   - [ ] UGC scenes (style="ugc" or scene_type="hook") → `ugc_talking_head_scene` (NO mic)
   - [ ] Podcast scenes → `talking_head_scene` (WITH mic)
   - [ ] Check `video_gen.py` is using the right prompt function

4. **Cost awareness**:
   - [ ] Each Kling clip costs ~$2.75
   - [ ] Generating 22 clips = ~$60
   - [ ] ALWAYS test with ONE clip first before batch generation

**If user asks "will this only generate one?" → TRACE THE FULL CODE PATH, don't assume.**

---

## API TIMEOUT SETTINGS

### 2026-02-26: "Signal Aborted" Errors from Short Timeouts

**Bug**: Frontend shows "Failed to generate scene: signal is aborted without reason"

**Root Cause**:
- `api.js` default timeout was 30 seconds
- Video/image generation takes 2-10+ minutes
- AbortController cancels the request before it completes

**Fix Applied**:
- Changed default timeout in `api.js` from 30000ms (30s) to 1800000ms (30 min)
- All API calls now have 30 minute default timeout

**LESSON**:
- Video generation = 2-10 minutes per clip
- Image generation = 30-120 seconds
- ALWAYS use long timeouts (30 min default) for this pipeline
- "Signal aborted" error = timeout too short

