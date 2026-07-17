from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.schemas.setting import SettingInDB, SettingUpdate
from app.repositories.setting import setting_repository
from app.auth.jwt_handler import get_current_user
from app.models.user import User

router = APIRouter(prefix="/settings", tags=["Profile & Settings"])

@router.get("", response_model=SettingInDB)
def get_user_settings(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    setting = setting_repository.get_by_user_id(db, user_id=current_user.id)
    if not setting:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Settings profile not found for current user"
        )
    return setting

@router.put("", response_model=SettingInDB)
def update_user_settings(
    settings_in: SettingUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    setting = setting_repository.get_by_user_id(db, user_id=current_user.id)
    if not setting:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Settings profile not found"
        )
    return setting_repository.update(db, db_obj=setting, obj_in=settings_in)
