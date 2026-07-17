from typing import List
from sqlalchemy.orm import Session
from app.models.telemetry import Telemetry
from app.schemas.telemetry import TelemetryCreate, TelemetryUpdate
from app.repositories.base import BaseRepository

class TelemetryRepository(BaseRepository[Telemetry, TelemetryCreate, TelemetryUpdate]):
    def get_by_user_id(self, db: Session, user_id: str, *, limit: int = 100) -> List[Telemetry]:
        return db.query(self.model).filter(
            self.model.user_id == user_id,
            self.model.deleted_at.is_(None)
        ).order_by(self.model.created_at.desc()).limit(limit).all()

telemetry_repository = TelemetryRepository(Telemetry)
