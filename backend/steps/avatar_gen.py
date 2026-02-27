"""Step 2: Generate avatar images using Gemini API or Nano Banana Pro via kie.ai."""

import base64
import time
import json
import random
import requests
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import Config


def validate_avatar_with_heygen(image_path: Path) -> bool:
    """Test if avatar passes HeyGen's NSFW filter.

    Returns True if avatar is accepted, False if rejected.
    """
    if not Config.HEYGEN_API_KEY:
        print("HEYGEN_API_KEY not configured, skipping validation")
        return True

    try:
        with open(image_path, "rb") as f:
            image_data = f.read()

        suffix = image_path.suffix.lower()
        mime_type = "image/png" if suffix == ".png" else "image/jpeg"

        response = requests.post(
            "https://upload.heygen.com/v1/talking_photo",
            headers={
                "X-Api-Key": Config.HEYGEN_API_KEY,
                "Content-Type": mime_type,
            },
            data=image_data,
            timeout=30
        )

        result = response.json()
        if result.get("code") == 100 and result.get("data", {}).get("talking_photo_id"):
            print(f"HeyGen validation PASSED: {image_path.name}")
            return True
        else:
            print(f"HeyGen validation FAILED: {result.get('message', 'Unknown error')}")
            return False
    except Exception as e:
        print(f"HeyGen validation error: {e}")
        return False
from prompts.podcast_image import (
    solo_podcast_prompt,
    two_person_guest_prompt,
    two_person_host_prompt,
    ugc_selfie_prompt,
)


def get_client():
    """Get Gemini API client."""
    from google import genai
    return genai.Client(api_key=Config.GOOGLE_API_KEY)


def generate_avatar(
    prompt: str,
    output_path: Path = None,
    num_variants: int = 2,
) -> list[Path]:
    """Generate avatar image(s) from prompt."""
    from google import genai
    from google.genai import types

    client = get_client()
    Config.ensure_dirs()

    if output_path is None:
        output_path = Config.AVATAR_OUTPUT_DIR / "avatar"

    saved = []
    for i in range(num_variants):
        try:
            response = client.models.generate_content(
                model=Config.NANO_BANANA_MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_modalities=["image", "text"],
                ),
            )

            for part in response.candidates[0].content.parts:
                if part.inline_data is not None:
                    img_path = Path(f"{output_path}_{i+1}.png")
                    img_data = base64.b64decode(part.inline_data.data)
                    with open(img_path, "wb") as f:
                        f.write(img_data)
                    saved.append(img_path)
                    break
        except Exception as e:
            print(f"Error generating variant {i+1}: {e}")

    return saved


def generate_solo_avatar(
    gender: str = "female",
    age: str = "mid 30s",
    hair: str = "warm honey blonde hair in loose waves past shoulders",
    clothing: str = None,
    background: str = "warm_studio",
    num_variants: int = 2,
) -> list[Path]:
    """Generate solo podcast avatar."""
    prompt = solo_podcast_prompt(gender, age, hair, clothing, background)
    return generate_avatar(
        prompt,
        Config.AVATAR_OUTPUT_DIR / f"solo_{gender}_{age.replace(' ', '_')}",
        num_variants,
    )


def generate_two_person_avatars(
    guest_gender: str = "female",
    guest_age: str = "mid 30s",
    guest_hair: str = "warm honey blonde hair in loose waves past shoulders",
    host_gender: str = "female",
    host_age: str = "early 30s",
    host_hair: str = "dark brown hair in a neat bun",
    background: str = "warm_studio",
    num_variants: int = 2,
) -> dict:
    """Generate both guest and host avatars."""
    guest_prompt = two_person_guest_prompt(guest_gender, guest_age, guest_hair, background=background)
    guest_images = generate_avatar(
        guest_prompt,
        Config.AVATAR_OUTPUT_DIR / f"guest_{guest_gender}",
        num_variants,
    )

    host_prompt = two_person_host_prompt(host_gender, host_age, host_hair, background=background)
    host_images = generate_avatar(
        host_prompt,
        Config.AVATAR_OUTPUT_DIR / f"host_{host_gender}",
        num_variants,
    )

    return {"guest": guest_images, "host": host_images}


def list_saved_avatars() -> list[Path]:
    """List all saved avatars in the avatars directory."""
    Config.ensure_dirs()
    avatars = list(Config.AVATARS_DIR.glob("*.png")) + list(Config.AVATARS_DIR.glob("*.jpg"))
    return sorted(avatars)


def use_saved_avatar(name: str) -> Path:
    """Find a saved avatar by name.

    Checks both AVATARS_DIR (saved) and AVATAR_OUTPUT_DIR (generated).
    """
    # Check saved avatars directory first
    for ext in [".png", ".jpg", ".jpeg", ".webp"]:
        path = Config.AVATARS_DIR / f"{name}{ext}"
        if path.exists():
            return path

    # Check output avatars directory (generated avatars)
    for ext in [".png", ".jpg", ".jpeg", ".webp"]:
        path = Config.AVATAR_OUTPUT_DIR / f"{name}{ext}"
        if path.exists():
            return path

    # Check preapproved avatars
    for ext in [".png", ".jpg", ".jpeg", ".webp"]:
        path = Config.AVATAR_OUTPUT_DIR / "preapproved" / f"{name}{ext}"
        if path.exists():
            return path

    # Fuzzy match in saved avatars
    for f in list_saved_avatars():
        if name.lower() in f.stem.lower():
            return f

    raise FileNotFoundError(f"No saved avatar matching '{name}'")


# ─── Nano Banana Pro via kie.ai ────────────────────────────────────────────────

