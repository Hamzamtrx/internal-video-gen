"""Smart script parser using Claude AI.

Adapts to any script format and asks clarifying questions when needed.
"""

import json
import re
from pathlib import Path
from typing import Optional
import anthropic

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import Config


def parse_script_with_ai(content: str, format_hint: str = None) -> dict:
    """Parse any script format using Claude AI.

    Args:
        content: Raw script text
        format_hint: Optional hint about the format (e.g., "dialogue", "timestamped")

    Returns:
        {
            "success": bool,
            "title": str,
            "characters": [{"name": str, "description": str}],
            "scenes": [
                {
                    "scene_number": int,
                    "name": str,
                    "duration": int,
                    "speaker": str,
                    "dialogue": str,
                    "visual_description": str,
                    "text_overlays": [str],
                }
            ],
            "questions": [str],  # Questions for user if clarification needed
            "format_detected": str,
        }
    """
    client = anthropic.Anthropic(api_key=Config.ANTHROPIC_API_KEY)

    prompt = f"""You are a script parser for video production. Parse this script into structured scenes.

SCRIPT CONTENT:
{content[:8000]}

FORMAT HINT: {format_hint or "auto-detect"}

INSTRUCTIONS:
1. Identify the title/name of the video
2. Extract all characters mentioned and CREATE DETAILED VISUAL DESCRIPTIONS for each:
   - For each character, you MUST define specific physical traits that will stay CONSISTENT across all scenes
   - Include: hair color/style, eye color, skin tone, age range, body type, clothing, distinctive features
   - Example: "Young woman in her late 20s with long wavy auburn hair, bright green eyes, fair skin with freckles, wearing a grey blazer over a white blouse, medium build, expressive eyebrows"
3. Break down into individual scenes - each scene should be 3-8 seconds of video
4. For each scene, extract:
   - speaker (who's talking, if any - must match a character name exactly)
   - dialogue (what they say)
   - visual_description (what should be shown visually)
   - text_overlays (any text that should appear on screen)
   - style: "ugc" for UGC-style hooks, "podcast" for main content, "standard" otherwise
   - scene_type: "hook" for attention-grabbing hooks, "main" for main content

HOOK VARIANTS (UGC STYLE):
- If you see "HOOK VARIANTS" or "Hook 1", "Hook 2" etc., these are UGC-style attention hooks
- Each hook should be its OWN SCENE with style="ugc" and scene_type="hook"
- UGC hooks are edgy, viral, attention-grabbing - shot as solo talking head
- Visual description for hooks: "Solo talking head, iPhone selfie style, authentic/organic feel, direct eye contact with camera"
- Hooks are SEPARATE from the main podcast content - parse them as individual scenes BEFORE the main content

IMPORTANT RULES:
- If dialogue is long, split into multiple shorter scenes (max ~15 words per scene)
- Visual directions in [brackets] describe what to show
- Each scene = one shot/clip in the final video
- Estimate duration based on dialogue length (roughly 1 second per 2-3 words)
- CRITICAL: Character descriptions must be detailed enough for AI image generation to produce CONSISTENT-LOOKING characters across multiple scenes
- For podcasts: one character for hooks (UGC presenter), may have different character for main content (expert/host)

SKIP THESE - DO NOT CREATE SCENES FOR:
- Section headers like "Hook variants", "HOOK VARIANTS", "Main Content" etc.
- Editor notes like "Organic style editing", "Don't add a cta", "Use small pop images", "caption style", "no CTA"
- Any text that is instructions to editors rather than dialogue/content
- Any text under 20 characters that isn't actual dialogue

CHARACTER TEMPLATES (use these as starting points):
- For SUPERHERO characters (Adam, TryAI Ads, Maximus, etc.): "Muscular male superhero in his early 30s with chiseled jaw, short dark hair, bright blue eyes, tan skin. Wearing a bright blue superhero suit with red accents, [LOGO PLACEHOLDER] on his chest, and a flowing red cape. Confident smirk, Metro Man energy - handsome and overconfident."
- For WOMAN/FOUNDER characters: "Latina woman in her mid-30s with shoulder-length blonde hair, warm brown eyes, olive skin tone, medium build wearing an oversized grey hoodie. Stressed but attractive expression, sitting casually with confident posture."
- For UGC PRESENTER: "Young Black woman in her mid-20s with natural curly hair, warm brown eyes, dark skin, casual streetwear. Direct eye contact, expressive reactions, authentic energy. iPhone selfie framing."
- For KOREAN DERMATOLOGIST: "Korean man in his late 40s with neat short black hair, warm brown eyes, professional demeanor. Wearing a white lab coat. Confident, authoritative presence."

IMPORTANT: If you detect a SUPERHERO character, you MUST add this question to the questions array:
"What logo or symbol should appear on the superhero's chest? (e.g., 'simple letter T in a red circle', 'lightning bolt', 'star', 'company name TAA')"

Return ONLY valid JSON in this exact format:
{{
    "success": true,
    "title": "Video Title",
    "format_detected": "dialogue|timestamped|visual|mixed|podcast_with_hooks",
    "characters": [
        {{
            "name": "Character Name",
            "role": "ugc_presenter|expert|host|main",
            "description": "DETAILED physical description: age, hair color/style, eye color, skin tone, body type, clothing, distinctive features. Be SPECIFIC - this will be used to maintain visual consistency across all scenes."
        }}
    ],
    "scenes": [
        {{
            "scene_number": 1,
            "name": "Scene name or description",
            "duration": 4,
            "speaker": "Character name or empty",
            "dialogue": "What they say or empty",
            "visual_description": "What to show visually",
            "text_overlays": ["Text to show on screen"],
            "style": "ugc|podcast|standard",
            "scene_type": "hook|main|intro|cta"
        }}
    ],
    "questions": []
}}

If anything is unclear or you need more information, add questions to the "questions" array like:
- "Who is the main character? I found multiple speakers."
- "Should the visual directions be literal or stylized?"
- "What should the Woman character look like? (hair color, age, style)"

Parse the script now:"""

    try:
        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=4000,
            messages=[{"role": "user", "content": prompt}]
        )

        response_text = response.content[0].text.strip()

        # Extract JSON from response (handle markdown code blocks)
        if "```json" in response_text:
            response_text = response_text.split("```json")[1].split("```")[0]
        elif "```" in response_text:
            response_text = response_text.split("```")[1].split("```")[0]

        result = json.loads(response_text)
        result["success"] = True
        return result

    except json.JSONDecodeError as e:
        return {
            "success": False,
            "error": f"Failed to parse AI response as JSON: {e}",
            "raw_response": response_text[:500] if 'response_text' in dir() else "",
            "scenes": [],
            "characters": [],
            "questions": ["The script format was not recognized. Can you describe what this script is about?"],
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "scenes": [],
            "characters": [],
            "questions": ["Failed to parse script. Please check the format."],
        }


