"""Server-side LLM extraction — converts a transcript or Bolna prose summary
into the structured JSON our scoring engine expects.

This is the *production* extraction path because Bolna's "Free Text" extraction
wraps LLM output in their own subjective/objective/confidence schema rather
than emitting our §6.5 JSON shape. We let Bolna give us either:
  - the prose `subjective` summary, or
  - the full transcript

…and ask OpenAI to extract our JSON shape from that.

Design refs: §4.5 (LLM provider abstraction), §6.5 (extraction JSON shape).
"""
from __future__ import annotations

import json
from typing import Any

from openai import OpenAI, OpenAIError

from app.config import settings
from app.logging import get_logger
from app.prompts.recruiter_screen import OPENAI_EXTRACTION_PROMPT

log = get_logger("openai_extraction")


class ExtractionFailure(Exception):
    """Raised when OpenAI extraction fails (API error, parse error, missing key)."""


def extract_screening_data(source_text: str, model: str = "gpt-4o-mini") -> dict[str, Any]:
    """Convert a transcript or prose summary into our §6.5 JSON shape.

    Args:
        source_text: candidate transcript or prose summary from Bolna's `subjective`.
        model: OpenAI model to use. Default gpt-4o-mini (cheap + fast).

    Returns:
        Dict matching the §6.5 extraction schema.

    Raises:
        ExtractionFailure on missing API key, empty input, API error, or invalid JSON.
    """
    if not settings.openai_api_key:
        raise ExtractionFailure("OPENAI_API_KEY is not configured")
    if not source_text or not source_text.strip():
        raise ExtractionFailure("source text is empty")

    client = OpenAI(api_key=settings.openai_api_key)

    try:
        response = client.chat.completions.create(
            model=model,
            response_format={"type": "json_object"},
            temperature=0.1,
            messages=[
                {"role": "system", "content": OPENAI_EXTRACTION_PROMPT},
                {"role": "user", "content": source_text},
            ],
        )
    except OpenAIError as exc:
        log.error("openai_extraction.api_error", error=str(exc), model=model)
        raise ExtractionFailure(f"OpenAI API error: {exc}") from exc

    raw = response.choices[0].message.content if response.choices else None
    if not raw:
        log.error("openai_extraction.empty_content")
        raise ExtractionFailure("OpenAI returned empty content")

    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as exc:
        log.error("openai_extraction.json_parse_error", raw=raw[:500], error=str(exc))
        raise ExtractionFailure(f"OpenAI returned invalid JSON: {exc}") from exc

    if not isinstance(parsed, dict):
        raise ExtractionFailure(f"OpenAI returned non-object JSON: {type(parsed).__name__}")

    log.info(
        "openai_extraction.success",
        model=model,
        tokens_in=response.usage.prompt_tokens if response.usage else None,
        tokens_out=response.usage.completion_tokens if response.usage else None,
    )
    return parsed


def find_bolna_subjective(extracted_data: Any) -> str | None:
    """Recursively search Bolna's extraction wrapper for a usable prose summary.

    Bolna's "Free Text" extraction nests output under arbitrary rule names like:
      extracted_data:
        Screening_data:
          screening_data:
            subjective: "<prose summary>"
            objective: null
            confidence: 1
            ...

    Returns the first non-empty `subjective` string found; None if not present.
    """
    if not isinstance(extracted_data, dict):
        return None
    val = extracted_data.get("subjective")
    if isinstance(val, str) and val.strip():
        return val
    for v in extracted_data.values():
        found = find_bolna_subjective(v)
        if found:
            return found
    return None
