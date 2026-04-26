"""Tests for the OpenAI extraction fallback path.

OpenAI is mocked — these tests verify our orchestration (prose detection,
JSON parsing, error paths), not the LLM itself.
"""
import json
from unittest.mock import MagicMock, patch

import pytest

from app.services.openai_extraction import (
    ExtractionFailure,
    extract_screening_data,
    find_bolna_subjective,
)


# ---------- find_bolna_subjective ----------

def test_find_subjective_top_level():
    payload = {"subjective": "candidate is a backend engineer..."}
    assert find_bolna_subjective(payload) == "candidate is a backend engineer..."


def test_find_subjective_deeply_nested():
    """Bolna nests under rule name → screening_data → subjective."""
    payload = {
        "Screening_data": {
            "screening_data": {
                "subjective": "candidate prose...",
                "objective": None,
                "confidence": 1,
            }
        }
    }
    assert find_bolna_subjective(payload) == "candidate prose..."


def test_find_subjective_empty_returns_none():
    assert find_bolna_subjective({"subjective": ""}) is None
    assert find_bolna_subjective({"subjective": "   "}) is None


def test_find_subjective_no_match_returns_none():
    assert find_bolna_subjective({"foo": "bar", "baz": {"qux": "quux"}}) is None


def test_find_subjective_non_dict_returns_none():
    assert find_bolna_subjective(None) is None
    assert find_bolna_subjective("string") is None
    assert find_bolna_subjective([{"subjective": "x"}]) is None


# ---------- extract_screening_data ----------

VALID_EXTRACTION = {
    "current_comp": {"fixed": 3200000, "variable": 400000, "currency": "INR"},
    "expected_comp": {"fixed": 4500000, "currency": "INR", "negotiable": True},
    "notice_period_days": 60,
    "location_preference": {"mode": "hybrid", "preferred_city": "Bangalore"},
    "work_auth": "india_citizen",
    "stack_experience": [{"stack": "Go", "yoe": 4, "depth": "primary"}],
    "interest_level": 4,
    "custom_answers": {"q_0": "yes", "q_1": None},
}


def _mock_openai_response(content: str | dict) -> MagicMock:
    body = content if isinstance(content, str) else json.dumps(content)
    msg = MagicMock(); msg.content = body
    choice = MagicMock(); choice.message = msg
    usage = MagicMock(); usage.prompt_tokens = 100; usage.completion_tokens = 50
    resp = MagicMock(); resp.choices = [choice]; resp.usage = usage
    return resp


def test_extract_returns_parsed_json(monkeypatch):
    monkeypatch.setattr("app.services.openai_extraction.settings.openai_api_key", "test-key")
    with patch("app.services.openai_extraction.OpenAI") as mock_client_cls:
        mock_client = mock_client_cls.return_value
        mock_client.chat.completions.create.return_value = _mock_openai_response(VALID_EXTRACTION)
        result = extract_screening_data("candidate prose summary...")
    assert result == VALID_EXTRACTION


def test_extract_raises_on_missing_api_key(monkeypatch):
    monkeypatch.setattr("app.services.openai_extraction.settings.openai_api_key", "")
    with pytest.raises(ExtractionFailure, match="OPENAI_API_KEY"):
        extract_screening_data("some text")


def test_extract_raises_on_empty_input(monkeypatch):
    monkeypatch.setattr("app.services.openai_extraction.settings.openai_api_key", "test-key")
    with pytest.raises(ExtractionFailure, match="empty"):
        extract_screening_data("")
    with pytest.raises(ExtractionFailure, match="empty"):
        extract_screening_data("   ")


def test_extract_raises_on_invalid_json(monkeypatch):
    monkeypatch.setattr("app.services.openai_extraction.settings.openai_api_key", "test-key")
    with patch("app.services.openai_extraction.OpenAI") as mock_client_cls:
        mock_client = mock_client_cls.return_value
        mock_client.chat.completions.create.return_value = _mock_openai_response("not valid json {{{")
        with pytest.raises(ExtractionFailure, match="invalid JSON"):
            extract_screening_data("some text")


def test_extract_raises_on_non_object_json(monkeypatch):
    monkeypatch.setattr("app.services.openai_extraction.settings.openai_api_key", "test-key")
    with patch("app.services.openai_extraction.OpenAI") as mock_client_cls:
        mock_client = mock_client_cls.return_value
        mock_client.chat.completions.create.return_value = _mock_openai_response("[1, 2, 3]")
        with pytest.raises(ExtractionFailure, match="non-object"):
            extract_screening_data("some text")


def test_extract_raises_on_api_error(monkeypatch):
    from openai import OpenAIError
    monkeypatch.setattr("app.services.openai_extraction.settings.openai_api_key", "test-key")
    with patch("app.services.openai_extraction.OpenAI") as mock_client_cls:
        mock_client = mock_client_cls.return_value
        mock_client.chat.completions.create.side_effect = OpenAIError("rate limited")
        with pytest.raises(ExtractionFailure, match="OpenAI API error"):
            extract_screening_data("some text")
