"""Comparison Animation prompts and character definitions.

For animated product faceoff videos (e.g., PQ bottle vs Vegetables).
"""

import re
from typing import Optional

# Default character templates
DEFAULT_CHARACTERS = {
    "pq_bottle": {
        "name": "Primal Queen Bottle",
        "description": "Anthropomorphic supplement bottle character with a confident smile, cute Pixar-style 3D animation, arms crossed, relaxed powerful posture. The bottle has the Primal Queen branding visible.",
        "personality": "Confident, calm, knowledgeable",
        "color": "dark amber/brown bottle with gold accents",
    },
    "vegetable": {
        "name": "Vegetable Character",
        "description": "Anthropomorphic vegetable character (lettuce head or generic veggie), Pixar-style 3D animation, fists up ready to fight, chest puffed, trying to look tough but slightly nervous.",
        "personality": "Defensive, trying hard, eventually overwhelmed",
        "color": "green leafy",
    },
}


def parse_comparison_script(content: str) -> dict:
    """Parse a comparison animation script into structured data.

    Supports multiple formats:
    1. Timestamped: [0-3s] SCENE_NAME
    2. Dialogue-based: Character: dialogue with [visual directions]

    Returns:
        {
            "title": str,
            "characters": [{"id": str, "name": str, "description": str}],
            "scenes": [
                {
                    "scene_number": int,
                    "name": str,
                    "timestamp": str,
                    "duration": int,
                    "visual_description": str,
                    "dialogue": str,
                    "speaker": str,
                    "text_overlays": [str],
                }
            ]
        }
    """
    result = {
        "title": "",
        "characters": [],
        "scenes": [],
        "voiceover": "",
        "format": "unknown",
    }

    # Extract title from first line
    lines = content.strip().split('\n')
    for line in lines[:5]:
        line = line.strip()
        if line and len(line) > 3 and len(line) < 100 and not line.startswith('http'):
            result["title"] = line
            break

    # Try to detect format and parse accordingly

    # Format 1: Timestamped scenes [0-3s], [3-12s], etc.
    timestamp_pattern = r'\[(\d+)-(\d+)s?\]\s*([A-Z0-9\s:]+)?'
    timestamp_matches = list(re.finditer(timestamp_pattern, content))

    if len(timestamp_matches) >= 2:
        result["format"] = "timestamped"
        return _parse_timestamped_format(content, result, timestamp_matches)

    # Format 2: Dialogue-based (Character: dialogue)
    dialogue_pattern = r'^([A-Za-z\s]+):\s*(.+?)(?=\n[A-Za-z\s]+:|$)'
    dialogue_matches = list(re.finditer(dialogue_pattern, content, re.MULTILINE | re.DOTALL))

    if len(dialogue_matches) >= 1:
        result["format"] = "dialogue"
        return _parse_dialogue_format(content, result)

    # Format 3: Visual directions only [action descriptions]
    visual_pattern = r'\[([^\]]+)\]'
    visual_matches = list(re.finditer(visual_pattern, content))

    if len(visual_matches) >= 2:
        result["format"] = "visual"
        return _parse_visual_format(content, result, visual_matches)

    return result


def _parse_timestamped_format(content: str, result: dict, matches: list) -> dict:
    """Parse timestamped format: [0-3s] SCENE_NAME"""

    # Find FULL VISUAL DIRECTIONS section if present
    visual_section = content
    if "FULL VISUAL DIRECTIONS:" in content:
        visual_section = content.split("FULL VISUAL DIRECTIONS:")[1]
    elif "VISUAL DIRECTIONS:" in content:
        visual_section = content.split("VISUAL DIRECTIONS:")[1]

    for i, match in enumerate(matches):
        start_time = int(match.group(1))
        end_time = int(match.group(2))
        scene_name = match.group(3).strip() if match.group(3) else f"Scene {i+1}"

        # Get content until next scene or end
        start_pos = match.end()
        end_pos = matches[i+1].start() if i+1 < len(matches) else len(visual_section)
        scene_content = visual_section[start_pos:end_pos].strip()

        # Extract text overlays
        text_overlays = re.findall(r'Text overlay:\s*([^\n]+)', scene_content, re.IGNORECASE)

        scene = {
            "scene_number": i + 1,
            "name": scene_name,
            "timestamp": f"{start_time}-{end_time}s",
            "start_time": start_time,
            "end_time": end_time,
            "duration": end_time - start_time,
            "visual_description": scene_content,
            "dialogue": "",
            "speaker": "",
            "text_overlays": text_overlays,
        }
        result["scenes"].append(scene)

    return result


