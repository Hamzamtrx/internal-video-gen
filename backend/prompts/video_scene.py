"""Veo 3 prompt templates - optimized for diffusion model (~120-150 words)."""

import re


def expand_for_tts(text: str) -> str:
    """Expand abbreviations and fix pronunciations for text-to-speech."""
    replacements = [
        # Units - must come before shorter patterns
        (r'\b(\d+)\s*mg\b', r'\1 milligrams'),
        (r'\b(\d+)\s*mcg\b', r'\1 micrograms'),
        (r'\b(\d+)\s*kg\b', r'\1 kilograms'),
        (r'\b(\d+)\s*g\b', r'\1 grams'),
        (r'\b(\d+)\s*ml\b', r'\1 milliliters'),
        (r'\b(\d+)\s*oz\b', r'\1 ounces'),
        (r'\b(\d+)\s*lbs?\b', r'\1 pounds'),
        # Standalone units (no number)
        (r'\bmg\b', 'milligrams'),
        (r'\bmcg\b', 'micrograms'),
        # Common abbreviations
        (r'\bDr\.\s?', 'Doctor '),
        (r'\bvs\.?\b', 'versus'),
        (r'\betc\.?\b', 'etcetera'),
        (r'\be\.g\.?\b', 'for example'),
        (r'\bi\.e\.?\b', 'that is'),
        # Pronunciation fixes
        (r'\bdough\b', 'doe'),
        (r'\bDough\b', 'Doe'),
        (r'\bautophagy\b', 'otoffafee'),
        (r'\bAutophagy\b', 'Otoffafee'),
        (r'\bspermidine\b', 'spurmideen'),
        (r'\bSpermidine\b', 'Spurmideen'),
        (r'\bluteolin\b', 'looteohlin'),
        (r'\bdihydroquercetin\b', 'dyhydrokwersehtin'),
    ]

    result = text
    for pattern, replacement in replacements:
        result = re.sub(pattern, replacement, result, flags=re.IGNORECASE if pattern.startswith(r'\b[a-z]') else 0)

    return result


def ugc_talking_head_scene(
    dialogue: str,
    speaker: str,
    emotion: str,
    visual_direction: str,
    is_first_scene: bool = False,
    previous_frame_context: str = None,
    avatar_description: str = None,
    duration: int = 6,
) -> str:
    """Generate UGC-style (TikTok/Instagram selfie) Veo 3 prompt (~120 words).

    NO MICROPHONE. Direct eye contact with camera. iPhone selfie style.
    Authentic, casual, organic feel - NOT professional studio.
    """

    # Emotion to delivery description - UGC style is more direct and energetic
    delivery_map = {
        "authoritative": "Confident and direct, speaking matter-of-factly to camera with conviction",
        "empathetic": "Warm and relatable, speaking like to a friend, genuine compassion",
        "serious": "Direct and earnest, speaking with gravity and weight",
        "passionate": "Excited and animated, high energy, genuinely pumped up about what they're saying",
        "calm": "Relaxed and chill, casual vibe, easy-going delivery",
        "urgent": "Fast-paced and energetic, pressing importance, leaning into camera",
        "frustrated": "Exasperated, venting to camera like venting to a friend",
        "curious": "Intrigued, raising eyebrows, questioning tone",
        "confident": "Bold and self-assured, declarative, owning the message",
        "revealing": "Conspiratorial, like sharing a secret with the viewer, building to reveal",
    }

    delivery = delivery_map.get(emotion.lower(), "natural and conversational, authentic TikTok creator energy")

    # Continuity prefix for scene 2+
    continuity = "Continuing from previous scene. " if not is_first_scene else ""

    # Expand abbreviations and fix pronunciations for TTS
    spoken_dialogue = expand_for_tts(dialogue)

    return f"""{continuity}UGC TikTok/Instagram style selfie video, 9:16 vertical. The person from the reference image is a content creator speaking DIRECTLY to camera like recording a selfie video.

They say exactly: "{spoken_dialogue}"

Performance: {delivery}. Looking DIRECTLY INTO THE CAMERA LENS - direct eye contact with viewer. Expressive, animated, authentic creator energy. Natural hand gestures, casual body language. VOICE: Conversational and engaging - like talking to a friend, not performing.

Setting: Casual indoor background - bedroom, living room, or neutral space. Natural daylight or ring light. NO MICROPHONE visible - this is NOT a podcast. NO professional studio setup. Authentic UGC aesthetic.

Camera: iPhone selfie style - slightly closer framing, face prominent, phone held at eye level or slightly above. Stable but not perfectly still (natural handheld micro-movement). Close-up to medium shot.

CRITICAL: NO MICROPHONE. NO podcast setup. NO interview style. This is direct-to-camera TikTok/Instagram content creator style.

Style: Authentic UGC aesthetic, slightly warm tones, natural lighting, casual vibe. {duration} seconds duration, ends right when dialogue finishes."""


