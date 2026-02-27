"""Prompt templates for Nano Banana Pro (Gemini) avatar generation."""

SKIN_DETAILS = """Skin that looks real not retouched, visible pore texture like unedited iPhone photo, no airbrushing no smoothing. Visible pores on nose forehead and cheeks, light freckles, subtle under-eye shadows (not dark circles), small moles on face neck and chest, natural skin tone, VISIBLE FOREHEAD WRINKLES AND HORIZONTAL LINES, crows feet around eyes, nasolabial folds, smile lines, slight healthy flush on cheeks only (NOT red nose), neck with natural skin texture."""

UGC_BACKGROUNDS = {
    "bedroom": "casual bedroom background, unmade bed visible, soft natural window light",
    "bathroom": "clean modern bathroom mirror selfie, bright overhead lighting, white tiles",
    "living_room": "casual living room background, couch and plants visible, natural daylight",
    "kitchen": "modern kitchen background, countertops visible, bright natural lighting",
    "neutral": "neutral indoor background, soft natural lighting from window",
}

BACKGROUNDS = {
    "warm_studio": "Warm beige textured walls, dusty monstera plant with browning edges blurred in background",
    "dark_moody": "Dark studio background with deep shadows, warm accent lighting, bookshelves blurred in background",
    "bright_airy": "Soft white walls, natural window light, minimal decor, clean bright atmosphere",
}

CLOTHING_DEFAULTS = {
    "female_casual": "Cream silk blouse open showing collarbone",
    "female_professional": "White lab coat over cream top, stethoscope around neck",
    "male_casual": "Black crew neck sweater",
    "male_professional": "Dark half-zip sweater",
}


def solo_podcast_prompt(
    gender: str = "female",
    age: str = "mid 30s",
    hair: str = "warm honey blonde hair in loose waves past shoulders",
    clothing: str = None,
    background: str = "warm_studio",
    expression: str = "genuine mid-laugh expression showing natural teeth",
) -> str:
    """Generate a solo podcast avatar prompt."""
    if clothing is None:
        clothing = CLOTHING_DEFAULTS.get(f"{gender}_casual", "Black crew neck sweater")

    bg = BACKGROUNDS.get(background, BACKGROUNDS["warm_studio"])

    return f"""ASPECT RATIO: Vertical 9:16 portrait, taller than wide, smartphone format.

Editorial 35mm photo, conventionally attractive {gender} {age}, {hair}, striking features, high cheekbones, podcast interview. {clothing}, subtle natural creases from movement.

SKIN DETAILS: {SKIN_DETAILS}

{expression}, natural and relaxed, healthy glowing appearance. BODY FACING MOSTLY FORWARD with head turned slightly to the right looking at interviewer, three-quarter face view, NOT looking at camera, body NOT diagonal.

Face in upper third of frame, minimal headroom, waist-up framing. Single black Shure SM7B microphone on boom arm from bottom right near chin, not blocking body. {bg}. Soft key light from left creating shadows on right side of face, warm golden tones only, no blue tones. Film grain, shallow depth of field, 35mm f1.4 lens, documentary editorial style, warm cinematic color grading."""


def two_person_guest_prompt(
    gender: str = "female",
    age: str = "mid 30s",
    hair: str = "warm honey blonde hair in loose waves past shoulders",
    clothing: str = None,
    background: str = "warm_studio",
) -> str:
    """Generate prompt for Person A (guest, looking RIGHT)."""
    if clothing is None:
        clothing = CLOTHING_DEFAULTS.get(f"{gender}_casual", "Black crew neck sweater")

    bg = BACKGROUNDS.get(background, BACKGROUNDS["warm_studio"])

    return f"""ASPECT RATIO: Vertical 9:16 portrait, taller than wide, smartphone format.

Editorial 35mm photo, conventionally attractive {gender} {age}, {hair}, striking features, high cheekbones, podcast guest. {clothing}, subtle natural creases from movement.

SKIN DETAILS: {SKIN_DETAILS}

Genuine mid-laugh expression showing natural teeth, natural and relaxed, healthy glowing appearance. BODY FACING MOSTLY FORWARD with head turned slightly to the right looking at host, three-quarter face view, NOT looking at camera, body NOT diagonal.

Face in upper third of frame, minimal headroom, waist-up framing. Single black Shure SM7B microphone on boom arm from bottom right near chin, not blocking body. {bg}. Soft key light from left creating shadows on right side of face, warm golden tones only, no blue tones. Film grain, shallow depth of field, 35mm f1.4 lens, documentary editorial style, warm cinematic color grading."""


def two_person_host_prompt(
    gender: str = "female",
    age: str = "early 30s",
    hair: str = "dark brown hair in a neat bun",
    clothing: str = None,
    background: str = "warm_studio",
) -> str:
    """Generate prompt for Person B (host, looking LEFT)."""
    if clothing is None:
        clothing = CLOTHING_DEFAULTS.get(f"{gender}_casual", "Black crew neck sweater")

    bg = BACKGROUNDS.get(background, BACKGROUNDS["warm_studio"])

    return f"""ASPECT RATIO: Vertical 9:16 portrait, taller than wide, smartphone format.

Editorial 35mm photo, conventionally attractive {gender} {age}, {hair}, striking features, high cheekbones, podcast host. {clothing}, subtle natural creases from movement.

SKIN DETAILS: {SKIN_DETAILS}

Engaged listening expression, slight smile, natural and relaxed, healthy glowing appearance. BODY FACING MOSTLY FORWARD with head turned slightly to the left looking at guest, three-quarter face view, NOT looking at camera, body NOT diagonal.

Face in upper third of frame, minimal headroom, waist-up framing. Single black Shure SM7B microphone on boom arm from bottom LEFT near chin, not blocking body. {bg}. Soft key light from right creating shadows on left side of face, warm golden tones only, no blue tones. Film grain, shallow depth of field, 35mm f1.4 lens, documentary editorial style, warm cinematic color grading."""


def ugc_selfie_prompt(
    gender: str = "female",
    age: str = "mid 20s",
    hair: str = "natural hair",
    clothing: str = None,
    background: str = "neutral",
    expression: str = "talking mid-sentence",
    ethnicity: str = None,
) -> str:
    """Generate a UGC selfie-style avatar prompt - TikTok/Instagram style."""
    if clothing is None:
        clothing = "casual everyday clothes, tank top or t-shirt"

    bg = UGC_BACKGROUNDS.get(background, UGC_BACKGROUNDS["neutral"])

    ethnicity_text = f"{ethnicity} " if ethnicity else ""

    return f"""ASPECT RATIO: Vertical 9:16 portrait, taller than wide, smartphone format.

iPhone front camera selfie photo, {ethnicity_text}{gender} {age}, {hair}, natural everyday look, UGC TikTok style content creator. {clothing}.

SKIN DETAILS: {SKIN_DETAILS}

{expression}, expressive face, LOOKING DIRECTLY AT CAMERA with direct eye contact, authentic organic energy, like recording a TikTok or Instagram story. Slight head tilt, natural casual pose.

Face takes up most of frame, close-up selfie framing, arm holding phone slightly visible at bottom edge. NO MICROPHONE. {bg}. Front-facing phone camera perspective, slightly elevated angle (holding phone up), soft natural indoor lighting, no professional studio setup. iPhone photo quality, slight lens distortion from wide selfie camera, authentic casual vibe, NOT polished or professional looking."""