def _parse_dialogue_format(content: str, result: dict) -> dict:
    """Parse dialogue format: Character: dialogue with [visual directions]"""

    # Find all dialogue lines: "Character: text"
    # Split by character name pattern
    lines = content.split('\n')
    current_scene = None
    scene_number = 0
    characters_found = set()

    for line in lines:
        line = line.strip()
        if not line:
            continue

        # Check for dialogue pattern: "Name: dialogue"
        dialogue_match = re.match(r'^([A-Za-z\s]{2,20}):\s*(.+)', line)

        if dialogue_match:
            speaker = dialogue_match.group(1).strip()
            dialogue = dialogue_match.group(2).strip()

            # Skip if it looks like a URL or metadata
            if speaker.lower() in ['http', 'https', 'editor', 'note', 'avatar']:
                continue

            characters_found.add(speaker)

            # Create new scene for each dialogue block
            scene_number += 1
            current_scene = {
                "scene_number": scene_number,
                "name": f"{speaker} speaks",
                "timestamp": f"{(scene_number-1)*4}-{scene_number*4}s",
                "start_time": (scene_number-1) * 4,
                "end_time": scene_number * 4,
                "duration": 4,
                "visual_description": "",
                "dialogue": dialogue,
                "speaker": speaker,
                "text_overlays": [],
            }
            result["scenes"].append(current_scene)

        # Check for visual direction: [something happens]
        elif line.startswith('[') and ']' in line:
            visual = line.strip('[]')
            if current_scene:
                current_scene["visual_description"] += visual + " "
            else:
                # Visual before any dialogue - create a scene for it
                scene_number += 1
                result["scenes"].append({
                    "scene_number": scene_number,
                    "name": f"Scene {scene_number}",
                    "timestamp": f"{(scene_number-1)*3}-{scene_number*3}s",
                    "start_time": (scene_number-1) * 3,
                    "end_time": scene_number * 3,
                    "duration": 3,
                    "visual_description": visual,
                    "dialogue": "",
                    "speaker": "",
                    "text_overlays": [],
                })

        # Continuation of previous dialogue
        elif current_scene and line and not line.startswith('http'):
            if current_scene["dialogue"]:
                current_scene["dialogue"] += " " + line
            else:
                current_scene["visual_description"] += line + " "

    # Add found characters
    for char in characters_found:
        result["characters"].append({
            "id": char.lower().replace(" ", "_"),
            "name": char,
            "description": f"Animated {char} character, Pixar-style 3D animation",
        })

    return result


def _parse_visual_format(content: str, result: dict, matches: list) -> dict:
    """Parse visual-only format: [visual descriptions]"""

    for i, match in enumerate(matches):
        visual = match.group(1).strip()

        # Skip very short visuals (likely not scene descriptions)
        if len(visual) < 10:
            continue

        scene = {
            "scene_number": i + 1,
            "name": f"Scene {i+1}",
            "timestamp": f"{i*4}-{(i+1)*4}s",
            "start_time": i * 4,
            "end_time": (i+1) * 4,
            "duration": 4,
            "visual_description": visual,
            "dialogue": "",
            "speaker": "",
            "text_overlays": [],
        }
        result["scenes"].append(scene)

    return result


