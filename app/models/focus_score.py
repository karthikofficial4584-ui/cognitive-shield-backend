from sqlalchemy import Column, String, Integer, ForeignKey, Index
from sqlalchemy.orm import relationship
from app.models.base import BaseModel

class FocusScore(BaseModel):
    __tablename__ = "focus_scores"

    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    focus_score = Column(Integer, nullable=False) # 0 - 100
    focus_state = Column(String(50), default="Normal") # Deep Focus, Focused, Normal, Distracted, Idle

    # Relationships
    user = relationship("User", back_populates="focus_scores")

    # Indexes
    __table_args__ = (
        Index("idx_focus_user_created", "user_id", "created_at"),
    )
