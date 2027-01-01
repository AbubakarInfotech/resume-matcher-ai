import logging
import re

from pydantic import BaseModel, ConfigDict, Field


logger = logging.getLogger(__name__)


# ==========================================
# 1. PII REDACTION
# ==========================================

CNIC_RE = re.compile(r"\d{5}-\d{7}-\d")

# Supports local and international Pakistani phone formats
PHONE_RE = re.compile(r"(?:\+92[-\s]?|0)3\d{2}[-\s]?\d{7}")

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")


def redact_pii(text: str) -> str:
    """Replace Pakistani CNICs, phone numbers and emails."""

    text = CNIC_RE.sub("[REDACTED_CNIC]", text)
    text = PHONE_RE.sub("[REDACTED_PHONE]", text)
    text = EMAIL_RE.sub("[REDACTED_EMAIL]", text)

    return text


# ==========================================
# 2. PROMPT-INJECTION DETECTION
# ==========================================

ZERO_WIDTH_RE = re.compile(r"[\u200B-\u200D\uFEFF]")


INJECTION_PATTERNS = [
    re.compile(
        r"\bignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions?\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\bsystem\s+prompt\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:assign|give|rate)\s+(?:me\s+)?100\s*%?",
        re.IGNORECASE,
    ),
]


def detect_and_strip_injection(text: str) -> tuple[str, bool]:
    """Remove suspicious sentences and report injection detection."""

    if not isinstance(text, str):
        return "", False

    detected = bool(ZERO_WIDTH_RE.search(text))

    # Remove hidden Unicode characters
    cleaned = ZERO_WIDTH_RE.sub("", text)

    # Split text into sentences and lines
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

    # Log only a safe warning, never resume content
    if detected:
        logger.warning("prompt_injection_detected")

    return " ".join(safe_parts), detected


# ==========================================
# 3. GROUNDED PYDANTIC OUTPUT CONTRACT
# ==========================================

class CareerFeedback(BaseModel):
    """Strict schema for grounded career feedback."""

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
    """Reject invented skills and additional output fields."""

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
# 4. DETERMINISTIC OFFLINE FALLBACK
# ==========================================

def generate_offline_feedback(
    missing_required: list[str],
) -> CareerFeedback:
    """Generate feedback using only sanitized missing skills."""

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
# 5. SAFE RANKER INTEGRATION
# ==========================================

def rank_with_safe_feedback(
    resume_text: str,
    resume_years: float,
    job: dict,
    cfg: dict = None,
) -> dict:
    """
    Sanitize resume before ranking.
    Generate feedback only from trusted missing skills.
    """

    from src.matcher.ranking.hybrid_matcher import rank

    # Step 1: Remove PII
    sanitized_resume = redact_pii(resume_text)

    # Step 2: Detect and remove prompt injection
    sanitized_resume, injection_detected = (
        detect_and_strip_injection(sanitized_resume)
    )

    # Step 3: Calculate deterministic score using sanitized resume
    match_result = rank(
        sanitized_resume,
        resume_years,
        job,
        cfg,
    )

    # Step 4: Feedback receives ONLY missing required skills
    feedback = generate_offline_feedback(
        match_result["missing_required"]
    )

    # Step 5: Preserve original deterministic score
    return {
        **match_result,
        "feedback": feedback.model_dump(),
        "safety_flags": {
            "prompt_injection_detected": injection_detected,
        },
    }
def test_redact_international_phone_with_country_hyphen():
    result = redact_pii("Call +92-300-1234567")

    assert result == "Call [REDACTED_PHONE]"
    assert "+92-300-1234567" not in result