def _detect_character_in_visual(visual_desc: str, characters: list) -> dict:
    """Detect which character is mentioned in the visual description."""
    visual_lower = visual_desc.lower()

    # Keywords that indicate specific character types
    superhero_keywords = ['superhero', 'hero ', 'hero.', 'hero,', 'lands', 'flies', 'cape', 'powers', 'super']
    woman_keywords = ['woman', 'latina', 'she ', 'her ', 'girl', 'female', 'lady', 'sitting at desk', 'scrolling']

    for char in characters:
        char_name = char.get("name", "").lower()
        desc = char.get("description", "").lower()

        # Check for exact character name
        if char_name and char_name in visual_lower:
            return char

        # Check for superhero character
        if "superhero" in desc or "hero" in desc:
            if any(kw in visual_lower for kw in superhero_keywords):
                return char

        # Check for woman character
        if "woman" in desc or "female" in desc or "latina" in desc:
            if any(kw in visual_lower for kw in woman_keywords):
                return char

    return None


def get_shot_type(scene: dict, characters: list, all_scenes: list = None) -> dict:
    """Determine cinematic shot type based on scene context.

    Returns dict with:
        - shot_type: "two-shot", "ots-woman", "ots-superhero", "close-up", "wide"
        - framing: Description of camera position and framing
        - character_positions: Where each character should be in frame
    """
    scene_number = scene.get("scene_number", 1)
    speaker = scene.get("speaker", "").lower()
    visual = scene.get("visual_description", "").lower()
    scene_name = scene.get("name", "").lower()

    # Detect which characters are in the scene
    superhero_keywords = ['superhero', 'hero ', 'lands', 'cape', 'powers', 'flies', 'entrance']
    woman_keywords = ['woman', 'latina', 'she ', 'her ', 'desk', 'scrolling', 'sitting']

    has_superhero = any(kw in visual or kw in scene_name for kw in superhero_keywords)
    has_woman = any(kw in visual or kw in scene_name for kw in woman_keywords)

    # Also check speaker
    if speaker in ['superhero', 'adam', 'hero']:
        has_superhero = True
    if speaker in ['woman', 'girl', 'she']:
        has_woman = True

    # Determine shot type based on scene context
    shot_info = {
        "shot_type": "medium",
        "framing": "",
        "character_positions": "",
        "eyeline": "",
    }

    # Scene 1: Usually establishing shot - woman alone
    if scene_number == 1 or (has_woman and not has_superhero):
        shot_info["shot_type"] = "medium-single"
        shot_info["framing"] = "Medium shot of woman at desk, slightly angled camera (not straight-on)"
        shot_info["character_positions"] = "Woman centered in frame, desk visible"
        shot_info["eyeline"] = "Looking at laptop screen or phone, NOT at camera"
        return shot_info

    # Entrance/action scenes - wide to show action
    if "entrance" in scene_name or "explosion" in visual or "lands" in visual or "crash" in visual:
        shot_info["shot_type"] = "wide-action"
        shot_info["framing"] = "Wide shot showing full room, woman on LEFT, action/superhero on RIGHT"
        shot_info["character_positions"] = "Woman on LEFT side of frame (near desk), Superhero on RIGHT (near wall/entrance)"
        shot_info["eyeline"] = "Woman looking RIGHT at superhero, Superhero looking LEFT at woman"
        return shot_info

    # Two characters in dialogue - alternate shot types
    if has_woman and has_superhero:
        # Determine who is speaking
        if speaker in ['superhero', 'adam', 'hero']:
            # Superhero speaking - over-the-shoulder from behind woman
            shot_info["shot_type"] = "ots-from-woman"
            shot_info["framing"] = "Over-the-shoulder shot: Camera behind WOMAN (showing back of her head/shoulder on LEFT), SUPERHERO facing camera on RIGHT"
            shot_info["character_positions"] = "Woman's back/shoulder visible on LEFT edge (30% of frame), Superhero on RIGHT facing LEFT toward woman (70% of frame)"
            shot_info["eyeline"] = "Superhero looking LEFT at woman (NOT at camera), making eye contact with her"
        else:
            # Woman speaking - over-the-shoulder from behind superhero
            shot_info["shot_type"] = "ots-from-superhero"
            shot_info["framing"] = "Over-the-shoulder shot: Camera behind SUPERHERO (showing back of his head/shoulder on RIGHT), WOMAN facing camera on LEFT"
            shot_info["character_positions"] = "Superhero's back/shoulder visible on RIGHT edge (30% of frame), Woman on LEFT facing RIGHT toward superhero (70% of frame)"
            shot_info["eyeline"] = "Woman looking RIGHT at superhero (NOT at camera), making eye contact with him"

        return shot_info

    # Default: medium shot
    shot_info["framing"] = "Medium shot, slight angle"
    shot_info["eyeline"] = "Character looking at scene elements, NOT at camera"
    return shot_info


