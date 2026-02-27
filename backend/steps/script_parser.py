"""Script parser for Word/PDF documents with marked sections.

Parses documents with [SECTION] markers to extract creator specs and dialogue.
"""

import re
from pathlib import Path
from typing import Union, List, Dict
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import Config


def detect_emotion_from_dialogue(dialogue: str, speaker: str = "Expert", role: str = None) -> str:
    """Analyze dialogue content to determine the appropriate emotion.

    Uses keyword patterns, punctuation, and semantic cues to detect emotion.
    Returns one of: passionate, skeptical, confident, frustrated, curious,
    surprised, authoritative, urgent, serious, revealing, defensive, aggressive
    """
    text = dialogue.lower()

    # Punctuation-based signals
    has_question = "?" in dialogue
    has_exclamation = "!" in dialogue
    has_ellipsis = "..." in dialogue

    # Count emotional indicators
    scores = {
        "frustrated": 0,
        "skeptical": 0,
        "passionate": 0,
        "confident": 0,
        "curious": 0,
        "surprised": 0,
        "authoritative": 0,
        "urgent": 0,
        "serious": 0,
        "revealing": 0,
        "defensive": 0,
        "aggressive": 0,
    }

    # Frustrated indicators
    frustrated_patterns = [
        r"\bcan't believe\b", r"\bseriously\b", r"\bridiculous\b", r"\babsurd\b",
        r"\bwhy (won't|don't|can't)\b", r"\bfrustrat", r"\bsick of\b", r"\btired of\b",
        r"\benough\b", r"\bcome on\b", r"\bwhat\?\!?\b", r"\byet (another|again)\b",
        r"\bstill\b.*\bnot\b", r"\bnot working\b", r"\bdoesn't work\b",
        r"\bwasted\b", r"\bmoney down\b", r"\bthrow(n|ing)? away\b",
    ]
    for pattern in frustrated_patterns:
        if re.search(pattern, text):
            scores["frustrated"] += 2

    # Skeptical indicators
    skeptical_patterns = [
        r"\breally\?\b", r"\bsure about\b", r"\bdoubt\b", r"\bskeptical\b",
        r"\bprove\b", r"\bevidence\b", r"\bwhere'?s the\b", r"\bshow me\b",
        r"\bbut (wait|hold on)\b", r"\bhow (do|can) (you|we) know\b",
        r"\bso you'?re (saying|telling)\b", r"\blet me get this\b",
        r"\bhear me out\b", r"\bi'?m not (so )?sure\b",
    ]
    for pattern in skeptical_patterns:
        if re.search(pattern, text):
            scores["skeptical"] += 2

    # Passionate/excited indicators
    passionate_patterns = [
        r"\bamazing\b", r"\bincredible\b", r"\blove\b", r"\bchanged my life\b",
        r"\bgame.?changer\b", r"\bblew my mind\b", r"\bfinally\b", r"\bat last\b",
        r"\bthis is (it|the one)\b", r"\bexactly what\b", r"\byes\!?\b",
        r"\babsolutely\b", r"\bperfect\b", r"\bwow\b",
    ]
    for pattern in passionate_patterns:
        if re.search(pattern, text):
            scores["passionate"] += 2

    # Confident indicators
    confident_patterns = [
        r"\bi (know|guarantee|promise)\b", r"\btrust me\b", r"\b100%\b",
        r"\bwithout (a )?doubt\b", r"\bno question\b", r"\bdefinitely\b",
        r"\bfact (is|of the matter)\b", r"\bhere'?s (the thing|what)\b",
        r"\bthe truth is\b", r"\blet me tell you\b", r"\bbelieve me\b",
    ]
    for pattern in confident_patterns:
        if re.search(pattern, text):
            scores["confident"] += 2

    # Curious indicators
    curious_patterns = [
        r"\bwonder\b", r"\bwhat if\b", r"\bhow (does|do|would|could)\b",
        r"\bwhy (does|do|is|are|would)\b", r"\binteresting\b", r"\bfascinating\b",
        r"\btell me (more|about)\b", r"\bwhat'?s\b.*\b(mean|about|like)\b",
    ]
    for pattern in curious_patterns:
        if re.search(pattern, text):
            scores["curious"] += 2

    # Surprised indicators
    surprised_patterns = [
        r"\bwait,?\s*(what|really)\b", r"\bno way\b", r"\bare you (serious|kidding)\b",
        r"\bi (can'?t|couldn'?t) believe\b", r"\bshocked\b", r"\bstunned\b",
        r"\bdidn'?t (know|expect|see)\b", r"\bturns out\b", r"\bsurpris",
        r"\bwhat\!+\b", r"\bhold on\b",
    ]
    for pattern in surprised_patterns:
        if re.search(pattern, text):
            scores["surprised"] += 2

    # Authoritative indicators
    authoritative_patterns = [
        r"\bstudies (show|prove|found)\b", r"\bresearch (shows|indicates)\b",
        r"\bdata (shows|proves)\b", r"\b\d+%\b", r"\baccording to\b",
        r"\bscientifically\b", r"\bclinical(ly)?\b", r"\bproven\b",
        r"\bexperts?\b", r"\bdoctors?\b", r"\bmedical\b", r"\bpublished\b",
        r"\bi'?ve (seen|treated|worked with)\b.*\b(patients?|women|people|clients?)\b",
        r"\b\d+ years?\b", r"\bin my (practice|experience)\b",
    ]
    for pattern in authoritative_patterns:
        if re.search(pattern, text):
            scores["authoritative"] += 2

    # Urgent indicators
    urgent_patterns = [
        r"\bright now\b", r"\bimmediately\b", r"\bdon'?t wait\b", r"\bbefore it'?s too late\b",
        r"\bneed to\b", r"\bhave to\b", r"\bmust\b", r"\bcrucial\b", r"\bcritical\b",
        r"\btime.?sensitive\b", r"\btoday\b", r"\bnow\b", r"\blisten\b",
        r"\bpay attention\b", r"\bthis is important\b",
    ]
    for pattern in urgent_patterns:
        if re.search(pattern, text):
            scores["urgent"] += 2

    # Serious/grave indicators
    serious_patterns = [
        r"\bdanger(ous)?\b", r"\brisk\b", r"\bharm\b", r"\bdamage\b",
        r"\bkilling\b", r"\bdying\b", r"\bdeath\b", r"\bsuffering\b",
        r"\bproblem is\b", r"\bissue is\b", r"\bthe truth\b", r"\bhonestly\b",
        r"\bno joke\b", r"\bi'?m (not|being) serious\b", r"\blook\b",
    ]
    for pattern in serious_patterns:
        if re.search(pattern, text):
            scores["serious"] += 2

    # Revealing indicators
    revealing_patterns = [
        r"\bsecret\b", r"\bno one tells you\b", r"\bhere'?s what they don'?t\b",
        r"\bthe real reason\b", r"\bwhat (they|doctors?) (don'?t|won'?t)\b",
        r"\bhidden\b", r"\btruth is\b", r"\bi discovered\b", r"\bfound out\b",
        r"\bturns out\b", r"\bactually\b", r"\bin fact\b",
    ]
    for pattern in revealing_patterns:
        if re.search(pattern, text):
            scores["revealing"] += 2

    # Defensive indicators (for debate host defending position)
    defensive_patterns = [
        r"\bbut (wait|that'?s not)\b", r"\bactually,?\s*(that'?s|it'?s)\b",
        r"\blet me explain\b", r"\byou'?re (missing|ignoring)\b",
        r"\bthat'?s not (what|how|true)\b", r"\bi never said\b",
        r"\bhold on\b", r"\bwait a (minute|second)\b",
    ]
    for pattern in defensive_patterns:
        if re.search(pattern, text):
            scores["defensive"] += 2

    # Aggressive indicators (for debate challenger)
    aggressive_patterns = [
        r"\bwrong\b", r"\blie\b", r"\blying\b", r"\bbs\b", r"\bnonsense\b",
        r"\bprove it\b", r"\bshow me\b", r"\bthat'?s (ridiculous|absurd)\b",
        r"\bstop\b", r"\benough\b", r"\bcome on\b",
    ]
    for pattern in aggressive_patterns:
        if re.search(pattern, text):
            scores["aggressive"] += 2

    # Punctuation modifiers
    if has_question and not has_exclamation:
        scores["curious"] += 1
        scores["skeptical"] += 1
    if has_exclamation:
        scores["passionate"] += 1
        scores["frustrated"] += 1
        scores["urgent"] += 1
    if has_ellipsis:
        scores["revealing"] += 1
        scores["serious"] += 1

    # Role-based adjustments for debate format
    if role == "guest":  # Challenger is more likely to be skeptical/aggressive
        scores["skeptical"] += 1
        scores["aggressive"] += 1
    elif role == "host":  # Host is more likely to be defensive/authoritative
        scores["defensive"] += 1
        scores["authoritative"] += 1

    # Find the highest scoring emotion
    best_emotion = max(scores, key=scores.get)

    # If no clear winner (score of 0), use defaults based on content
    if scores[best_emotion] == 0:
        if has_question:
            return "curious"
        elif has_exclamation:
            return "passionate"
        else:
            return "confident"

    return best_emotion


def parse_word_document(file_path: Path) -> str:
    """Extract raw text from .docx file, including tables."""
    from docx import Document

    doc = Document(file_path)
    all_text = []

    # Extract paragraphs
    for para in doc.paragraphs:
        text = para.text.strip()
        if text:
            all_text.append(text)

    # Extract text from tables (important for scripts in table format)
    # Each cell gets its own line to preserve HOST:/DR: separation
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                # Get paragraphs within the cell to preserve internal line breaks
                for para in cell.paragraphs:
                    cell_text = para.text.strip()
                    if cell_text:
                        all_text.append(cell_text)

    return "\n\n".join(all_text)


def parse_pdf_document(file_path: Path) -> str:
    """Extract raw text from .pdf file."""
    import pdfplumber

    text_parts = []

    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text.strip())

    return "\n\n".join(text_parts)


def parse_document(file_path: Path) -> str:
    """Parse document based on file extension."""
    file_path = Path(file_path)
    suffix = file_path.suffix.lower()

    if suffix == ".docx":
        return parse_word_document(file_path)
    elif suffix == ".pdf":
        return parse_pdf_document(file_path)
    elif suffix == ".txt":
        return file_path.read_text()
    else:
        raise ValueError(f"Unsupported file type: {suffix}")


