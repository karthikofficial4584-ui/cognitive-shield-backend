from typing import Optional
from sqlalchemy.orm import Session
from app.models.setting import Setting
from app.schemas.setting import SettingCreate, SettingUpdate
from app.repositories.base import BaseRepository

class SettingRepository(BaseRepository[Setting, SettingCreate, SettingUpdate]):
    def get_by_user_id(self, db: Session, user_id: str) -> Optional[Setting]:
        return db.query(self.model).filter(
            self.model.user_id == user_id,
            self.model.deleted_at.is_(None)
        ).first()

setting_repository = SettingRepository(Setting)
