from datetime import datetime
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from app.database import get_session
from app.logging import get_logger
from app.models import Call, CallState, Campaign, Candidate, CandidateState
from app.schemas import CallTriggerResponse
from app.services.agent_context import build_agent_context
from app.services.bolna import VoiceProviderError, get_voice_provider

router = APIRouter(tags=["calls"])
log = get_logger("calls")


@router.post(
    "/candidates/{candidate_id}/call",
    response_model=CallTriggerResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def trigger_call(candidate_id: UUID, session: Session = Depends(get_session)) -> CallTriggerResponse:
    candidate = session.get(Candidate, candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="candidate not found")

    if candidate.state in (CandidateState.calling,):
        raise HTTPException(status_code=409, detail="a call is already in progress for this candidate")

    existing_call = session.exec(
        select(Call).where(Call.candidate_id == candidate_id, Call.state == CallState.initiated)
    ).first()
    if existing_call:
        raise HTTPException(status_code=409, detail="a call has already been initiated for this candidate")

    campaign = session.get(Campaign, candidate.campaign_id)
    if not campaign:
        raise HTTPException(status_code=500, detail="campaign missing for candidate")

    context = build_agent_context(campaign, candidate)
    provider = get_voice_provider()

    log.info(
        "call.trigger.attempt",
        candidate_id=str(candidate.id),
        campaign_id=str(campaign.id),
    )

    try:
        bolna_call_id = await provider.place_call(candidate.phone, context)
    except VoiceProviderError as exc:
        log.error("call.trigger.provider_failure", error=str(exc))
        raise HTTPException(status_code=503, detail=f"voice provider error: {exc}") from exc

    call = Call(
        candidate_id=candidate.id,
        bolna_call_id=bolna_call_id,
        state=CallState.initiated,
        started_at=datetime.utcnow(),
    )
    session.add(call)

    candidate.state = CandidateState.calling
    candidate.updated_at = datetime.utcnow()
    session.add(candidate)
    session.commit()
    session.refresh(call)

    log.info(
        "call.trigger.success",
        candidate_id=str(candidate.id),
        call_id=str(call.id),
        bolna_call_id=bolna_call_id,
    )

    return CallTriggerResponse(call_id=call.id, bolna_call_id=bolna_call_id, state=call.state)
