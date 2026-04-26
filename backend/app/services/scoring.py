"""Deterministic fit-score engine.

Pure function of (extraction, campaign requirements) → (overall_score, hard_dq, breakdown).
Rationale: design_doc §4.4 AD-4.

Scoring model
-------------
Each requirement is evaluated to pass | soft | fail:
  - comp_within_band: pass if expected_comp.fixed inside band; soft if <= 15% over max
                      (negotiable); fail otherwise. Hard DQ on fail.
  - notice_within_max: pass if notice_period_days <= max; soft if within 30 days over;
                       fail otherwise. Hard DQ on fail.
  - location_match: pass if candidate's mode matches; soft if candidate open to negotiation;
                    fail otherwise. Hard DQ on fail.
  - work_auth: pass if match; fail otherwise. Hard DQ on fail.
  - stack/<name>: per-stack requirement — pass if yoe >= min; soft if within 1 year short
                  AND depth == primary; fail otherwise. Not a hard DQ; weighted.
  - interest_level: pass if >= 3/5; soft if == 2; fail if <= 1. Not a hard DQ.

Overall score
-------------
100 points distributed as:
  - 25 comp_within_band
  - 15 notice_within_max
  - 15 location_match
  - 10 work_auth
  - 25 stack requirements (evenly split across them; primary-depth bonus)
  - 10 interest_level

soft awards 60% of the points, fail awards 0.
If any hard-DQ requirement fails, `hard_dq=True` regardless of the summed score.
"""
from __future__ import annotations

from typing import Any


Status = str  # "pass" | "soft" | "fail"


def _status_points(status: Status, full: float) -> float:
    return {"pass": full, "soft": full * 0.6, "fail": 0.0}.get(status, 0.0)


def _score_comp(extraction: dict, requirements: dict) -> tuple[Status, str]:
    band = requirements.get("comp_band") or {}
    expected = (extraction.get("expected_comp") or {}).get("fixed")
    if expected is None:
        return "fail", "expected comp not captured"
    fixed_min = band.get("fixed_min", 0)
    fixed_max = band.get("fixed_max", 0)
    if fixed_min <= expected <= fixed_max:
        return "pass", f"expected {_fmt_inr(expected)} inside band"
    if expected > fixed_max and expected <= fixed_max * 1.15 and (extraction.get("expected_comp") or {}).get("negotiable"):
        return "soft", f"expected {_fmt_inr(expected)} over {_fmt_inr(fixed_max)}, candidate flagged negotiable"
    return "fail", f"expected {_fmt_inr(expected)} outside band {_fmt_inr(fixed_min)}–{_fmt_inr(fixed_max)}"


def _score_notice(extraction: dict, requirements: dict) -> tuple[Status, str]:
    max_days = requirements.get("max_notice_days")
    notice = extraction.get("notice_period_days")
    if notice is None:
        return "fail", "notice period not captured"
    if max_days is None:
        return "pass", f"{notice} days"
    if notice <= max_days:
        return "pass", f"{notice} days within {max_days}-day ceiling"
    if notice <= max_days + 30:
        return "soft", f"{notice} days vs {max_days}-day ceiling; potentially negotiable"
    return "fail", f"{notice} days exceeds {max_days}-day ceiling by more than a month"


def _score_location(extraction: dict, requirements: dict) -> tuple[Status, str]:
    required = (requirements.get("location_requirement") or {}).get("mode")
    candidate_mode = (extraction.get("location_preference") or {}).get("mode")
    if not candidate_mode:
        return "fail", "location preference not captured"
    if not required:
        return "pass", f"candidate prefers {candidate_mode}"
    if candidate_mode == required:
        return "pass", f"both {required}"
    if required == "remote" and candidate_mode == "hybrid":
        return "soft", "role is remote; candidate prefers hybrid"
    if required == "hybrid" and candidate_mode == "remote":
        return "soft", "role is hybrid; candidate prefers remote"
    return "fail", f"candidate wants {candidate_mode}, role is {required}"


