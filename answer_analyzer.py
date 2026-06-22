"""
MirrorMind — Answer Analysis Engine
Analyzes interview answers for:
  - Filler words frequency
  - Speaking pace estimate
  - Keyword/structure matching (STAR method detection)
  - Sentiment & confidence language
  - Overall quality score
"""
import re
import warnings
warnings.filterwarnings("ignore")

FILLER_WORDS = [
    "um", "uh", "like", "you know", "basically", "actually", "literally",
    "sort of", "kind of", "i mean", "so yeah", "right", "okay so",
    "well", "anyway", "stuff like that", "and stuff", "or whatever"
]

STAR_INDICATORS = {
    "situation": ["when i", "at my", "during", "while working", "in my role", "there was a time", "situation was"],
    "task": ["i needed to", "my goal was", "i was responsible", "the task was", "i had to"],
    "action": ["i decided", "i implemented", "i created", "i built", "i organized", "i led", "i developed", "i analyzed"],
    "result": ["as a result", "this led to", "the outcome", "ultimately", "in the end", "we achieved", "this resulted in", "increased", "decreased", "improved"],
}

CONFIDENCE_PHRASES = [
    "i am confident", "i believe", "i'm certain", "i know", "definitely",
    "i successfully", "i achieved", "i'm proud", "i ensured"
]
HEDGING_PHRASES = [
    "i think maybe", "i'm not sure but", "kind of", "sort of", "i guess",
    "probably", "i don't know if", "maybe i", "i could be wrong"
]


def count_filler_words(text: str) -> dict:
    text_lower = text.lower()
    counts = {}
    total = 0
    for filler in FILLER_WORDS:
        n = len(re.findall(r'\b' + re.escape(filler) + r'\b', text_lower))
        if n > 0:
            counts[filler] = n
            total += n
    word_count = len(text.split())
    filler_rate = round(total / max(word_count, 1) * 100, 2)
    return {
        "total_fillers": total,
        "filler_breakdown": counts,
        "filler_rate_pct": filler_rate,
        "word_count": word_count,
    }


def detect_star_structure(text: str) -> dict:
    text_lower = text.lower()
    found = {}
    for component, phrases in STAR_INDICATORS.items():
        matched = [p for p in phrases if p in text_lower]
        found[component] = len(matched) > 0

    components_present = sum(found.values())
    star_score = round(components_present / 4 * 100, 1)

    missing = [k.capitalize() for k, v in found.items() if not v]

    return {
        "star_components": found,
        "star_score": star_score,
        "missing_components": missing,
    }


def analyze_confidence_language(text: str) -> dict:
    text_lower = text.lower()
    confidence_hits = sum(1 for p in CONFIDENCE_PHRASES if p in text_lower)
    hedging_hits = sum(1 for p in HEDGING_PHRASES if p in text_lower)

    net_confidence = confidence_hits - hedging_hits
    if net_confidence >= 2:
        label = "Strong & Confident"
    elif net_confidence >= 0:
        label = "Neutral"
    else:
        label = "Hesitant / Hedging"

    return {
        "confidence_phrases_found": confidence_hits,
        "hedging_phrases_found": hedging_hits,
        "confidence_label": label,
    }


def estimate_speaking_pace(text: str, duration_seconds: float) -> dict:
    word_count = len(text.split())
    if duration_seconds <= 0:
        return {"wpm": 0, "pace_label": "Unknown"}

    wpm = round(word_count / (duration_seconds / 60), 1)

    if wpm < 110:
        label = "Too Slow — may seem unsure"
    elif wpm <= 160:
        label = "Ideal Pace"
    elif wpm <= 190:
        label = "Slightly Fast"
    else:
        label = "Too Fast — may seem nervous"

    return {"wpm": wpm, "pace_label": label, "word_count": word_count}


def keyword_match_score(text: str, keywords_good: list, keywords_bad: list) -> dict:
    text_lower = text.lower()
    good_hits = [k for k in keywords_good if k.lower() in text_lower]
    bad_hits  = [k for k in keywords_bad if k.lower() in text_lower]

    score = len(good_hits) * 10 - len(bad_hits) * 15
    score = max(0, min(100, score + 40))  # baseline 40, capped 0-100

    return {
        "good_keywords_found": good_hits,
        "bad_keywords_found": bad_hits,
        "keyword_score": score,
    }


def full_analysis(text: str, question: dict, duration_seconds: float = 60.0) -> dict:
    """Run full NLP analysis on an interview answer."""
    if not text or len(text.strip()) < 5:
        return {"error": "Answer too short to analyze. Please provide a more detailed response."}

    fillers     = count_filler_words(text)
    star        = detect_star_structure(text)
    confidence  = analyze_confidence_language(text)
    pace        = estimate_speaking_pace(text, duration_seconds)
    keywords    = keyword_match_score(text, question.get("keywords_good", []),
                                       question.get("keywords_bad", []))

    # composite overall score (weighted)
    filler_penalty = min(fillers["filler_rate_pct"] * 3, 30)  # max 30pt penalty
    overall = (
        star["star_score"] * 0.30 +
        keywords["keyword_score"] * 0.35 +
        (100 if confidence["confidence_label"]=="Strong & Confident"
         else 60 if confidence["confidence_label"]=="Neutral" else 30) * 0.20 +
        max(0, 100 - filler_penalty) * 0.15
    )
    overall = round(overall, 1)

    if overall >= 80:    grade = "Excellent"
    elif overall >= 65:  grade = "Good"
    elif overall >= 50:  grade = "Needs Improvement"
    else:                grade = "Weak"

    # actionable feedback
    feedback = []
    if star["star_score"] < 75:
        feedback.append(f"Your answer is missing: {', '.join(star['missing_components'])}. "
                        f"Use the STAR method (Situation, Task, Action, Result) for structure.")
    if fillers["filler_rate_pct"] > 3:
        top_filler = max(fillers["filler_breakdown"], key=fillers["filler_breakdown"].get) if fillers["filler_breakdown"] else None
        feedback.append(f"You used filler words {fillers['total_fillers']} times "
                        f"({fillers['filler_rate_pct']}% of words)"
                        + (f" — most common: '{top_filler}'." if top_filler else "."))
    if confidence["confidence_label"] == "Hesitant / Hedging":
        feedback.append("Your language sounds hesitant. Replace phrases like 'I think maybe' with "
                        "definitive statements like 'I ensured' or 'I successfully'.")
    if pace["wpm"] > 0 and "Ideal" not in pace["pace_label"]:
        feedback.append(f"Your speaking pace was {pace['wpm']} WPM — {pace['pace_label']}. "
                        f"Aim for 110-160 words per minute.")
    if len(keywords["good_keywords_found"]) == 0:
        feedback.append("Your answer didn't include key terms interviewers look for. "
                        f"Consider mentioning: {', '.join(question.get('keywords_good', [])[:3])}.")
    if not feedback:
        feedback.append("Strong answer! Well-structured with confident language and relevant detail.")

    return {
        "overall_score": overall,
        "grade": grade,
        "fillers": fillers,
        "star_structure": star,
        "confidence": confidence,
        "pace": pace,
        "keywords": keywords,
        "feedback": feedback,
        "tip": question.get("tip", ""),
    }