def talking_head_scene(
    dialogue: str,
    speaker: str,
    emotion: str,
    visual_direction: str,
    is_first_scene: bool = False,
    previous_frame_context: str = None,
    avatar_description: str = None,
    duration: int = 6,
) -> str:
    """Generate concise Veo 3 prompt (~120 words).

    Structure: intro → dialogue → delivery → setting → camera → style
    Duration: 4s for split clips, 6s for full scenes.
    """

    # Emotion to delivery description - VOICE-FOCUSED with minimal physical direction
    # Podcast style: looking off-camera to interviewer, NOT at camera
    # Keep physical movement natural and understated - let the voice carry the emotion
    delivery_map = {
        "authoritative": "Voice is deep, measured, and commanding with conviction on every word. Speaks with confident authority and a strong resonant tone",
        "empathetic": "Voice tender and caring, slightly lower volume, compassionate tone. Genuine warmth and concern comes through in the delivery",
        "serious": "Voice slower, deeper, deliberate pauses for emphasis. Grave tone with weight behind every word",
        "passionate": "Voice rises with enthusiasm, varies in pitch, genuinely excited. Engaged energy that comes through in the vocal delivery",
        "calm": "Voice smooth and soothing, even tempo, reassuring tone. Relaxed and steady pace throughout",
        "urgent": "Voice faster pace, higher energy, pressing importance, slight tension. Leaning into the urgency vocally",
        "frustrated": "Voice shows controlled exasperation, sighing undertone. The frustration is conveyed through vocal inflection",
        "curious": "Voice lilting upward with wonder, questioning inflection. Natural curiosity in the tone",
        "confident": "Voice bold and self-assured, no hesitation, declarative statements. Speaks with conviction",
        "revealing": "Voice drops to almost conspiratorial, then builds to the reveal with excitement. Like sharing a secret",
    }

    delivery = delivery_map.get(emotion.lower(), "natural and conversational with hands mostly still, occasional subtle gesture for emphasis")

    # Continuity prefix for scene 2+
    continuity = "Continuing from previous scene. " if not is_first_scene else ""

    # Expand abbreviations and fix pronunciations for TTS
    spoken_dialogue = expand_for_tts(dialogue)

    return f"""{continuity}Podcast interview style, 9:16 vertical. The person from the reference image is a health expert being interviewed in a professional studio. IMPORTANT: They are looking at an interviewer sitting just to the LEFT of the camera - their eye line should be slightly off-center, NOT looking into the lens.

They say exactly: "{spoken_dialogue}"

Performance: {delivery}. Natural, understated body language - hands relaxed, minimal movement. Eyes directed to interviewer OFF-CAMERA LEFT throughout. VOICE: Expressive and emotionally engaged - not flat or monotone. Natural pauses, emphasis on key words. Speak like a real passionate expert.

Setting: warm beige studio, Shure SM7B microphone on boom arm near chin, soft diffused lighting from front-left, subtle hair light. Clean minimal background. ONLY ONE PERSON IN FRAME.

Camera: locked tripod, fixed frame, zero movement throughout. Waist-up framing showing hands, subject centered. Interviewer is off-screen to the left.

Style: documentary editorial, shallow depth of field, film grain, warm golden color grade. {duration} seconds duration, ends right when dialogue finishes."""


