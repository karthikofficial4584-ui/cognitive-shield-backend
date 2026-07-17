from typing import Optional
from datetime import datetime, date
from pydantic import BaseModel, ConfigDict

class AnalyticsBase(BaseModel):
    date: date
    productivity_score: Optional[int] = 0
    deep_focus_minutes: Optional[int] = 0
    prevented_interactions: Optional[int] = 0
    saved_minutes: Optional[int] = 0
    focus_efficiency: Optional[int] = 0
    allowed_notif: Optional[int] = 0
    blocked_notif: Optional[int] = 0
    critical_alerts: Optional[int] = 0
    queued_notif: Optional[int] = 0
    released_notif: Optional[int] = 0
    avg_queue_time: Optional[int] = 0
    avg_velocity: Optional[int] = 0
    switches_prevented: Optional[int] = 0
    attention_stability: Optional[int] = 0

class AnalyticsCreate(AnalyticsBase):
    user_id: str

class AnalyticsUpdate(BaseModel):
    productivity_score: Optional[int] = None
    deep_focus_minutes: Optional[int] = None
    prevented_interactions: Optional[int] = None
    saved_minutes: Optional[int] = None
    focus_efficiency: Optional[int] = None
    allowed_notif: Optional[int] = None
    blocked_notif: Optional[int] = None
    critical_alerts: Optional[int] = None
    queued_notif: Optional[int] = None
    released_notif: Optional[int] = None
    avg_queue_time: Optional[int] = None
    avg_velocity: Optional[int] = None
    switches_prevented: Optional[int] = None
    attention_stability: Optional[int] = None

class AnalyticsInDB(AnalyticsBase):
    id: str
    user_id: str
    created_at: datetime
    updated_at: datetime
    deleted_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)

class ChartAnalyticsResponse(BaseModel):
    average_focus_score: float
    deep_focus_minutes: int
    focus_distribution: dict # e.g. {"Deep Focus": 10, "Focused": 5, ...}
    productivity_score: float
    notifications_allowed: int
    notifications_queued: int
    notifications_released: int
    critical_alerts: int
    saved_interruptions: int
    average_queue_wait_time: float
    longest_queue_wait: float
    total_coding_sessions: int
    focus_history: list # List of integers for charts
