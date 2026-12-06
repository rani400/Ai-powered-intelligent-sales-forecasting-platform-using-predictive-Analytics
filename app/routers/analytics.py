"""Module 6: Sales Analytics, Pipeline Kanban, Forecasting, and Demo Seeding Router."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.analytics import AnalyticsOverview, SnapshotCreate, SnapshotRead, StageMoveRequest
from app.schemas.lead import LeadRead, LeadUpdate
from app.services import analytics_service, lead_service, scoring_service

router = APIRouter(prefix='/api/analytics', tags=['Module 6 · Sales Analytics & Forecasting'])


@router.get('/overview', response_model=AnalyticsOverview)
def analytics_overview(db: Session = Depends(get_db)):
    """Compute live KPIs, funnel, industry performance, Kanban board, follow-up queue, and forecasts."""
    return analytics_service.compute_overview(db)


@router.post('/snapshot', response_model=SnapshotRead, status_code=201)
def create_snapshot(body: SnapshotCreate = SnapshotCreate(), db: Session = Depends(get_db)):
    """Persist a point-in-time analytics snapshot into the sales_analytics table."""
    return analytics_service.save_snapshot(db, body.snapshot_label)


@router.get('/snapshots', response_model=list[SnapshotRead])
def list_snapshots(limit: int = Query(default=25, ge=1, le=100), db: Session = Depends(get_db)):
    """Return historical analytics snapshots."""
    return analytics_service.list_snapshots(db, limit)


@router.patch('/pipeline/{lead_id}/stage', response_model=LeadRead)
def move_pipeline_stage(lead_id: int, body: StageMoveRequest, db: Session = Depends(get_db)):
    """Move a lead to another Kanban pipeline stage and optionally refresh its score."""
    lead = lead_service.update(db, lead_id, LeadUpdate(lead_status=body.lead_status))
    if body.recompute_score:
        scoring_service.compute(db, lead)
    return lead


@router.post('/seed-demo')
def seed_demo(db: Session = Depends(get_db)):
    """Seed realistic demonstration records across all 6 modules."""
    return analytics_service.seed_demo_pipeline(db)