def build_nano_banana_prompt(creator_spec: dict, role: str = "solo") -> str:
    """Build image generation prompt from creator spec.

    creator_spec: {gender, age, hair, clothing, ethnicity, expression, video_style, raw_description}
    role: "solo", "guest" (Person A - looking right), or "host" (Person B - looking left)

    video_style can be:
    - "podcast" (default): Studio with mic, looking at host/interviewer
    - "office": Cozy office setting, direct to camera, warm lamp lighting
    - "direct": Direct to camera, neutral background
    """
    gender = creator_spec.get("gender", "female")
    age = creator_spec.get("age", "mid 30s")
    hair = creator_spec.get("hair", "")
    clothing = creator_spec.get("clothing", "")
    ethnicity = creator_spec.get("ethnicity", "")
    custom_expression = creator_spec.get("expression", "")
    video_style = creator_spec.get("video_style", "podcast")
    raw_desc = creator_spec.get("raw_description", "").lower()

    # Extract ethnicity from raw_description if not set
    if not ethnicity and raw_desc:
        ethnicity_keywords = {
            "black": "black",
            "african": "african",
            "african american": "african american",
            "white": "white",
            "caucasian": "caucasian",
            "asian": "asian",
            "korean": "korean",
            "chinese": "chinese",
            "japanese": "japanese",
            "indian": "indian",
            "south asian": "south asian",
            "latina": "latina",
            "latino": "latino",
            "hispanic": "hispanic",
            "middle eastern": "middle eastern",
            "arab": "arab",
        }
        for keyword, eth_value in ethnicity_keywords.items():
            if keyword in raw_desc:
                ethnicity = eth_value
                break

    # Extract clothing from raw_description if not set
    # Include color modifiers for better accuracy
    if not clothing and raw_desc:
        import re
        # Look for color + clothing patterns
        clothing_patterns = [
            r'(black|white|red|blue|navy|burgundy|cream|green|pink|purple|grey|gray)\s+(dress|blazer|suit|blouse|shirt|top|jacket|sweater|coat|tracksuit|hoodie)',
            r'(scrubs|lab coat|white coat|suit|blazer|hoodie|t-shirt|dress|uniform|jacket|blouse|sweater|tracksuit|athletic wear|joggers)'
        ]
        for pattern in clothing_patterns:
            match = re.search(pattern, raw_desc)
            if match:
                clothing = match.group(0)
                break

    # Enhance clothing description to be more explicit
    if clothing:
        # Make simple clothing terms more descriptive
        clothing_enhancements = {
            "scrubs": "wearing medical scrubs (hospital uniform)",
            "suit": "wearing a professional business suit",
            "lab coat": "wearing a white lab coat over clothes",
            "uniform": "wearing a professional uniform",
            "casual": "wearing casual comfortable clothes",
            "formal": "wearing formal professional attire",
            "white coat": "wearing a white doctor's coat",
        }
        clothing_lower = clothing.lower().strip()
        if clothing_lower in clothing_enhancements:
            clothing = clothing_enhancements[clothing_lower]
        elif len(clothing.split()) == 1:
            # Single word - make it more explicit
            clothing = f"wearing {clothing}"
    else:
        # Default clothing based on video style
        # IMPORTANT: Animated avatars need conservative clothing or HeyGen rejects them as NSFW
        if video_style == "animated":
            clothing = "modest professional sweater with high neckline" if gender == "female" else "casual crew neck sweater"
        elif video_style == "office":
            clothing = "wearing a striped button-up dress shirt" if gender == "male" else "wearing a professional blouse"
        elif video_style == "debate" or video_style.startswith("debate_"):
            clothing = ""  # Will be set per-role in debate section below
        elif gender == "female":
            clothing = "cream silk blouse open showing collarbone"
        else:
            clothing = "black crew neck sweater"

    # Extract hair from raw_description if not set
    if not hair and raw_desc:
        import re
        # Look for hair descriptions - length, style, color
        hair_patterns = [
            r'(long|short|medium|shoulder[- ]length|waist[- ]length)\s+(straight|curly|wavy|braided|natural|afro)?\s*hair',
            r'(long|short|medium|shoulder[- ]length|waist[- ]length)\s+hair',
            r'(straight|curly|wavy|braided|natural|afro|locs|dreadlocks|twists|box braids)\s+hair',
            r'(blonde|brunette|black|brown|red|auburn|grey|gray|silver|white)\s+hair',
            r'(ponytail|bun|updo|pixie cut|bob|mohawk)',
        ]
        for pattern in hair_patterns:
            match = re.search(pattern, raw_desc)
            if match:
                hair = match.group(0)
                break

    # Build hair description - default if still not set
    if not hair:
        if video_style == "debate" or video_style.startswith("debate_"):
            hair = ""  # Will be set per-role in debate section below
        else:
            hair = "natural hair"

    # Ethnicity prefix
    ethnicity_desc = f"{ethnicity} " if ethnicity else ""

    # Build expression
    if custom_expression:
        expression = f"{custom_expression.capitalize()} expression, natural and authentic"
    else:
        expression = "Thoughtful expression, slight smile, natural and relaxed"

    # Check for distinctive features in raw_description (raw_desc already defined above)
    has_glasses = "glasses" in raw_desc or "spectacles" in raw_desc
    glasses_desc = ", wearing modern rectangular glasses" if has_glasses else ""

    # Check for skin-specific features (important for debate ads)
    has_dark_spots = "dark spots" in raw_desc or "dark spot" in raw_desc or "hyperpigmentation" in raw_desc or "melasma" in raw_desc
    no_dark_spots = "no dark spots" in raw_desc or "clear skin" in raw_desc or "even skin" in raw_desc or "glass skin" in raw_desc

    if has_dark_spots and "no dark spot" not in raw_desc:
        # Natural-looking hyperpigmentation like real melasma/dark spots
        skin_feature = """. NATURAL SKIN WITH HYPERPIGMENTATION:
This person has real, natural-looking dark spots and uneven skin tone:
- Subtle darker patches on cheeks and around mouth (like natural melasma)
- Small scattered dark spots on forehead and temples
- Slightly uneven skin tone - some areas a shade darker than others
- Looks like real skin with natural hyperpigmentation, NOT dramatic or exaggerated
- Similar to how real people look with untreated dark spots"""
    elif no_dark_spots:
        if "glass skin" in raw_desc:
            skin_feature = ". GLASS SKIN: Luminous, dewy, glowing skin with healthy radiant sheen. Smooth poreless appearance, perfectly even skin tone, natural highlight on cheekbones and nose bridge, hydrated glossy finish like Korean skincare glass skin trend. Flawless complexion, NO dark spots, NO blemishes, NO discoloration"
        else:
            skin_feature = ". SKIN: Perfectly clear, flawless even skin tone - absolutely NO dark spots, NO patches, NO discoloration anywhere - smooth uniform complexion"
    else:
        skin_feature = ""

    # ─── UGC STYLE: iPhone selfie, TikTok/Instagram style ───────────────────────
    # Direct to camera selfie, casual authentic feel, NOT podcast interview
    if role == "ugc":
        # UGC backgrounds
        ugc_backgrounds = {
            "bedroom": "casual bedroom background, soft natural window light",
            "bathroom": "clean modern bathroom, bright natural lighting",
            "living_room": "casual living room background, couch visible, natural daylight",
            "neutral": "neutral indoor background, soft natural lighting from window",
        }
        bg = ugc_backgrounds.get("neutral")

        # UGC uses casual clothes
        if not clothing or clothing == "black crew neck sweater":
            if gender == "female":
                clothing = "casual tank top, minimal makeup, authentic everyday look"
            else:
                clothing = "casual t-shirt, authentic everyday look"

        # Check for glass skin in description
        has_glass_skin = "glass skin" in raw_desc or "glowing skin" in raw_desc or "perfect skin" in raw_desc
        if has_glass_skin:
            skin_details = "GLASS SKIN: Luminous, dewy, glowing skin with a healthy radiant sheen. Smooth poreless appearance, even skin tone, natural highlight on cheekbones and nose bridge, hydrated glossy finish like Korean skincare glass skin trend. Flawless complexion."
        else:
            skin_details = "Skin that looks real not retouched, visible pore texture like unedited iPhone photo, no airbrushing no smoothing. Visible pores on nose forehead and cheeks, light freckles, subtle under-eye shadows (not dark circles), natural skin tone, expression lines, authentic imperfect skin."

        prompt = f"""iPhone front camera selfie photo, {ethnicity_desc}{gender} {age}, {hair}, natural everyday look, UGC TikTok style content creator. {clothing}.

SKIN DETAILS: {skin_details}

{expression}, expressive face, LOOKING DIRECTLY AT CAMERA with direct eye contact, authentic organic energy, like recording a TikTok or Instagram story. Slight head tilt, natural casual pose.

Face takes up most of frame, close-up selfie framing, arm holding phone slightly visible at bottom edge. NO MICROPHONE - this is NOT a podcast. {bg}. Front-facing phone camera perspective, slightly elevated angle (holding phone up), soft natural indoor lighting, no professional studio setup. iPhone photo quality, slight wide-angle lens distortion from selfie camera, authentic casual vibe, NOT polished or professional looking, raw authentic UGC creator energy."""
        return prompt

    # ─── ANIMATED STYLE: 3D Pixar/Disney animated character ───────────────────
    # NOTE: HeyGen rejects animated avatars that look childlike/young.
    # MUST emphasize ADULT proportions - medium eyes, defined features, mature face.
    # Also clothing must be modest - HeyGen rejects revealing clothing as "NSFW".
    if video_style == "animated":
        # Get build description if available
        build = creator_spec.get("build", "")

        # Make athletic build visually descriptive (but keep it modest for HeyGen)
        if build and "athletic" in build.lower():
            build_visual = "healthy athletic appearance, confident upright posture"
        elif build:
            build_visual = f"{build} body type"
        else:
            build_visual = "healthy fit appearance"

        prompt = f"""3D Pixar Disney animated character portrait, {ethnicity_desc}{gender} {age}, stylized cartoon features.

CHARACTER DESIGN:
- ADULT {gender.upper()} with MATURE facial proportions - NOT childlike
- Medium-sized expressive eyes (NOT overly large cute eyes)
- Defined cheekbones and jawline showing maturity
- Subtle expression lines around eyes and mouth{skin_feature}
- {hair}
- {build_visual}
- {expression}
- Wearing {clothing}

CRITICAL POSE REQUIREMENTS:
- Face and body DIRECTLY FACING CAMERA, completely front-facing
- Eyes looking STRAIGHT INTO CAMERA LENS, direct eye contact
- Head straight, not tilted or turned to side
- Shoulders square to camera, symmetrical
- Neutral mouth position, lips together, slight confident smile
- NO pointing, NO hand gestures, arms relaxed at sides or not visible

FRAMING: Waist-up portrait, showing head, shoulders, chest and arms down to waist. Face in upper third of frame. Nothing below waist visible. Medium shot framing like a news anchor or presenter.

STYLE: High quality 3D render, Pixar/Disney animation style but with MORE REALISTIC ADULT proportions, soft subsurface scattering on skin, clean edge lighting.

BACKGROUND: Solid purple or blue gradient background, clean and simple.

TECHNICAL: 4K render quality, soft ambient occlusion, rim lighting, professional portrait lighting. This is for lip-sync video, face must be perfectly front-facing.

IMPORTANT: This is an ADULT professional {gender}, NOT a teenager or child. Facial proportions must reflect {age} age with mature features."""
        return prompt

    # ─── OFFICE STYLE: Direct to camera, cozy office setting ─────────────────
    if video_style == "office":
        prompt = f"""Editorial 35mm photo, {ethnicity_desc}{gender} {age}, {hair}, natural features{glasses_desc}{skin_feature}, {clothing}.

SKIN DETAILS: Skin that looks real not retouched, visible pore texture like unedited iPhone photo, no airbrushing no smoothing. Visible pores on nose forehead and cheeks, subtle under-eye shadows, natural skin tone, expression lines, healthy appearance.

{expression}. Looking DIRECTLY into camera lens, mid-sentence speaking to viewer, engaged and present. Shoulders relaxed, body facing camera, slightly leaning forward like in a one-on-one consultation.

FRAMING: Face in upper third of frame, chest and shoulders visible, intimate medium close-up like sitting across a desk.

COZY OFFICE SETTING: Warm brass desk lamp with soft amber glow visible to the side, wooden bookshelf with hardcover books softly blurred in background, warm mahogany and leather tones. Evening consultation atmosphere, feels like a private conversation not a recording.

LIGHTING: Soft warm key light from lamp side creating gentle shadows, warm golden hour color temperature (3200K), fill light from ambient room glow, no harsh highlights. Rembrandt lighting pattern.

TECHNICAL: Film grain, shallow depth of field f1.4 bokeh on background, 35mm lens, intimate documentary style, warm cinematic color grading, slightly desaturated shadows."""
        return prompt

    # ─── DIRECT STYLE: Simple direct to camera ───────────────────────────────
    if video_style == "direct":
        prompt = f"""Editorial 35mm photo, {ethnicity_desc}{gender} {age}, {hair}, natural features{glasses_desc}{skin_feature}, {clothing}.

SKIN DETAILS: Skin that looks real not retouched, visible pore texture, natural skin tone, natural expression lines.

{expression}. Looking DIRECTLY at camera, speaking to viewer. Body facing forward, centered in frame.

Face in upper third of frame, waist-up framing. Clean neutral background with soft gradient. Soft diffused lighting, natural tones. Film grain, shallow depth of field, 35mm f1.4 lens, clean documentary style."""
        return prompt

    # ─── STAGE VSL STYLE: Keynote speaker on stage ───────────────────────
    # Ultra-realistic style like actual conference presentation footage
    if video_style == "stage" or video_style.startswith("stage_"):
        # Get camera angle from video_style (e.g., "stage_wide", "stage_medium", "stage_close")
        camera_angle = "medium"  # default
        if "_wide" in video_style:
            camera_angle = "wide"
        elif "_close" in video_style:
            camera_angle = "close"
        elif "_medium" in video_style:
            camera_angle = "medium"

        # For two-person stage presentations, use role to determine positioning
        # This makes it look like they're co-presenting on the same stage
        # IMPORTANT: Subtle angle only - NOT full profile, NOT staring directly at camera
        # Think TED talk - mostly facing forward with eyes just slightly off camera
        if role == "guest":
            # Speaker A - very subtle angle, mostly facing forward
            body_direction = "body facing mostly FORWARD toward audience, with just a SLIGHT turn to the left (10-15 degrees max)"
            eye_direction = "eyes looking SLIGHTLY to the left of camera (just 5-10 degrees off-center), face still mostly toward viewer"
        elif role == "host":
            # Speaker B - very subtle angle, mostly facing forward
            body_direction = "body facing mostly FORWARD toward audience, with just a SLIGHT turn to the right (10-15 degrees max)"
            eye_direction = "eyes looking SLIGHTLY to the right of camera (just 5-10 degrees off-center), face still mostly toward viewer"
        else:
            # Solo speaker - looking at audience
            body_direction = "body facing forward toward audience"
            eye_direction = "eyes looking slightly past camera at audience, face toward viewer"

        # Camera angle specific settings - MORE ZOOMED OUT framing
        if camera_angle == "wide":
            framing = "WIDE SHOT: Full body from mid-thigh up, speaker takes up 50% of frame height, significant stage floor and backdrop visible around them"
            pose = "confident stance, weight balanced, one hand may be gesturing"
        elif camera_angle == "close":
            framing = "CLOSE-UP: Head and upper chest, face takes up most of frame"
            pose = "mid-sentence, intense focused expression"
        else:  # medium - default, also zoomed out more
            framing = "MEDIUM SHOT: From hips up, full torso visible with arms, speaker takes up 60% of frame height, backdrop visible around them"
            pose = "natural speaking pose, both hands visible, may be gesturing"

        # Determine clothing if not specified
        if not clothing or clothing == "smart professional attire":
            if gender == "male":
                clothing = "dark navy suit jacket, white dress shirt, burgundy tie"
            else:
                clothing = "professional blazer or elegant top suitable for keynote speech"

        prompt = f"""Still frame captured from a real professional keynote presentation video, {ethnicity_desc}{gender} {age} giving a keynote speech on stage.

PERSON:
- {hair if hair else 'natural well-groomed hair'}
- {clothing}
- Small black LAVALIER MICROPHONE clipped to collar or lapel (tiny clip-on mic, NOT headset)
- {expression if expression else 'serious composed expression, NOT smiling, neutral professional demeanor'}
- {pose}
- {body_direction}
- {eye_direction}
- Real human with natural skin texture, visible pores, subtle imperfections
- Looks like a real person caught mid-sentence during their talk

STAGE/BACKGROUND:
- SOLID DEEP BLUE backdrop - MUST be consistent blue
- Simple dark blue curtain behind speaker
- NO logos, NO text, NO watermarks, NO branding on backdrop
- NO other colors, NO gradients, NO patterns - just solid deep blue
- Clean professional conference stage look
- This is a CO-PRESENTATION with another speaker, so backdrop MUST match
- NO PODIUM, NO DESK, NO LECTERN - speaker is standing freely on open stage
- NO furniture, NO props - just speaker on empty stage

LIGHTING:
- Professional stage lighting from above
- Soft key light on face
- Subtle warm rim light on edges
- Looks like actual broadcast video lighting
- Natural shadows, not overly dramatic
- Consistent lighting setup for multi-speaker presentation

FRAMING: {framing}. 9:16 vertical aspect ratio. Speaker should be CENTERED in frame with head in upper third. NO excessive empty space above head. Well-balanced composition.

STYLE: Looks like a screenshot from actual TED talk or keynote presentation footage. Broadcast video quality. Natural and unposed. Real photography, NOT illustration, NOT 3D render, NOT AI art style. Like a frame grabbed from YouTube video of a real speech.

EXPRESSION: Serious and composed. NOT smiling. Professional neutral expression suitable for discussing important topics. May show subtle intensity or concern depending on content.

CRITICAL: This must look like a REAL PERSON giving a REAL SPEECH at a TED-style talk. They are CO-PRESENTING with another speaker on the SAME STAGE, so the backdrop and lighting must be IDENTICAL and consistent. Natural, authentic, documentary style. NO logos or text overlays anywhere in the image. DO NOT make them smile. They are looking at the AUDIENCE, not at the camera. NO podium, NO desk - standing freely on stage.

ABSOLUTELY NO: blurry foreground elements, other people in frame, audience members visible, depth of field blur showing other figures, silhouettes. ONLY the single speaker should be visible. Clean clear shot of just this one person against the blue backdrop.

GAZE ANGLE: Face should be mostly toward viewer (80-90% forward facing). Only a SUBTLE angle off camera - NOT a full profile, NOT looking sharply to the side. Think TED talk speaker - engaging the audience while mostly facing forward."""
        return prompt

    # ─── DEBATE STYLE: Podcast debate with live audience ─────────────────────
    if video_style == "debate" or video_style.startswith("debate_"):
        # Role determines which side they're on AND different visual style

        # ─── CROWD REACTION: Audience member reacting ─────────────────────
        if role == "crowd" or role == "reaction":
            reaction_type = creator_spec.get("reaction", "thinking")  # thinking, nodding, surprised, skeptical
            reaction_expressions = {
                "thinking": "thoughtful expression, hand on chin, contemplating what was said",
                "nodding": "nodding in agreement, slight smile, engaged expression",
                "surprised": "eyebrows raised, surprised expression, mouth slightly open",
                "skeptical": "slightly furrowed brow, skeptical expression, not fully convinced",
                "amused": "slight smirk, finding something funny or ironic",
            }
            reaction_expr = reaction_expressions.get(reaction_type, reaction_expressions["thinking"])

            # Include user's description for specific features
            user_description = creator_spec.get("raw_description", "")
            crowd_user_features = f"\n- IMPORTANT: {user_description}" if user_description else ""

            prompt = f"""Audience member reacting during podcast debate, {ethnicity_desc}{gender} {age} seated in studio.

PERSON - MUST MATCH DESCRIPTION:
- AGE IS CRITICAL: This person is {age} - show appropriate age features (wrinkles, grey hair if older)
- {hair if hair else "natural styled hair appropriate for age"}
- {clothing if clothing else "casual sweater or top"}
- {reaction_expr}
- Real human with natural skin texture{skin_feature}{crowd_user_features}
- Seated, upper body visible
- NOT looking at camera - looking slightly to the side as if watching the debate

BACKGROUND - DEBATE STUDIO:
- Exposed red/brown BRICK WALL clearly visible behind
- Same podcast studio as main speakers
- Warm studio lighting with amber tones
- Industrial podcast aesthetic like "Surrounded" show
- NO OTHER PEOPLE VISIBLE - just this ONE person and brick wall
- Clean background - brick wall only

FRAMING (MUST BE CONSISTENT):
- Medium close-up: head, shoulders, upper chest visible
- Face in UPPER THIRD of frame
- Person CENTERED horizontally in frame
- Brick wall fills background behind them
- VERTICAL 9:16 portrait orientation
- Same framing as other crowd reaction shots

LIGHTING:
- Warm studio lighting matching debate speakers
- Soft key light on face
- Same lighting setup as main debate

STYLE: Reaction cutaway from podcast debate. Same setting as main speakers. Real photography.

CRITICAL:
- AGE MUST MATCH: {age} - if 60+ show visible aging, wrinkles, grey hair
- NOT looking at camera - eyes looking to the side watching debate
- ONLY THIS ONE PERSON - absolutely NO other people in frame
- NO crowd, NO audience members around them
- Just this person against brick wall background
- ABSOLUTELY NO MICROPHONE - no mic, no mic stand, no audio equipment visible anywhere
- This person is AUDIENCE not a speaker - they do NOT have a microphone
- Consistent positioning - face in upper third, centered
- NO TEXT, NO WATERMARKS"""
            return prompt

        if role == "guest":
            # Guest slightly angled RIGHT toward host, mostly facing camera
            body_direction = "MOSTLY FACING CAMERA with SLIGHT turn to the right (about 15-20 degrees). Both eyes clearly visible. Face nearly front-facing with subtle angle toward opponent. Eyes looking slightly RIGHT toward opponent - NOT looking directly at camera"
            mic_position = "BOTTOM-RIGHT corner of frame, on speaker's RIGHT side"
            mic_angle = "angled from the RIGHT toward speaker's mouth"
            expression_default = "engaged in conversation, speaking or listening intently"
            default_clothing = "dark top or blazer"
            default_hair = "natural styled hair" if gender == "female" else "short hair"
        elif role == "host":
            # Host slightly angled LEFT toward guest, mostly facing camera
            body_direction = "MOSTLY FACING CAMERA with SLIGHT turn to the left (about 15-20 degrees). Both eyes clearly visible. Face nearly front-facing with subtle angle toward opponent. Eyes looking slightly LEFT toward opponent - NOT looking directly at camera"
            mic_position = "BOTTOM-LEFT corner of frame, on speaker's LEFT side"
            mic_angle = "angled from the LEFT toward speaker's mouth"
            expression_default = "engaged in conversation, speaking or listening intently"
            default_clothing = "professional blazer over light top"
            default_hair = "straight shoulder-length hair" if gender == "female" else "natural styled hair"
        else:
            body_direction = "facing camera"
            mic_position = "BOTTOM-LEFT corner of frame"
            mic_angle = "angled toward speaker's mouth"
            expression_default = "engaged, animated expression"
            default_clothing = "smart professional attire"
            default_hair = "natural styled hair"

        # Include user's full description for specific features
        user_description = creator_spec.get("raw_description", "")
        user_features = f"\n- IMPORTANT USER REQUIREMENTS: {user_description}" if user_description else ""

        prompt = f"""Podcast debate screenshot, {ethnicity_desc}{gender} {age} seated at table speaking into desk microphone.

EXACT SCENE SETUP (MUST MATCH EXACTLY):
- Person SEATED at dark wooden table/desk
- Shure SM7B microphone on SHORT TABLETOP STAND (12 inches tall, round black base sitting ON the table)
- Mic positioned in {mic_position}
- Red/brown BRICK WALL fills entire background - NOTHING ELSE visible
- NO boom arms, NO floor stands, NO couches, NO chairs, NO lamps, NO plants, NO people

PERSON:
- {hair if hair else default_hair}
- {clothing if clothing else default_clothing}
- {expression if expression else expression_default}
- {body_direction}
- Hands gesturing naturally while speaking
- Speaking INTO the microphone (mouth directed toward mic)
- Real human with natural skin texture{skin_feature}{user_features}

MICROPHONE DETAILS:
- Black Shure SM7B style mic (cylindrical with rectangular windscreen)
- Mounted on SHORT tabletop stand with round base ON TABLE
- Stand is approximately 12 inches tall
- Mic {mic_angle}
- Mic in {mic_position}
- Speaker is FACING TOWARD the mic and speaking into it
- NO boom arm, NO swing arm, NO floor stand

BACKGROUND WITH AUDIENCE:
- Red/brown exposed brick wall as main background
- 2-3 audience members visible at DIFFERENT DEPTHS - some closer, some further back
- NOT all in a row - staggered naturally at various distances from camera
- Some audience members more in focus, others more blurred based on distance
- They are watching the debate, facing toward the speakers
- Audience wearing casual dark clothing (sweaters, t-shirts)
- Brick wall visible behind the audience members
- NO lamps, NO decorations
- Natural scattered arrangement like real podcast audience

LIGHTING:
- Warm studio lighting with soft key light
- Natural-looking interview lighting
- Subtle rim light for separation from brick background
- Even, flattering illumination on face
- Professional podcast studio look

FRAMING AND POSITIONING (CRITICAL FOR CONSISTENCY - ALL SPEAKERS MUST MATCH):
- VERTICAL 9:16 portrait orientation (tall and narrow like phone screen)
- Face positioned in UPPER THIRD of frame - forehead near top edge
- Face takes up approximately 25-30% of frame height
- Eyes at roughly 25% down from top of frame
- Shoulders visible, chest visible down to mid-torso
- Speaker CENTERED horizontally in frame (equal space on left and right)
- Distance from camera: medium close-up, same for all speakers
- Body fills approximately 60% of frame width
- Small amount of headroom above head (5-10% of frame)
- NO BLACK BARS, NO LETTERBOXING - content extends to all edges
- IDENTICAL framing for every debate speaker - same face size, same position

FACE REQUIREMENTS (CRITICAL):
- Clear, well-lit face with no distortions or artifacts
- Natural facial proportions - no stretched or compressed features
- Both eyes clearly visible (even in 3/4 profile)
- Natural skin texture, no glitches or rendering errors
- Face must look photorealistic, not AI-generated looking

STYLE: Looks like screenshot from professional podcast interview. Real footage aesthetic. High production value but authentic. Like "Surrounded" or similar brick-wall studio podcasts. NOT illustration, NOT AI art style.

CRITICAL REQUIREMENTS:
- {body_direction} - THIS IS ESSENTIAL for debate feel
- IDENTICAL positioning and framing as other debate speakers
- Face in upper third, properly proportioned, no distortions
- Content must reach all edges of the image
- Brick wall background visible behind speaker
- NO TEXT, NO CAPTIONS, NO WATERMARKS, NO LOGOS
- Face clearly visible in 3/4 profile
- Realistic photography style only
- NO duplicates, NO glitches, NO artifacts, NO face distortions"""
        return prompt

    # ─── PODCAST STYLE (default): Studio with mic ────────────────────────────
    # Role-specific settings for podcast
    if role == "guest":
        role_text = "podcast guest"
        head_direction = "head turned slightly to the right looking at host"
        mic_position = "from bottom right"
        light_direction = "Soft key light from left creating shadows on right side of face"
    elif role == "host":
        role_text = "podcast host"
        head_direction = "head turned slightly to the left looking at guest"
        mic_position = "from bottom LEFT"
        light_direction = "Soft key light from right creating shadows on left side of face"
    else:
        role_text = "podcast interview"
        head_direction = "head turned slightly to the right looking at interviewer"
        mic_position = "from bottom right"
        light_direction = "Soft key light from left creating shadows on right side of face"
        if custom_expression:
            expression = f"{custom_expression.capitalize()} expression, natural and relaxed, healthy glowing appearance"
        else:
            expression = "Thoughtful expression, slight smile, natural and relaxed, healthy glowing appearance"

    # Check for glass skin in description
    print(f"[DEBUG] raw_desc = '{raw_desc}'")
    print(f"[DEBUG] 'glass skin' in raw_desc = {'glass skin' in raw_desc}")
    has_glass_skin = "glass skin" in raw_desc or "glowing skin" in raw_desc or "perfect skin" in raw_desc or "flawless skin" in raw_desc
    print(f"[DEBUG] has_glass_skin = {has_glass_skin}")
    if has_glass_skin:
        skin_details = "GLASS SKIN: Luminous, dewy, glowing skin with a healthy radiant sheen. Smooth poreless appearance, perfectly even skin tone, natural highlight on cheekbones and nose bridge, hydrated glossy finish like Korean skincare glass skin trend. Flawless complexion, no visible pores, no wrinkles, no blemishes."
    else:
        skin_details = "Skin that looks real not retouched, visible pore texture like unedited iPhone photo, no airbrushing no smoothing. Visible pores on nose forehead and cheeks, light freckles, subtle under-eye shadows (not dark circles), small moles on face neck and chest, natural skin tone, VISIBLE FOREHEAD WRINKLES AND HORIZONTAL LINES, crows feet around eyes, nasolabial folds, smile lines, slight healthy flush on cheeks only (NOT red nose), neck with natural skin texture."

    prompt = f"""Editorial 35mm photo, conventionally attractive {ethnicity_desc}{gender} {age}, {hair}, striking features{glasses_desc}{skin_feature}, high cheekbones, {role_text}. {clothing}, subtle natural creases from movement.

SKIN DETAILS: {skin_details}

{expression}. BODY FACING MOSTLY FORWARD with {head_direction}, three-quarter face view, NOT looking at camera, body NOT diagonal.

Face in upper third of frame, minimal headroom, waist-up framing. ONLY ONE PERSON IN FRAME - no other people, no silhouettes, no blurred figures on edges. Single black Shure SM7B microphone on boom arm {mic_position} near chin, not blocking body. Warm beige textured walls, dusty monstera plant with browning edges blurred in background. {light_direction}, warm golden tones only, no blue tones. Film grain, shallow depth of field, 35mm f1.4 lens, documentary editorial style, warm cinematic color grading."""

    return prompt


