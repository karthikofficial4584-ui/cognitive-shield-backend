from typing import List, Optional
from sqlalchemy.orm import Session
from app.models.queue import QueueItem
from app.schemas.queue import QueueItemCreate, QueueItemUpdate
from app.repositories.base import BaseRepository

class QueueRepository(BaseRepository[QueueItem, QueueItemCreate, QueueItemUpdate]):
    def get_active_queue(self, db: Session, user_id: str) -> List[QueueItem]:
        return db.query(self.model).filter(
            self.model.user_id == user_id,
            self.model.status == "Queued",
            self.model.deleted_at.is_(None)
        ).order_by(self.model.queue_position.asc()).all()

    def get_next_item(self, db: Session, user_id: str) -> Optional[QueueItem]:
        return db.query(self.model).filter(
            self.model.user_id == user_id,
            self.model.status == "Queued",
            self.model.deleted_at.is_(None)
        ).order_by(self.model.queue_position.asc()).first()

queue_repository = QueueRepository(QueueItem)
