import time
import uuid
import os
from contextlib import asynccontextmanager

from fastapi import Request, FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator

from src.matcher.ranking.hybrid_matcher import load_config
from src.matcher.safety.guardrails import (
    rank_with_safe_feedback,
    rank_with_deterministic_fallback,
)
from src.matcher.taxonomy.normalizer import load_taxonomy


MODEL_VERSION = "hybrid-v1.0"
MAX_RESUME_BYTES = 50 * 1024


@asynccontextmanager
async def lifespan(app: FastAPI):
    load_config()
    load_taxonomy()
    yield


app = FastAPI(title="Resume Matcher API", lifespan=lifespan)


@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError):
    errors = [
        {"loc": e["loc"], "msg": e["msg"], "type": e["type"]}
        for e in exc.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": errors})


class MatchRequest(BaseModel):
    candidate_resume: str
    candidate_years_exp: float = Field(ge=0)
    job_title: str = Field(min_length=1)
    required_skills: list[str] = Field(min_length=1, max_length=100)
    preferred_skills: list[str] = Field(
        default_factory=list,
        max_length=100
    )

    @field_validator("candidate_resume")
    @classmethod
    def resume_not_too_big(cls, value: str) -> str:
        if len(value.encode("utf-8")) > MAX_RESUME_BYTES:
            raise ValueError("candidate_resume must be at most 50KB")

        if not value.strip():
            raise ValueError("candidate_resume cannot be empty")

        if not any(char.isalnum() for char in value):
            raise ValueError("candidate_resume must contain readable text")

        return value


@app.post("/api/v1/match")
def match(payload: MatchRequest):
    start = time.perf_counter()

    job = {
        "mandatory_skills": payload.required_skills,
        "preferred_skills": payload.preferred_skills,
        "description": (
            payload.job_title + " "
            + " ".join(
                payload.required_skills + payload.preferred_skills
            )
        ),
        "required_years": 0,
    }

    mode = os.getenv("MATCHER_MODE", "hybrid").strip().lower()

    if mode == "deterministic_only":
        result = rank_with_deterministic_fallback(
            payload.candidate_resume,
            job,
        )
    elif mode == "hybrid":
        result = rank_with_safe_feedback(
            payload.candidate_resume,
            payload.candidate_years_exp,
            job,
        )
    else:
        raise ValueError(f"Unsupported MATCHER_MODE: {mode}")

    return {
        "score": result["score"],
        "matched_required": result["matched_required"],
        "missing_required": result["missing_required"],
        "feedback": result["feedback"],
        "safety_flags": result["safety_flags"],
        "model_version": MODEL_VERSION,
        "latency_ms": round(
            (time.perf_counter() - start) * 1000, 1
        ),
        "request_id": "req_" + uuid.uuid4().hex[:6],
    }


@app.get("/healthz")
def healthz():
    return {
        "status": "ok",
        "model_version": MODEL_VERSION
    }