def broll_scene(description: str, mood: str = "warm", duration: int = 6) -> str:
    """Concise B-roll prompt (~50 words)."""
    mood_map = {
        "warm": "golden hour lighting, soft organic feel",
        "clinical": "bright clean lighting, sharp focus",
        "lifestyle": "natural daylight, airy and fresh",
        "dramatic": "cinematic contrast, moody atmosphere",
    }

    tone = mood_map.get(mood, "warm natural lighting")

    return f"""Cinematic B-roll, 9:16 vertical. {description}

{tone}. Slow smooth camera drift. Shallow depth of field. Film grain, premium production quality. {duration} seconds."""


def product_shot(
    product_name: str,
    product_type: str = "supplement bottle",
    surface: str = "marble",
) -> str:
    """Concise product shot prompt (~60 words)."""
    return f"""Product hero shot, 9:16 vertical. {product_name} {product_type} centered on {surface} surface.

Soft directional lighting from left. A few loose capsules scattered artfully. Background softly blurred.

Slow push-in toward product. Warm golden tones, shallow depth of field, editorial photography style. 6 seconds."""


def stage_speaker_scene(
    dialogue: str,
    speaker: str,
    emotion: str,
    camera_angle: str = "medium",
    is_first_scene: bool = False,
    duration: int = 6,
) -> str:
    """Generate Kling prompt for Stage VSL format (~120 words).

    TED-talk style speaker on stage with dramatic backdrop.
    Supports multiple camera angles: wide, medium, close.
    """

    # Emotion to performance AND expression mapping
    # Serious emotions get composed/neutral expressions, not smiling
    performance_map = {
        "authoritative": ("Commanding presence, measured gestures, strong eye contact", "serious composed expression, NOT smiling"),
        "empathetic": ("Leaning forward slightly, open palms, connecting emotionally", "concerned caring expression, slight frown"),
        "passionate": ("Animated gestures, energetic delivery", "intense focused expression, eyebrows raised"),
        "urgent": ("Emphatic hand movements, leaning into the message", "serious urgent expression, furrowed brow, NOT smiling"),
        "inspiring": ("Arms opening wide, then connecting with audience", "hopeful determined expression"),
        "revealing": ("Dramatic pause, then building to revelation", "knowing expression, slight intensity"),
        "confident": ("Standing tall, measured gestures, unwavering eye contact", "self-assured composed expression"),
        "serious": ("Still, deliberate movements, gravitas in every word", "grave serious expression, NO smile, concerned look"),
        "frustrated": ("Controlled exasperation, hands spread", "frustrated expression, slight grimace"),
        "direct": ("Pointing gesture, leaning forward", "direct intense gaze, matter-of-fact expression"),
        "sarcastic": ("Slight head tilt, knowing look", "wry expression, raised eyebrow"),
        "questioning": ("Head tilted, open gesture", "curious questioning expression"),
        "intense": ("Locked eye contact, minimal movement", "intense piercing gaze, serious expression"),
    }

    perf_data = performance_map.get(emotion.lower(), ("natural confident stage presence, measured gestures", "neutral composed expression"))
    performance = perf_data[0]
    expression = perf_data[1]

    # Camera angle descriptions - MORE DISTINCT framing
    angle_desc = {
        "wide": "WIDE SHOT: Full body from knees up, speaker takes up only 40% of frame height, stage floor visible, backdrop fills frame, speaker standing center stage with space around them",
        "medium": "MEDIUM SHOT: Waist-up framing, speaker fills 60% of frame height, hands and gestures clearly visible, some backdrop context visible around speaker",
        "close": "CLOSE-UP: Head and upper chest only, face fills most of frame, intimate framing capturing facial expressions, minimal backdrop visible",
    }

    framing = angle_desc.get(camera_angle, angle_desc["medium"])

    continuity = "Continuing from previous shot. " if not is_first_scene else ""
    spoken_dialogue = expand_for_tts(dialogue)

    return f"""{continuity}Professional keynote presentation, 9:16 vertical. The person from reference image is giving a speech on stage.

They say exactly: "{spoken_dialogue}"

Performance: {performance}. {expression}. Speaking directly to audience. Small lavalier microphone clipped to collar.

Stage: SOLID FLAT BLUE backdrop (#1e3a5f navy blue). Plain matte fabric curtain with ZERO texture, ZERO patterns, ZERO gradients. The backdrop is ONE SINGLE COLOR that NEVER changes. NO AUDIENCE visible. Speaker is ALONE on stage.

Camera: {framing}. ABSOLUTE ZERO camera movement. NO zoom in. NO zoom out. NO pan. NO tilt. NO dolly. NO tracking. COMPLETELY FROZEN FRAME like a photograph. Tripod locked. The framing at second 0 must be IDENTICAL to the framing at second {duration}.

AUDIO: Speaker's voice ONLY. ZERO crowd sounds. NO applause. NO laughter. NO audience reactions. NO background murmur. Clean isolated speech audio like a professional recording studio.

FORBIDDEN: Camera zooming, camera movement, background color shifting, crowd sounds, audience noise, applause, laughter, background morphing, audience appearing, backdrop changing, any visual transition effects, smiling if emotion is serious/urgent/frustrated.

REQUIRED: Static locked camera, solid unchanging blue backdrop, speaker ALONE, clean audio with voice only, consistent lighting throughout. {duration} seconds duration."""


