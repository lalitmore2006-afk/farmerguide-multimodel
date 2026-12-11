"""
AgriMind AI — Translation API Router
Translates engine text shown on the feature pages (advisories, notes, crop and disease names) into the
user's app language. The UI's own labels are translated in the frontend; this endpoint covers text that
comes from the engines. Every translation is verified (numbers and chemical names unchanged, see
app/ml/translator.py); a string that cannot be translated safely comes back as null and the page shows
the English text.
"""

from typing import List

from fastapi import APIRouter, Depends
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field, field_validator

from app.ml import translator
from app.models import User
from app.utils.auth import get_current_user
from app.utils.rate_limit import enforce, translate_limiter

router = APIRouter(prefix="/i18n", tags=["Translation"])

MAX_TEXTS = 60
MAX_TEXT_CHARS = translator.MAX_TEXT_CHARS


class TranslateRequest(BaseModel):
    language: str = Field(..., pattern=r"^(hi|mr)$")
    texts: List[str] = Field(..., min_length=1, max_length=MAX_TEXTS)

    @field_validator("texts")
    @classmethod
    def _bounded(cls, value: List[str]) -> List[str]:
        if any(len(t) > MAX_TEXT_CHARS for t in value):
            raise ValueError(f"each text must be at most {MAX_TEXT_CHARS} characters")
        return value


@router.post("/translate")
async def translate(data: TranslateRequest, current_user: User = Depends(get_current_user)):
    """{language, translations: [string | null], status}. status: ok (every text translated), partial
    (some are null: show those in English), unavailable (no AI provider available right now)."""
    enforce(translate_limiter, current_user.id, "Too many translation requests. Please wait a minute.")
    results, stats = await run_in_threadpool(translator.translate_texts, data.texts, data.language)
    missing = sum(1 for r in results if r is None)
    if not missing:
        state = "ok"
    elif missing == len(results) and not translator.is_available():
        state = "unavailable"
    else:
        state = "partial"
    return {"language": data.language, "translations": results, "status": state,
            "cached": stats["cached"]}
