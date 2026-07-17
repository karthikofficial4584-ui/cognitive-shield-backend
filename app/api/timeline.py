from typing import List, Optional
from datetime import date
from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.schemas.timeline import TimelineEventResponse
from app.services.timeline_service import timeline_service
from app.auth.jwt_handler import get_current_user
from app.models.user import User

router = APIRouter(prefix="/timeline", tags=["Timeline Engine"])

@router.get("", response_model=List[TimelineEventResponse])
def get_timeline_events(
    event_type: Optional[str] = Query(None, description="Filter by event type"),
    event_date: Optional[str] = Query(None, description="Filter by date (YYYY-MM-DD)"),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    parsed_date = None
    if event_date:
        try:
            parsed_date = date.fromisoformat(event_date)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid date format. Expected YYYY-MM-DD"
            )
            
    events = timeline_service.get_events(
        db, 
        user_id=current_user.id, 
        event_type=event_type, 
        event_date=parsed_date, 
        limit=limit, 
        offset=offset
    )
    return [timeline_service.map_to_response(e) for e in events]

@router.get("/today", response_model=List[TimelineEventResponse])
def get_today_timeline_events(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    events = timeline_service.get_events_today(db, user_id=current_user.id)
    return [timeline_service.map_to_response(e) for e in events]

@router.get("/week", response_model=List[TimelineEventResponse])
def get_week_timeline_events(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    events = timeline_service.get_events_week(db, user_id=current_user.id)
    return [timeline_service.map_to_response(e) for e in events]

@router.get("/demo", response_model=List[TimelineEventResponse])
def get_demo_timeline_events(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    events = timeline_service.get_events_demo(db, user_id=current_user.id)
    return [timeline_service.map_to_response(e) for e in events]
