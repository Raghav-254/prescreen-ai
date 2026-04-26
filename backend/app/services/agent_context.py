"""Composes Bolna dynamic-variable payloads from campaign + candidate rows.

See design_doc §6.4 for the variable contract.
"""
from typing import Any

from app.config import settings
from app.models import Campaign, Candidate


def build_location_prose(location_requirement: dict) -> str:
    mode = (location_requirement or {}).get("mode", "onsite")
    city = (location_requirement or {}).get("city")
    if mode == "remote":
        return "fully remote"
    if mode == "hybrid":
        return f"hybrid — 3 days a week in {city}" if city else "hybrid"
    if city:
        return f"fully onsite in {city}"
    return "onsite"


def build_stack_prose(stack_requirements: list[dict]) -> str:
    if not stack_requirements:
        return "no specific stack requirements"
    parts = [f"{item['stack']} with at least {item['min_yoe']} years" for item in stack_requirements]
    return ", ".join(parts)


def build_agent_context(campaign: Campaign, candidate: Candidate) -> dict[str, Any]:
    return {
        "candidate_name": candidate.name,
        "role_title": campaign.role_title,
        "company_name": settings.default_company_name,
        "stack_requirements": campaign.stack_requirements,
        "stack_prose": build_stack_prose(campaign.stack_requirements),
        "location_prose": build_location_prose(campaign.location_requirement),
        "max_notice_days": campaign.max_notice_days,
        "custom_questions": campaign.custom_questions,
        "followup_days": settings.default_followup_days,
    }