def parse_docx_with_ai(docx_path: Path, format_hint: str = None) -> dict:
    """Parse a .docx script file using AI.

    Args:
        docx_path: Path to .docx file
        format_hint: Optional format hint

    Returns:
        Parsed script data
    """
    from docx import Document

    doc = Document(docx_path)

    # First, detect and extract hooks section
    hooks = []
    main_content_parts = []
    editor_notes = []

    for table in doc.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells]

            for i, cell_text in enumerate(cells):
                cell_lower = cell_text.lower()

                # Skip empty cells
                if not cell_text or len(cell_text) < 5:
                    continue

                # Skip header cells
                if cell_text in ["For Creator/Avatar", "Editor Note", "Brief"]:
                    continue

                # Look for hook variants (cell contains "Hook 1", "Hook 2", etc.)
                if "hook variant" in cell_lower or re.search(r'hook\s*\d+', cell_lower):
                    # Extract individual hooks using findall
                    hook_matches = re.findall(
                        r'Hook\s*\d+\s*(.+?)(?=Hook\s*\d+|\Z)',
                        cell_text,
                        flags=re.IGNORECASE | re.DOTALL
                    )
                    for hook in hook_matches:
                        hook = hook.strip()
                        if hook and len(hook) > 20:
                            hooks.append(hook)

                # Look for editor notes (skip these - don't send to AI)
                elif any(x in cell_lower for x in [
                    "editor note", "organic style", "don't add", "use small",
                    "caption style", "no cta", "b roll should be", "pop images",
                    "use b roll", "editing style", "no text overlay", "editor:",
                    "note:", "instruction"
                ]):
                    editor_notes.append(cell_text)
                    # Don't add to main content

                # Skip section headers
                elif cell_lower in ["hook variants", "hook variant", "hooks", "main content", "script"]:
                    # Skip headers - don't add as content
                    pass

                # Main content (longer dialogue sections that aren't hooks or editor notes)
                elif len(cell_text) > 150:
                    main_content_parts.append(cell_text)

    # Collect remaining text from paragraphs
    for para in doc.paragraphs:
        if para.text.strip() and len(para.text.strip()) > 20:
            main_content_parts.append(para.text)

    # Build structured content for AI parsing
    structured_content = []

    if hooks:
        structured_content.append("=== HOOK VARIANTS (UGC Style - Solo talking head, organic editing) ===")
        for i, hook in enumerate(hooks, 1):
            structured_content.append(f"HOOK {i}: {hook}")
        structured_content.append("")

    if editor_notes:
        structured_content.append("=== EDITOR NOTES ===")
        for note in editor_notes:
            structured_content.append(note)
        structured_content.append("")

    if main_content_parts:
        structured_content.append("=== MAIN PODCAST CONTENT ===")
        for part in main_content_parts:
            structured_content.append(part)

    content = "\n".join(structured_content)

    # Add hook info to format hint
    if hooks:
        format_hint = f"podcast_with_hooks. Found {len(hooks)} UGC-style hook variants. " + (format_hint or "")

    result = parse_script_with_ai(content, format_hint)

    # Post-process: Filter out editor notes and headers from scenes
    if result.get("success") and result.get("scenes"):
        # Patterns that indicate editor notes (not actual content)
        skip_patterns = [
            "hook variant", "organic style", "don't add", "use small",
            "caption style", "no cta", "b roll should", "pop images",
            "use b roll", "editing style", "no text overlay", "editor note",
            "editor:", "note:", "instruction", "main content"
        ]

        filtered_scenes = []
        for scene in result["scenes"]:
            dialogue = (scene.get("dialogue") or scene.get("name") or "").lower().strip()

            # Skip if dialogue is too short or matches skip patterns
            if len(dialogue) < 25:
                # Check if it's an editor note or header
                if any(pat in dialogue for pat in skip_patterns):
                    continue
                # Skip very short non-content entries
                if dialogue in ["hook variants", "hooks", "main content", "script"]:
                    continue

            # Skip if dialogue contains editor instruction patterns
            if any(pat in dialogue for pat in skip_patterns):
                continue

            filtered_scenes.append(scene)

        result["scenes"] = filtered_scenes

        # Re-number scenes
        for i, scene in enumerate(result["scenes"], 1):
            scene["scene_number"] = i

        # Mark hook scenes with style
        for scene in result["scenes"]:
            # Check if this scene corresponds to a hook
            dialogue = scene.get("dialogue", "").lower()
            for hook in hooks:
                if hook[:30].lower() in dialogue or dialogue[:30] in hook.lower():
                    scene["style"] = "ugc"
                    scene["scene_type"] = "hook"
                    break

    # Add hooks info to result
    if hooks:
        result["hooks"] = hooks
        result["has_ugc_hooks"] = True

    return result


