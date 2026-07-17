from typing import Optional
from datetime import datetime
from pydantic import BaseModel, ConfigDict

class FocusScoreBase(BaseModel):
    focus_score: int
    focus_state: Optional[str] = "Normal"

class FocusScoreCreate(FocusScoreBase):
    user_id: str

class FocusScoreUpdate(BaseModel):
    focus_score: Optional[int] = None
    focus_state: Optional[str] = None

class FocusScoreInDB(FocusScoreBase):
    id: str
    user_id: str
    created_at: datetime
    updated_at: datetime
    deleted_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
