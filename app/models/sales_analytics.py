from datetime import datetime, timezone
from sqlalchemy import String, Integer, Float, DateTime, JSON
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class SalesAnalytics(Base):
    __tablename__ = 'sales_analytics'

    analytics_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    snapshot_label: Mapped[str] = mapped_column(String(120), nullable=False, default='Pipeline Snapshot')
    total_leads: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    active_leads: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    qualified_leads: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    converted_leads: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    conversion_rate: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    pipeline_value: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    weighted_pipeline_value: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    avg_response_time_hours: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    avg_sales_cycle_days: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    avg_lead_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    avg_conversion_probability: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    stage_breakdown: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    industry_breakdown: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)
