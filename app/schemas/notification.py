from typing import Optional
from datetime import datetime
from pydantic import BaseModel, ConfigDict

class NotificationBase(BaseModel):
    sender: str
    app_name: str
    title: str
    message: str
    urgency_score: float
    focus_score_at_arrival: int
    status: str # Allowed, Blocked, Critical
    decision_text: Optional[str] = None

class NotificationCreate(NotificationBase):
    user_id: str

class NotificationUpdate(BaseModel):
    status: Optional[str] = None
    decision_text: Optional[str] = None

class NotificationInDB(NotificationBase):
    id: str
    user_id: str
    created_at: datetime
    updated_at: datetime
    deleted_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)

class DecisionRequest(BaseModel):
    app_name: str
    sender: str
    title: str
    message: str
    urgency_score: float
    focus_score: int

class DecisionResponse(BaseModel):
    decision: str
    reason: str
    current_focus: int
    urgency: float
    queue_status: str

class DecisionLogResponse(BaseModel):
    id: str
    app_name: str
    sender: str
    title: str
    message: str
    decision: str
    reason: str
    current_focus: int
    urgency: float
    queue_status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
