from datetime import datetime
from typing import Any, Optional
from pydantic import BaseModel, ConfigDict, Field


class InteractionCreate(BaseModel):
    lead_id: int
    title: str = Field(min_length=2, max_length=200)
    interaction_type: str = Field(default="Call", max_length=50)
    raw_transcript: str = Field(min_length=10)


class ActionItem(BaseModel):
    task: str
    owner: str = "Sales Team"
    priority: str = "Medium"
    due: Optional[str] = None


class InteractionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    interaction_id: int
    lead_id: int
    interaction_type: str
    title: str
    raw_transcript: str
    executive_summary: str
    key_discussion_points: list[str]
    action_items: list[dict[str, Any]]
    sentiment: str
    created_at: datetime


class ActivityItem(BaseModel):
    activity_id: str
    activity_type: str
    lead_id: int
    company_name: str
    title: str
    description: str
    status: str
    created_at: datetime

