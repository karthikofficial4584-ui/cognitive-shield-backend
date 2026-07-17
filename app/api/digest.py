from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.schemas.digest import DigestResponse
from app.services.digest_service import digest_service
from app.auth.jwt_handler import get_current_user
from app.models.user import User

router = APIRouter(prefix="/digest", tags=["AI Notification Digest"])

@router.post("/generate", response_model=DigestResponse, status_code=status.HTTP_201_CREATED)
def generate_notification_digest(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    digest = digest_service.generate_digest(db, user_id=current_user.id)
    if not digest:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No notifications currently queued to summarize."
        )
    return digest_service.map_to_response(digest)

@router.get("/latest", response_model=DigestResponse)
def get_latest_digest(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    digest = digest_service.get_latest(db, user_id=current_user.id)
    if not digest:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No digests generated yet."
        )
    return digest_service.map_to_response(digest)

@router.get("/history", response_model=List[DigestResponse])
def get_digest_history(
    limit: int = 20,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    digests = digest_service.get_history(db, user_id=current_user.id, limit=limit)
    return [digest_service.map_to_response(d) for d in digests]
