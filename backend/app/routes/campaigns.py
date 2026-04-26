from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from app.database import get_session
from app.logging import get_logger
from app.models import Campaign, Candidate, CandidateState
from app.schemas import CampaignCreate, CampaignRead, CampaignSummary

router = APIRouter(prefix="/campaigns", tags=["campaigns"])
log = get_logger("campaigns")


@router.post("", response_model=CampaignRead, status_code=status.HTTP_201_CREATED)
def create_campaign(payload: CampaignCreate, session: Session = Depends(get_session)) -> Campaign:
    campaign = Campaign(
        role_title=payload.role_title,
        stack_requirements=[req.model_dump() for req in payload.stack_requirements],
        comp_band=payload.comp_band.model_dump(),
        max_notice_days=payload.max_notice_days,
        location_requirement=payload.location_requirement.model_dump(),
        work_auth_requirement=payload.work_auth_requirement,
        custom_questions=payload.custom_questions,
    )
    session.add(campaign)
    session.commit()
    session.refresh(campaign)
    log.info("campaign.created", campaign_id=str(campaign.id), role=campaign.role_title)
    return campaign


@router.get("", response_model=list[CampaignSummary])
def list_campaigns(session: Session = Depends(get_session)) -> list[CampaignSummary]:
    campaigns = session.exec(select(Campaign).order_by(Campaign.created_at.desc())).all()
    out: list[CampaignSummary] = []
    for c in campaigns:
        total = session.exec(
            select(Candidate).where(Candidate.campaign_id == c.id)
        ).all()
        pending = [cand for cand in total if cand.state == CandidateState.pending]
        out.append(
            CampaignSummary(
                id=c.id,
                role_title=c.role_title,
                candidate_count=len(total),
                pending_count=len(pending),
                created_at=c.created_at,
            )
        )
    return out


@router.get("/{campaign_id}", response_model=CampaignRead)
def get_campaign(campaign_id: UUID, session: Session = Depends(get_session)) -> Campaign:
    campaign = session.get(Campaign, campaign_id)
    if not campaign:
        raise HTTPException(status_code=404, detail="campaign not found")
    return campaign
