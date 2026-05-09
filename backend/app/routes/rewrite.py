import hashlib
import logging
from fastapi import APIRouter, HTTPException, Request, Depends
from pydantic import BaseModel, field_validator
from app.services.llm_service import rewrite_batch
from app.services.cache_service import get_cached, set_cached
from app.services.safety_service import is_safe_input, is_safe_output, sanitize_input
from app.utils.text_utils import clean_text, is_worth_rewriting

logger = logging.getLogger(__name__)
router = APIRouter()

VALID_MODES = {"genz", "gamer", "brainrot", "nyc", "chill"}


class RewriteRequest(BaseModel):
    texts: list[str]
    mode: str = "genz"

    @field_validator("texts")
    @classmethod
    def validate_texts(cls, v: list[str]) -> list[str]:
        if not v:
            raise ValueError("texts must not be empty")
        if len(v) > 50:
            raise ValueError("Max 50 texts per request")
        return v

    @field_validator("mode")
    @classmethod
    def validate_mode(cls, v: str) -> str:
        if v not in VALID_MODES:
            return "genz"
        return v


class RewriteResult(BaseModel):
    original: str
    rewritten: str
    cached: bool


class RewriteResponse(BaseModel):
    results: list[RewriteResult]


def _cache_key(text: str, mode: str) -> str:
    return hashlib.sha256(f"{mode}:{text}".encode()).hexdigest()[:32]


@router.post("/rewrite", response_model=RewriteResponse)
async def rewrite(req: RewriteRequest):
    results: list[RewriteResult | None] = [None] * len(req.texts)
    to_rewrite: list[str] = []
    to_rewrite_indices: list[int] = []
    cache_keys: list[str] = []

    for i, raw_text in enumerate(req.texts):
        text = clean_text(sanitize_input(raw_text))

        # Skip empty, unsafe, or not worth rewriting
        if not text or not is_safe_input(text) or not is_worth_rewriting(text):
            results[i] = RewriteResult(original=raw_text, rewritten=raw_text, cached=False)
            continue

        key = _cache_key(text, req.mode)
        cached = await get_cached(key)

        if cached:
            results[i] = RewriteResult(original=raw_text, rewritten=cached, cached=True)
        else:
            to_rewrite.append(text)
            to_rewrite_indices.append(i)
            cache_keys.append(key)

    if to_rewrite:
        rewritten_texts = await rewrite_batch(to_rewrite, req.mode)

        for idx, (original_index, key, rewritten) in enumerate(
            zip(to_rewrite_indices, cache_keys, rewritten_texts)
        ):
            original_raw = req.texts[original_index]
            safe_output = rewritten if is_safe_output(rewritten) else original_raw
            results[original_index] = RewriteResult(
                original=original_raw,
                rewritten=safe_output,
                cached=False,
            )
            await set_cached(key, safe_output)

    return RewriteResponse(results=[r for r in results if r is not None])


@router.get("/modes")
async def get_modes():
    return {"modes": list(VALID_MODES)}
