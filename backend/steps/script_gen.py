"""Step 1: Generate podcast ad script using Claude API."""

import json
import anthropic
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import Config

# Load Solo Authority rules (prefer the detailed skill file)
PROMPTS_DIR = Path(__file__).parent.parent / "prompts"
SOLO_AUTHORITY_RULES = ""
skill_file = PROMPTS_DIR / "solo_authority_skill.md"
if skill_file.exists():
    with open(skill_file) as f:
        SOLO_AUTHORITY_RULES = f.read()
elif (PROMPTS_DIR / "solo_authority.md").exists():
    with open(PROMPTS_DIR / "solo_authority.md") as f:
        SOLO_AUTHORITY_RULES = f.read()

SOLO_AUTHORITY_PROMPT = f"""You are an expert direct-response copywriter specializing in Solo Authority podcast ads.

You write scripts for a SINGLE EXPERT speaking directly to camera in a podcast setting. This is NOT a conversation - it's one credentialed person (nutritionist, practitioner, specialist) educating and prescribing.

{SOLO_AUTHORITY_RULES}

═══════════════════════════════════════════════════════════
OUTPUT FORMAT (CRITICAL)
═══════════════════════════════════════════════════════════

Return a JSON object with:
{{
  "title": "Script title/angle - one sentence",
  "format": "solo_authority",
  "awareness_level": "unaware|problem_aware|solution_aware|most_aware",
  "lead_angle": "The ONE primary angle in one sentence",
  "total_words": number,
  "estimated_seconds": number,
  "hooks": ["hook1", "hook2", "hook3"],
  "scenes": [
    {{
      "scene_number": 1,
      "speaker": "Expert",
      "dialogue": "The actual spoken words",
      "visual_direction": "What should be happening visually",
      "duration_seconds": 6,
      "emotion": "authoritative|empathetic|serious|passionate|calm|urgent"
    }}
  ],
  "broll_suggestions": [
    "Description of B-roll shot 1",
    "Description of B-roll shot 2"
  ]
}}

CRITICAL SCENE RULES:
- Each scene should be 4-6 seconds of dialogue (12-18 words max per scene)
- Each scene becomes ONE video clip - shorter is better for AI video quality
- Total script: 6-8 scenes for a 30-40 second ad (FAST PACED - no filler!)
- Speaker is always "Expert" for solo authority format
- Every line must PUNCH - cut anything that doesn't hook or payoff"""


