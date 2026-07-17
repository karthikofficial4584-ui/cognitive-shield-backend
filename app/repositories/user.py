from typing import Optional
from sqlalchemy.orm import Session
from app.models.user import User
from app.schemas.user import UserCreate, UserUpdate
from app.repositories.base import BaseRepository

class UserRepository(BaseRepository[User, UserCreate, UserUpdate]):
    def get_by_email(self, db: Session, email: str) -> Optional[User]:
        return db.query(self.model).filter(
            self.model.email == email,
            self.model.deleted_at.is_(None)
        ).first()

    def create(self, db: Session, *, obj_in: UserCreate, hashed_password: str) -> User:
        db_obj = User(
            name=obj_in.name,
            email=obj_in.email,
            hashed_password=hashed_password,
            role=obj_in.role,
            phone=obj_in.phone,
            status=obj_in.status,
            member_since=obj_in.member_since
        )
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

user_repository = UserRepository(User)