def parse_single_creator(creator_text: str, creator_id: str = "creator_1") -> dict:
    """Parse a single creator description into structured spec.

    Returns dict with: id, gender, age, hair, clothing, ethnicity, expression, etc.
    """
    spec = {
        "id": creator_id,
        "gender": "female",
        "age": "mid 30s",
        "hair": "",
        "clothing": "",
        "ethnicity": "",
        "expression": "warm and approachable",
        "raw_description": creator_text.strip(),
    }

    text = creator_text.lower().strip()

    # Extract gender - check for male indicators first
    if "guy" in text or ("man" in text and "woman" not in text):
        spec["gender"] = "male"
    elif "male" in text and "female" not in text:
        spec["gender"] = "male"
    elif "female" in text or "woman" in text or "lady" in text:
        spec["gender"] = "female"
    elif "he " in text or "him" in text or "his " in text:
        spec["gender"] = "male"

    # Extract age patterns
    age_patterns = [
        r"(\d+)s",  # "30s"
        r"mid[- ]?(\d+)s",  # "mid-30s"
        r"early[- ]?(\d+)s",  # "early 30s"
        r"late[- ]?(\d+)s",  # "late 30s"
        r"(\d+)[- ]year[s]?[- ]old",  # "30 years old"
        r"age[d]?[: ]+(\d+)",  # "age: 35"
    ]

    for pattern in age_patterns:
        match = re.search(pattern, text)
        if match:
            full_match = re.search(r"((?:mid|early|late)[- ]?\d+s|\d+s|\d+[- ]?years?[- ]?old)", text)
            if full_match:
                spec["age"] = full_match.group(1).replace("-", " ")
            break

    # Extract hair description
    hair_patterns = [
        r"hair[: ]+([^,.]+)",
        r"([a-z]+ (?:blonde|brunette|brown|black|red|auburn|gray|grey|white) hair[^,.]*)",
        r"((?:blonde|brunette|brown|black|red|auburn|gray|grey|white)[^,.]*hair[^,.]*)",
        r"hair (receding|balding|thinning)",
    ]

    for pattern in hair_patterns:
        match = re.search(pattern, text)
        if match:
            spec["hair"] = match.group(1).strip() if match.lastindex else match.group(0).strip()
            break

    # Extract clothing
    clothing_keywords = ["wearing", "dressed in", "dressed smart", "clothing:", "outfit:"]
    for keyword in clothing_keywords:
        if keyword in text:
            idx = text.find(keyword)
            end_idx = text.find(".", idx)
            if end_idx == -1:
                end_idx = text.find(",", idx)
            if end_idx == -1:
                end_idx = len(text)
            clothing_desc = text[idx:end_idx].replace(keyword, "").strip()
            # Clean up negations and trailing words (handle typos like "ins" for "in")
            clothing_desc = re.sub(r"not\s+in[s]?\s+\w+", "", clothing_desc).strip()
            clothing_desc = re.sub(r"\b(too|also|as well)\b", "", clothing_desc).strip()
            # Remove "similar" references
            clothing_desc = re.sub(r"similar\s+\w+\s+to\s+\w+\s*\w*", "", clothing_desc).strip()
            # If it's just "smart" or empty after cleanup, use full description
            if clothing_desc and clothing_desc not in ["too", "also", "as well", "but", ""]:
                spec["clothing"] = clothing_desc
            elif "smart" in keyword or "smart" in text:
                spec["clothing"] = "smart professional attire"
            break

    # Only set scrubs if explicitly wearing them (not "not in scrubs")
    if "scrubs" in text and "not" not in text and "don't" not in text:
        spec["clothing"] = "medical scrubs"

    # Extract ethnicity
    ethnicity_terms = [
        "korean", "chinese", "japanese", "asian",
        "caucasian", "african american", "black", "hispanic",
        "latina", "latino", "middle eastern", "indian", "mixed race",
        "white", "european", "east asian", "south asian"
    ]
    for term in ethnicity_terms:
        if term in text:
            spec["ethnicity"] = term
            break

    # Extract role/type
    role_terms = ["doctor", "expert", "host", "guest", "biohacker", "authority"]
    for term in role_terms:
        if term in text:
            spec["role"] = term
            break

    # Extract expression/demeanor
    expression_terms = [
        "warm", "friendly", "confident", "professional", "approachable",
        "serious", "energetic", "calm", "authoritative", "empathetic",
        "relatable"
    ]
    found_expressions = [term for term in expression_terms if term in text]
    if found_expressions:
        spec["expression"] = " and ".join(found_expressions[:2])

    return spec


def parse_creator_description(creator_text: str) -> Union[Dict, List]:
    """Parse creator description(s) into structured spec(s).

    Handles both single creator and multiple creators (podcast format).

    Expected formats:
    Single: Female, mid-30s, warm honey blonde hair...

    Multiple (podcast):
    Person one: Korean doctor. Female. Early 50s.
    Person two: White male, early 30s, biohacker type.

    Two-person stage (natural language):
    One guy looking similar to this...
    And a black woman founder in her early 40s...

    Returns: Single dict for one creator, or list of dicts for multiple.
    """
    text = creator_text.strip()

    # Remove "Creator Style:" header if present
    text = re.sub(r"^creator\s*style[:\s]*", "", text, flags=re.IGNORECASE).strip()

    # Remove content after certain markers (these aren't part of creator descriptions)
    stop_markers = [
        r"\n\s*reference\s*video[:\s]",
        r"\n\s*accent[:\s]",
        r"\n\s*editing\s*style[:\s]",
        r"\n\s*notes?[:\s]",
        r"\n\s*script[:\s]",
        r"\n\s*HOST[:\s]",
        r"\n\s*DR[:\s]",
        r"\n\s*HER[:\s]",
        r"\n\s*HIM[:\s]",
    ]
    for marker in stop_markers:
        match = re.search(marker, text, re.IGNORECASE)
        if match:
            text = text[:match.start()].strip()

    # Check for multiple creators pattern
    multi_patterns = [
        r"person\s*(one|1|two|2|three|3)[:\s]",
        r"creator\s*(one|1|two|2|three|3)[:\s]",
        r"host[:\s].*guest[:\s]",
        r"speaker\s*(one|1|two|2)[:\s]",
        # Natural language two-person patterns (stage VSL)
        r"one\s+(?:guy|man|woman|person).+(?:and\s+a|another)",
        r"(?:guy|man|male).+(?:woman|female|lady)",
        # Debate format: "Two black women Jada and Lakeisha"
        r"two\s+(?:\w+\s+)?(?:women|men|people)\s+\w+\s+and\s+\w+",
    ]

    is_multi = any(re.search(p, text, re.IGNORECASE) for p in multi_patterns)

    # Also check for "And a" pattern which often indicates a second person
    if not is_multi and re.search(r"\band\s+a\s+(?:black|white|asian|male|female|man|woman|guy)", text, re.IGNORECASE):
        is_multi = True

    # Check for debate format: "Two [ethnicity] women Name1 and Name2"
    debate_match = re.search(
        r"two\s+(\w+)?\s*(women|men|people)\s+(\w+)\s+and\s+(\w+)",
        text, re.IGNORECASE
    )
    if debate_match:
        is_multi = True

    if is_multi:
        # Parse multiple creators
        creators = []

        # Try to split by "Person one:", "Person two:", etc.
        # Use a capturing pattern to get the content after each marker
        person_matches = list(re.finditer(
            r"person\s*(?:one|1|two|2|three|3)[:\s]+",
            text,
            flags=re.IGNORECASE
        ))

        for i, match in enumerate(person_matches):
            start = match.end()
            # End at the next person marker or end of text
            if i + 1 < len(person_matches):
                end = person_matches[i + 1].start()
            else:
                end = len(text)

            part = text[start:end].strip()
            if part:
                creator_id = f"person_{i+1}"
                creator = parse_single_creator(part, creator_id)
                creators.append(creator)

        # If we didn't find any with that pattern, try host/guest
        if not creators:
            if "host:" in text.lower():
                host_match = re.search(r"host[:\s]+(.+?)(?:guest[:\s]|$)", text, re.IGNORECASE | re.DOTALL)
                if host_match:
                    creators.append(parse_single_creator(host_match.group(1), "host"))

            if "guest:" in text.lower():
                guest_match = re.search(r"guest[:\s]+(.+?)$", text, re.IGNORECASE | re.DOTALL)
                if guest_match:
                    creators.append(parse_single_creator(guest_match.group(1), "guest"))

        # If still no creators, try natural language two-person pattern
        # "One guy... And a black woman..."
        if not creators:
            # Split on "And a" or similar connectors
            and_split = re.split(r"\band\s+a\s+", text, flags=re.IGNORECASE)
            if len(and_split) >= 2:
                # First person (before "And a")
                first_desc = and_split[0].strip()
                if first_desc:
                    creator1 = parse_single_creator(first_desc, "him")
                    # Check if it's a man
                    if any(word in first_desc.lower() for word in ["guy", "man", "male", "he"]):
                        creator1["id"] = "him"
                    else:
                        creator1["id"] = "her"
                    creators.append(creator1)

                # Second person (after "And a")
                second_desc = and_split[1].strip()
                if second_desc:
                    creator2 = parse_single_creator(second_desc, "her")
                    # Check if it's a woman
                    if any(word in second_desc.lower() for word in ["woman", "female", "lady", "she"]):
                        creator2["id"] = "her"
                    else:
                        creator2["id"] = "him"
                    creators.append(creator2)

        # Try debate format: "Two black women Jada and Lakeisha"
        # followed by "Name - description" lines
        if not creators:
            debate_match = re.search(
                r"two\s+(\w+)?\s*(women|men|people)\s+(\w+)\s+and\s+(\w+)",
                text, re.IGNORECASE
            )
            if debate_match:
                ethnicity = debate_match.group(1) or ""
                gender_word = debate_match.group(2).lower()
                name1 = debate_match.group(3).strip()
                name2 = debate_match.group(4).strip()

                # Determine gender from "women"/"men"
                gender = "female" if "women" in gender_word else "male" if "men" in gender_word else ""

                # Look for "Name - description" lines for each person
                # Use fuzzy matching to handle spelling variations (e.g., Lakeisha vs Lakiesha)
                name1_desc = ""
                name2_desc = ""

                # Try exact match first, then fuzzy match
                for name, desc_holder in [(name1, "name1_desc"), (name2, "name2_desc")]:
                    # Exact match
                    pattern = rf"{name}\s*[-–:]\s*(.+?)(?=\n|$)"
                    match = re.search(pattern, text, re.IGNORECASE)
                    if match:
                        if desc_holder == "name1_desc":
                            name1_desc = match.group(1).strip()
                        else:
                            name2_desc = match.group(1).strip()
                    else:
                        # Fuzzy match: allow 1-2 character differences
                        # Build a pattern that allows optional/swapped vowels
                        fuzzy_name = ""
                        for c in name.lower():
                            if c in "aeiou":
                                fuzzy_name += "[aeiou]?"  # vowels are optional/interchangeable
                            else:
                                fuzzy_name += c
                        fuzzy_pattern = rf"{fuzzy_name}\s*[-–:]\s*(.+?)(?=\n|$)"
                        fuzzy_match = re.search(fuzzy_pattern, text, re.IGNORECASE)
                        if fuzzy_match:
                            if desc_holder == "name1_desc":
                                name1_desc = fuzzy_match.group(1).strip()
                            else:
                                name2_desc = fuzzy_match.group(1).strip()

                # Create creator specs for each person
                creator1 = {
                    "id": name1.lower(),
                    "name": name1.title(),
                    "gender": gender,
                    "age": "",
                    "hair": "",
                    "clothing": "",
                    "ethnicity": ethnicity.lower() if ethnicity else "",
                    "expression": "",
                    "raw_description": f"{name1}: {name1_desc}" if name1_desc else name1,
                }

                creator2 = {
                    "id": name2.lower(),
                    "name": name2.title(),
                    "gender": gender,
                    "age": "",
                    "hair": "",
                    "clothing": "",
                    "ethnicity": ethnicity.lower() if ethnicity else "",
                    "expression": "",
                    "raw_description": f"{name2}: {name2_desc}" if name2_desc else name2,
                }

                # Extract age if present (e.g., "Both aged mid 30's")
                age_match = re.search(r"both\s+aged?\s+([\w\s']+)", text, re.IGNORECASE)
                if age_match:
                    age = age_match.group(1).strip().replace("'s", "s")
                    creator1["age"] = age
                    creator2["age"] = age

                # Extract narrative style for expression
                style_match = re.search(r"narrative\s*style[:\s]*(.+?)(?=\n|$)", text, re.IGNORECASE)
                if style_match:
                    style = style_match.group(1).strip()
                    # Parse expressions for each character from narrative
                    if name1.lower() in style.lower():
                        expr_match = re.search(rf"{name1}\s+(.+?)(?:,|{name2}|$)", style, re.IGNORECASE)
                        if expr_match:
                            creator1["expression"] = expr_match.group(1).strip()
                    if name2.lower() in style.lower():
                        expr_match = re.search(rf"{name2}\s+(.+?)(?:,|$)", style, re.IGNORECASE)
                        if expr_match:
                            creator2["expression"] = expr_match.group(1).strip()

                creators = [creator1, creator2]

        if creators:
            return creators

    # Single creator - return as before (dict, not list)
    return parse_single_creator(text, "creator_1")