def character_reference_prompt(character: dict) -> str:
    """Generate a standalone character reference image prompt.

    This creates a clear, well-lit reference image of the character
    that can be used for consistency across all scenes.

    Args:
        character: Character dict with name, description, etc.

    Returns:
        Prompt string for character reference image generation
    """
    name = character.get("name", "Character")
    description = character.get("description", "")

    # Extract key visual traits from description
    prompt = f"""Pixar-style 3D animated CHARACTER PORTRAIT - REFERENCE SHEET.

CHARACTER: {name}

APPEARANCE:
{description}

POSE: Standing in neutral pose, facing camera directly.
CONSISTENT MEDIUM SHOT: Show character from WAIST UP to HEAD.
Character takes up 60-70% of frame height, centered horizontally.
Clear view of face, upper body, and clothing details.

STYLE:
- Pixar/Disney 3D animation quality
- Clean, well-lit studio lighting
- Simple gradient background (not distracting)
- Vibrant colors, expressive features
- High detail on face and costume

CRITICAL REQUIREMENTS:
- This is a CHARACTER REFERENCE IMAGE for consistency
- Show the character clearly with all distinguishing features visible
- NO other characters
- NO action or movement
- NO text, captions, or watermarks
- VERTICAL 9:16 portrait orientation
- Character should fill most of the frame
"""
    return prompt


