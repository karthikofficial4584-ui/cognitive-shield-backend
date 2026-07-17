from sqlalchemy import Column, String, Integer, Float, ForeignKey, Index
from sqlalchemy.orm import relationship
from app.models.base import BaseModel

class Telemetry(BaseModel):
    __tablename__ = "telemetry"

    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    typing_speed = Column(Integer, default=0) # WPM
    code_changes = Column(Integer, default=0) # line additions/deletions
    window_consistency = Column(Integer, default=100) # percentage spent in core tools
    mouse_activity = Column(Integer, default=0) # events per minute
    active_window = Column(String(200), default="VS Code")
    velocity = Column(Float, default=0.0)

    # Relationships
    user = relationship("User", back_populates="telemetry")

    # Indexes
    __table_args__ = (
        Index("idx_telemetry_user_created", "user_id", "created_at"),
    )
