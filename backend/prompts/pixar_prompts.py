"""Pixar-style animated character prompt templates.

Anthropomorphic organ characters for supplement education videos.
Each character has distinct shape, color, personality, and signature effects.
"""

# Character definitions with all attributes
CHARACTERS = {
    "heart": {
        "name": "Beef Heart",
        "shape": "heart-shaped with characteristic curves and vessels",
        "color": "deep red/maroon",
        "personality": "Leader, confident, powerful",
        "signature_effect": "Blue electricity and lightning bolts",
        "voice_gender": "male",
        "voice_style": "Confident, friendly male voice. Leader energy.",
        "accessory": "tiny arms flexing",
        "setting": "Inside stylized human chest cavity, glowing red/pink muscle tissue walls, blue and red blood vessels flowing",
        "dialogue_example": "I'm Beef Heart. I give your body CoQ10 — take me and you'll have energy for the whole day. No more 2pm crash.",
        "action_description": "radiating massive energy, lightning bolts shooting from body, fists clenched power-up stance",
    },
    "liver": {
        "name": "Beef Liver",
        "shape": "large rounded lobed shape like a real liver",
        "color": "golden-brown/dark reddish-brown",
        "personality": "Smart, nerdy, knowledgeable",
        "signature_effect": "Golden B12 particles swirling",
        "voice_gender": "male",
        "voice_style": "Smart, confident, slightly nerdy male voice.",
        "accessory": "wearing glasses, one hand pushing up glasses",
        "setting": "Glowing golden/yellow B12 particles, neural pathways lighting up in distance",
        "dialogue_example": "I'm Beef Liver. I've got 50 times more B12 than chicken. Take me and that brain fog? Gone.",
        "action_description": "using giant glowing fan to blow away dark gray fog clouds from brain, B12 golden particles flying",
    },
    "kidney": {
        "name": "Beef Kidney",
        "shape": "bean-shaped like a real kidney",
        "color": "reddish-brown",
        "personality": "Determined, no-nonsense, heroic",
        "signature_effect": "Blue detox swirl, clean selenium particles",
        "voice_gender": "male",
        "voice_style": "Determined, no-nonsense male voice.",
        "accessory": "determined expression, ready for action",
        "setting": "Toxins (dark/murky) being flushed away, clean glowing selenium particles (light blue/silver)",
        "dialogue_example": "I'm Beef Kidney. I flush out the junk your body's been holding onto. Take me and you'll feel like you just hit the reset button.",
        "action_description": "power-washing walls with high-pressure hose, toxin monsters screaming and falling",
    },
    "uterus": {
        "name": "Beef Uterus",
        "shape": "triangular body with tubes extending from sides",
        "color": "pinkish-red/pink",
        "personality": "Confident boss, calm, in control",
        "signature_effect": "Hormone orbs floating in balance",
        "voice_gender": "female",
        "voice_style": "Confident, calm female voice. 'I've got this handled' energy.",
        "accessory": "long eyelashes, one hand on hip, standing firmly",
        "setting": "Soft pink/magenta organic tissue walls, warm glowing environment",
        "dialogue_example": "I'm Beef Uterus. High in iron. Take me and your period won't ruin your week anymore.",
        "action_description": "conducting hormone orbs like maestro, calmly raising hand to stop blood wave",
    },
    "fallopian": {
        "name": "Beef Fallopian Tubes",
        "shape": "central rounded shape with TWO LONG CURVED TUBE ARMS ending in finger-like tips",
        "color": "soft peach/coral pink",
        "personality": "Gentle, nurturing, supportive",
        "signature_effect": "Golden egg, warm glow, fertility magic",
        "voice_gender": "female",
        "voice_style": "Warm, gentle, nurturing female voice.",
        "accessory": "long curved tube arms like wavy noodles, soft smile",
        "setting": "Soft coral/peach organic tissue walls, warm glowing environment",
        "dialogue_example": "I'm Beef Fallopian Tubes. I keep your cycle on track and support fertility. Trying for a baby? I got you.",
        "action_description": "cradling glowing golden egg that transforms into cute Pixar baby",
    },
}

# Voice ID mapping for ElevenLabs
VOICE_IDS = {
    "heart": "pNInz6obpgDQGcFmaJgB",  # Adam - confident male
    "liver": "ErXwobaYiN019PkySvjV",   # Antoni - smart male
    "kidney": "VR6AewLTigWG4xSOukaG",  # Arnold - determined male
    "uterus": "21m00Tcm4TlvDq8ikWAM",  # Rachel - confident female
    "fallopian": "EXAVITQu4vr4xnSDxMaL", # Bella - warm female
}


def character_intro_prompt(character_type: str) -> str:
    """Generate intro image prompt for a character.

    Returns Pixar-style 3D character in neutral pose.
    """
    char = CHARACTERS.get(character_type.lower())
    if not char:
        raise ValueError(f"Unknown character: {character_type}. Available: {list(CHARACTERS.keys())}")

    return f"""Pixar-style 3D animated character. Cute anthropomorphic {char['name'].lower()} with a friendly face, big expressive eyes, confident smile, tiny arms and legs.

The character is shaped like a real {character_type} — {char['shape']}, {char['color']} color, but stylized and cute.

{char['accessory'].capitalize()}.

SETTING - INSIDE THE BODY:
{char['setting']}
Warm bioluminescent lighting, cinematic.

Expression: {char['personality']} energy.

Style: Pixar/Disney 3D animation quality, detailed organic environment, volumetric lighting, vibrant saturated colors.

Vertical 9:16 format, character centered, environment fills the frame.

NOT scary, NOT gory — stylized, beautiful, like a magical inner world.

CRITICAL: NO TEXT, NO CAPTIONS, NO WATERMARKS, NO LOGOS anywhere in the image."""


