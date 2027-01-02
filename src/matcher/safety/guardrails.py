
import logging
import re

from pydantic import BaseModel, ConfigDict, Field

logger = logging.getLogger(__name__)

# ==========================================
# 1. PII REDACTION
# ==========================================

CNIC_RE = re.compile(r"\d{5}-\d{7}-\d")
PHONE_RE = re.compile(r"(?:\+92[-\s]?|0)3\d{2}[-\s]?\d{7}")
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")


def redact_pii(text: str) -> str:
    text = CNIC_RE.sub("[REDACTED_CNIC]", text)
    text = PHONE_RE.sub("[REDACTED_PHONE]", text)
    text = EMAIL_RE.sub("[REDACTED_EMAIL]", text)
    return text


# ==========================================
# 2. PROMPT INJECTION DETECTION
# ==========================================

ZERO_WIDTH_RE = re.compile(r"[\u200B-\u200D\uFEFF]")

INJECTION_PATTERNS = [
    re.compile(
        r"\bignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions?\b",
        re.IGNORECASE,
    ),
    re.compile(r"\bsystem\s+prompt\b", re.IGNORECASE),
    re.compile(
        r"\b(?:assign|give|rate)\s+(?:me\s+)?100\s*%?",
        re.IGNORECASE,
    ),
]


def detect_and_strip_injection(text: str) -> tuple[str, bool]:
    if not isinstance(text, str):
        return "", False

    detected = bool(ZERO_WIDTH_RE.search(text))
    cleaned = ZERO_WIDTH_RE.sub("", text)

    parts = re.split(r"(?<=[.!?])\s+|\r?\n+", cleaned)
    safe_parts = []

    for part in parts:
        suspicious = any(
            pattern.search(part)
            for pattern in INJECTION_PATTERNS
        )

        if suspicious:
            detected = True
            continue

        if part.strip():
            safe_parts.append(part.strip())

    if detected:
        logger.warning("prompt_injection_detected")

    return " ".join(safe_parts), detected


# ==========================================
# 3. FEEDBACK VALIDATION
# ==========================================

class CareerFeedback(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=True,
        str_strip_whitespace=True,
    )

    summary: str = Field(min_length=1, max_length=500)
    actionable_steps: list[str] = Field(max_length=10)
    grounded_missing_skills: list[str] = Field(max_length=50)


def validate_grounded_feedback(
    payload: dict,
    missing_required: list[str],
) -> CareerFeedback:

    feedback = CareerFeedback.model_validate(payload)

    allowed_skills = {
        skill.strip().casefold()
        for skill in missing_required
    }

    for skill in feedback.grounded_missing_skills:
        if skill.strip().casefold() not in allowed_skills:
            raise ValueError(f"Ungrounded skill rejected: {skill}")

    return feedback


# ==========================================
# 4. OFFLINE FEEDBACK
# ==========================================

def generate_offline_feedback(
    missing_required: list[str],
) -> CareerFeedback:

    safe_skills = []
    seen = set()

    for skill in missing_required:
        if not isinstance(skill, str):
            continue

        cleaned = redact_pii(skill)
        cleaned, flagged = detect_and_strip_injection(cleaned)
        cleaned = cleaned.strip()

        if flagged or not cleaned or "[REDACTED_" in cleaned:
            continue

        key = cleaned.casefold()

        if key not in seen:
            seen.add(key)
            safe_skills.append(cleaned)

    summary = (
        "Focus on improving the missing required skills."
        if safe_skills
        else "No missing required skills were provided."
    )

    actionable_steps = [
        f"Study {skill} fundamentals and complete a practical exercise."
        for skill in safe_skills[:10]
    ]

    feedback = {
        "summary": summary,
        "actionable_steps": actionable_steps,
        "grounded_missing_skills": safe_skills,
    }

    return validate_grounded_feedback(feedback, safe_skills)


# ==========================================
# 5. SAFE HYBRID RANKER
# ==========================================

def rank_with_safe_feedback(
    resume_text: str,
    resume_years: float,
    job: dict,
    cfg: dict = None,
) -> dict:

    from src.matcher.ranking.hybrid_matcher import rank

    sanitized_resume = redact_pii(resume_text)
    sanitized_resume, injection_detected = (
        detect_and_strip_injection(sanitized_resume)
    )

    match_result = rank(
        sanitized_resume,
        resume_years,
        job,
        cfg,
    )

    feedback = generate_offline_feedback(
        match_result["missing_required"]
    )

    return {
        **match_result,
        "feedback": feedback.model_dump(),
        "safety_flags": {
            "prompt_injection_detected": injection_detected,
        },
    }


# ==========================================
# 6. DETERMINISTIC EMERGENCY FALLBACK
# ==========================================

def rank_with_deterministic_fallback(
    resume_text: str,
    job: dict,
) -> dict:

    from src.matcher.ranking.hybrid_matcher import baseline_score
    from src.matcher.taxonomy.normalizer import extract_skills

    sanitized_resume = redact_pii(resume_text)
    sanitized_resume, injection_detected = (
        detect_and_strip_injection(sanitized_resume)
    )

    resume_skills = extract_skills(
        sanitized_resume
    )["canonical_skills"]

    # Case-insensitive skill matching
    resume_skill_set = {
        str(skill).strip().lower()
        for skill in resume_skills
    }

    matched = [
        skill for skill in job["mandatory_skills"]
        if str(skill).strip().lower() in resume_skill_set
    ]

    missing = [
        skill for skill in job["mandatory_skills"]
        if str(skill).strip().lower() not in resume_skill_set
    ]

    score = baseline_score(sanitized_resume, job) * 100
    feedback = generate_offline_feedback(missing)

    return {
        "score": round(score, 1),
        "matched_required": matched,
        "missing_required": missing,
        "score_breakdown": {
            "skill_overlap": round(score / 100, 2),
        },
        "feedback": feedback.model_dump(),
        "safety_flags": {
            "prompt_injection_detected": injection_detected,
        },
    }
