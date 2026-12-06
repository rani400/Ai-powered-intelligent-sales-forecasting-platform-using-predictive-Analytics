from datetime import datetime, timezone
from sqlalchemy import String, Integer, DateTime, Text, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class SalesInteraction(Base):
    __tablename__ = 'sales_interactions'

    interaction_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    lead_id: Mapped[int] = mapped_column(Integer, ForeignKey('leads.lead_id', ondelete='CASCADE'), nullable=False, index=True)
    interaction_type: Mapped[str] = mapped_column(String(50), nullable=False, default='Call')
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    raw_transcript: Mapped[str] = mapped_column(Text, nullable=False)
    executive_summary: Mapped[str] = mapped_column(Text, nullable=False)
    key_discussion_points: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    action_items: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    sentiment: Mapped[str] = mapped_column(String(30), nullable=False, default='Positive')
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    lead = relationship('Lead', back_populates='interactions')

