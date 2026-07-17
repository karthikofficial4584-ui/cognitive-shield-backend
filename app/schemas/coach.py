from typing import List
from pydantic import BaseModel

class CoachInsightsResponse(BaseModel):
    overall_ai_score: int
    productivity_score: int
    focus_trend: str
    burnout_risk: str
    peak_focus_hours: List[str]
    most_distracting_apps: List[str]
    deep_work_duration_minutes: int
    saved_interruptions: int
    queue_efficiency: int
    ai_recommendations: List[str]