def debate_speaker_scene(
    dialogue: str,
    speaker: str,
    emotion: str,
    role: str = "guest",
    duration: int = 6,
) -> str:
    """Generate Kling prompt for Debate Ad format (~120 words).

    Podcast-style debate with live audience visible behind the speaker.
    Two speakers (guest=challenger, host=defender) going back and forth.
    """

    # Emotion to performance AND expression mapping
    performance_map = {
        "passionate": ("Making emphatic point with animated hand gestures, leaning forward", "intense focused expression"),
        "skeptical": ("Raised eyebrow, slight head tilt, dismissive hand wave", "skeptical doubting expression"),
        "confident": ("Relaxed but assertive posture, measured gestures", "self-assured composed expression"),
        "defensive": ("Palms up in explanation, earnest expression", "earnest explaining expression"),
        "aggressive": ("Finger pointing, intense eye contact, cutting through", "intense confrontational expression, NOT smiling"),
        "amused": ("Slight smirk, head shake", "wry amused expression"),
        "authoritative": ("Steady gaze, controlled gestures", "serious authoritative expression"),
        "frustrated": ("Exasperated expression, hands spread wide", "frustrated exasperated expression, NOT smiling"),
        "curious": ("Leaning in, thoughtful expression", "curious questioning expression"),
        "surprised": ("Eyes widened, taken aback", "surprised shocked expression"),
        "serious": ("Still, deliberate movements", "grave serious expression, NO smile"),
        "urgent": ("Leaning forward, pressing importance", "urgent intense expression, NOT smiling"),
        "direct": ("Pointing gesture, matter-of-fact", "direct no-nonsense expression"),
        "sarcastic": ("Slight head tilt, knowing look", "sarcastic wry expression"),
    }

    perf_data = performance_map.get(emotion.lower(), ("animated debate expression, making a strong point", "engaged intense expression"))
    performance = perf_data[0]
    expression = perf_data[1]

    # Role affects positioning and demeanor
    if role == "guest":
        # Challenger - more aggressive, skeptical
        angle_desc = "angled slightly right as if facing opponent to their left"
        demeanor = "challenger in debate, pushing back on conventional wisdom"
    else:
        # Host/defender - more confident, authoritative
        angle_desc = "angled slightly left as if facing opponent to their right"
        demeanor = "defender in debate, confident in their expertise"

    spoken_dialogue = expand_for_tts(dialogue)

    return f"""Podcast debate with live studio audience, 9:16 vertical. The person from reference image is a {demeanor}.

They say exactly: "{spoken_dialogue}"

Speaker: {angle_desc}. {performance}. {expression}. Natural hand gestures while speaking. Shure SM7B podcast microphone on boom arm in front of them.

Background: 3-5 audience members visible behind speaker, slightly blurred. Mixed reactions - some nodding, some skeptical. Dark moody studio lighting. Audience seated in shadows.

Lighting: Dramatic key light on speaker's face, rim light on edges. Dark cinematic atmosphere. High contrast, moody shadows.

Camera: Medium close-up, waist to head. STATIC locked camera, NO movement. Shallow depth of field with audience soft in background. Tripod locked.

CRITICAL AUDIO REQUIREMENTS - MUST FOLLOW:
- ONLY the speaker's voice should be audible
- COMPLETE SILENCE from audience - they are watching quietly, mouths closed
- NO crowd reactions whatsoever: no murmuring, no gasps, no "ooh", no "ahh", no whispers
- NO applause, NO laughter, NO cheering, NO background chatter
- Audio should sound like a SOUNDPROOFED RECORDING STUDIO
- Clean isolated vocal audio like a professional podcast recording booth
- The audience is MUTED - as if behind soundproof glass

FORBIDDEN: Any crowd sounds, audience noise, applause, laughter, gasps, murmuring, background chatter, audience reactions of any kind, camera movement, zooming.

Style: Viral podcast debate, like Jubilee or heated Joe Rogan moment. Real footage aesthetic, high production value. {duration} seconds duration."""