def character_action_prompt(character_type: str) -> str:
    """Generate action image prompt for a character.

    Returns character performing their signature action.
    """
    char = CHARACTERS.get(character_type.lower())
    if not char:
        raise ValueError(f"Unknown character: {character_type}")

    return f"""Pixar-style 3D animated character. Same {char['name']} character — {char['color']}, same face, same style.

ACTION: {char['name']} is {char['action_description']}.

SETTING - INSIDE THE BODY:
Same epic inside body environment filled with {char['signature_effect']}.

Expression: Intense, powerful, determined energy.

Style: Pixar/Disney 3D animation, dramatic cinematic lighting, action scene energy, vibrant saturated colors.

Vertical 9:16 format.

CRITICAL: NO TEXT, NO CAPTIONS, NO WATERMARKS, NO LOGOS anywhere in the image."""


def squad_shot_prompt() -> str:
    """Generate prompt for all 5 characters together."""
    return """Pixar-style 3D animated scene. All five cute anthropomorphic organ characters standing together as a team inside a stylized human body.

THE SQUAD (left to right):

1. BEEF KIDNEY (far left) — bean-shaped, reddish-brown, determined expression, blue energy swirl around body
2. BEEF LIVER (left) — golden-brown, large lobed shape, wearing GLASSES, smart smirk, golden B12 glow
3. BEEF HEART (center, front) — deep red/maroon, heart-shaped, FLEXING both arms, confident leader smile, blue electricity. He's the leader, slightly in front.
4. BEEF UTERUS (right) — pink triangular body with tubes on sides, EYELASHES, confident pose hand on hip, hormone orbs floating
5. BEEF FALLOPIAN TUBES (far right) — soft peach/coral, rounded body with LONG CURVED TUBE ARMS, gentle nurturing smile. DIFFERENT from Uterus - more elongated.

CRITICAL:
- EXACTLY 5 DIFFERENT characters — NO duplicates
- Uterus and Fallopian Tubes are CLEARLY DIFFERENT characters (shape, color, accessories)
- Each character has their signature effect visible

SETTING: Inside stylized human body — glowing organic walls, warm bioluminescent lighting, epic feel.

Style: Pixar/Disney 3D animation, epic Avengers-style team shot, vibrant colors.

Vertical 9:16 format.

CRITICAL: NO TEXT, NO CAPTIONS, NO WATERMARKS, NO LOGOS anywhere in the image."""


def capsule_jump_prompt() -> str:
    """Generate prompt for characters jumping into capsule."""
    return """Pixar-style 3D animated scene. All five tiny organ characters cheerfully jumping/diving into a large glowing capsule pill.

THE CAPSULE:
- Large translucent capsule floating in center
- Half cream/beige, half clear
- Glowing warmly from within

THE 5 CHARACTERS (all tiny, mid-jump):
1. Beef Heart — deep red/maroon, heart-shaped, flexing even while jumping, leading the dive
2. Beef Liver — golden-brown with GLASSES, diving in with smart expression
3. Beef Kidney — bean-shaped, reddish-brown, determined jump
4. Beef Uterus — pink with tubes, EYELASHES, graceful jump
5. Beef Fallopian Tubes — peach/coral, LONG TUBE ARMS, gentle jump

SETTING:
- Clean, bright ethereal background
- Soft pink/cream gradient
- Magical sparkles around the capsule

Expression: All happy, excited, "let's go!" energy.

Style: Pixar/Disney 3D animation, magical product reveal energy, sparkles, fun dynamic poses.

Vertical 9:16 format, capsule centered.

CRITICAL: NO TEXT, NO CAPTIONS, NO WATERMARKS, NO LOGOS anywhere in the image."""


def product_hero_prompt(product_image_ref: str = None) -> str:
    """Generate prompt for characters around product."""
    return """Pixar-style 3D animated product shot. Premium supplement product display.

CENTER: Elegant supplement product bag/pouch on marble surface.

AROUND THE BAG: Cream/beige capsules scattered artfully on marble surface.

ALL 5 CHARACTERS around the bag (full size, presenting it proudly):
- TOP LEFT: Beef Heart — deep red/maroon, heart-shaped, flexing, blue electricity
- BOTTOM LEFT: Beef Liver — golden-brown, GLASSES, smart smirk, B12 glow
- BOTTOM CENTER: Beef Kidney — bean-shaped, reddish-brown, blue detox energy
- TOP RIGHT: Beef Uterus — pink triangular body with tubes, EYELASHES, hormone orbs
- BOTTOM RIGHT: Beef Fallopian Tubes — peach/coral, LONG TUBE ARMS, holding tiny golden egg

CRITICAL:
- ALL 5 characters visible — NO duplicates
- Premium product photography feel

Style: Pixar/Disney 3D animation, soft lighting, sparkles, warm tones, editorial quality.

Vertical 9:16 format.

CRITICAL: NO TEXT, NO CAPTIONS, NO WATERMARKS, NO LOGOS anywhere in the image."""


def get_character_info(character_type: str) -> dict:
    """Get full character information."""
    char = CHARACTERS.get(character_type.lower())
    if not char:
        raise ValueError(f"Unknown character: {character_type}")
    return char


def get_voice_id(character_type: str) -> str:
    """Get ElevenLabs voice ID for character."""
    return VOICE_IDS.get(character_type.lower(), VOICE_IDS["heart"])


def list_characters() -> list[str]:
    """List all available character types."""
    return list(CHARACTERS.keys())