def answer_parser_questions(
    original_result: dict,
    answers: dict,
    original_content: str,
) -> dict:
    """Re-parse script with user's answers to clarifying questions.

    Args:
        original_result: The original parse result with questions
        answers: Dict mapping question -> user's answer
        original_content: The original script content

    Returns:
        Updated parsed script data
    """
    client = anthropic.Anthropic(api_key=Config.ANTHROPIC_API_KEY)

    # Format Q&A
    qa_text = "\n".join([f"Q: {q}\nA: {a}" for q, a in answers.items()])

    prompt = f"""You previously parsed this script and had questions. The user has answered them.

ORIGINAL SCRIPT:
{original_content[:6000]}

YOUR QUESTIONS AND USER'S ANSWERS:
{qa_text}

PREVIOUS PARSE RESULT:
{json.dumps(original_result.get('scenes', [])[:3], indent=2)}
(showing first 3 scenes)

Now re-parse the script with this additional context.

CRITICAL: If the user answered a question about logo/symbol for a character, you MUST update that character's description to include the specific logo they requested. For example, if they said "simple T in a red circle", update the superhero's description to include "a large bold letter 'T' on his chest (simple white T inside a red circle)".

Return the complete JSON with all scenes.

Return ONLY valid JSON in this format:
{{
    "success": true,
    "title": "Video Title",
    "format_detected": "dialogue|timestamped|visual|mixed",
    "characters": [...],
    "scenes": [...],
    "questions": []
}}"""

    try:
        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=4000,
            messages=[{"role": "user", "content": prompt}]
        )

        response_text = response.content[0].text.strip()

        if "```json" in response_text:
            response_text = response_text.split("```json")[1].split("```")[0]
        elif "```" in response_text:
            response_text = response_text.split("```")[1].split("```")[0]

        result = json.loads(response_text)
        result["success"] = True
        return result

    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "scenes": original_result.get("scenes", []),
            "characters": original_result.get("characters", []),
            "questions": [],
        }


if __name__ == "__main__":
    # Test with a sample script
    test_content = """
    UGC Script #4

    Woman: Ugh... my agency STILL hasn't sent me my ad creatives. It's been FIVE WEEKS!

    [superhero teleports in through smoke]

    Superhero: Did someone say they need ads... FAST?

    Woman: Woah… Who the hell are you?

    Superhero: I'm Adam! My full name is TryAiAds but people call me Adam.
    """

    result = parse_script_with_ai(test_content)
    print(json.dumps(result, indent=2))
