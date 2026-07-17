from sqlalchemy import Column, String, Integer, Float, ForeignKey, Index, Date
from sqlalchemy.orm import relationship
from app.models.base import BaseModel

class Analytics(BaseModel):
    __tablename__ = "analytics"

    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    date = Column(Date, nullable=False)
    productivity_score = Column(Integer, default=0) # percentage
    deep_focus_minutes = Column(Integer, default=0)
    prevented_interactions = Column(Integer, default=0)
    saved_minutes = Column(Integer, default=0)
    focus_efficiency = Column(Integer, default=0) # percentage
    
    # Block rates counters
    allowed_notif = Column(Integer, default=0)
    blocked_notif = Column(Integer, default=0)
    critical_alerts = Column(Integer, default=0)
    queued_notif = Column(Integer, default=0)
    released_notif = Column(Integer, default=0)
    avg_queue_time = Column(Integer, default=0) # in minutes
    avg_velocity = Column(Integer, default=0)
    switches_prevented = Column(Integer, default=0)
    attention_stability = Column(Integer, default=0)

    # Relationships
    user = relationship("User", back_populates="analytics_logs")

    # Indexes
    __table_args__ = (
        Index("idx_analytics_user_date", "user_id", "date", unique=True),
    )
