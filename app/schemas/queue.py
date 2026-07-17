from typing import Optional
from datetime import datetime
from pydantic import BaseModel, ConfigDict

class QueueItemBase(BaseModel):
    sender: str
    app_name: str
    title: str
    message: str
    urgency_score: float
    focus_score_at_arrival: int
    est_release_time: Optional[str] = "5 mins"
    queue_position: int
    status: Optional[str] = "Queued"

class QueueItemCreate(QueueItemBase):
    user_id: str

class QueueItemUpdate(BaseModel):
    queue_position: Optional[int] = None
    status: Optional[str] = None
    est_release_time: Optional[str] = None

class QueueItemInDB(QueueItemBase):
    id: str
    user_id: str
    created_at: datetime
    updated_at: datetime
    deleted_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)

class QueueStats(BaseModel):
    current_queue_size: int
    avg_wait_time: float
    longest_wait: float
    released_today: int
    saved_interruptions: int