def comparison_scene_prompt(scene: dict, characters: list, all_scenes: list = None) -> str:
    """Generate image prompt for a comparison scene.

    Args:
        scene: Scene dict with visual_description, text_overlays, etc.
        characters: List of character dicts
        all_scenes: All scenes for continuity tracking

    Returns:
        Prompt string for image generation
    """
    # Get scene state for continuity
    scene_number = scene.get('scene_number', 1)
    scene_state = ""
    if all_scenes:
        scene_state = get_scene_state(scene_number, all_scenes)
    # Determine if this is a single-character scene or a comparison/faceoff scene
    speaker = scene.get('speaker', '').strip()
    visual_desc = scene.get('visual_description', '')
    dialogue = scene.get('dialogue', '')
    scene_name = scene.get('name', '')

    # Check if this is a comparison/faceoff scene (has left/right characters)
    left_char = next((c for c in characters if c.get("side") == "left"), None)
    right_char = next((c for c in characters if c.get("side") == "right"), None)
    is_comparison = left_char is not None and right_char is not None

    # Also check if visual description suggests a comparison
    comparison_keywords = ['vs', 'versus', 'face-off', 'faceoff', 'split', 'left side', 'right side', 'both characters']
    has_comparison_visual = any(kw in visual_desc.lower() for kw in comparison_keywords)

    if is_comparison and has_comparison_visual:
        # Use split-screen comparison layout
        prompt = f"""Pixar-style 3D animated scene, split-screen comparison layout.

SCENE: {scene_name}

LEFT SIDE: {left_char['description'] if left_char else 'Product character'}
{scene.get('character_actions', {}).get('left', '')}

RIGHT SIDE: {right_char['description'] if right_char else 'Competitor character'}
{scene.get('character_actions', {}).get('right', '')}

VISUAL DESCRIPTION:
{visual_desc}

STYLE: Pixar/Disney 3D animation quality, vibrant colors, expressive characters, clean composition.
Split-screen or face-off layout with both characters visible.
Background: Kitchen counter or clean gradient.

FRAMING: VERTICAL 9:16 portrait orientation.
CRITICAL: NO TEXT, NO CAPTIONS, NO WATERMARKS, NO LOGOS.
Camera: COMPLETELY STATIC, no movement.
"""
    else:
        # Get cinematic shot type for this scene
        shot_info = get_shot_type(scene, characters, all_scenes)

        # Check if this is a multi-character scene (both appear)
        visual_lower = visual_desc.lower()
        has_superhero = any(kw in visual_lower for kw in ['superhero', 'hero ', 'lands', 'through the hole', 'cape'])
        has_woman = any(kw in visual_lower for kw in ['woman', 'latina', 'she ', 'her ', 'desk'])

        if has_superhero and has_woman:
            # Multi-character scene - include both with proper shot framing
            all_char_descs = []
            for char in characters:
                name = char.get("name", "Character")
                desc = char.get("description", "")
                if desc:
                    all_char_descs.append(f"{name}: {desc}")

            prompt = f"""Pixar-style 3D animated MOVIE scene with TWO CHARACTERS INTERACTING.

SCENE: {scene.get('name', 'Scene')}

########## CINEMATIC SHOT TYPE - CRITICAL ##########
{shot_info['framing']}

CHARACTER POSITIONS:
{shot_info['character_positions']}

EYELINE/GAZE (VERY IMPORTANT):
{shot_info['eyeline']}

CRITICAL: Characters must be looking AT EACH OTHER, NOT at the camera!
This is a MOVIE scene - characters interact with each other, not the viewer.
####################################################

VISUAL DIRECTION:
{visual_desc}

CHARACTERS IN SCENE:
{chr(10).join(all_char_descs)}

CRITICAL: Each character must match their description EXACTLY. Same face, body, clothing as described.

BACKGROUND: Home office setting with desk and monitors.
{f'CONTINUITY: {scene_state}' if scene_state else ''}

STYLE: Pixar/Disney 3D animation quality, CINEMATIC composition like a movie frame.

MANDATORY FRAMING:
- VERTICAL 9:16 portrait orientation
- {shot_info['framing']}
- Characters positioned as described above

CRITICAL: NO TEXT, NO CAPTIONS, NO WATERMARKS, NO LOGOS, NO SPLIT SCREEN.
Camera: COMPLETELY STATIC, no movement. Characters look at EACH OTHER.
"""
            return prompt

        # Single character scene
        character_desc = ""
        character_name = ""
        matching_char = None

        # First try to find character by speaker name
        if speaker:
            matching_char = next(
                (c for c in characters if c.get("name", "").lower() == speaker.lower()),
                None
            )

        # If no speaker, detect character from visual description
        if not matching_char:
            matching_char = _detect_character_in_visual(visual_desc, characters)

        # If still no match, check scene name for hints
        if not matching_char:
            matching_char = _detect_character_in_visual(scene_name, characters)

        if matching_char:
            character_desc = matching_char.get("description", "")
            character_name = matching_char.get("name", "Character")

        # If no character found, DON'T default - use visual description to guide
        if not character_desc:
            character_name = "Scene"
            character_desc = ""

        # Detect background from scene context
        # Build background with scene state continuity
        background = "Modern home office with desk, computer setup, warm lighting"
        visual_lower = visual_desc.lower()

        # Check scene state for continuity (e.g., wall broken from previous scene)
        if scene_state and "HOLE" in scene_state.upper():
            background = "Home office with LARGE HOLE in wall behind desk (debris visible), broken drywall, dust settled"
        elif "wall" in visual_lower and ("explosion" in visual_lower or "crash" in visual_lower):
            background = "Home office with dramatic hole blown in wall, dust and debris settling, broken drywall"
        elif "office" in visual_lower or "desk" in visual_lower:
            background = "Modern home office with messy desk, multiple monitors, coffee cups, warm ambient lighting"

        # Build emotion hint from dialogue
        emotion_hint = ""
        if dialogue:
            lower_dialogue = dialogue.lower()
            if any(w in lower_dialogue for w in ['ugh', 'still', 'frustrated', 'angry', 'annoyed']):
                emotion_hint = "Expression: Frustrated, annoyed, exasperated."
            elif any(w in lower_dialogue for w in ['wow', 'woah', 'amazing', 'surprised', 'gotta be', '??']):
                emotion_hint = "Expression: Surprised, amazed, eyes wide, skeptical."
            elif any(w in lower_dialogue for w in ['happy', 'great', 'love', 'excited']):
                emotion_hint = "Expression: Happy, excited, smiling."
            else:
                emotion_hint = "Expression: Natural, conversational."

        # Build the prompt - FRAMING IS MANDATORY, then visual direction
        prompt = f"""Pixar-style 3D animated MOVIE scene.

####### CINEMATIC SHOT TYPE ##########
{shot_info['framing']}

EYELINE/GAZE: {shot_info['eyeline']}
CRITICAL: Character must NOT look at camera - this is a MOVIE, not a vlog!
#####################################

####### MANDATORY FRAMING - MUST BE FOLLOWED EXACTLY #######
- VERTICAL 9:16 portrait orientation
- MEDIUM SHOT ONLY: Character shown from WAIST to TOP OF HEAD
- Character's HEAD must be FULLY VISIBLE near top of frame (not cropped)
- Character's WAIST must be visible at bottom third of frame
- Character takes up 60-70% of frame height
- NEVER crop the head, NEVER zoom closer than waist-up
- NO extreme close-ups, NO full body shots
- Camera angle: SLIGHT ANGLE (not straight-on facing camera)
########################################################

SCENE: {scene.get('name', 'Scene')}

{f'''####### CHARACTER CONSISTENCY - CRITICAL #######
CHARACTER: {character_name}

CRITICAL: Reference images are provided. COPY THEM EXACTLY - this is the #1 priority.

The character in the output MUST BE IDENTICAL to the reference image:
- EXACT SAME FACE - same facial structure, same eyes, same nose, same mouth
- EXACT SAME HAIR - same color, same style, same length (DO NOT CHANGE HAIR)
- EXACT SAME SKIN TONE - match perfectly
- EXACT SAME OUTFIT - same clothes, same colors (grey hoodie for woman, blue suit for superhero)
- EXACT SAME BODY TYPE - same proportions

THIS IS A STRICT COPY OPERATION. The character must look like a photograph of the same person.
If the reference shows blonde hair, output MUST have blonde hair.
If the reference shows a grey hoodie, output MUST have a grey hoodie.
DO NOT interpret or reimagine - COPY EXACTLY.
########################################################

''' if character_desc else ''}
{emotion_hint}

ACTION/MOOD (adapt to framing above):
{visual_desc}

BACKGROUND: {background}

{f'''########## SCENE CONTINUITY - CRITICAL ##########
This is scene {scene.get('scene_number', 1)}. Current environment state:
- {scene_state}
MAINTAIN exact continuity with the environment state above.
##################################################
''' if scene_state else ''}
DIALOGUE CONTEXT (DO NOT show as text): "{dialogue if dialogue else ''}"

STYLE: Pixar/Disney 3D animation quality, vibrant colors, expressive character.
CINEMATIC movie framing - character angled slightly, NOT facing camera directly.
SAME indoor office setting throughout, warm lighting.

########## ABSOLUTELY NO TEXT ##########
- DO NOT add ANY text, captions, subtitles, or words to the image
- DO NOT add watermarks, logos, or labels
- DO NOT add dialogue bubbles or speech text
- The image must be COMPLETELY FREE of any written text
- This is a STRICT requirement - any text will ruin the image
############################################

Camera: COMPLETELY STATIC. Character looks at environment/other person, NOT at camera.
"""
    return prompt