def parse_speaker_dialogue(dialogue_text: str) -> list[dict]:
    """Parse speaker-based dialogue (HOST:, DR:, HER:, HIM:, JADA:, etc.) into scenes.

    Format:
    HOST: I tested spermidine for 6 months. Nothing happened.
    DR: What dose were you taking?
    HOST: 1mg. That's what was on the label.

    Also handles:
    HER: Two years ago I flew to Seoul...
    HIM: She walked into my clinic...

    Debate format with custom names:
    JADA: When was the last Ambi made a difference...
    LAKEISHA: Maybe their skin responds differently?

    Also handles inline markers like:
    "Some text HOST: more text DR: even more"
    """
    # First, normalize the text by splitting on speaker markers
    # This handles cases where NAME: appears inline
    # Generic pattern: any UPPERCASE word followed by colon
    speaker_markers = r'([A-Z][A-Z]+:)'

    # Insert newlines before speaker markers so they're on their own lines
    normalized = re.sub(speaker_markers, r'\n\1', dialogue_text)

    scenes = []
    lines = normalized.strip().split("\n")

    # Generic pattern: any uppercase word(s) followed by colon
    speaker_pattern = r"^([A-Z][A-Z\s]*)[:\s]+(.*)$"

    current_speaker = None
    current_dialogue = []
    scene_num = 0

    # Map known speaker labels to friendly names (custom names use Title case)
    speaker_map = {
        "HOST": "Host",
        "DR": "Doctor",
        "DOCTOR": "Doctor",
        "GUEST": "Guest",
        "EXPERT": "Expert",
        "INTERVIEWER": "Interviewer",
        "PERSON ONE": "Person 1",
        "PERSON TWO": "Person 2",
        "PERSON 1": "Person 1",
        "PERSON 2": "Person 2",
        "HER": "Her",
        "HIM": "Him",
        "SHE": "Her",
        "HE": "Him",
    }

    # Patterns to skip (not actual dialogue - editor notes, B-roll instructions, etc.)
    skip_patterns = [
        r'^\[.*\]$',  # Stage directions like [crowd make a noise]
        r'^add\s+\w+',  # "Add heated debate"
        r'^use\s+(some|diff|the)',  # "Use some 50/50 split"
        r'^show\s+',  # "show a crowd reaction"
        r'^then\s+start',  # "Then start from"
        r'^start\s+from',  # "Start from hook"
        r'^hook\s*\d',  # "Hook 1", "Hook 2"
        r'^b\s*roll',  # "B roll images"
        r'^this\s+caption',  # "this caption style"
        r'^editor\s*note',  # "Editor Note"
        r'^hook\s*variants',  # "Hook variants"
        r'^for\s*creator',  # "For Creator/Avatar"
        r'^breaking\s*news',  # "Breaking news"
        r'^\d+\s*star',  # "5 star reviews"
        r'^ambi\s*(product|reviews)',
        r'^seora\s*product',
        r'^cinical|clinical\s*studies',
    ]

    # False positive speaker patterns to skip (section headers that look like speakers)
    # These match uppercase words followed by colon but aren't dialogue speakers
    false_speaker_patterns = [
        r'^NARRATIVE\s*STYLE:',
        r'^FORMAT:',
        r'^CONCEPT:',
        r'^WHY\s*THIS\s*WILL\s*WORK:',
        r'^HYPOTHESIS:',
        r'^EDITOR\s*NOTE:',
        r'^HOOK\s*\d*:',
        r'^B\s*ROLL:',
        r'^ITEMS\s*NEEDED:',
        r'^ATTIRE:',
        r'^SETTING:',
        r'^CLIENT\s*NAME:',
        r'^WEBSITE:',
        r'^VIDEO\s*REFERENCE:',
        r'^BRIEF:',
        r'^CREATOR\s*NEEDED:',
    ]

    for line in lines:
        line = line.strip()
        if not line:
            continue

        # Skip non-dialogue lines
        line_lower = line.lower()
        if any(re.match(pattern, line_lower) for pattern in skip_patterns):
            continue

        match = re.match(speaker_pattern, line)
        # Skip false positive speakers (section headers)
        is_false_speaker = any(re.match(fp, line, re.IGNORECASE) for fp in false_speaker_patterns)

        if match and not is_false_speaker:
            # Save previous scene if exists
            if current_dialogue and current_speaker:
                scene_num += 1
                speaker_key = current_speaker.upper().strip()
                friendly_speaker = speaker_map.get(speaker_key, current_speaker.title())

                # Clean dialogue: remove stage directions
                dialogue_text = " ".join(current_dialogue).strip()
                dialogue_text = re.sub(r'\[.*?\]\s*', '', dialogue_text).strip()

                # Only add if we have actual dialogue
                if dialogue_text and len(dialogue_text) > 3:
                    scenes.append({
                        "scene_number": scene_num,
                        "dialogue": dialogue_text,
                        "speaker": friendly_speaker,
                        "emotion": detect_emotion_from_dialogue(dialogue_text, friendly_speaker),
                        "visual_direction": "",
                    })
                current_dialogue = []

            # Start new speaker
            current_speaker = match.group(1)
            dialogue = match.group(2).strip()
            if dialogue:
                current_dialogue.append(dialogue)
        else:
            # Continuation of current speaker's dialogue
            if current_speaker:
                current_dialogue.append(line)

    # Don't forget the last scene
    if current_dialogue and current_speaker:
        scene_num += 1
        speaker_key = current_speaker.upper().strip()
        friendly_speaker = speaker_map.get(speaker_key, current_speaker.title())

        # Clean dialogue: remove stage directions
        dialogue_text = " ".join(current_dialogue).strip()
        dialogue_text = re.sub(r'\[.*?\]\s*', '', dialogue_text).strip()

        if dialogue_text and len(dialogue_text) > 3:
            scenes.append({
                "scene_number": scene_num,
                "dialogue": dialogue_text,
                "speaker": friendly_speaker,
                "emotion": detect_emotion_from_dialogue(dialogue_text, friendly_speaker),
                "visual_direction": "",
            })

    return scenes