def generate_avatar_kie(
    creator_spec: dict,
    output_path: Path = None,
    num_variants: int = 2,
    role: str = "solo",
    reference_images: list[str] = None,
) -> list[Path]:
    """Generate avatar via kie.ai Nano Banana Pro API.

    creator_spec: {gender, age, hair, clothing, ethnicity, expression}
    role: "solo", "guest" (looking right), or "host" (looking left)
    reference_images: Optional list of image URLs to use as style reference
    Uses existing kie.ai auth (KIE_API_KEY)

    Returns list of generated image paths.
    """
    Config.ensure_dirs()

    if not Config.KIE_API_KEY:
        print("KIE_API_KEY not configured, falling back to Gemini")
        return generate_avatar_from_spec_gemini(creator_spec, output_path, num_variants, role)

    if output_path is None:
        gender = creator_spec.get("gender", "person")
        age = creator_spec.get("age", "adult").replace(" ", "_")
        # Add timestamp to ensure unique filename on each regeneration
        timestamp = int(time.time())
        output_path = Config.AVATAR_OUTPUT_DIR / f"nano_{role}_{gender}_{age}_{timestamp}"

    prompt = build_nano_banana_prompt(creator_spec, role)

    # If reference images provided, add instruction to match style
    if reference_images:
        prompt = f"Match the EXACT same lighting, background style, and color tones as the reference image(s). {prompt}"

    print(f"Nano Banana Pro prompt:\n{prompt}\n---")
    if reference_images:
        print(f"Using reference images: {reference_images}")

    headers = {
        "Authorization": f"Bearer {Config.KIE_API_KEY}",
        "Content-Type": "application/json"
    }

    saved = []
    max_heygen_retries = 5  # Max retries per variant if HeyGen rejects

    for i in range(num_variants):
        heygen_attempts = 0
        variant_saved = False

        while heygen_attempts < max_heygen_retries and not variant_saved:
            try:
                print(f"Submitting Nano Banana Pro generation {i+1}/{num_variants} (HeyGen attempt {heygen_attempts + 1}/{max_heygen_retries})...")

                # Use random seed for variety, especially on retries
                seed = random.randint(1, 2**31 - 1)

                input_params = {
                    "prompt": prompt,
                    "aspect_ratio": "9:16",
                    "resolution": "1K",
                    "output_format": "png",
                    "seed": seed,  # For reproducibility
                }

                # Add reference images if provided
                if reference_images:
                    input_params["image_input"] = reference_images

                request_payload = {
                    "model": "nano-banana-pro",
                    "input": input_params
                }
                print(f"Using seed: {seed}")

                response = requests.post(
                    "https://api.kie.ai/api/v1/jobs/createTask",
                    headers=headers,
                    json=request_payload,
                    timeout=30
                )

                result = response.json()
                print(f"Kie.ai response: {result}")

                if result.get("code") != 200:
                    print(f"Kie.ai error: {result}")
                    heygen_attempts += 1
                    continue

                task_id = result.get("data", {}).get("taskId")
                record_id = result.get("data", {}).get("recordId")
                if not task_id:
                    print(f"No taskId in response: {result}")
                    heygen_attempts += 1
                    continue

                print(f"Task created: taskId={task_id}, recordId={record_id}")

                # Correct endpoint: recordInfo (camelCase, not kebab-case!)
                poll_url = f"https://api.kie.ai/api/v1/jobs/recordInfo?taskId={task_id}"
                print(f"Will poll at: {poll_url}")

                max_attempts = 60  # 5 minutes max (5 second intervals)

                for attempt in range(max_attempts):
                    print(f"Polling attempt {attempt + 1}/{max_attempts}...", flush=True)
                    time.sleep(5)

                    poll_response = requests.get(poll_url, headers=headers, timeout=30)
                    poll_result = poll_response.json()
                    print(f"Poll response: {poll_result}", flush=True)

                    if poll_result.get("code") == 200:
                        data = poll_result.get("data", {})
                        state = data.get("state", "")

                        if state == "success":
                            # Get the image URL from resultJson
                            result_json_str = data.get("resultJson", "")
                            if result_json_str:
                                result_json = json.loads(result_json_str)
                                result_urls = result_json.get("resultUrls", [])

                                if result_urls:
                                    image_url = result_urls[0]
                                    print(f"Downloading avatar from: {image_url}")

                                    # Download the image
                                    img_response = requests.get(image_url, timeout=60)
                                    img_path = Path(f"{output_path}_{i+1}.png")
                                    with open(img_path, "wb") as f:
                                        f.write(img_response.content)

                                    print(f"Avatar saved to: {img_path}")

                                    # Validate with HeyGen before accepting
                                    if validate_avatar_with_heygen(img_path):
                                        saved.append(img_path)
                                        variant_saved = True
                                        break
                                    else:
                                        print(f"Avatar failed HeyGen validation, will retry with different seed...")
                                        heygen_attempts += 1
                                        break  # Break poll loop, while loop will retry

                        elif state == "failed":
                            fail_msg = data.get("failMsg", "Unknown error")
                            print(f"Nano Banana Pro generation failed: {fail_msg}")
                            heygen_attempts += 1
                            break

                        print(f"Generating... state={state} (attempt {attempt + 1}/{max_attempts})")

            except Exception as e:
                print(f"Error generating variant {i+1}: {e}")
                heygen_attempts += 1

    # If kie.ai failed, fall back to Gemini
    if not saved:
        print("Kie.ai avatar generation failed, falling back to Gemini...")
        return generate_avatar_from_spec_gemini(creator_spec, output_path, num_variants)

    return saved


