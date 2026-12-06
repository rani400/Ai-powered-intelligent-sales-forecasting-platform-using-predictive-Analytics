"""Module 5: Conversation Intelligence & Meeting Summarization Router."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.conversation import ActivityItem, InteractionCreate, InteractionRead
from app.services import conversation_service

router = APIRouter(prefix='/api/conversations', tags=['Module 5 · Conversation Intelligence'])


@router.post('/summarize', response_model=InteractionRead)
def summarize_and_save_interaction(payload: InteractionCreate, db: Session = Depends(get_db)):
    """Analyze a call/meeting transcript, generate summary, action items, sentiment, and persist it."""
    return conversation_service.create_interaction(db, payload)


@router.get('/lead/{lead_id}', response_model=list[InteractionRead])
def get_interactions(lead_id: int, db: Session = Depends(get_db)):
    """Get all summarized interactions recorded for a specific prospect."""
    return conversation_service.get_interactions_by_lead(db, lead_id)


@router.get('/recent', response_model=list[ActivityItem])
def get_recent_activities(limit: int = Query(default=30, ge=1, le=100), db: Session = Depends(get_db)):
    """Unified chronological activity feed aggregating meetings, CRM syncs, and outreach drafts."""
    return conversation_service.get_recent_activity_feed(db, limit)


@router.get('/samples')
def get_sample_transcripts():
    """Return pre-configured sales meeting transcripts for quick demo evaluation."""
    return conversation_service.SAMPLE_TRANSCRIPTS