def parse_dialogue_section(dialogue_text: str) -> list[dict]:
    """Parse dialogue section into individual scenes.

    Expected formats:
    Scene 1: "Dialogue here..."
    Scene 2: "Next line..."

    OR speaker-based format:
    HOST: I tested spermidine for 6 months...
    DR: What dose were you taking?

    OR two-person stage format:
    HER: Two years ago I flew to Seoul...
    HIM: She walked into my clinic...

    OR debate format with custom names:
    JADA: When was the last Ambi made a difference...
    LAKEISHA: Maybe their skin just responds differently?

    OR just paragraphs separated by newlines.

    IMPORTANT: Each paragraph becomes its own scene - never merge short lines
    with adjacent content to preserve transitional dialogue.
    """
    scenes = []

    # First, check if this is a speaker-based format
    # Match: HOST:, DR:, HER:, HIM:, or any UPPERCASE_NAME: pattern (for debate scripts)
    lines = dialogue_text.strip().split("\n")
    # Generic pattern: any uppercase word(s) followed by colon and content
    speaker_pattern = r"^([A-Z][A-Z\s]*)[:\s]+(.+)"

    # False positive patterns (section headers that look like speakers)
    false_positive_patterns = [
        r'^NARRATIVE\s*STYLE:',
        r'^FORMAT:',
        r'^CONCEPT:',
        r'^WHY\s*THIS:',
        r'^HYPOTHESIS:',
        r'^EDITOR\s*NOTE:',
        r'^HOOK\s*\d*:',
        r'^B\s*ROLL:',
        r'^ITEMS:',
        r'^ATTIRE:',
        r'^SETTING:',
        r'^CLIENT:',
        r'^WEBSITE:',
        r'^VIDEO:',
        r'^BRIEF:',
        r'^CREATOR:',
        r'^BOTH:',  # "Both aged mid 30s"
    ]

    def is_real_speaker(line):
        """Check if a line is a real speaker, not a section header."""
        if not re.match(speaker_pattern, line):
            return False
        # Check it's not a false positive
        for fp in false_positive_patterns:
            if re.match(fp, line, re.IGNORECASE):
                return False
        return True

    has_speakers = any(is_real_speaker(line.strip()) for line in lines if line.strip())

    if has_speakers:
        return parse_speaker_dialogue(dialogue_text)

    # First try to split by double newlines (paragraphs)
    paragraphs = [p.strip() for p in re.split(r'\n\s*\n', dialogue_text) if p.strip()]

    # If that doesn't work well, split by single newlines
    if len(paragraphs) <= 1:
        paragraphs = [p.strip() for p in dialogue_text.split("\n") if p.strip()]

    # Filter out non-dialogue content (B-roll instructions, headers, creator descriptions, etc.)
    skip_patterns = [
        r'^b-roll[:\s]',
        r'^show[:\s]',
        r'^#',
        r'^\d+\s+[A-Z][a-z]+\s+[A-Z]',  # Table-like "1  Athlete struggling"
        r'^definition\s*/',
        r'^context',
        r'^media\s*upload',
        r'^google\s*drive',
        r'^please\s*ensure',
        r'^hook\s*\d',
        r'^for\s*hook',
        r'^make\s*everything',
        r'^bring\s*every',
        # Creator description patterns (shouldn't be in dialogue)
        r'^\d+\+?\s*year\s*old',  # "45+ YEAR OLD MAN"
        r'^it\'s\s*clear\s*that\s*this',  # "It's clear that this men takes care"
        r'^in\s*really\s*good\s*shape',
        r'^on\s*a\s*stage$',
        r'^for\s*creator',
        r'^items\s*needed',
        r'^editor\s*note',
        r'^n/a',
        # Editor/production instructions (not dialogue)
        r'^add\s+\w+',  # "Add heated debate", "Add music"
        r'^use\s+(some|diff|the)',  # "Use some 50/50 split", "Use diff colour"
        r'^start\s+from',  # "Start from hook 1"
        r'^then\s+start',  # "Then start from"
        r'^\[?show\s+',  # "[show a crowd reaction]"
        r'^this\s+caption',  # "this caption style"
        r'^cinical\s+studies',  # Typo: "Cinical studies"
        r'^clinical\s+studies',
        r'^\d+\s*star\s+',  # "5 star Seora reviews"
        r'^ambi\s+product',
        r'^ambi\s+reviews',
        r'^seora\s+product',
        # Creator character descriptions in dialogue
        r'^two\s+black\s+women',
        r'^both\s+aged',
        r'^crowd\s+is\s+',  # "Crowd is black women"
        r'^narrative\s+style',
        r'^format:\s*',
        r'^concept:\s*',
        r'^why\s+this\s+will\s+work',
        r'^lakiesha\s*-\s*the\s+one',  # Character description not dialogue
        r'^jada\s*-\s*the\s+one',
        r'^b\s*roll\s+images',  # "B roll images to use"
    ]

    filtered_paragraphs = []
    for para in paragraphs:
        para_lower = para.lower().strip()
        # Skip if matches any skip pattern
        if any(re.match(pattern, para_lower) for pattern in skip_patterns):
            continue
        # Skip if it looks like a table row (number followed by tab/spaces and text)
        if re.match(r'^\d+\s{2,}', para):
            continue
        # Skip very short non-dialogue lines (likely headers)
        if len(para) < 10 and not para.endswith('?') and not para.endswith('.'):
            continue
        filtered_paragraphs.append(para)

    # Now check for scene markers within paragraphs
    for para in filtered_paragraphs:
        # Check if this paragraph has a scene number prefix
        scene_match = re.match(r"(?:scene\s*)?(\d+)[:.]\s*(.+)", para, re.IGNORECASE | re.DOTALL)
        if scene_match:
            scene_num = int(scene_match.group(1))
            dialogue = scene_match.group(2).strip().strip('"')
        else:
            scene_num = len(scenes) + 1
            dialogue = para.strip().strip('"')

        # Skip empty dialogue
        if not dialogue:
            continue

        # Parse speaker name from dialogue (e.g., "JADA: When was the last...")
        speaker = "Expert"
        speaker_match = re.match(r'^([A-Z][A-Z\s]+?):\s*(.+)', dialogue, re.DOTALL)
        if speaker_match:
            speaker = speaker_match.group(1).strip().title()  # "JADA" -> "Jada"
            dialogue = speaker_match.group(2).strip()

        # Skip stage directions that are the entire dialogue (e.g., "[crowd make a noise]")
        if dialogue.startswith('[') and dialogue.endswith(']') and len(dialogue) < 100:
            continue

        # Clean up stage directions from dialogue but keep the text
        # e.g., "JADA: [Gets reviews up] Pull up the Ambi website" -> "Pull up the Ambi website"
        dialogue = re.sub(r'\[.*?\]\s*', '', dialogue).strip()

        # Skip if dialogue is now empty or too short
        if not dialogue or len(dialogue) < 5:
            continue

        scenes.append({
            "scene_number": scene_num,
            "dialogue": dialogue,
            "speaker": speaker,
            "emotion": detect_emotion_from_dialogue(dialogue, speaker),
            "visual_direction": "",
        })

    # Renumber scenes sequentially if needed
    for i, scene in enumerate(scenes):
        scene["scene_number"] = i + 1
        # Re-detect emotion in case dialogue was cleaned up
        if "emotion" not in scene or scene["emotion"] in ["authoritative", "passionate", "empathetic", "confident", "urgent", "revealing"]:
            scene["emotion"] = detect_emotion_from_dialogue(scene.get("dialogue", ""), scene.get("speaker", "Expert"))

    return scenes


def extract_dialogue_paragraphs(text: str) -> list[str]:
    """Extract dialogue paragraphs from raw script text.

    Filters out B-roll instructions, hooks that are duplicates, metadata, etc.
    Returns list of dialogue strings, one per paragraph/scene.
    """
    lines = text.split('\n')

    # Patterns to skip (non-dialogue content)
    skip_patterns = [
        r'^hook\s*\d',  # "Hook 1", "Hook 2"
        r'^for\s*hook',  # "For hook #1"
        r'^b-roll',
        r'^show[:\s]',
        r'^#\s',  # Markdown headers
        r'^\d+\s{2,}[A-Z]',  # Table rows like "1  Athlete struggling"
        r'^definition\s*/',
        r'^context',
        r'^media\s*upload',
        r'^google\s*drive',
        r'^please\s*ensure',
        r'^make\s*everything',
        r'^bring\s*every',
        r'^https?://',  # URLs
        r'^video\s*reference',
        r'^client\s*name',
        r'^website',
        r'^hypothesis',
        r'^concept',
        r'^why\s*this\s*will',
        r'^format',
        r'^avatar',
        r'^creator\s*needed',
        r'^items\s*needed',
        r'^attire',
        r'^setting',
        r'^editor\s*note',
        r'^brief',
        # Creator description patterns (shouldn't be in dialogue)
        r'^\d+\+?\s*year\s*old',  # "45+ YEAR OLD MAN"
        r'^it\'s\s*clear\s*that\s*this',  # "It's clear that this men takes care"
        r'^in\s*really\s*good\s*shape',
        r'^on\s*a\s*stage$',
        r'^for\s*creator',
        r'^n/a$',
        r'^sidekick',  # Brand names
        r'^angle\s*being\s*tested',
        r'^glp-1\s*users\s*especially',  # Hypothesis text
        r'^watch\s*this\s*first',
        r'^must\s*watch',
        r'^brief\s*explanation',
        r'^video\s*explanation',
        r'^frequently\s*asked',
        r'^q:',
        r'^a:',
        # Additional metadata patterns
        r'^awareness',
        r'^angle\s*[-–]',
        r'^mtrx_',  # Script IDs
        r'^primal\s*queen$',  # Brand names alone
        r'^animated\s*character',
        r'^competitive,',  # Character traits as standalone
        r'^female,\s*\d',  # Age descriptions "Female, 35-45"
        r'^like\s*your\s*running',  # Reference descriptions
        r'^0\s*\(ai',  # "0 (AI + voiceover)"
        r'^animated\s*avatar\s*running',  # Item lists
        r'^n/a\s*\(',  # "N/A (animated avatar)"
        r'^for\s*creator',
        r'^ai\s*mashup',
        r'^fe\s*\+\s*ai',  # "FE + AI Mashup"
        r'^visual\s*hook',  # B-roll descriptions
        r'^blood\s*cells\s*carry',
        r'^foot-strike\s*hemolysis\s*=',
        r'^iron\s*loss\s*through\s*sweat\s*=',
        r'^ferrous\s*sulfate\s*=',
        r'^ferritin\s*levels\s*climbing',
        r'^heme\s*iron\s*from\s*animal',
        r'^product\s*shot',
        r'^transformation\s*visual',
        r'^athlete\s*struggling',
        r'^3d\s*red\s*blood',
        r'^foot\s*striking\s*ground',
        r'^sweat\s*with\s*iron',
        r'^pill\s*bottle',
        r'^performance\s*data',
        r'^liver\s*with\s*\d',
        r'^pr\s*time\s*on',
        r'bottle,\s*athletic',  # "Primal Queen bottle, athletic context"
        # More metadata
        r'^video\s*explanation',
        r"^voice:\s*female",
        r'^animated\s*avatar\s*\w',  # "Animated avatar Running/lifting..."
        # Hypothesis/pitch lines
        r"^female\s*athletes\s*deplete",  # "Female athletes deplete iron 3 ways"
        r"^you're\s*not\s*overtraining",  # Hypothesis pitch
        r"running/lifting\s*footage",  # Item list fragment
        r"ferritin\s*level\s*graphics",  # Item list fragment
        r"primal\s*queen\s*bottle",  # B-roll description
        # Skip Hook 2 variants (alternative hooks)
        r"^female\s*athletes\s*lose\s*iron\s*three",  # Hook 2 variant
        # Debate script patterns
        r'^add\s+\w+',  # "Add heated debate", "Add music"
        r'^use\s+(some|diff|the)',  # "Use some 50/50 split", "Use diff colour"
        r'^start\s+from',  # "Start from hook 1"
        r'^then\s+start',  # "Then start from"
        r'^\[?show\s+',  # "[show a crowd reaction]"
        r'^this\s+caption',  # "this caption style"
        r'^cinical\s+studies',  # Typo: "Cinical studies"
        r'^clinical\s+studies',
        r'^\d+\s*star\s+',  # "5 star Seora reviews"
        r'^ambi\s+(product|reviews)',
        r'^seora\s+product',
        r'^two\s+black\s+women',
        r'^both\s+aged',
        r'^crowd\s+is\s+',  # "Crowd is black women"
        r'^narrative\s+style',
        r'^lakiesha\s*-\s*the\s+one',  # Character description not dialogue
        r'^jada\s*-\s*the\s+one',
        r'^\[crowd\s+',  # Stage directions for crowd
        r'^breaking\s+news',  # Hook 2 news report style
        r'^b\s*roll\s+images',  # "B roll images to use"
        # Editor notes (not dialogue content)
        r'^hook\s*variants?$',  # "Hook variants" header
        r'^organic\s*style',  # "Organic style editing"
        r'^don\'?t\s*add',  # "Don't add a cta"
        r'^use\s*small',  # "Use small pop images"
        r'^no\s*cta',  # "no CTA"
        r'^caption\s*style',  # "caption style"
        r'b\s*roll\s*should',  # "b roll should be in image format"
        r'^pop\s*images',  # "pop images"
        r'^use\s*b\s*roll',  # "use b roll"
        r'^editing\s*style',  # "editing style"
        r'^no\s*text\s*overlay',  # "no text overlay"
    ]

    # Patterns that indicate dialogue content (first-person, direct address, etc.)
    dialogue_indicators = [
        r"^you('re|r|'ve|'ll|\s)",  # "You're", "You need", etc.
        r"^i('m|'ve|'ll|\s)",  # "I'm", "I tested", etc.
        r"^we('re|'ve|'ll|\s)",
        r"^(so|and|but|what|why|how|the|there|this|that|it|one|two|three)\s",
        r"\?$",  # Questions
        r"^(female|male)\s+athletes",  # Topic sentences
        r"^way\s+number",
        r"^iron\s+supplements",
        r"^\d+%\s+absorption",
    ]

    # Build paragraphs from lines
    paragraphs = []
    current = []

    dialogue_started = False  # Track if we've hit the dialogue section

    for line in lines:
        line_stripped = line.strip()

        if not line_stripped:
            # Empty line - end of paragraph
            if current:
                para = ' '.join(current).strip()
                if para and len(para) > 5:
                    paragraphs.append(para)
                current = []
            continue

        line_lower = line_stripped.lower()

        # Check if we should skip this line
        should_skip = any(re.match(pattern, line_lower) for pattern in skip_patterns)

        # Also skip if it looks like a section header (all caps, short)
        if line_stripped.isupper() and len(line_stripped) < 50:
            should_skip = True

        # Skip table-like content (tab or multiple spaces followed by definition)
        if re.match(r'^[A-Za-z\s]+\s{2,}', line_stripped):
            should_skip = True

        if should_skip:
            # End current paragraph if we hit skippable content
            if current:
                para = ' '.join(current).strip()
                if para and len(para) > 5:
                    paragraphs.append(para)
                current = []
            continue

        # Check if this looks like actual dialogue
        is_dialogue = False

        # Must be a proper sentence (ends with punctuation or is long enough)
        if len(line_stripped) > 15 or line_stripped.endswith('?') or line_stripped.endswith('.'):
            # Check for dialogue indicators
            if any(re.match(pattern, line_lower) for pattern in dialogue_indicators):
                is_dialogue = True
                dialogue_started = True
            # Once dialogue has started, be more permissive
            elif dialogue_started and len(line_stripped) > 20:
                is_dialogue = True
            # Longer sentences are likely dialogue
            elif len(line_stripped) > 40:
                is_dialogue = True

        if is_dialogue:
            current.append(line_stripped)

    # Don't forget last paragraph
    if current:
        para = ' '.join(current).strip()
        if para and len(para) > 5:
            paragraphs.append(para)

    # Filter out duplicates (hooks often appear twice)
    unique_paragraphs = []
    seen = set()
    for para in paragraphs:
        # Normalize for comparison
        normalized = para.lower()[:50]
        if normalized not in seen:
            seen.add(normalized)
            unique_paragraphs.append(para)

    return unique_paragraphs


