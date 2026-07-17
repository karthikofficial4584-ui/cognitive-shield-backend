from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.repositories.user import user_repository
from app.repositories.setting import setting_repository
from app.schemas.user import UserCreate, UserInDB
from app.schemas.setting import SettingCreate
from app.services.auth_service import auth_service
from app.auth.jwt_handler import get_current_user
from app.models.user import User

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/register", response_model=UserInDB, status_code=status.HTTP_201_CREATED)
def register_user(user_in: UserCreate, db: Session = Depends(get_db)):
    # Check email exists
    existing = user_repository.get_by_email(db, user_in.email)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Hash password
    hashed_pass = auth_service.get_password_hash(user_in.password)
    
    user = user_repository.create(db, obj_in=user_in, hashed_password=hashed_pass)

    # Automatically generate default Settings profile
    default_settings = SettingCreate(
        user_id=user.id,
        focus_threshold=75,
        urgency_threshold=0.50,
        enable_notif=True,
        critical_alerts=True,
        sound_enabled=True,
        vibration_enabled=True,
        queue_auto_release=True
    )
    setting_repository.create(db, obj_in=default_settings)

    return user

@router.post("/login")
def login_user(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = auth_service.authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    token = auth_service.create_access_token({"sub": user.id})
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "role": user.role
        }
    }

@router.get("/me", response_model=UserInDB)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user
