from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from datetime import datetime, timedelta, timezone

from app.api.auth import get_current_user
from app.database.session import get_db
from app.schemas.coach import CoachInsightsResponse
from app.services.coach_service import coach_service

router = APIRouter(prefix="/coach", tags=["AI Coach"])

@router.get("", response_model=CoachInsightsResponse)
def get_coach_default(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    start_date = now.replace(hour=0, minute=0, second=0, microsecond=0)
    end_date = now.replace(hour=23, minute=59, second=59, microsecond=999999)
    return coach_service.get_coach_insights(db, current_user.id, start_date, end_date)

@router.get("/today", response_model=CoachInsightsResponse)
def get_coach_today(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    start_date = now.replace(hour=0, minute=0, second=0, microsecond=0)
    end_date = now.replace(hour=23, minute=59, second=59, microsecond=999999)
    return coach_service.get_coach_insights(db, current_user.id, start_date, end_date)

@router.get("/week", response_model=CoachInsightsResponse)
def get_coach_week(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    start_date = now - timedelta(days=7)
    end_date = now
    return coach_service.get_coach_insights(db, current_user.id, start_date, end_date)

@router.get("/month", response_model=CoachInsightsResponse)
def get_coach_month(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    start_date = now - timedelta(days=30)
    end_date = now
    return coach_service.get_coach_insights(db, current_user.id, start_date, end_date)