def pixar_character_scene(
    dialogue: str,
    character_type: str,
    action: str = None,
    setting: str = None,
    duration: int = 6,
) -> str:
    """Generate Veo/Kling prompt for Pixar-style animated character video.

    The character from the reference image speaks dialogue with lip-sync
    and performs signature action in inside-body environment.
    """
    # Character-specific settings
    character_settings = {
        "heart": {
            "color": "deep red/maroon",
            "shape": "heart-shaped with vessels",
            "effect": "Blue electricity and lightning bolts radiating from body",
            "setting": "Inside stylized human chest cavity, glowing red/pink muscle tissue walls, blue and red blood vessels flowing in background",
            "action_default": "flexing tiny arms, power-up stance, electricity crackling around body",
        },
        "liver": {
            "color": "golden-brown",
            "shape": "large rounded lobed shape",
            "effect": "Golden B12 particles swirling around",
            "setting": "Glowing golden/yellow B12 particles, neural pathways lighting up in distance, warm organic environment",
            "action_default": "adjusting glasses knowingly, golden particles emanating from body",
        },
        "kidney": {
            "color": "reddish-brown",
            "shape": "bean-shaped",
            "effect": "Blue detox swirl and clean selenium particles",
            "setting": "Pink/red organic tissue walls, toxins being flushed away, blue/silver clean energy",
            "action_default": "power-washing stance, blue cleansing energy swirling around",
        },
        "uterus": {
            "color": "pinkish-red/pink",
            "shape": "triangular body with tubes on sides, eyelashes",
            "effect": "Hormone orbs floating in perfect balance",
            "setting": "Soft pink/magenta organic tissue walls, warm glowing environment, hormone orbs floating",
            "action_default": "conducting hormone orbs like maestro, calm in-control pose",
        },
        "fallopian": {
            "color": "soft peach/coral pink",
            "shape": "rounded body with long curved tube arms",
            "effect": "Golden egg glow, warm nurturing light",
            "setting": "Soft coral/peach organic tissue walls, warm glowing environment",
            "action_default": "cradling glowing golden egg in tube arms, gentle nurturing pose",
        },
    }

    char = character_settings.get(character_type.lower(), character_settings["heart"])

    if not action:
        action = char["action_default"]
    if not setting:
        setting = char["setting"]

    # Expand dialogue for TTS
    spoken_dialogue = expand_for_tts(dialogue)

    return f"""Pixar-style 3D animation. The {character_type} character from the reference image comes to life and speaks directly to camera.

CHARACTER: Cute anthropomorphic {character_type} — {char['color']}, {char['shape']}, same face as reference, tiny arms and legs. Big expressive eyes, friendly appearance.

They say exactly: "{spoken_dialogue}"

SETTING - INSIDE THE BODY:
{setting}
Warm bioluminescent lighting, cinematic atmosphere.

ACTION SEQUENCE:
- Character looks at camera with expressive eyes
- Speaks the dialogue with natural lip-sync movement
- While speaking: {action}
- {char['effect']}
- Natural eye blinks (2-3 times during clip)
- Ends with satisfied confident expression

VOICE: Expressive and emotionally engaged. Natural pauses, emphasis on key words. NOT flat or monotone.

CRITICAL REQUIREMENTS:
- Character MUST match reference image exactly
- Mouth moves naturally with dialogue (lip-sync)
- Eyes blink naturally throughout
- Background stays COMPLETELY STABLE - no morphing, no shifting
- Video ENDS exactly when dialogue finishes
- {duration} seconds total duration

Camera: LOCKED tripod, ZERO movement. Character centered in frame.

Style: Pixar/Disney 3D animation quality. NOT scary, NOT gory — stylized, beautiful, magical inner world. Vibrant saturated colors, volumetric lighting.

FORBIDDEN: Camera movement, background morphing, extra characters appearing, text/captions/watermarks.

Vertical 9:16 format. {duration} seconds duration, ends right when dialogue finishes."""


