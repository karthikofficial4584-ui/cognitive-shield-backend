from typing import Optional
from datetime import datetime
from pydantic import BaseModel, ConfigDict

class SettingBase(BaseModel):
    focus_threshold: Optional[int] = 75
    urgency_threshold: Optional[float] = 0.50
    enable_notif: Optional[bool] = True
    critical_alerts: Optional[bool] = True
    sound_enabled: Optional[bool] = True
    vibration_enabled: Optional[bool] = True
    queue_auto_release: Optional[bool] = True

class SettingCreate(SettingBase):
    user_id: str

class SettingUpdate(BaseModel):
    focus_threshold: Optional[int] = None
    urgency_threshold: Optional[float] = None
    enable_notif: Optional[bool] = None
    critical_alerts: Optional[bool] = None
    sound_enabled: Optional[bool] = None
    vibration_enabled: Optional[bool] = None
    queue_auto_release: Optional[bool] = None

class SettingInDB(SettingBase):
    id: str
    user_id: str
    created_at: datetime
    updated_at: datetime
    deleted_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