def get_scene_state(scene_number: int, all_scenes: list) -> str:
    """Track cumulative scene state for continuity.

    Analyzes all previous scenes to build current environment state.
    Includes SPATIAL BLOCKING to maintain character positions.
    """
    state_items = []

    # CAMERA LOCK - strongest instruction first
    state_items.append("*** CAMERA LOCK: Do NOT change camera angle, room layout, or character positions from previous scenes ***")

    # Default starting state - SPATIAL BLOCKING
    state_items.append("ROOM LAYOUT: Modern home office, desk on LEFT side, broken wall on RIGHT side")
    state_items.append("WOMAN POSITION: Seated at desk on LEFT side of frame - SHE NEVER MOVES FROM THIS SPOT")

    superhero_entered = False
    wall_broken = False

    # Track state changes from previous scenes
    for scene in all_scenes:
        if scene.get("scene_number", 0) >= scene_number:
            break  # Only look at previous scenes

        visual = scene.get("visual_description", "").lower()
        name = scene.get("name", "").lower()

        # Detect wall explosion
        if "wall" in visual and ("explo" in visual or "crash" in visual or "burst" in visual or "break" in visual):
            wall_broken = True
        if "explo" in name or ("wall" in name and "crash" in name):
            wall_broken = True

        # Detect superhero entrance
        if "superhero" in visual or "hero" in visual:
            if "enter" in visual or "appear" in visual or "land" in visual or "arriv" in visual or "through" in visual:
                superhero_entered = True

    # Add environment state
    if wall_broken:
        state_items.append("WALL: Large HOLE in wall on RIGHT side (debris visible) - THIS HOLE STAYS VISIBLE IN EVERY SCENE")

    # Add character blocking after superhero enters
    if superhero_entered:
        state_items.append("SUPERHERO POSITION: Standing on RIGHT side of frame, near the broken wall - HE STAYS HERE")
        state_items.append("BLOCKING: Woman on LEFT at desk, Superhero on RIGHT standing - EXACT SAME POSITIONS EVERY SCENE")
        state_items.append("CAMERA: Same medium two-shot showing BOTH characters in their FIXED positions")

    # Remove duplicates while preserving order
    seen = set()
    unique_state = []
    for item in state_items:
        if item not in seen:
            seen.add(item)
            unique_state.append(item)

    return "\n- ".join(unique_state)