def _score_work_auth(extraction: dict, requirements: dict) -> tuple[Status, str]:
    required = requirements.get("work_auth_requirement")
    candidate = extraction.get("work_auth")
    if not candidate:
        return "fail", "work auth not captured"
    if required in (None, "", "any_work_auth"):
        return "pass", candidate
    if required == candidate:
        return "pass", candidate
    return "fail", f"candidate is {candidate}, role requires {required}"


def _score_stack(extraction: dict, req: dict) -> tuple[Status, str]:
    """Score one stack requirement."""
    target_stack = req.get("stack", "").lower()
    min_yoe = req.get("min_yoe", 0)

    experiences = extraction.get("stack_experience") or []
    for exp in experiences:
        if exp.get("stack", "").lower() == target_stack:
            yoe = exp.get("yoe", 0)
            depth = exp.get("depth", "primary")
            if yoe >= min_yoe:
                return "pass", f"{yoe} yrs {target_stack}, {depth}"
            if yoe >= min_yoe - 1 and depth == "primary":
                return "soft", f"{yoe} yrs {target_stack} (1 short), primary — trainable"
            return "fail", f"{yoe} yrs {target_stack} vs {min_yoe} yr min, {depth}"

    return "fail", f"no {target_stack} experience captured"


def _score_interest(extraction: dict) -> tuple[Status, str]:
    level = extraction.get("interest_level")
    if level is None:
        return "fail", "interest level not captured"
    if level >= 3:
        return "pass", f"{level}/5"
    if level == 2:
        return "soft", f"{level}/5 — lukewarm"
    return "fail", f"{level}/5 — low interest"


def _fmt_inr(v: float | int) -> str:
    lakhs = v / 100000
    return f"₹{lakhs:.1f}L"


def score_candidate(extraction: dict, campaign_requirements: dict) -> dict[str, Any]:
    """Compute the fit score. Returns dict with overall_score, hard_dq, breakdown."""
    breakdown: list[dict] = []
    hard_dq = False

    # Non-stack requirements
    st, reason = _score_comp(extraction, campaign_requirements)
    breakdown.append({"req": "comp_within_band", "status": st, "reason": reason})
    if st == "fail":
        hard_dq = True
    comp_pts = _status_points(st, 25)

    st, reason = _score_notice(extraction, campaign_requirements)
    breakdown.append({"req": "notice_within_max", "status": st, "reason": reason})
    if st == "fail":
        hard_dq = True
    notice_pts = _status_points(st, 15)

    st, reason = _score_location(extraction, campaign_requirements)
    breakdown.append({"req": "location_match", "status": st, "reason": reason})
    if st == "fail":
        hard_dq = True
    loc_pts = _status_points(st, 15)

    st, reason = _score_work_auth(extraction, campaign_requirements)
    breakdown.append({"req": "work_auth", "status": st, "reason": reason})
    if st == "fail":
        hard_dq = True
    auth_pts = _status_points(st, 10)

    # Stack requirements
    stacks = campaign_requirements.get("stack_requirements") or []
    stack_pts = 0.0
    if stacks:
        per_stack_full = 25.0 / len(stacks)
        for req in stacks:
            st, reason = _score_stack(extraction, req)
            breakdown.append({
                "req": f"stack::{req.get('stack')}",
                "status": st,
                "reason": reason,
            })
            stack_pts += _status_points(st, per_stack_full)
    else:
        stack_pts = 25.0

    # Interest level
    st, reason = _score_interest(extraction)
    breakdown.append({"req": "interest_level", "status": st, "reason": reason})
    interest_pts = _status_points(st, 10)

    total = round(comp_pts + notice_pts + loc_pts + auth_pts + stack_pts + interest_pts)
    total = max(0, min(100, total))

    return {
        "overall_score": total,
        "hard_dq": hard_dq,
        "breakdown": breakdown,
    }
