"""Pydantic schemas for Module 6: Sales Analytics, Forecasting, Kanban, and Recommendations."""
from datetime import datetime
from typing import Any
from pydantic import BaseModel, ConfigDict
from app.schemas.lead import LeadStatus


class StageMetric(BaseModel):
    stage: str
    count: int
    pipeline_value: float
    weighted_value: float
    avg_probability: float


class IndustryMetric(BaseModel):
    industry: str
    count: int
    pipeline_value: float
    weighted_value: float
    avg_score: float
    avg_probability: float


class ScoreBucket(BaseModel):
    band: str
    count: int


class KanbanCard(BaseModel):
    lead_id: int
    company_name: str
    contact_name: str | None = None
    industry: str | None = None
    lead_status: str
    company_size: str | None = None
    engagement_score: float
    estimated_value: float
    lead_score: float
    priority_band: str
    conversion_probability: float
    prediction_mode: str
    recommended_action: str
    suggested_outreach_goal: str


class FollowUpRecommendation(BaseModel):
    lead_id: int
    company_name: str
    contact_name: str | None = None
    industry: str | None = None
    lead_status: str
    lead_score: float
    conversion_probability: float
    priority: str
    recommended_action: str
    reason: str
    channel_mix: str
    timing: str
    suggested_outreach_goal: str
    estimated_value: float


class ForecastPoint(BaseModel):
    period: str
    baseline_pipeline: float
    predicted_revenue: float
    optimistic_revenue: float
    expected_conversions: float


class AnalyticsOverview(BaseModel):
    total_leads: int
    active_leads: int
    qualified_leads: int
    converted_leads: int
    conversion_rate: float
    pipeline_value: float
    weighted_pipeline_value: float
    predicted_conversions: float
    avg_response_time_hours: float
    avg_sales_cycle_days: float
    avg_lead_score: float
    avg_conversion_probability: float
    total_outreach_drafts: int
    total_interactions: int
    total_crm_syncs: int
    stage_funnel: list[StageMetric]
    industry_metrics: list[IndustryMetric]
    score_distribution: list[ScoreBucket]
    kanban_pipeline: dict[str, list[KanbanCard]]
    follow_up_recommendations: list[FollowUpRecommendation]
    forecast_series: list[ForecastPoint]
    model_status: dict[str, Any]
    methodology_note: str


class SnapshotCreate(BaseModel):
    snapshot_label: str = 'Scheduled Pipeline Snapshot'


class SnapshotRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    analytics_id: int
    snapshot_label: str
    total_leads: int
    active_leads: int
    qualified_leads: int
    converted_leads: int
    conversion_rate: float
    pipeline_value: float
    weighted_pipeline_value: float
    avg_response_time_hours: float
    avg_sales_cycle_days: float
    avg_lead_score: float
    avg_conversion_probability: float
    stage_breakdown: dict[str, Any]
    industry_breakdown: dict[str, Any]
    created_at: datetime


class StageMoveRequest(BaseModel):
    lead_status: LeadStatus
    recompute_score: bool = True
