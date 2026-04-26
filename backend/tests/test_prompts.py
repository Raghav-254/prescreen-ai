"""Smoke tests on the recruiter-screen prompt content.

These catch accidental edits that would silently break the agent at runtime
(missing variables, dropped guardrails, missing extraction fields).
"""
from app.prompts.recruiter_screen import (
    EXTRACTION_PROMPT,
    PROMPT_VERSION,
    SYSTEM_PROMPT,
    WELCOME_MESSAGE,
    render_all,
)


# ---------- Welcome message ----------

def test_welcome_includes_consent_disclosure():
    assert "AI assistant" in WELCOME_MESSAGE, "consent disclosure (AI nature) missing"
    assert "recorded" in WELCOME_MESSAGE, "consent disclosure (recording) missing"


def test_welcome_uses_dynamic_variables():
    # Bolna uses (var) parenthesis syntax — verified empirically that {{var}} is literal.
    for var in ("{candidate_name}", "{company_name}", "{role_title}"):
        assert var in WELCOME_MESSAGE, f"welcome message missing variable {var}"


def test_welcome_uses_only_single_brace_syntax():
    """Regression guard: Bolna uses {var}, NOT {{var}} or (var)."""
    assert "{{" not in WELCOME_MESSAGE, "found {{...}} — Bolna treats this as literal {var}"
    # parens-as-variables: only flag when paired with a known variable name
    for var_name in ("candidate_name", "company_name", "role_title"):
        assert f"({var_name})" not in WELCOME_MESSAGE, f"found ({var_name}) — Bolna won't substitute parens"


# ---------- System prompt structure ----------

def test_system_prompt_has_all_required_sections():
    required_sections = [
        "# ROLE",
        "# GOAL",
        "# STYLE",
        "# OPENING",
        "# SCREENING FLOW",
        "# GUARDRAILS",
        "# BEHAVIOR",
        "# TERMINATION",
    ]
    for section in required_sections:
        assert section in SYSTEM_PROMPT, f"system prompt missing section: {section!r}"


def test_system_prompt_uses_all_dynamic_variables():
    required_vars = [
        "{candidate_name}",
        "{company_name}",
        "{role_title}",
        "{stack_requirements}",
        "{location_prose}",
        "{custom_questions}",
        "{followup_days}",
    ]
    for var in required_vars:
        assert var in SYSTEM_PROMPT, f"system prompt missing variable {var}"


def test_system_prompt_uses_only_single_brace_syntax():
    """Regression guard: Bolna uses {var}, NOT {{var}} or (var)."""
    assert "{{" not in SYSTEM_PROMPT, "found {{...}} — Bolna treats this as literal {var}"
    for var_name in (
        "candidate_name",
        "company_name",
        "role_title",
        "stack_requirements",
        "location_prose",
        "custom_questions",
        "followup_days",
    ):
        assert f"({var_name})" not in SYSTEM_PROMPT, f"found ({var_name}) — parens are not substituted"


def test_system_prompt_forbids_protected_attributes():
    """Hard guardrail — the prompt MUST forbid asking about legally-protected attributes."""
    forbidden_topics = ["age", "marital status", "religion", "caste", "disability"]
    lower = SYSTEM_PROMPT.lower()
    for topic in forbidden_topics:
        assert topic in lower, f"prompt should explicitly forbid asking about {topic!r}"


def test_system_prompt_has_hard_call_cap():
    """The 10-minute hard cap is non-negotiable — verify it's in the prompt."""
    assert "10 minutes" in SYSTEM_PROMPT, "hard 10-minute cap missing from prompt"
    assert "HARD CAP" in SYSTEM_PROMPT, "HARD CAP marker missing"


# ---------- Extraction prompt ----------

def test_extraction_prompt_lists_six_critical_fields():
    """The scoring engine depends on all 6 critical fields being requested."""
    required_fields = [
        "current_comp",
        "expected_comp",
        "notice_period_days",
        "location_preference",
        "work_auth",
        "stack_experience",
        "interest_level",
        "custom_answers",
    ]
    for field in required_fields:
        assert field in EXTRACTION_PROMPT, f"extraction prompt missing field: {field}"


def test_extraction_prompt_forbids_fabrication():
    assert (
        "NEVER fabricate" in EXTRACTION_PROMPT
        or "never fabricate" in EXTRACTION_PROMPT.lower()
    ), "extraction prompt must explicitly forbid fabricating numbers"


def test_extraction_prompt_specifies_inr_units():
    """INR-rupees-as-integer is what scoring expects (e.g. ₹32L = 3200000)."""
    assert "INR" in EXTRACTION_PROMPT
    assert "3200000" in EXTRACTION_PROMPT, "concrete unit example (₹32L = 3200000) missing"


# ---------- Bundle ----------

def test_render_all_returns_canonical_keys():
    out = render_all()
    assert set(out.keys()) == {"version", "welcome_message", "system_prompt", "extraction_prompt"}
    assert out["version"] == PROMPT_VERSION
    assert out["welcome_message"] == WELCOME_MESSAGE
    assert out["system_prompt"] == SYSTEM_PROMPT
    assert out["extraction_prompt"] == EXTRACTION_PROMPT
