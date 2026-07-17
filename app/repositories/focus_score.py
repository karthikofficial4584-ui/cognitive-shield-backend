from typing import List
from sqlalchemy.orm import Session
from app.models.focus_score import FocusScore
from app.schemas.focus_score import FocusScoreCreate, FocusScoreUpdate
from app.repositories.base import BaseRepository

class FocusScoreRepository(BaseRepository[FocusScore, FocusScoreCreate, FocusScoreUpdate]):
    def get_by_user_id(self, db: Session, user_id: str, *, limit: int = 100) -> List[FocusScore]:
        return db.query(self.model).filter(
            self.model.user_id == user_id,
            self.model.deleted_at.is_(None)
        ).order_by(self.model.created_at.desc()).limit(limit).all()

focus_score_repository = FocusScoreRepository(FocusScore)