def extract_delivery_style(text: str) -> dict:
    """Extract expression and video style from script notes.

    Detects:
    - animated: "animated character", "AI avatar", "animated avatar"
    - office: Office setting references
    - direct: Direct to camera style
    - podcast (default): Standard podcast/interview style

    Returns dict with:
    - expression: Description for avatar expression
    - video_style: "animated", "office", "direct", or "podcast"
    """
    text_lower = text.lower()

    # Determine video style
    video_style = "podcast"  # Default

    # Check for animated character indicators
    if any(phrase in text_lower for phrase in [
        "animated character",
        "animated avatar",
        "ai avatar",
        "ai character",
        "3d character",
        "cartoon character",
        "pixar",
        "disney style",
        "ai generated visuals",
        "ai + voiceover",
    ]):
        video_style = "animated"
    elif "office" in text_lower and "setting" in text_lower:
        video_style = "office"
    elif "direct to camera" in text_lower:
        video_style = "direct"

    result = {
        "expression": "",
        "video_style": video_style,
    }

    # Look for "Delivery style:" section to extract expression hints
    delivery_match = re.search(
        r"delivery\s*style[:\s]*\n([^\n]+(?:\n[^\n]+)*?)(?=\n\s*\n|\n[A-Z][a-z]+\s*:|$)",
        text,
        re.IGNORECASE
    )

    if delivery_match:
        delivery_text = delivery_match.group(1).strip().lower()

        # Extract expression hints from delivery style
        expression_parts = []
        if "frustrated" in delivery_text:
            expression_parts.append("slightly frustrated")
        if "direct" in delivery_text:
            expression_parts.append("direct")
        if "unhurried" in delivery_text or "calm" in delivery_text:
            expression_parts.append("calm")
        if "authoritative" in delivery_text or "authority" in delivery_text:
            expression_parts.append("authoritative")
        if "concerned" in delivery_text or "serious" in delivery_text:
            expression_parts.append("concerned")
        if "passionate" in delivery_text or "energetic" in delivery_text:
            expression_parts.append("passionate")
        if "warm" in delivery_text or "friendly" in delivery_text:
            expression_parts.append("warm")

        if expression_parts:
            result["expression"] = ", ".join(expression_parts)

    # Also look for PERSONALITY section for expression
    personality_match = re.search(
        r"personality[:\s]*\n?([^\n]+)",
        text,
        re.IGNORECASE
    )
    if personality_match and not result["expression"]:
        result["expression"] = personality_match.group(1).strip()

    return result


