from typing import Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, ConfigDict

class TimelineEventBase(BaseModel):
    event_type: str
    title: str
    description: Optional[str] = None
    metadata_json: Optional[str] = None

class TimelineEventCreate(TimelineEventBase):
    user_id: str
    timestamp: Optional[datetime] = None

class TimelineEventResponse(TimelineEventBase):
    id: str
    user_id: str
    timestamp: datetime
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