def generate_avatar_from_spec_gemini(
    creator_spec: dict,
    output_path: Path = None,
    num_variants: int = 2,
    role: str = "solo",
) -> list[Path]:
    """Generate avatar from creator spec using Gemini (fallback).

    creator_spec: {gender, age, hair, clothing, ethnicity, expression}
    role: "solo", "guest", or "host"
    """
    # Use the podcast prompt template
    prompt = build_nano_banana_prompt(creator_spec, role)

    gender = creator_spec.get("gender", "person")
    age = creator_spec.get("age", "adult").replace(" ", "_")

    if output_path is None:
        # Add timestamp to ensure unique filename on each regeneration
        timestamp = int(time.time())
        output_path = Config.AVATAR_OUTPUT_DIR / f"gemini_{role}_{gender}_{age}_{timestamp}"

    return generate_avatar(prompt, output_path, num_variants)


def generate_avatar_from_spec(
    creator_spec: dict,
    output_path: Path = None,
    num_variants: int = 2,
    prefer_kie: bool = True,
    role: str = "solo",
    reference_images: list[str] = None,
) -> list[Path]:
    """Generate avatar from parsed creator specification.

    This is the main entry point for generating avatars from script parser output.

    Args:
        creator_spec: Dict with gender, age, hair, clothing, etc.
        output_path: Base path for output files
        num_variants: Number of avatar variants to generate
        prefer_kie: If True, try kie.ai Nano Banana Pro first
        role: "solo", "guest" (looking right), or "host" (looking left)
        reference_images: Optional list of image URLs to use as style reference

    Returns:
        List of generated avatar paths
    """
    if prefer_kie and Config.KIE_API_KEY:
        return generate_avatar_kie(creator_spec, output_path, num_variants, role, reference_images)
    else:
        return generate_avatar_from_spec_gemini(creator_spec, output_path, num_variants, role)