def pixar_squad_scene(
    dialogue: str,
    duration: int = 4,
) -> str:
    """Generate prompt for all 5 characters speaking in unison."""
    spoken_dialogue = expand_for_tts(dialogue)

    return f"""Pixar-style 3D animation. All five organ characters from the reference image standing together as a team, speaking IN UNISON.

CHARACTERS (matching reference exactly):
- Beef Heart (center front, deep red/maroon, flexing, blue electricity)
- Beef Liver (back left, golden-brown with glasses, smart expression)
- Beef Kidney (front left, bean-shaped, reddish-brown, blue energy)
- Beef Uterus (back right, pink with eyelashes, confident)
- Beef Fallopian Tubes (front right, peach/coral, long tube arms)

They ALL say together: "{spoken_dialogue}"

SETTING: Inside stylized human body — glowing organic walls, warm bioluminescent lighting, epic team atmosphere.

ACTION SEQUENCE:
- All 5 standing in formation, eyes looking at camera
- They speak the line IN PERFECT UNISON - all mouths moving together
- Energy radiates from each character (their signature effects)
- Epic power-up moment with combined energy burst
- End pose: all standing proud together, still glowing

VOICE: Mixed male/female voices speaking together in harmony. Powerful, unified, heroic energy.

CRITICAL:
- ALL 5 characters must be visible
- All speak at the SAME TIME (unison)
- Match reference composition exactly
- {duration} seconds total

Camera: LOCKED, wide shot showing all characters. ZERO movement.

Style: Pixar/Disney 3D animation, epic Avengers-style team moment.

Vertical 9:16 format. {duration} seconds duration."""


def pixar_product_scene(
    dialogue: str,
    duration: int = 8,
) -> str:
    """Generate prompt for capsule-to-product reveal sequence."""
    spoken_dialogue = expand_for_tts(dialogue)

    return f"""Pixar-style 3D animation. Characters jump into capsule, then product reveal.

Voiceover says: "{spoken_dialogue}"

PART 1 — CAPSULE JUMP (0-4 sec):
- Large glowing translucent capsule floating in center
- All 5 tiny organ characters jumping/diving into the capsule
- Heart leads the dive, others follow
- Fun "WOOHOO!" jumping energy
- Capsule closes and glows bright golden

TRANSITION (4-5 sec):
- Glowing capsule zooms toward camera
- Magical sparkle whoosh effect
- Capsule shrinks down

PART 2 — PRODUCT HERO (5-{duration} sec):
- Camera reveals product bag on elegant marble surface
- All 5 characters appear around the bag (full size now)
- They're presenting it proudly, gesturing toward product
- Capsules scattered artfully around
- Premium sparkles, warm golden glow
- Characters look happy and proud

SETTING:
- Part 1: Ethereal pink/cream gradient background
- Part 2: Clean marble surface, soft pink/cream tones, premium lighting

CRITICAL:
- Seamless smooth transition between parts
- All 5 characters visible in final shot
- Premium product photography feel
- {duration} seconds total

Camera: Smooth motion for transition only, otherwise stable. Premium reveal energy.

Style: Pixar/Disney 3D animation, magical product commercial, high production value.

Vertical 9:16 format. {duration} seconds duration."""


def generate_full_prompt_preview(scene: dict, avatar_desc: str = None) -> str:
    """Generate preview of prompt for debugging."""
    return talking_head_scene(
        dialogue=scene.get("dialogue", ""),
        speaker=scene.get("speaker", "Expert"),
        emotion=scene.get("emotion", "authoritative"),
        visual_direction=scene.get("visual_direction", ""),
        is_first_scene=scene.get("scene_number", 1) == 1,
        avatar_description=avatar_desc,
    )