def generate_angles(
    brand_config: dict,
    awareness: str = "problem_aware",
    num_angles: int = 4,
    exclude_angles: list[dict] = None,
    research_data: dict = None,
) -> list[dict]:
    """Generate unique angle suggestions for a Solo Authority script."""
    client = anthropic.Anthropic(api_key=Config.ANTHROPIC_API_KEY)

    # Build exclusion section if we have previous angles
    exclusion_section = ""
    if exclude_angles and len(exclude_angles) > 0:
        excluded_titles = [a.get("title", "") for a in exclude_angles]
        excluded_hooks = [a.get("example_hook", "") for a in exclude_angles]
        exclusion_section = f"""
═══════════════════════════════════════════════════════════
ALREADY USED (DO NOT REPEAT THESE)
═══════════════════════════════════════════════════════════
Previous angle titles: {', '.join(excluded_titles)}
Previous hooks used: {' | '.join(excluded_hooks)}

You MUST generate completely NEW angles that are DIFFERENT from the above.
Do NOT repeat similar titles, hooks, or approaches.
"""

    # Build research section if we have research data
    research_section = ""
    if research_data:
        real_language = research_data.get("real_language", [])
        emotional_triggers = research_data.get("emotional_triggers", [])
        failed_attempts = research_data.get("failed_attempts", [])
        skepticism = research_data.get("skepticism_points", [])
        breakthroughs = research_data.get("breakthrough_moments", [])
        unique_angles = research_data.get("unique_angles", [])
        gaps = research_data.get("competitor_gaps", [])

        viral_hooks = research_data.get("viral_hooks", [])
        trending_phrases = research_data.get("trending_phrases", [])

        research_section = f"""
═══════════════════════════════════════════════════════════
REAL RESEARCH FROM REDDIT, TIKTOK & WEB (USE THIS!)
═══════════════════════════════════════════════════════════
ACTUAL LANGUAGE PEOPLE USE:
{chr(10).join(f'- "{phrase}"' for phrase in real_language)}

EMOTIONAL TRIGGERS DISCOVERED:
{chr(10).join(f'- {trigger}' for trigger in emotional_triggers)}

WHAT THEY'VE TRIED THAT FAILED:
{chr(10).join(f'- {attempt}' for attempt in failed_attempts)}

WHAT MAKES THEM SKEPTICAL:
{chr(10).join(f'- {point}' for point in skepticism)}

BREAKTHROUGH MOMENTS THEY DESCRIBE:
{chr(10).join(f'- {moment}' for moment in breakthroughs)}

VIRAL TIKTOK HOOKS (PROVEN ATTENTION-GRABBERS):
{chr(10).join(f'- "{hook}"' for hook in viral_hooks)}

TRENDING TIKTOK PHRASES:
{chr(10).join(f'- {phrase}' for phrase in trending_phrases)}

FRESH ANGLE IDEAS FROM RESEARCH:
{chr(10).join(f'- {angle}' for angle in unique_angles)}

GAPS COMPETITORS MISS:
{chr(10).join(f'- {gap}' for gap in gaps)}

USE THE REAL LANGUAGE AND INSIGHTS ABOVE. These are from actual people discussing this problem.
The TikTok hooks are especially powerful - they've proven to grab attention on short-form video.
"""

    # Add randomization to force different outputs
    import random
    angle_styles = [
        "visceral pain moment", "shocking statistic", "contrarian claim",
        "personal confession", "myth-busting", "insider secret",
        "what doctors won't tell you", "the real reason why", "before/after contrast",
        "money wasted angle", "time lost angle", "relationship impact",
        "morning routine disruption", "mirror moment", "closet/clothes angle",
        "social embarrassment", "medical gaslighting", "supplement graveyard"
    ]
    random.shuffle(angle_styles)
    suggested_styles = ", ".join(angle_styles[:6])

    emotions = ["fear", "frustration", "hope", "curiosity", "anger", "shame", "desperation", "skepticism", "relief", "vindication"]
    random.shuffle(emotions)
    suggested_emotions = ", ".join(emotions[:5])

    # Awareness level guidance with SPECIFIC examples
    awareness_guide = {
        "unaware": """
╔═══════════════════════════════════════════════════════════╗
║  AWARENESS LEVEL: UNAWARE - THEY DON'T KNOW THEY HAVE    ║
║  A PROBLEM YET. YOUR JOB IS TO WAKE THEM UP.             ║
╚═══════════════════════════════════════════════════════════╝

These people have NORMALIZED their symptoms. They think it's just aging, stress, or "being a mom."
Your hook must make them realize something is WRONG.

HOOK PATTERNS FOR UNAWARE:
- "You think [normalized symptom] is just [excuse]... it's not."
- "What if that [symptom] you've been ignoring is actually..."
- "Everyone told me [symptom] was normal. My bloodwork said otherwise."
- "I didn't know [symptom] was a sign of [root cause] until..."

EXAMPLE HOOKS FOR UNAWARE:
✓ "You think being exhausted by 2pm is just part of having kids... it's not."
✓ "What if that brain fog you've been blaming on stress is actually a deficiency?"
✓ "I thought everyone's hair thinned in their 30s. Then I got my ferritin tested."
✓ "Nobody told me that feeling cold all the time meant my body was starving for iron."

DO NOT: Mention solutions, supplements, or products. Focus ONLY on the wake-up call.""",

        "problem_aware": """
╔═══════════════════════════════════════════════════════════╗
║  AWARENESS LEVEL: PROBLEM AWARE - THEY KNOW THE PROBLEM  ║
║  BUT DON'T KNOW THE RIGHT SOLUTION EXISTS YET.           ║
╚═══════════════════════════════════════════════════════════╝

These people are SUFFERING and SEARCHING. They've Googled, asked friends, maybe seen doctors.
Your hook must VALIDATE their pain and hint at the ROOT CAUSE they missed.

HOOK PATTERNS FOR PROBLEM AWARE:
- "You've tried everything for [problem]... here's what you missed."
- "Your doctor said your labs are fine, but you still feel like [visceral description]"
- "The real reason your [symptom] won't go away isn't what you think."
- "[Symptom]? It's not [common blame]. It's [root cause]."

EXAMPLE HOOKS FOR PROBLEM AWARE:
✓ "You've tried every supplement for your hair... but nobody tested your ferritin."
✓ "Your doctor said your thyroid is fine. So why do you still feel like a zombie by noon?"
✓ "The real reason you're exhausted isn't sleep. It's what's missing from your diet."
✓ "Hair thinning? It's not genetics. It's not stress. It's iron your body can't absorb."

DO NOT: Jump to product. Focus on revealing the ROOT CAUSE.""",

        "solution_aware": """
╔═══════════════════════════════════════════════════════════╗
║  AWARENESS LEVEL: SOLUTION AWARE - THEY'VE TRIED OTHER   ║
║  SOLUTIONS THAT DIDN'T WORK. SHOW WHY YOURS IS DIFFERENT.║
╚═══════════════════════════════════════════════════════════╝

These people have a GRAVEYARD of failed supplements. They're SKEPTICAL.
Your hook must acknowledge their failures and show WHY your mechanism is different.

HOOK PATTERNS FOR SOLUTION AWARE:
- "I tried [solution 1], [solution 2], [solution 3]... none of it worked until..."
- "Why your [failed solution] isn't working: it's the wrong TYPE of [ingredient]."
- "The supplement industry lied to you about [common solution]."
- "Stop wasting money on [failed solution]. Here's what actually absorbs."

EXAMPLE HOOKS FOR SOLUTION AWARE:
✓ "I tried biotin, collagen, every Amazon shampoo... my hair kept falling out until I fixed THIS."
✓ "Iron pills made me constipated and didn't help. Because it's the wrong type of iron."
✓ "Your multivitamin is expensive pee. Here's why your body can't absorb synthetic nutrients."
✓ "I spent $500 on hair supplements that did nothing. The answer was beef organs."

FOCUS ON: Why other solutions fail, and what makes your mechanism different.""",

        "product_aware": """
╔═══════════════════════════════════════════════════════════╗
║  AWARENESS LEVEL: PRODUCT AWARE - THEY KNOW YOUR PRODUCT ║
║  BUT AREN'T CONVINCED YET. GIVE THEM PROOF.              ║
╚═══════════════════════════════════════════════════════════╝

These people have SEEN your product. Maybe visited the site. They need PROOF to buy.
Your hook must address objections, show results, and reduce risk.

HOOK PATTERNS FOR PRODUCT AWARE:
- "I know what you're thinking about [product]... let me show you my results."
- "[Number] women tried [product]. Here's what happened after [timeframe]."
- "I was skeptical about eating organs too. Then I saw my bloodwork."
- "365-day guarantee. Let the results speak for themselves."

EXAMPLE HOOKS FOR PRODUCT AWARE:
✓ "I know beef organs sound gross. But look at my hair 8 weeks later."
✓ "2,000 women in our clinical study. 73% saw results in the first month."
✓ "I was skeptical about Primal Queen. Then my ferritin went from 15 to 80."
✓ "I'll show you my before and after. 365-day guarantee if it doesn't work for you."

FOCUS ON: Social proof, clinical results, testimonials, and risk reversal.""",

        "most_aware": """
╔═══════════════════════════════════════════════════════════╗
║  AWARENESS LEVEL: MOST AWARE - THEY'RE READY TO BUY.     ║
║  JUST GIVE THEM THE PUSH AND THE OFFER.                  ║
╚═══════════════════════════════════════════════════════════╝

These people WANT to buy. They just need a reason to do it NOW.
Your hook should be direct, offer-focused, and create urgency.

HOOK PATTERNS FOR MOST AWARE:
- "This is your sign to finally try [product]."
- "[Offer]: [price/discount/bonus] ends [timeframe]."
- "You've been thinking about it. Here's why today."
- "Stop waiting. [Simple benefit]. [Guarantee]."

EXAMPLE HOOKS FOR MOST AWARE:
✓ "This is your sign to stop thinking about it and just try Primal Queen."
✓ "20% off ends tonight. 365-day guarantee. What are you waiting for?"
✓ "You've read the reviews. You've seen the results. Now it's your turn."
✓ "One bottle. 30 days. If your energy doesn't change, full refund. Simple."

FOCUS ON: Urgency, offer, guarantee, simple action."""
    }

    awareness_instructions = awareness_guide.get(awareness, awareness_guide["problem_aware"])

    # Create very specific examples based on awareness level
    awareness_examples = {
        "unaware": '''GOOD "UNAWARE" HOOKS (use these as templates):
✓ "You think being exhausted by 2pm is just part of having kids... it's not."
✓ "What if that brain fog you've been blaming on stress is actually a nutrient deficiency?"
✓ "I thought everyone's hair thinned in their 30s. Then I got my ferritin tested."
✓ "Nobody told me that feeling cold all the time meant my body was starving."

BAD - DO NOT USE THESE FOR UNAWARE:
✗ "I tried biotin, collagen..." (this is solution-aware, mentions failed solutions)
✗ "365-day guarantee..." (this is most-aware, mentions offer)
✗ "Here's what your doctor missed..." (this is problem-aware)''',

        "problem_aware": '''PROBLEM AWARE: She KNOWS something's wrong but hasn't tried solutions yet. She's googling symptoms, not products.

WHO SHE IS: She knows her hair is thinning, she's always tired, something's off. But she HASN'T tried supplements yet. She's at "what's wrong with me?" not "what should I take?"

HOOK TYPE: Validate her symptom + reveal the ROOT CAUSE she didn't know about.

GOOD "PROBLEM AWARE" HOOKS - Focus on SYMPTOMS and ROOT CAUSE:
✓ "Your ponytail used to take three wraps. Now it takes five. That's not aging. There's a name for what your body is doing." (symptom + unknown cause)
✓ "Your doctor looked at your ferritin level of 15 and told you it was normal. It's not." (medical dismissal + root cause)
✓ "If your hair is thinning, your nails snap like chalk, and your skin aged five years in one, your body is making a choice you don't know about." (symptoms + mystery)
✓ "The real reason you're exhausted isn't sleep. It's what's missing from your diet." (symptom + root cause)

BAD - DO NOT USE THESE FOR PROBLEM AWARE:
✗ "I tried biotin, collagen..." (this is SOLUTION AWARE - she hasn't tried solutions yet!)
✗ "Biotin doesn't grow hair..." (this is SOLUTION AWARE - attacking solutions she hasn't tried)
✗ "365-day guarantee..." (this is MOST AWARE)''',

        "solution_aware": '''SOLUTION AWARE: She's TRIED specific solutions that FAILED. Your hook must ATTACK what she's already buying.

WHO SHE IS: She's tried biotin, collagen powders, iron tablets, hair gummies, adaptogens. They didn't work. She needs to know WHY they failed.

HOOK TYPE: Attack her current solution OR introduce unknown concept that explains why nothing worked.

GOOD "SOLUTION AWARE" HOOKS - Must mention FAILED SOLUTIONS:
✓ "Your ponytail used to take three wraps. Now it takes five. That's not aging. Your body is stealing from your hair to keep your organs alive. There's a name for it." (introduces unknown concept: nutrient triage)
✓ "Biotin doesn't grow hair. It never did. Your body has a priority system and your hair is at the bottom of the list." (attacks biotin directly)
✓ "You've spent more on collagen powders this year than your car insurance. Your hair is still thinning. Here's why." (attacks collagen)
✓ "Iron pills made me constipated and did nothing. Because it's the wrong type of iron." (attacks iron tablets)
✓ "I tried biotin, collagen, every Amazon shampoo... my hair kept falling out until I fixed THIS." (lists failed solutions)

NAMED ENEMIES TO ATTACK (pick one):
- Hair problems → biotin, collagen powders, hair gummies, expensive shampoos
- Energy/iron → iron tablets (60% cause constipation), B12 shots
- Hormones → synthetic HRT, birth control as band-aid, adaptogens
- General → multivitamins, greens powders

BAD - DO NOT USE THESE FOR SOLUTION AWARE:
✗ "You think being tired is normal..." (this is UNAWARE - she already knows she has a problem!)
✗ "Your doctor said your labs are fine..." (this is PROBLEM AWARE - she's past doctors, she's tried supplements!)
✗ "365-day guarantee..." (this is MOST AWARE)
✗ Any hook that doesn't mention a FAILED SOLUTION she's tried''',

        "product_aware": '''GOOD "PRODUCT AWARE" HOOKS (use these as templates):
✓ "I know beef organs sound gross. But look at my hair 8 weeks later."
✓ "2,000 women in our clinical study. 73% saw results in the first month."
✓ "I was skeptical about Primal Queen. Then my ferritin went from 15 to 80."
✓ "Here's my before and after. 365-day guarantee if yours doesn't look like this."

BAD - DO NOT USE THESE FOR PRODUCT AWARE:
✗ "You think being tired is normal..." (this is unaware)
✗ "I tried biotin, collagen..." (this is solution-aware)''',

        "most_aware": '''GOOD "MOST AWARE" HOOKS (use these as templates):
✓ "This grass-fed beef organ capsule has 6 organs in one. Liver, heart, kidney, and female-specific organs. Link in bio."
✓ "Primal Queen: freeze-dried beef organs, 50x more B12 than chicken, 365-day guarantee. Link below."
✓ "One capsule. Six organs. All the nutrients your body's been missing. Primal Queen, link in bio."
✓ "This is the beef organ supplement everyone's talking about. 365-day guarantee, link below."
✓ "Grass-fed. Freeze-dried. No fillers. Primal Queen beef organs - link in bio to try it."
✓ "The only supplement I take now. Six beef organs, one capsule. Link to Primal Queen below."
✓ "Stop buying synthetic vitamins. This has real beef liver, heart, kidney. Link in bio."
✓ "Primal Queen: what your great-grandmother ate, in capsule form. 365 days to decide. Link below."

BAD - DO NOT USE THESE FOR MOST AWARE:
✗ "You think being tired is normal..." (this is unaware - wrong level!)
✗ "Your doctor said your labs are fine..." (this is problem-aware - wrong level!)
✗ "I tried biotin, collagen..." (this is solution-aware - wrong level!)
✗ Any hook about PROBLEMS or SYMPTOMS (most-aware is about the PRODUCT, not the problem!)

MOST AWARE HOOKS MUST:
- Lead with the PRODUCT or what it IS (beef organ capsule, 6 organs, etc.)
- Mention specific benefits/ingredients (B12, iron, liver, heart)
- Include the product name (Primal Queen)
- End with CTA (link in bio, link below, try it)
- Be DIRECT - no storytelling, no problem setup
- Assume they already know WHY they need it'''
    }

    level_examples = awareness_examples.get(awareness, awareness_examples["problem_aware"])

    # DEBUG: Print what awareness level we're using
    print(f"=== GENERATING ANGLES FOR AWARENESS: '{awareness}' ===")
    print(f"=== Is most_aware? {awareness == 'most_aware'} ===")

    # Different JSON output format based on awareness level
    if awareness == "most_aware":
        json_format = '''[
  {
    "id": "angle_1",
    "title": "Short title (3-5 words)",
    "product_focus": "Which product aspect to highlight (ingredients, benefits, guarantee, price)",
    "key_benefit": "The main benefit or feature to mention",
    "cta_style": "Type of call to action (link in bio, shop now, try it)",
    "example_hook": "YOUR HOOK - MUST mention the product name and end with a CTA!"
  }
]

REMEMBER: Most aware hooks are PRODUCT INTROS, not problem stories!
- MUST mention "Primal Queen" or "beef organs" or the product
- MUST end with CTA (link in bio, link below, try it, shop now)
- NO symptoms, NO problems, NO stories - just product + benefit + CTA'''
    elif awareness == "product_aware":
        json_format = '''[
  {
    "id": "angle_1",
    "title": "Short title (3-5 words)",
    "proof_type": "Type of proof (testimonial, clinical data, before/after, bloodwork)",
    "objection_addressed": "What doubt or hesitation this addresses",
    "one_liner": "one sentence approach",
    "example_hook": "YOUR HOOK - MUST include proof or results!"
  }
]

REMEMBER: Product aware hooks need PROOF and RESULTS!
- Mention specific numbers, timeframes, or results
- Address skepticism directly'''
    else:
        json_format = f'''[
  {{
    "id": "angle_1",
    "title": "Short title (3-5 words)",
    "emotion": "primary emotion",
    "lead_symptom": "specific symptom/moment",
    "one_liner": "one sentence approach",
    "example_hook": "YOUR HOOK - MUST match {awareness.upper()} level examples above!"
  }}
]'''

    user_prompt = f"""
╔══════════════════════════════════════════════════════════════════════════════╗
║  AWARENESS LEVEL: {awareness.upper():^58} ║
║  ALL HOOKS MUST BE WRITTEN FOR THIS SPECIFIC AWARENESS LEVEL                 ║
╚══════════════════════════════════════════════════════════════════════════════╝

{level_examples}

───────────────────────────────────────────────────────────────────────────────
BRAND: {brand_config.get('brand', 'Unknown')} | PRODUCT: {brand_config.get('product_name', 'Unknown')}
PRODUCT DESCRIPTION: Grass-fed beef organ supplement with 6 organs (liver, heart, kidney, ovaries, uterus, fallopian tubes)
KEY INGREDIENTS: {', '.join(brand_config.get('key_ingredients', []))}
GUARANTEE: {brand_config.get('guarantee', '365-day money-back guarantee')}
PRICE: {brand_config.get('price', '')}
───────────────────────────────────────────────────────────────────────────────

Generate {num_angles} angles for {awareness.upper()} awareness level.

{research_section}{exclusion_section}

Return JSON array:
{json_format}

{"FINAL CHECK for MOST AWARE:" if awareness == "most_aware" else f"FINAL CHECK for {awareness.upper()}:"}
{'''- Does each hook mention the PRODUCT NAME (Primal Queen)?
- Does each hook mention a PRODUCT FEATURE (beef organs, 6 organs, B12, etc.)?
- Does each hook end with a CTA (link in bio, link below, try it)?
- Did you AVOID talking about problems, symptoms, or struggles?
- If your hook talks about tiredness, hair loss, or symptoms - DELETE IT and write a product intro instead!''' if awareness == "most_aware" else f'''- Is each hook appropriate for {awareness.upper()} audience?
- Does each hook follow the {awareness.upper()} patterns shown above?
- Did you avoid using hooks from OTHER awareness levels?'''}

Return ONLY valid JSON array."""

    # DEBUG: Print first 500 chars of prompt
    print(f"=== PROMPT START ===\n{user_prompt[:1000]}\n=== PROMPT END ===")

    response = client.messages.create(
        model=Config.CLAUDE_MODEL,
        max_tokens=1500,
        temperature=1.0,  # High temperature for creative variety
        messages=[{"role": "user", "content": user_prompt}],
    )

    text = response.content[0].text
    if "```json" in text:
        text = text.split("```json")[1].split("```")[0]
    elif "```" in text:
        text = text.split("```")[1].split("```")[0]

    angles = json.loads(text.strip())
    return angles