def generate_podcast_avatars(
    creators: list[dict],
    num_variants: int = 1,
    format_type: str = "podcast",
) -> dict:
    """Generate avatars for a podcast with multiple creators.

    For 2-person podcasts:
    - Person 1 (first creator) = Guest (looking RIGHT)
    - Person 2 (second creator) = Host (looking LEFT)

    Args:
        creators: List of creator spec dicts from script parser
        num_variants: Number of variants per creator
        format_type: "podcast", "debate", "stage", "animated" - used for filename prefix

    Returns:
        Dict mapping creator index to list of avatar paths
        e.g., {"person_1": [path1, path2], "person_2": [path1, path2]}
    """
    Config.ensure_dirs()

    result = {}
    timestamp = int(time.time())

    # Override video_style based on format_type
    # This ensures the avatar prompt matches the format
    # IMPORTANT: Always set video_style to prevent stale values (e.g., 'animated' from previous mode)
    if format_type == "debate":
        video_style_override = "debate"
    elif format_type == "stage":
        video_style_override = "stage"
    elif format_type == "animated":
        video_style_override = "animated"
    else:
        # podcast/real mode - force podcast style (real talking head, not animated)
        video_style_override = "podcast"

    if len(creators) == 1:
        # Solo - single creator
        creator = creators[0].copy()
        if video_style_override:
            creator["video_style"] = video_style_override

        # Include format_type in filename for filtering
        gender = creator.get("gender", "person")
        age = creator.get("age", "adult").replace(" ", "_")
        output_path = Config.AVATAR_OUTPUT_DIR / f"{format_type}_solo_{gender}_{age}_{timestamp}"

        paths = generate_avatar_from_spec(creator, output_path=output_path, num_variants=num_variants, role="solo")
        result["person_1"] = paths

    elif len(creators) >= 2:
        # Multi-person format
        # Use creator's role if provided (ugc/podcast), otherwise default to guest/host
        for i, creator in enumerate(creators[:2]):
            creator_copy = creator.copy()
            if video_style_override:
                creator_copy["video_style"] = video_style_override

            gender = creator_copy.get("gender", "person")
            age = creator_copy.get("age", "adult").replace(" ", "_")

            # Use role from creator if available, otherwise default based on index
            role = creator_copy.get("role", "guest" if i == 0 else "host")

            output_path = Config.AVATAR_OUTPUT_DIR / f"{format_type}_{role}_{gender}_{age}_{timestamp}"

            print(f"Generating Person {i+1} ({role}): {creator}")
            paths = generate_avatar_from_spec(creator_copy, output_path=output_path, num_variants=num_variants, role=role)
            result[f"person_{i+1}"] = paths

        # If more than 2 creators, generate additional as solo
        for i, creator in enumerate(creators[2:], start=3):
            creator_copy = creator.copy()
            if video_style_override:
                creator_copy["video_style"] = video_style_override

            gender = creator_copy.get("gender", "person")
            age = creator_copy.get("age", "adult").replace(" ", "_")
            output_path = Config.AVATAR_OUTPUT_DIR / f"{format_type}_extra_{gender}_{age}_{timestamp}_{i}"

            print(f"Generating Person {i} (additional): {creator}")
            paths = generate_avatar_from_spec(creator_copy, output_path=output_path, num_variants=num_variants, role="solo")
            result[f"person_{i}"] = paths

    return result
