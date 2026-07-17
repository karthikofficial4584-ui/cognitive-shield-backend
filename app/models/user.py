from sqlalchemy import Column, String, DateTime
from sqlalchemy.orm import relationship
from app.models.base import BaseModel

class User(BaseModel):
    __tablename__ = "users"

    name = Column(String(100), nullable=False)
    email = Column(String(150), unique=True, index=True, nullable=False)
    hashed_password = Column(String(200), nullable=False)
    role = Column(String(50), default="Developer")
    phone = Column(String(30), nullable=True)
    status = Column(String(50), default="Monitoring Active")
    member_since = Column(String(50), default="Jul 2026")

    # Relationships
    settings = relationship("Setting", back_populates="user", uselist=False, cascade="all, delete-orphan")
    telemetry = relationship("Telemetry", back_populates="user", cascade="all, delete-orphan")
    focus_scores = relationship("FocusScore", back_populates="user", cascade="all, delete-orphan")
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")
    queue_items = relationship("QueueItem", back_populates="user", cascade="all, delete-orphan")
    analytics_logs = relationship("Analytics", back_populates="user", cascade="all, delete-orphan")
