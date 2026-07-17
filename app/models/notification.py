from sqlalchemy import Column, String, Float, Integer, ForeignKey, Index
from sqlalchemy.orm import relationship
from app.models.base import BaseModel

class Notification(BaseModel):
    __tablename__ = "notifications"

    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    sender = Column(String(100), nullable=False) # e.g. Dave, PagerDuty, CEO
    app_name = Column(String(50), nullable=False) # e.g. Slack, Teams, GitHub
    title = Column(String(200), nullable=False)
    message = Column(String(500), nullable=False)
    urgency_score = Column(Float, nullable=False) # 0.0 - 1.0
    focus_score_at_arrival = Column(Integer, nullable=False) # 0 - 100
    status = Column(String(50), nullable=False) # Allowed, Blocked, Critical
    decision_text = Column(String(500), nullable=True)

    # Relationships
    user = relationship("User", back_populates="notifications")

    # Indexes
    __table_args__ = (
        Index("idx_notifications_status", "status"),
        Index("idx_notifications_user_created", "user_id", "created_at"),
    )
