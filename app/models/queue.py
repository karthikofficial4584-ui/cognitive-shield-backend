from sqlalchemy import Column, String, Float, Integer, ForeignKey, Index
from sqlalchemy.orm import relationship
from app.models.base import BaseModel

class QueueItem(BaseModel):
    __tablename__ = "queue"

    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    sender = Column(String(100), nullable=False)
    app_name = Column(String(50), nullable=False)
    title = Column(String(200), nullable=False)
    message = Column(String(500), nullable=False)
    urgency_score = Column(Float, nullable=False)
    focus_score_at_arrival = Column(Integer, nullable=False)
    est_release_time = Column(String(50), default="5 mins")
    queue_position = Column(Integer, nullable=False)
    status = Column(String(50), default="Queued") # Queued, Releasing, Released

    # Relationships
    user = relationship("User", back_populates="queue_items")

    # Indexes
    __table_args__ = (
        Index("idx_queue_position", "queue_position"),
        Index("idx_queue_user_status", "user_id", "status"),
    )