def parse_marked_sections(text: str) -> dict:
    """Parse [SECTION] markers from script text.

    Expected format:
    [CREATOR]
    Female, mid-30s, warm honey blonde hair...

    [DIALOGUE]
    Scene 1: "Hook line here..."
    Scene 2: "Next line..."

    Also handles alternative formats like:
    Creator Style:
    Person one: ...

    Script:
    Scene 1: ...

    Returns: {
        "creator": {gender, age, hair, clothing, etc.},
        "creators": [list of creator specs],
        "scenes": [{scene_number, dialogue, emotion}, ...]
    }
    """
    result = {
        "creator": {},
        "creators": [],
        "scenes": [],
        "raw_text": text,
    }

    # Extract delivery style for expression
    delivery_expression = extract_delivery_style(text)

    sections = {}

    # Try bracket markers first: [CREATOR], [DIALOGUE], etc.
    # IMPORTANT: Use case-sensitive match for UPPERCASE section names only
    # This avoids matching stage directions like [pause], [crowd noise], etc.
    section_pattern = r"\[([A-Z][A-Z_]+)\]"  # Requires at least 2 uppercase chars
    matches = list(re.finditer(section_pattern, text))

    # If no bracket markers, try colon markers: "Creator Style:", "Script:", etc.
    if not matches:
        # Look for common section headers
        # IMPORTANT: Require colon to distinguish section headers from content
        # "Character" alone is often content, but "Character:" or "Creator Style:" is a header
        creator_patterns = [
            r"(?:creator\s*style|creator\s*needed|creator|creators|cast)[:\s]*\n",
            r"(?:character|characters):\s*\n",  # Only match "Character:" not just "Character"
        ]
        dialogue_patterns = [
            r"for\s*creator/?avatar[:\s]*\n",  # "For Creator/Avatar" - PRIMARY marker
            r"(?:script|dialogue|lines)[:\s]*\n",
            r"(?:editor\s*note)[:\s]*\n",  # "Editor Note" often precedes dialogue
            r"(?:scene\s*1)[:\s]",
            r"\n\s*1[\.\)]\s*[A-Z]",  # "1. Doctor:" or "1) Scene"
            r"\n(?:HOST|DR|DOCTOR|GUEST)[:\s]",  # Speaker-based dialogue
            r"\n(?:HER|HIM|SHE|HE)[:\s]",  # Two-person stage VSL dialogue
        ]

        # Patterns that mark end of creator section (dialogue comes after these)
        end_creator_patterns = [
            r"(?:reference\s*video|delivery\s*style|notes?)[:\s]*\n",
            r"(?:items\s*needed)[:\s]*\n",  # Metadata after creator
            r"(?:for\s*creator/?avatar)[:\s]*\n",  # "For Creator/Avatar" - dialogue starts here
            r"(?:editor\s*note)[:\s]*\n",
            r"\n(?:script)[:\s]*\n",  # "Script" header
        ]

        creator_start = None
        creator_end = None
        dialogue_start = None

        for pattern in creator_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                creator_start = match.start()
                break

        for pattern in dialogue_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                dialogue_start = match.start()
                break

        # Find where creator section ends (if there's a "Reference video:" or similar)
        if creator_start is not None:
            for pattern in end_creator_patterns:
                match = re.search(pattern, text[creator_start:], re.IGNORECASE)
                if match:
                    creator_end = creator_start + match.start()
                    break

        # If we found both, extract sections
        if creator_start is not None and dialogue_start is not None:
            if creator_start < dialogue_start:
                sections["CREATOR"] = text[creator_start:dialogue_start].strip()
                sections["DIALOGUE"] = text[dialogue_start:].strip()
            else:
                sections["DIALOGUE"] = text[dialogue_start:creator_start].strip()
                sections["CREATOR"] = text[creator_start:].strip()
        elif creator_start is not None:
            # Only creator section found
            if creator_end:
                sections["CREATOR"] = text[creator_start:creator_end].strip()
            else:
                sections["CREATOR"] = text[creator_start:].strip()
            # Don't set DIALOGUE - will use Claude fallback
        elif dialogue_start is not None:
            # Only dialogue found
            sections["DIALOGUE"] = text[dialogue_start:].strip()
    else:
        # Process bracket markers
        for i, match in enumerate(matches):
            section_name = match.group(1).upper()
            start = match.end()

            # Find the end (next section or end of text)
            if i + 1 < len(matches):
                end = matches[i + 1].start()
            else:
                end = len(text)

            section_content = text[start:end].strip()
            sections[section_name] = section_content

    # Parse CREATOR section (can be single or multiple)
    if "CREATOR" in sections:
        parsed_creators = parse_creator_description(sections["CREATOR"])
        # Normalize to always have both "creator" (first/primary) and "creators" (all)
        if isinstance(parsed_creators, list):
            result["creators"] = parsed_creators
            result["creator"] = parsed_creators[0] if parsed_creators else {}
        else:
            result["creator"] = parsed_creators
            result["creators"] = [parsed_creators]

        # Apply delivery style (expression + video_style) to all creators
        if delivery_expression.get("expression"):
            for creator in result["creators"]:
                creator["expression"] = delivery_expression["expression"]
            if result["creator"]:
                result["creator"]["expression"] = delivery_expression["expression"]

        # Apply video_style to all creators
        if delivery_expression.get("video_style"):
            for creator in result["creators"]:
                creator["video_style"] = delivery_expression["video_style"]
            if result["creator"]:
                result["creator"]["video_style"] = delivery_expression["video_style"]

    # Parse DIALOGUE section
    if "DIALOGUE" in sections:
        result["scenes"] = parse_dialogue_section(sections["DIALOGUE"])
    elif "SCRIPT" in sections:
        result["scenes"] = parse_dialogue_section(sections["SCRIPT"])

    # Filter out editor notes from scenes
    if result["scenes"]:
        editor_patterns = [
            "hook variant", "organic style", "don't add", "don\u2019t add", "use small",
            "no cta", "caption style", "b roll should", "pop images",
            "use b roll", "editing style", "no text overlay", "editor note"
        ]
        filtered = []
        for scene in result["scenes"]:
            dialogue = (scene.get("dialogue") or "").lower()
            # Skip editor notes
            if any(pat in dialogue for pat in editor_patterns):
                continue
            # Skip short headers
            if len(dialogue) < 20 and dialogue.strip() in ["hook variants", "hooks", "main content"]:
                continue
            filtered.append(scene)
        # Re-number scenes
        for i, scene in enumerate(filtered, 1):
            scene["scene_number"] = i
        result["scenes"] = filtered

        # Auto-detect UGC hooks based on content patterns
        hook_patterns = [
            "y'all", "yall", "watch before", "take it down", "deleted",
            "motherfucker", "holy shit", "wtf", "omg", "no way",
            "can't believe", "breaking", "just found out", "nobody",
            "they don't want", "secret", "exposed", "viral", "banned"
        ]
        for scene in result["scenes"]:
            dialogue_lower = scene.get("dialogue", "").lower()
            # Short + edgy = likely UGC hook
            if len(dialogue_lower) < 150 and any(p in dialogue_lower for p in hook_patterns):
                scene["style"] = "ugc"
                scene["scene_type"] = "hook"
            elif not scene.get("style"):
                scene["style"] = "podcast"
                scene["scene_type"] = "main"

    # If no scenes found, try to intelligently parse with Claude
    # This handles scripts where dialogue isn't clearly marked
    if not result["scenes"]:
        parsed = parse_unmarked_text(text)
        result["scenes"] = parsed.get("scenes", [])
        # Only override creator if we didn't find one
        if not result["creator"]:
            result["creator"] = parsed.get("creator", {})
            result["creators"] = parsed.get("creators", [parsed.get("creator", {})])

            # Apply delivery style (expression + video_style) to creators from unmarked text too
            if delivery_expression.get("expression") and result["creator"]:
                result["creator"]["expression"] = delivery_expression["expression"]
                for creator in result["creators"]:
                    creator["expression"] = delivery_expression["expression"]

            if delivery_expression.get("video_style") and result["creator"]:
                result["creator"]["video_style"] = delivery_expression["video_style"]
                for creator in result["creators"]:
                    creator["video_style"] = delivery_expression["video_style"]

    return result


def parse_unmarked_text(text: str) -> dict:
    """Parse text without explicit section markers.

    Uses direct extraction for scenes (more reliable) and Claude for creator description.
    """
    import anthropic
    import json

    # First, extract dialogue paragraphs directly (more reliable than Claude)
    paragraphs = extract_dialogue_paragraphs(text)

    # Editor note patterns to filter out (safety net)
    editor_patterns = [
        "hook variant", "organic style", "don't add", "use small",
        "no cta", "caption style", "b roll should", "pop images",
        "use b roll", "editing style", "no text overlay", "editor note"
    ]

    # Build scenes from paragraphs with emotion detection
    scenes = []
    for i, para in enumerate(paragraphs):
        # Skip editor notes
        para_lower = para.lower()
        if any(pat in para_lower for pat in editor_patterns):
            continue
        # Skip very short non-dialogue
        if len(para) < 25 and para_lower in ["hook variants", "hooks", "main content"]:
            continue

        scenes.append({
            "scene_number": len(scenes) + 1,
            "dialogue": para,
            "speaker": "Expert",
            "emotion": detect_emotion_from_dialogue(para, "Expert"),
        })

    # Use Claude only for creator description
    client = anthropic.Anthropic(api_key=Config.ANTHROPIC_API_KEY)

    prompt = f"""Extract the CREATOR/CHARACTER description from this script.

Look for sections like "Avatar", "Character", "Creator", "Cast" that describe:
- Gender, age, appearance
- Voice type, personality
- Clothing, setting
- Avatar type (animated character vs real person)

IMPORTANT:
- If it says "animated character", "AI avatar", or "animated avatar", set video_style to "animated"
- Extract the PERSONALITY description for the expression field
- Look for physical descriptions like "athletic build", age ranges like "35-45"

Text to analyze:
---
{text[:3000]}
---

Respond in this exact JSON format:
{{
    "gender": "female",
    "age": "35-45 or mid 30s",
    "hair": "description or empty string",
    "clothing": "description or empty string",
    "ethnicity": "if specified or empty string",
    "expression": "personality traits like 'competitive, intense, passionate'",
    "video_style": "animated OR podcast OR real",
    "build": "athletic, slim, etc or empty string",
    "raw_description": "original character description text if found"
}}

Return ONLY the JSON, no other text."""

    try:
        response = client.messages.create(
            model=Config.CLAUDE_MODEL,
            max_tokens=500,
            messages=[{"role": "user", "content": prompt}],
        )

        response_text = response.content[0].text.strip()

        # Extract JSON from response
        if "```json" in response_text:
            response_text = response_text.split("```json")[1].split("```")[0]
        elif "```" in response_text:
            response_text = response_text.split("```")[1].split("```")[0]

        creator = json.loads(response_text)
    except Exception:
        # Default creator if Claude fails
        creator = {
            "gender": "female",
            "age": "mid 30s",
            "hair": "",
            "clothing": "",
            "ethnicity": "",
            "expression": "warm and approachable",
            "video_style": "podcast",
            "build": "",
            "raw_description": "",
        }

    return {
        "creator": creator,
        "scenes": scenes,
        "raw_text": text,
    }


def parse_animated_script(text: str) -> dict:
    """Parse animated script formats (Pixar characters OR animated explainers).

    Detects TWO formats:

    1. PIXAR ORGAN CHARACTERS - Each organ introduces itself
       - Has "SHOT 1 — BEEF HEART" format
       - Individual character scenes
       - Each organ speaks about itself

    2. ANIMATED EXPLAINER - Full narrative with characters
       - Has timestamped sections like [0-3s], [3-12s]
       - Two characters battling/comparing
       - Visual directions alongside dialogue

    Returns:
        {
            "format": "pixar" or "animated_explainer",
            "title": "...",
            "scenes": [...],
            "hooks": [...],
            "metadata": {...}
        }
    """
    text_lower = text.lower()

    # Detect if this is an animated script at all
    is_animated = (
        "animation" in text_lower or
        "animated" in text_lower or
        "pixar" in text_lower or
        "organ squad" in text_lower or
        ("beef heart" in text_lower and "beef liver" in text_lower) or
        "animated character" in text_lower or
        re.search(r'\[\d+-\d+s\]', text)  # Timestamped sections like [0-3s]
    )

    if not is_animated:
        return None

    # Determine which sub-format
    has_shots = bool(re.search(r'SHOT\s*\d+\s*[—–-]', text, re.IGNORECASE))
    has_timestamps = bool(re.search(r'\[\d+-\d+s\]', text))

    if has_shots:
        return _parse_pixar_organ_script(text)
    elif has_timestamps:
        return _parse_animated_explainer_script(text)
    else:
        # Try pixar format first, fall back to explainer
        result = _parse_pixar_organ_script(text)
        if result and result.get("scenes"):
            return result
        return _parse_animated_explainer_script(text)


