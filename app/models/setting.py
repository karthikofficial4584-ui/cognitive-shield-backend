from sqlalchemy import Column, String, Integer, Float, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from app.models.base import BaseModel

class Setting(BaseModel):
    __tablename__ = "settings"

    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    focus_threshold = Column(Integer, default=75)
    urgency_threshold = Column(Float, default=0.50)
    enable_notif = Column(Boolean, default=True)
    critical_alerts = Column(Boolean, default=True)
    sound_enabled = Column(Boolean, default=True)
    vibration_enabled = Column(Boolean, default=True)
    queue_auto_release = Column(Boolean, default=True)

    # Relationships
    user = relationship("User", back_populates="settings")
