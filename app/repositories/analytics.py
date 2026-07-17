from typing import Optional, List
from datetime import date
from sqlalchemy.orm import Session
from app.models.analytics import Analytics
from app.schemas.analytics import AnalyticsCreate, AnalyticsUpdate
from app.repositories.base import BaseRepository

class AnalyticsRepository(BaseRepository[Analytics, AnalyticsCreate, AnalyticsUpdate]):
    def get_by_date(self, db: Session, user_id: str, report_date: date) -> Optional[Analytics]:
        return db.query(self.model).filter(
            self.model.user_id == user_id,
            self.model.date == report_date,
            self.model.deleted_at.is_(None)
        ).first()

    def get_history(self, db: Session, user_id: str, *, limit: int = 30) -> List[Analytics]:
        return db.query(self.model).filter(
            self.model.user_id == user_id,
            self.model.deleted_at.is_(None)
        ).order_by(self.model.date.desc()).limit(limit).all()

analytics_repository = AnalyticsRepository(Analytics)