def _parse_pixar_organ_script(text: str) -> dict:
    """Parse Pixar organ character format (SHOT 1 — BEEF HEART style).

    Returns:
        {
            "format": "pixar",
            "title": "...",
            "scenes": [
                {
                    "scene_number": 1,
                    "character_type": "heart",
                    "character_name": "Beef Heart",
                    "dialogue": "...",
                    "visual_cues": "...",
                    "duration": 6,
                    "scene_type": "character",  # or "squad", "product"
                }
            ],
            "hooks": [...],
            "metadata": {...}
        }
    """
    # Normalize quotes - convert curly quotes to straight quotes
    # Use unicode escapes to ensure correct characters regardless of file encoding
    text = text.replace('\u201c', '"').replace('\u201d', '"')  # Curly double quotes → straight
    text = text.replace('\u2018', "'").replace('\u2019', "'")  # Curly single quotes → straight

    # Check if this is a Pixar script
    text_lower = text.lower()
    is_pixar = (
        "pixar" in text_lower or
        "animated character" in text_lower or
        "organ squad" in text_lower or
        ("beef heart" in text_lower and "beef liver" in text_lower)
    )

    if not is_pixar:
        return None

    result = {
        "format": "pixar",
        "title": "",
        "scenes": [],
        "hooks": [],
        "metadata": {},
    }

    lines = text.split("\n")

    # Extract title (usually first non-empty line)
    for line in lines:
        line = line.strip()
        if line and not line.startswith("---"):
            result["title"] = line
            break

    # Extract hooks
    hook_section = False
    for line in lines:
        line_stripped = line.strip()
        if "hook variation" in line.lower() or "hook 1" in line.lower():
            hook_section = True
            continue
        if hook_section:
            if line_stripped.startswith("HOOK") or line_stripped.startswith("["):
                # Extract hook text
                hook_match = re.search(r'\]?\s*["\']?(.+?)["\']?\s*$', line_stripped)
                if hook_match:
                    result["hooks"].append(hook_match.group(1).strip('"\''))
            elif line_stripped.startswith("Script") or line_stripped.startswith("Delivery"):
                hook_section = False

    # Character type mapping
    char_map = {
        "heart": "heart",
        "beef heart": "heart",
        "liver": "liver",
        "beef liver": "liver",
        "kidney": "kidney",
        "beef kidney": "kidney",
        "uterus": "uterus",
        "beef uterus": "uterus",
        "fallopian": "fallopian",
        "beef fallopian": "fallopian",
        "fallopian tubes": "fallopian",
        "beef fallopian tubes": "fallopian",
        "squad": "squad",
        "all": "squad",
        "capsule": "product",
        "product": "product",
    }

    # Parse shots from text
    # Pattern: SHOT 1 — BEEF HEART (5–6s) or SHOT 1 - BEEF HEART (5-6s)
    shot_pattern = r'SHOT\s*(\d+)\s*[—–-]\s*(.+?)\s*\((\d+)[–-](\d+)s?\)'

    # First, try to parse from table cells (dialogue and visual in same cell)
    # Split by | to separate dialogue column from visual column
    if "|" in text:
        # Parse table rows
        rows = []
        current_row_dialogue = []
        current_row_visual = []

        for line in lines:
            line_stripped = line.strip()
            if "|" in line_stripped:
                parts = line_stripped.split("|")
                if len(parts) >= 2:
                    left = parts[0].strip()
                    right = parts[1].strip()

                    # Skip header
                    if "SCRIPT" in left.upper() or "DIALOGUE" in left.upper():
                        continue

                    # Check if this row has a SHOT header
                    shot_match = re.search(shot_pattern, left, re.IGNORECASE)
                    if shot_match:
                        # This is a new shot row
                        shot_num = int(shot_match.group(1))
                        char_name = shot_match.group(2).strip()
                        duration_min = int(shot_match.group(3))
                        duration_max = int(shot_match.group(4))
                        duration = (duration_min + duration_max) // 2

                        # Extract dialogue from the same cell (after the header)
                        # The header and dialogue are separated by newlines in the cell
                        cell_lines = left.split("\n")
                        dialogue_lines = []
                        for cl in cell_lines:
                            cl = cl.strip()
                            # Skip the shot header line
                            if re.search(shot_pattern, cl, re.IGNORECASE):
                                continue
                            # Look for quoted dialogue or VO:
                            if cl.startswith('"'):
                                dialogue_lines.append(cl.strip('"'))
                            elif cl.startswith("VO:"):
                                dialogue_lines.append(cl[3:].strip().strip('"'))
                            elif "[ALL" in cl.upper():
                                # Extract quoted text from [ALL IN UNISON] "text"
                                match = re.search(r'"(.+?)"', cl)
                                if match:
                                    dialogue_lines.append(match.group(1))

                        dialogue = " ".join(dialogue_lines).strip()

                        # Determine character type
                        char_lower = char_name.lower()
                        char_type = None
                        for key, val in char_map.items():
                            if key in char_lower:
                                char_type = val
                                break
                        if not char_type:
                            char_type = "unknown"

                        # Determine scene type
                        # Note: "fallopian" contains "all" so we use word boundary check
                        if "squad" in char_lower or re.search(r'\ball\b', char_lower):
                            scene_type = "squad"
                        elif "capsule" in char_lower or "product" in char_lower:
                            scene_type = "product"
                        else:
                            scene_type = "character"

                        result["scenes"].append({
                            "scene_number": shot_num,
                            "character_type": char_type,
                            "character_name": char_name,
                            "dialogue": dialogue,
                            "visual_cues": right,
                            "duration": duration,
                            "scene_type": scene_type,
                        })

    # Line-by-line parsing (primary method for this format)
    # The format is:
    # SHOT 1 — BEEF HEART (5–6s)
    #
    # "I'm Beef Heart. I give your body CoQ10..."
    #
    # Inside glowing chest cavity...
    #
    # SHOT 2 — BEEF LIVER (5–6s)
    # ...

    current_shot = None
    current_dialogue = []
    current_visual = []
    dialogue_done = False  # Track if we've passed the dialogue section

    for i, line in enumerate(lines):
        line_stripped = line.strip()

        # Check for shot header
        shot_match = re.search(shot_pattern, line_stripped, re.IGNORECASE)
        if shot_match:
            # Save previous shot if exists
            if current_shot:
                current_shot["dialogue"] = " ".join(current_dialogue).strip().strip('"')
                current_shot["visual_cues"] = " ".join(current_visual).strip()
                result["scenes"].append(current_shot)

            shot_num = int(shot_match.group(1))
            char_name = shot_match.group(2).strip()
            duration_min = int(shot_match.group(3))
            duration_max = int(shot_match.group(4))
            duration = (duration_min + duration_max) // 2

            # Determine character type
            char_lower = char_name.lower()
            char_type = None
            for key, val in char_map.items():
                if key in char_lower:
                    char_type = val
                    break
            if not char_type:
                char_type = "unknown"

            # Determine scene type
            # Note: "fallopian" contains "all" so we use word boundary check
            if "squad" in char_lower or re.search(r'\ball\b', char_lower):
                scene_type = "squad"
            elif "capsule" in char_lower or "product" in char_lower:
                scene_type = "product"
            else:
                scene_type = "character"

            current_shot = {
                "scene_number": shot_num,
                "character_type": char_type,
                "character_name": char_name,
                "dialogue": "",
                "visual_cues": "",
                "duration": duration,
                "scene_type": scene_type,
            }
            current_dialogue = []
            current_visual = []
            dialogue_done = False
            continue

        if not current_shot:
            continue

        # Skip empty lines
        if not line_stripped:
            # Empty line after dialogue means we're into visual cues
            if current_dialogue:
                dialogue_done = True
            continue

        # Check for dialogue in quotes (can be at start or contain quotes)
        if line_stripped.startswith('"') or ('"' in line_stripped and not dialogue_done):
            # Extract all quoted text
            quotes = re.findall(r'"([^"]+)"', line_stripped)
            if quotes:
                current_dialogue.extend(quotes)
                continue

        # Check for VO: lines
        if line_stripped.upper().startswith("VO:"):
            vo_text = line_stripped[3:].strip().strip('"')
            # Extract quoted text from VO line
            quotes = re.findall(r'"([^"]+)"', line_stripped)
            if quotes:
                current_dialogue.extend(quotes)
            elif vo_text:
                current_dialogue.append(vo_text)
            continue

        # Check for [ALL IN UNISON] type markers
        if "[ALL" in line_stripped.upper():
            match = re.search(r'"(.+?)"', line_stripped)
            if match:
                current_dialogue.append(match.group(1))
            continue

        # If we have dialogue already and this line doesn't start with quote,
        # it's probably visual cues
        if current_dialogue or dialogue_done:
            # Skip metadata-like lines
            if ":" in line_stripped and line_stripped.split(":")[0].upper() in [
                "SCRIPT", "DIALOGUE", "VISUAL", "NOTES"
            ]:
                continue
            current_visual.append(line_stripped)

    # Don't forget the last shot
    if current_shot:
        current_shot["dialogue"] = " ".join(current_dialogue).strip().strip('"')
        current_shot["visual_cues"] = " ".join(current_visual).strip()
        result["scenes"].append(current_shot)

    # Extract metadata
    for line in lines:
        line_stripped = line.strip()
        if line_stripped.startswith("DURATION:"):
            result["metadata"]["duration"] = line_stripped.split(":", 1)[1].strip()
        elif line_stripped.startswith("AWARENESS"):
            result["metadata"]["awareness"] = line_stripped.split(":", 1)[1].strip()
        elif line_stripped.startswith("FORMAT:"):
            result["metadata"]["format_desc"] = line_stripped.split(":", 1)[1].strip()
        elif line_stripped.startswith("VIDEO GEN:"):
            result["metadata"]["video_gen"] = line_stripped.split(":", 1)[1].strip()

    return result


