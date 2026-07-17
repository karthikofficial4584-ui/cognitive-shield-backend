from sqlalchemy import Column, String, Integer, Float, Text, ForeignKey
from sqlalchemy.orm import relationship
from app.models.base import BaseModel

class NotificationDigest(BaseModel):
    __tablename__ = "notification_digests"

    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    summary = Column(Text, nullable=False)
    notification_count = Column(Integer, default=0)
    highest_urgency = Column(Float, default=0.0)
    time_saved_minutes = Column(Integer, default=0)
    app_grouping_json = Column(Text, nullable=False)  # Store JSON representation of app counts

    # Relationships
    user = relationship("User")
