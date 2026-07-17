from typing import Optional
from pydantic import BaseModel, ConfigDict, Field
from datetime import datetime

class TelemetryBase(BaseModel):
    typing_speed: Optional[int] = 0
    code_changes: Optional[int] = 0
    window_consistency: Optional[int] = 100
    mouse_activity: Optional[int] = 0
    active_window: Optional[str] = "VS Code"
    velocity: Optional[float] = 0.0
    timestamp: Optional[datetime] = Field(default=None, exclude=True)

class TelemetryCreate(TelemetryBase):
    user_id: str
    created_at: Optional[datetime] = None

class TelemetryUpdate(BaseModel):
    typing_speed: Optional[int] = None
    code_changes: Optional[int] = None
    window_consistency: Optional[int] = None
    mouse_activity: Optional[int] = None
    active_window: Optional[str] = None
    velocity: Optional[float] = None

class TelemetryInDB(TelemetryBase):
    id: str
    user_id: str
    created_at: datetime
    updated_at: datetime
    deleted_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