def _parse_animated_explainer_script(text: str) -> dict:
    """Parse full animation format with timestamped sections and two-column table.

    This format has:
    - Copy column: The dialogue/script text
    - Visual column (Editor only): Timestamped visual directions like [0-3s] OPENER

    The parser correlates dialogue from Copy with timestamps from Visual by:
    1. Extracting timestamps and section names from Visual
    2. Splitting Copy text into dialogue chunks
    3. Matching dialogue to sections (OPENER has no dialogue, ROUNDs get dialogue)

    Returns:
        {
            "format": "full_animation",
            "title": "...",
            "scenes": [
                {
                    "scene_number": 1,
                    "section_name": "OPENER",
                    "start_time": 0,
                    "end_time": 3,
                    "duration": 3,
                    "dialogue": "...",
                    "visual_cues": "...",
                    "text_overlays": [...],
                }
            ],
            "metadata": {...}
        }
    """
    result = {
        "format": "full_animation",
        "title": "",
        "scenes": [],
        "hooks": [],
        "metadata": {},
    }

    lines = text.split("\n")

    # Extract title - look for format identifier or first meaningful line
    for line in lines:
        line = line.strip()
        if not line or line.startswith("---") or line.startswith("|"):
            continue
        # Skip metadata-like lines
        if ":" in line and line.split(":")[0].strip().lower() in [
            "brief", "video explanation", "client name", "website", "hypothesis",
            "copy", "editor only", "full visual directions"
        ]:
            continue
        result["title"] = line
        break

    # Collect all text, then find sections marked with timestamps
    # The docx extraction puts Copy and Visual as separate paragraphs
    full_text = "\n".join(lines)

    # Find the visual directions section (contains timestamps)
    visual_start = full_text.find("FULL VISUAL DIRECTIONS:")
    if visual_start == -1:
        visual_start = full_text.find("[0-")  # Look for first timestamp

    visual_section = ""
    if visual_start != -1:
        visual_section = full_text[visual_start:]

    # Find the copy/dialogue section
    # The actual dialogue typically starts with "You could eat" pattern
    # Everything between that and "FULL VISUAL DIRECTIONS" is the script
    copy_section = ""

    # Look for the first "You could eat" which marks the start of actual dialogue
    dialogue_start_match = re.search(r'You could eat', full_text, re.IGNORECASE)
    if dialogue_start_match and visual_start != -1:
        dialogue_start = dialogue_start_match.start()
        copy_section = full_text[dialogue_start:visual_start].strip()
    elif dialogue_start_match:
        # No visual section found, take from dialogue start to end
        dialogue_start = dialogue_start_match.start()
        copy_section = full_text[dialogue_start:].strip()
    else:
        # Fallback: try to find after "Copy:" marker
        copy_markers = ["Copy:", "SCRIPT:"]
        for marker in copy_markers:
            copy_start = full_text.find(marker)
            if copy_start != -1:
                copy_end = visual_start if visual_start > copy_start else len(full_text)
                copy_section = full_text[copy_start + len(marker):copy_end].strip()
                break

    # If still no copy section, look for dialogue patterns before visual
    if not copy_section and visual_start > 0:
        pre_visual = full_text[:visual_start]
        dialogue_lines = []
        for line in pre_visual.split("\n"):
            line = line.strip()
            if not line:
                continue
            if ":" in line and line.split(":")[0].strip().lower() in [
                "brief", "video explanation", "client name", "website", "hypothesis",
                "format", "length", "creator needed", "items needed", "attire",
                "video reference", "copy", "editor only"
            ]:
                continue
            if line.startswith("http"):
                continue
            if "animation" in line.lower() and len(line) < 50:
                continue
            # This looks like dialogue
            if len(line) > 20:
                dialogue_lines.append(line)
        copy_section = "\n".join(dialogue_lines)

    # Parse timestamped sections from visual directions
    # Pattern: [0-3s] SECTION NAME followed by content until next timestamp
    timestamp_pattern = r'\[(\d+)-(\d+)s\]\s*(.+?)(?=\[\d+-\d+s\]|\Z)'
    sections = re.findall(timestamp_pattern, visual_section, re.DOTALL | re.IGNORECASE)

    # Split copy into dialogue chunks
    # The pattern is typically "You could eat X... Or this much Y... explanation"
    # Split on "You could eat" to get dialogue for each ROUND
    dialogue_chunks = []
    if copy_section:
        # Split by "You could eat" pattern
        chunks = re.split(r'(?=You could eat)', copy_section, flags=re.IGNORECASE)
        for chunk in chunks:
            chunk = chunk.strip()
            if chunk and len(chunk) > 10:
                dialogue_chunks.append(chunk)

    # Further split the last chunk which may contain KNOCKOUT + SHELBY + PRODUCT + CTA
    # These are separated by distinct phrases
    if dialogue_chunks:
        last_chunk = dialogue_chunks[-1]
        # Normalize curly quotes in the chunk for matching
        last_chunk_normalized = last_chunk.replace('\u2019', "'").replace('\u2018', "'")

        # Check if it contains multiple sections (KNOCKOUT + more)
        if "And it" in last_chunk_normalized and "why" in last_chunk_normalized:
            # Split off KNOCKOUT portion (up to capsules)
            knockout_match = re.search(r'^(.*?capsules?\.)', last_chunk_normalized, re.IGNORECASE | re.DOTALL)
            if knockout_match:
                knockout_text = knockout_match.group(1).strip()
                remaining = last_chunk_normalized[knockout_match.end():].strip()

                # Replace last chunk with just knockout
                dialogue_chunks[-1] = knockout_text

                # Split remaining into SHELBY, PRODUCT, CTA
                # SHELBY: from "And it's why" to before "But eating raw"
                shelby_match = re.search(r"(And it.?s why.*?)(?=But eating raw)", remaining, re.IGNORECASE | re.DOTALL)
                if shelby_match:
                    dialogue_chunks.append(shelby_match.group(1).strip())
                    remaining = remaining[shelby_match.end():].strip()

                # PRODUCT: from "But eating raw" to before "365-day" or end
                product_match = re.search(r"(But eating raw.*?)(?=365-day|\Z)", remaining, re.IGNORECASE | re.DOTALL)
                if product_match:
                    dialogue_chunks.append(product_match.group(1).strip())
                    remaining = remaining[product_match.end():].strip()

                # CTA: remaining text (365-day guarantee, link below, etc.)
                if remaining and len(remaining) > 10:
                    dialogue_chunks.append(remaining.strip())

    # Map dialogue chunks to sections
    # OPENER typically has no dialogue
    # ROUNDs 1-5 get "You could eat..." chunks
    # Later sections (KNOCKOUT, BRIDGE, PRODUCT, CTA) get remaining dialogue
    dialogue_index = 0

    for i, (start, end, content) in enumerate(sections):
        start_time = int(start)
        end_time = int(end)

        # Extract section name from first line
        content_lines = content.strip().split("\n")
        section_name = content_lines[0].strip() if content_lines else f"SECTION {i+1}"

        # Extract text overlays from visual content
        text_overlays = []
        visual_parts = []

        for line in content_lines[1:]:
            line = line.strip()
            if not line:
                continue
            if line.lower().startswith("text overlay:"):
                overlay = line.split(":", 1)[1].strip()
                text_overlays.append(overlay)
            else:
                visual_parts.append(line)

        # Determine dialogue for this section
        dialogue = ""
        section_lower = section_name.lower()

        # OPENER typically has no dialogue
        if "opener" in section_lower:
            dialogue = ""
        # ROUNDs get "You could eat..." chunks
        elif "round" in section_lower and dialogue_index < len(dialogue_chunks):
            dialogue = dialogue_chunks[dialogue_index]
            dialogue_index += 1
        # KNOCKOUT section - "You could eat all of this..."
        elif "knockout" in section_lower and dialogue_index < len(dialogue_chunks):
            dialogue = dialogue_chunks[dialogue_index]
            dialogue_index += 1
        # BRIDGE/SHELBY section - about Shelby's story
        elif "bridge" in section_lower or "shelby" in section_lower:
            # Look for Shelby content in remaining copy
            for chunk in dialogue_chunks[dialogue_index:]:
                if "shelby" in chunk.lower() or "woman named" in chunk.lower():
                    dialogue = chunk
                    break
        # PRODUCT section
        elif "product" in section_lower:
            for chunk in dialogue_chunks[dialogue_index:]:
                if "freeze-dried" in chunk.lower() or "capsule" in chunk.lower():
                    dialogue = chunk
                    break
        # CTA section
        elif "cta" in section_lower:
            for chunk in dialogue_chunks[dialogue_index:]:
                if "guarantee" in chunk.lower() or "link" in chunk.lower():
                    dialogue = chunk
                    break

        scene = {
            "scene_number": i + 1,
            "section_name": section_name,
            "start_time": start_time,
            "end_time": end_time,
            "duration": end_time - start_time,
            "dialogue": dialogue.strip(),
            "visual_cues": " ".join(visual_parts).strip(),
            "text_overlays": text_overlays,
        }
        result["scenes"].append(scene)

    # If no timestamped sections found, fall back to paragraph-based parsing
    if not result["scenes"] and copy_section:
        paragraphs = [p.strip() for p in copy_section.split("\n\n") if p.strip()]
        for i, para in enumerate(paragraphs):
            if len(para) > 10:
                result["scenes"].append({
                    "scene_number": i + 1,
                    "section_name": f"Scene {i + 1}",
                    "dialogue": para,
                    "visual_cues": "",
                    "text_overlays": [],
                    "duration": max(3, min(8, len(para.split()) // 3)),
                })

    # Extract metadata from table structure
    for line in lines:
        line_stripped = line.strip()
        lower = line_stripped.lower()
        if "hypothesis" in lower or "concept" in lower:
            result["metadata"]["hypothesis"] = line_stripped
        elif "format:" in lower:
            result["metadata"]["format"] = line_stripped.split(":", 1)[1].strip()
        elif "length:" in lower:
            result["metadata"]["length"] = line_stripped.split(":", 1)[1].strip()

    return result


def parse_script_file(file_path: Path, use_claude_fallback: bool = True) -> dict:
    """Full pipeline: parse document and extract structured data.

    Args:
        file_path: Path to .docx, .pdf, or .txt file
        use_claude_fallback: If True, use Claude to parse unmarked text

    Returns:
        {
            "creator": {...},
            "scenes": [...],
            "raw_text": "...",
            "source_file": "...",
            "format": "..." (optional - "pixar", "animated_explainer", etc.)
        }
    """
    file_path = Path(file_path)

    # Extract text from document
    raw_text = parse_document(file_path)

    # Try animated script parser first (Pixar characters or explainers)
    animated_result = parse_animated_script(raw_text)
    if animated_result and animated_result.get("scenes"):
        animated_result["raw_text"] = raw_text
        animated_result["source_file"] = str(file_path)
        return animated_result

    # Parse marked sections
    result = parse_marked_sections(raw_text)

    # If no sections found and Claude fallback enabled
    if use_claude_fallback and not result["creator"] and not result["scenes"]:
        result = parse_unmarked_text(raw_text)

    result["source_file"] = str(file_path)

    return result


def generate_script_id(parsed: dict, brand_id: str = "unknown") -> str:
    """Generate a script ID from parsed content."""
    import hashlib
    import time

    # Use first 20 chars of first scene dialogue + timestamp
    first_dialogue = ""
    if parsed.get("scenes"):
        first_dialogue = parsed["scenes"][0].get("dialogue", "")[:20]

    # Create hash from content
    content_hash = hashlib.md5(
        (first_dialogue + str(time.time())).encode()
    ).hexdigest()[:8]

    return f"{brand_id}_parsed_{content_hash}"


def save_parsed_script(parsed: dict, brand_id: str) -> Path:
    """Save parsed script to the scripts directory."""
    import json

    Config.ensure_dirs()

    script_id = generate_script_id(parsed, brand_id)

    script = {
        "id": script_id,
        "brand_id": brand_id,
        "format_type": "parsed",
        "awareness": "custom",
        "creator_spec": parsed.get("creator", {}),
        "creators": parsed.get("creators", []),  # Full list for multi-person
        "scenes": parsed.get("scenes", []),
        "hook": parsed["scenes"][0]["dialogue"] if parsed.get("scenes") else "",
        "cta": parsed["scenes"][-1]["dialogue"] if parsed.get("scenes") else "",
        "raw_text": parsed.get("raw_text", ""),
        "source_file": parsed.get("source_file", ""),
    }

    path = Config.SCRIPTS_DIR / f"{script_id}.json"
    with open(path, "w") as f:
        json.dump(script, f, indent=2)

    return path