def generate_script(
    brand_config: dict,
    format_type: str = "solo_authority",
    awareness: str = "problem_aware",
    angle: dict = None,  # Now accepts full angle object
    research_data: dict = None,
) -> dict:
    """Generate a Solo Authority podcast ad script."""
    client = anthropic.Anthropic(api_key=Config.ANTHROPIC_API_KEY)

    # Build angle section
    angle_section = ""
    if angle and isinstance(angle, dict):
        angle_section = f"""
═══════════════════════════════════════════════════════════
SELECTED ANGLE (YOU MUST USE THIS)
═══════════════════════════════════════════════════════════
ANGLE TITLE: {angle.get('title', '')}
HOOK STYLE: {angle.get('hook_style', '')} — Your hook MUST use this style
EMOTIONAL TONE: {angle.get('emotion', '')} — This emotion should drive the whole script
LEAD SYMPTOM: {angle.get('lead_symptom', '')} — Open with THIS problem
EXAMPLE HOOK TO USE: "{angle.get('example_hook', '')}"
ANGLE APPROACH: {angle.get('one_liner', '')}

The script MUST follow this angle. The hook should be similar to the example hook above.
"""
    elif angle and isinstance(angle, str):
        angle_section = f"\nSPECIFIC ANGLE: {angle}\n"

    # Build research section
    research_section = ""
    if research_data:
        real_language = research_data.get("real_language", [])
        emotional_triggers = research_data.get("emotional_triggers", [])
        failed_attempts = research_data.get("failed_attempts", [])
        viral_hooks = research_data.get("viral_hooks", [])

        if real_language or emotional_triggers or failed_attempts or viral_hooks:
            research_section = f"""
═══════════════════════════════════════════════════════════
REAL LANGUAGE FROM RESEARCH (USE THESE EXACT PHRASES)
═══════════════════════════════════════════════════════════
PHRASES PEOPLE ACTUALLY USE:
{chr(10).join(f'- "{phrase}"' for phrase in real_language[:6])}

EMOTIONAL MOMENTS TO TAP INTO:
{chr(10).join(f'- {trigger}' for trigger in emotional_triggers[:4])}

WHAT THEY'VE TRIED THAT FAILED (mention these):
{chr(10).join(f'- {attempt}' for attempt in failed_attempts[:4])}

VIRAL TIKTOK HOOKS TO INSPIRE YOUR OPENING:
{chr(10).join(f'- "{hook}"' for hook in viral_hooks[:4])}

USE THESE REAL PHRASES in your dialogue. They come from actual people.
The TikTok hooks show what's currently grabbing attention on social media.
"""

    # Awareness level guidance for script structure
    awareness_guide = {
        "unaware": """UNAWARE SCRIPT STRUCTURE:
- Scene 1-2: Pattern interrupt - make them realize they have a problem they've been ignoring
- Scene 3-4: Reveal the hidden cause they never considered
- Scene 5-6: Introduce the solution concept (not product yet)
- Scene 7-8: Product as the answer + CTA
- TONE: Eye-opening, educational, "wait, that's ME" energy""",

        "problem_aware": """PROBLEM AWARE SCRIPT STRUCTURE:
- Scene 1: Validate their frustration ("You've tried everything...")
- Scene 2-3: Show you understand the problem deeply, agitate the pain
- Scene 4-5: Reveal the ROOT CAUSE - the thing they missed
- Scene 6-7: Product solves the root cause + results
- Scene 8: CTA with guarantee
- TONE: Empathetic, validating, then authoritative revelation""",

        "solution_aware": """SOLUTION AWARE SCRIPT STRUCTURE:
- Scene 1-2: Acknowledge what they've tried and why it failed
- Scene 3-4: Explain your UNIQUE mechanism - why this is different
- Scene 5-6: Product introduction with differentiation
- Scene 7-8: Results + CTA
- TONE: "I get it, you're skeptical - here's why this is different" """,

        "product_aware": """PRODUCT AWARE SCRIPT STRUCTURE:
- Scene 1-2: Address their specific objection or hesitation
- Scene 3-4: Provide proof (clinical data, testimonials, specifics)
- Scene 5-6: Risk reversal (guarantee, what they have to lose)
- Scene 7-8: Direct CTA with urgency
- TONE: Confident, proof-heavy, "let me address what's holding you back" """,

        "most_aware": """MOST AWARE SCRIPT STRUCTURE:
- Scene 1: Remind them of the pain/desire
- Scene 2-3: The offer (price, guarantee, what's included)
- Scene 4-5: Quick social proof / results reminder
- Scene 6: Urgency (limited time, running low, etc.)
- TONE: Direct, action-oriented, "you know you want this - here's why now" """
    }

    awareness_instructions = awareness_guide.get(awareness, awareness_guide["problem_aware"])

    user_prompt = f"""Write a SOLO AUTHORITY podcast ad script following ALL rules below.

═══════════════════════════════════════════════════════════
AWARENESS LEVEL: {awareness.upper()} - STRUCTURE YOUR SCRIPT FOR THIS LEVEL
═══════════════════════════════════════════════════════════
{awareness_instructions}

═══════════════════════════════════════════════════════════
BRAND INFORMATION
═══════════════════════════════════════════════════════════
BRAND: {brand_config.get('brand', 'Unknown')}
PRODUCT: {brand_config.get('product_name', 'Unknown')}
WEBSITE: {brand_config.get('website', '')}
PRICE: {brand_config.get('price', '')}
GUARANTEE: {brand_config.get('guarantee', '')}

═══════════════════════════════════════════════════════════
MECHANISM & SCIENCE
═══════════════════════════════════════════════════════════
ROOT CAUSE: {brand_config.get('root_cause', '')}
KEY INGREDIENTS: {', '.join(brand_config.get('key_ingredients', []))}
HOW IT WORKS: {brand_config.get('mechanism', '')}
UNIQUE MECHANISM: {brand_config.get('unique_mechanism', '')}

═══════════════════════════════════════════════════════════
TARGET AUDIENCE
═══════════════════════════════════════════════════════════
TARGET GENDER: {brand_config.get('gender', 'Female')}
AGE RANGE: {brand_config.get('age_range', '30-55')}
PRIMARY SYMPTOMS: {', '.join(brand_config.get('symptoms', []))}
FAILED SOLUTIONS: {', '.join(brand_config.get('failed_solutions', []))}
{angle_section}{research_section}
═══════════════════════════════════════════════════════════
SOLO AUTHORITY RULES (NON-NEGOTIABLE)
═══════════════════════════════════════════════════════════

1. EVERY LINE MUST EARN ITS PLACE
   - Each line must: stop the scroll, build tension, OR pay off something
   - NO filler. NO "connective tissue" lines. Cut anything that doesn't grab.
   - Test: Would you keep watching if you scrolled onto THIS line?

2. NO RESUME LINES
   - BAD: "I'm an integrative nutritionist — I've worked with women's hormones for over twelve years."
   - GOOD: "Twelve years I've been treating women's hormones, and the thing that gets missed more than anything? Iron."
   - Credential must be EMBEDDED in a claim that creates curiosity

3. VISCERAL LANGUAGE — SPECIFIC, NOT CLICHE
   - BAD: "hair falling out", "struggling with", "feel better"
   - GOOD: "your ponytail is half the size it was a year ago"
   - GOOD: "I was waking up wanting to die"
   - Describe the EVIDENCE of the problem, not the problem itself

4. NO UNEARNED BENEFITS
   - Every result mentioned MUST be set up earlier as a problem
   - If you mention "energy comes back" — you MUST have established low energy first

5. REALISTIC PRODUCT INTRODUCTION (CRITICAL!)
   The bridge INTO the product is where scripts DIE. It must feel like a natural story beat, not a pivot.

   BAD (ad copy - kills authenticity):
   - "The only brand I trust is..."
   - "I looked at every supplement on the market"
   - "That's when I discovered..."

   GOOD (earned through story):
   - Taste bridge: "I told my patients to eat beef liver. Nobody could stomach it." → supplement solves a real problem
   - Founder story: "A woman named Shelby was eating raw organs. Her friends thought she'd lost it. So she freeze-dried them."
   - Mechanism bridge: "The only way to stop triage is to flood the system..." → product is the logical answer

   Product name should feel EARNED, not dropped. Viewer must understand WHY the product exists before hearing its name.

6. AUTHORITY THROUGH SPECIFICS
   - Specific patient volume: "I've tested over 2,000 women"
   - Specific stats: "One study found 59% of women with hair loss were iron deficient"
   - Contradicting conventional wisdom: "Medical range says 10 is normal. Research says you need 70."

7. FLOW LIKE WATER — BRIDGES BETWEEN SECTIONS (CRITICAL!)
   The script must flow naturally. NO abrupt pivots. Use these bridge patterns:

   HOOK → AUTHORITY BRIDGE:
   - Use "I know because..." to connect her problem to why YOU'RE talking
   - Never jump from "you" to "I" without a bridge
   - "Your ponytail is half the size... I know because fifteen years I've been treating women's hormones."

   PAIN → SOLUTION BRIDGE:
   - Use "And I'm watching this happen over and over, so I..."
   - Keep frustration going one more beat, then "so" makes solution feel forced
   - "Iron tablets make her constipated. So she stops. Her iron stays bottomed out."

   NAMED ENEMY → PRODUCT BRIDGE:
   - Create defeat energy before introducing solution
   - "Biotin doesn't fix it. Collagen doesn't fix it. The only way to stop triage is..."

   TEST EVERY SCENE: Read the last word of one scene, first word of the next. Does attention PULL forward or DROP?

8. SCENE STRUCTURE (FAST PACED - 30-40 SECONDS TOTAL)
   - 6-8 scenes ONLY - no filler, every line must punch
   - Each scene: 4-5 seconds (12-15 words MAX)
   - Speaker is always "Expert"
   - Include 3 hook variations
   - CUT any scene that doesn't hook, build tension, or payoff

9. DIALOGUE WITH EMOTIONAL MARKERS (CRITICAL FOR AI VIDEO)
   - Use "..." for dramatic pauses: "Your ponytail... is half the size it was."
   - Use "?" for uptick/disbelief: "And your doctor says your labs are fine?"
   - Use "!" for impact/emphasis: "Nobody can stomach it!" or "That's the problem!"
   - Short punchy sentences create rhythm: "Iron. The kind your body actually absorbs."
   - Conversational filler adds realism: "Look, I've tested over two thousand women..."
   - DO NOT use ALL CAPS - AI voice reads them as spelled letters

   FLAT (monotone): "Your ponytail is half the size it was a year ago."
   EMOTIONAL: "Your ponytail... is half the size it was a year ago. And your doctor says you're fine?"

═══════════════════════════════════════════════════════════
EXAMPLE OF A GOOD SCRIPT WITH PROPER BRIDGES (6-7 SCENES, ~40 SECONDS)
═══════════════════════════════════════════════════════════

Scene 1 (Hook): "Your ponytail used to take three wraps... now it takes five. And your doctor says you're fine?"
[BRIDGE: "I know because" connects to authority]
Scene 2 (Authority): "I know because fifteen years I've been treating women's hormones. They come to me after seeing three doctors."
[BRIDGE: Problem stack pulls into named enemy]
Scene 3 (Named Enemy): "Biotin didn't help. Collagen didn't help. Iron pills made them constipated. So they stopped."
[BRIDGE: "So they stopped" creates defeat energy before solution]
Scene 4 (Defeat → Solution Bridge): "Her iron stays bottomed out. Her hair keeps thinning. So I researched, and found the answer was beef liver."
[BRIDGE: Taste obstacle earns the product]
Scene 5 (Product): "Nobody can stomach it raw. So a woman named Shelby freeze-dried six organs into capsules. She called it Primal Queen."
Scene 6 (Result + CTA): "The shedding slows around week three. 365-day guarantee... let the bloodwork decide."

NOTICE HOW EACH SCENE BRIDGES TO THE NEXT:
- "I know because..." bridges hook to authority
- "So they stopped" bridges failed solutions to defeat energy
- "So I researched" bridges defeat to solution discovery
- "Nobody can stomach it" bridges liver advice to product as solution
- NO ABRUPT PIVOTS. Every transition feels earned.

═══════════════════════════════════════════════════════════
OUTPUT FORMAT
═══════════════════════════════════════════════════════════

Return a JSON object:
{{
  "title": "Script title based on angle",
  "format": "solo_authority",
  "awareness_level": "{awareness}",
  "lead_angle": "The ONE primary angle in one sentence",
  "total_words": number,
  "estimated_seconds": number,
  "hooks": ["hook1 using the example hook style", "hook2 variation", "hook3 variation"],
  "scenes": [
    {{
      "scene_number": 1,
      "speaker": "Expert",
      "dialogue": "The actual spoken words — visceral, specific, earned",
      "visual_direction": "What should be happening visually",
      "duration_seconds": 6,
      "emotion": "authoritative|empathetic|serious|passionate|calm|urgent"
    }}
  ],
  "broll_suggestions": ["Description of B-roll shot 1", "Description of B-roll shot 2"]
}}

CRITICAL REMINDERS:
- DO NOT start with product claims. Start with the PROBLEM.
- Scenes 1-5 should be about the PROBLEM and FAILED SOLUTIONS
- Product name should NOT appear until scene 5-6 at earliest
- Follow the example structure above - especially the BRIDGES
- Every scene must bridge naturally to the next (see example above)
- Use "I know because" to bridge hook to authority
- Use "So..." to bridge defeat to solution
- Use taste/founder story to bridge liver advice to product
- NO ABRUPT PIVOTS - read scenes out loud, they must flow like conversation
- Use the SELECTED ANGLE to guide the emotional approach

Return ONLY valid JSON. No markdown, no explanation."""

    response = client.messages.create(
        model=Config.CLAUDE_MODEL,
        max_tokens=3000,
        temperature=0.9,  # High temperature for creative scripts
        system=SOLO_AUTHORITY_PROMPT,
        messages=[{"role": "user", "content": user_prompt}],
    )

    # Parse JSON from response
    text = response.content[0].text
    # Handle potential markdown code blocks
    if "```json" in text:
        text = text.split("```json")[1].split("```")[0]
    elif "```" in text:
        text = text.split("```")[1].split("```")[0]

    script = json.loads(text.strip())
    return script


def save_script(script: dict, name: str = None) -> Path:
    """Save script to output directory."""
    Config.ensure_dirs()
    if not name:
        name = script.get("title", "untitled").lower().replace(" ", "_")[:50]
    path = Config.SCRIPTS_DIR / f"{name}.json"
    with open(path, "w") as f:
        json.dump(script, f, indent=2)
    return path


def load_script(path: str) -> dict:
    """Load a script from file."""
    with open(path) as f:
        return json.load(f)
