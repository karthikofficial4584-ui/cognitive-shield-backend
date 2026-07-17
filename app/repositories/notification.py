from typing import List, Optional
from sqlalchemy.orm import Session
from app.models.notification import Notification
from app.schemas.notification import NotificationCreate, NotificationUpdate
from app.repositories.base import BaseRepository

class NotificationRepository(BaseRepository[Notification, NotificationCreate, NotificationUpdate]):
    def get_by_user_id(
        self,
        db: Session,
        user_id: str,
        *,
        status: Optional[str] = None,
        limit: int = 100
    ) -> List[Notification]:
        query = db.query(self.model).filter(
            self.model.user_id == user_id,
            self.model.deleted_at.is_(None)
        )
        if status:
            query = query.filter(self.model.status == status)
        return query.order_by(self.model.created_at.desc()).limit(limit).all()

notification_repository = NotificationRepository(Notification)
