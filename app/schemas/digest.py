from typing import Optional, Dict
from datetime import datetime
from pydantic import BaseModel, ConfigDict

class DigestBase(BaseModel):
    summary: str
    notification_count: int
    highest_urgency: float
    time_saved_minutes: int
    app_grouping: Dict[str, int]

class DigestCreate(DigestBase):
    user_id: str

class DigestResponse(DigestBase):
    id: str
    user_id: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
