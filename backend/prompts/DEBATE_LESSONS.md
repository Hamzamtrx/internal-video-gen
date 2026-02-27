# Debate Ad Pipeline - Lessons Learned

## Script Writing Guidelines

### Creator Descriptions
- Be explicit about visual differences between creators
- Include skin features directly: "Jada: clear skin, no dark spots" vs "Lakeisha: has dark spots on face"
- Include clothing colors if you want them distinct
- Include hairstyle differences (curly vs straight, long vs short)

### Dialogue Format
- Write dialogue exactly as it should be spoken
- Include pauses with "..." or "-" for natural breaks
- Keep individual lines short (under 15 words) to avoid splitting issues
- Speaker names should be UPPERCASE followed by colon: `JADA: "text here"`

### Emotion Tags
- Emotions are now **auto-detected** from dialogue content (no manual tags needed)
- The system analyzes punctuation, keywords, and patterns to assign emotion
- Available emotions: passionate, skeptical, confident, frustrated, curious, surprised, authoritative, urgent, serious, revealing, defensive, aggressive

### Emotion Detection Examples
- Question marks + skeptical keywords → `skeptical`
- "Can't believe", "seriously?", "ridiculous" → `frustrated`
- "Studies show", "research proves", clinical language → `authoritative`
- "Secret", "what they don't tell you", "the real reason" → `revealing`
- "Right now", "immediately", "before it's too late" → `urgent`
- "Amazing", "incredible", "changed my life" → `passionate`
- "I know", "trust me", "100%" → `confident`

### Manual Override
If auto-detection isn't right, you can still add explicit emotion tags in the script:
- `[skeptical]`, `[passionate]`, `[frustrated]` etc. before dialogue

## Technical Issues & Fixes

### Kling API
- Minimum duration is 3 seconds (not 2)
- Audio generation can include unwanted crowd noise - use strict SILENT AUDIENCE prompts
- Generation can take 2-10 minutes per clip depending on queue
- Use parallel generation for speed (max 5 concurrent)

### Avatar Generation
- AI often ignores subtle skin features - be very emphatic
- Different clothing colors (burgundy vs navy) are easier to render than skin differences
- Hairstyle differences also help distinguish characters
- 9:16 aspect ratio must be emphasized to avoid letterboxing

### Job Management
- Jobs are stored in memory - server restart loses job state
- Generating clip state is persisted but can become stale
- Stale entries cleared after 10 minutes
- Always check if output file actually exists, not just "generating" flag

## Prompt Tips for Better Results

### Audio (to avoid crowd noise)
```
CRITICAL AUDIO REQUIREMENTS - MUST FOLLOW:
- ONLY the speaker's voice should be audible
- COMPLETE SILENCE from audience - they are watching quietly
- Audio should sound like a SOUNDPROOFED RECORDING STUDIO
- The audience is MUTED - as if behind soundproof glass
```

### Visual Framing
```
FRAMING: VERTICAL 9:16 portrait orientation (tall and narrow like phone screen)
Content must extend to all edges - NO BLACK BARS, NO LETTERBOXING
```

### No Text/Watermarks
```
CRITICAL: NO TEXT, NO CAPTIONS, NO WATERMARKS, NO LOGOS anywhere in the image
```
