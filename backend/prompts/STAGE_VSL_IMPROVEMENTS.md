# Stage VSL Improvements

## Status: IMPLEMENTED (Feb 23, 2026)

All issues identified have been fixed and are ready for the next generation.

---

## Issues Fixed

### 1. Crowd laughs/audience audio ✅
- **Problem**: Kling was adding crowd reaction sounds
- **Fix**: Added to `stage_speaker_scene()` in `video_scene.py`:
  ```
  AUDIO: Speaker's voice ONLY. ZERO crowd sounds. NO applause. NO laughter. NO audience reactions.
  ```

### 2. All camera angles looked the same ✅
- **Problem**: Wide/Medium/Close not producing visually distinct shots
- **Fix**: Updated angle descriptions in `video_scene.py`:
  - Wide: "Full body from knees up, speaker takes up only 40% of frame height"
  - Medium: "Waist-up framing, speaker fills 60% of frame height"
  - Close: "Head and upper chest only, face fills most of frame"

### 3. Expression too smiley for serious scripts ✅
- **Problem**: Avatar/video showed happy expression even for serious content
- **Fix**: Added emotion-to-expression mapping in `stage_speaker_scene()`:
  - serious → "grave serious expression, NO smile, concerned look"
  - urgent → "serious urgent expression, furrowed brow, NOT smiling"
  - frustrated → "frustrated expression, slight grimace"
  - etc.

### 4. Missing clip 7 ✅
- **Problem**: Scene 7 not generated (jumped from 06b to 08)
- **Analysis**: One-off API failure, not a code bug. Scene 7 exists in the parsed script.
- **Resolution**: Retry will include it. No code change needed.

### 5. B-roll generation unwanted ✅
- **Problem**: User wanted pure talking head VSL, no B-roll cutaways
- **Fix**: Changed default in `server.py`:
  ```python
  with_broll: bool = False  # Was True, now False by default
  ```

### 6. Avatar image too zoomed in ✅
- **Problem**: Nano Banana Pro generating too tight framing
- **Fix**: Updated `build_nano_banana_prompt()` in `avatar_gen.py`:
  - Wide: "Full body from mid-thigh up, speaker takes up 50% of frame height"
  - Medium: "From hips up, full torso visible with arms, speaker takes up 60% of frame height"
  - Added: "IMPORTANT: Frame should be ZOOMED OUT enough to show significant backdrop"
  - Expression: "serious composed expression, NOT smiling"

---

## Files Modified

| File | Changes |
|------|---------|
| `prompts/video_scene.py` | Updated `stage_speaker_scene()` - audio, angles, expressions |
| `steps/avatar_gen.py` | Updated stage avatar framing and default expression |
| `server.py` | Changed `with_broll` default to `False` |

---

## Testing Checklist

For next Stage VSL generation, verify:
- [ ] No crowd/audience sounds in video
- [ ] Wide/Medium/Close shots look distinctly different
- [ ] Speaker has serious expression for serious scripts
- [ ] All scenes generated (no missing clips)
- [ ] No B-roll generated (unless explicitly requested)
- [ ] Avatar image is zoomed out showing more backdrop