def comparison_video_prompt(scene: dict, characters: list, all_scenes: list = None) -> str:
    """Generate video prompt for animating a scene with dialogue.

    Args:
        scene: Scene dict
        characters: List of character dicts
        all_scenes: All scenes for continuity tracking

    Returns:
        Prompt string for video generation
    """
    speaker = scene.get('speaker', '')
    dialogue = scene.get('dialogue', '')
    visual_desc = scene.get('visual_description', '')
    scene_number = scene.get('scene_number', 1)

    # Get cinematic shot type
    shot_info = get_shot_type(scene, characters, all_scenes)

    # Find the speaking character
    character_desc = ""
    if speaker:
        matching_char = next(
            (c for c in characters if c.get("name", "").lower() == speaker.lower()),
            None
        )
        if matching_char:
            character_desc = matching_char.get("description", "")

    # Get cumulative scene state for continuity
    scene_state = ""
    if all_scenes:
        scene_state = get_scene_state(scene_number, all_scenes)

    # Build prompt - MOVIE STYLE (not talking to camera)
    if dialogue:
        prompt = f"""Pixar-style 3D animated MOVIE scene. CINEMATIC STYLE - characters talk TO EACH OTHER.

########## CINEMATIC SHOT TYPE ##########
{shot_info['framing']}

CHARACTER POSITIONS: {shot_info['character_positions']}

EYELINE/GAZE: {shot_info['eyeline']}
CRITICAL: Characters must look AT EACH OTHER, never at camera!
#########################################

CHARACTER: {speaker if speaker else 'Main character'}
{character_desc}

DIALOGUE: "{dialogue}"
(Character speaks this TO THE OTHER CHARACTER - looking at them, NOT at camera)

SCENE ACTION:
{visual_desc}

########## SCENE CONTINUITY - CRITICAL ##########
Current environment state (MUST be shown):
- {scene_state}
This is scene {scene_number} - maintain EXACT continuity with previous scenes.
##################################################

CRITICAL ANIMATION RULES:
- Character speaks TO the other character (eye contact with them, NOT viewer)
- {shot_info['eyeline']}
- Natural lip sync matching the dialogue
- Expressive hand gestures and body language
- MAINTAIN the environment state listed above
- High quality Pixar/Disney 3D animation

Camera: {shot_info['framing']}
Vertical 9:16 aspect ratio.
"""
    else:
        # No dialogue - just visual animation
        prompt = f"""Pixar-style 3D animated movie scene.

########## CINEMATIC SHOT TYPE ##########
{shot_info['framing']}
EYELINE: {shot_info['eyeline']}
#########################################

{visual_desc}

SCENE CONTINUITY (MUST be shown):
- {scene_state}

Animation:
- Cinematic camera movement
- Expressive character reactions
- Characters look at each other or environment, NOT at camera
- MAINTAIN the environment state listed above
- Smooth Pixar-quality animation

Camera: {shot_info['framing']}. Vertical 9:16.
"""
    # Truncate to 2400 chars (Kling API limit is 2500)
    if len(prompt) > 2400:
        prompt = prompt[:2400] + "..."
    return prompt


def extract_characters_from_script(content: str) -> list:
    """Extract character descriptions from script content.

    Returns list of character dicts.
    """
    characters = []

    # Look for explicit character definitions
    # Pattern: "Left: [character description]" or "Character 1: [description]"
    left_match = re.search(r'Left:\s*([^—\n]+(?:—[^\n]+)?)', content, re.IGNORECASE)
    right_match = re.search(r'Right:\s*([^—\n]+(?:—[^\n]+)?)', content, re.IGNORECASE)

    if left_match:
        characters.append({
            "id": "left",
            "side": "left",
            "name": "Left Character",
            "description": left_match.group(1).strip(),
        })
    else:
        characters.append({
            "id": "left",
            "side": "left",
            **DEFAULT_CHARACTERS["pq_bottle"]
        })

    if right_match:
        characters.append({
            "id": "right",
            "side": "right",
            "name": "Right Character",
            "description": right_match.group(1).strip(),
        })
    else:
        characters.append({
            "id": "right",
            "side": "right",
            **DEFAULT_CHARACTERS["vegetable"]
        })

    return characters


if __name__ == "__main__":
    # Test parsing
    test_content = """
    BEEF ORGANS vs VEGETABLES

    FULL VISUAL DIRECTIONS:
    [0-3s] OPENER
    Both characters appear on screen
    Left: PQ bottle character — confident smile
    Right: Vegetable character — fists up
    Text overlay: BEEF ORGANS vs VEGETABLES

    [3-12s] ROUND 1: VITAMIN A
    Visual: Ten plates of lettuce on right
    Small portion of beef liver on left
    Text overlay: You could eat 10 plates of lettuce
    Text overlay: Or this much Beef Liver
    """

    result = parse_comparison_script(test_content)
    print(f"Title: {result['title']}")
    print(f"Scenes: {len(result['scenes'])}")
    for scene in result['scenes']:
        print(f"  - {scene['name']} ({scene['timestamp']})")
