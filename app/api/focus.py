from typing import List
from fastapi import APIRouter, Depends, status, Query, BackgroundTasks
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.schemas.focus_score import FocusScoreInDB
from app.services.focus_service import focus_service
from app.auth.jwt_handler import get_current_user
from app.models.user import User

router = APIRouter(prefix="/focus", tags=["Focus Score Engine"])

@router.post("/calculate", response_model=FocusScoreInDB)
def calculate_focus_score(
    background_tasks: BackgroundTasks,
    velocity: float = Query(..., description="Current developer velocity index"),
    prev_score: int = Query(80, description="Previous focus score index to compute decay"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = focus_service.calculate_next_score(
        db,
        user_id=current_user.id,
        current_velocity=velocity,
        prev_score=prev_score
    )

    # Aggregate daily analytics metrics after calculation
    from app.services.analytics_service import analytics_service
    from datetime import date
    analytics_record = analytics_service.aggregate_daily_metrics(
        db, user_id=current_user.id, report_date=date.today()
    )

    # Broadcast focus score update
    from app.websocket.manager import ws_manager
    background_tasks.add_task(
        ws_manager.broadcast,
        {"event": "focus_update", "payload": {"focus_score": result.focus_score}},
        "focus"
    )

    # Broadcast queue update (since auto-release checks trigger on focus calculations)
    from app.repositories.queue import queue_repository
    from app.schemas.queue import QueueItemInDB
    active_queue = queue_repository.get_active_queue(db, user_id=current_user.id)
    queue_payload = [QueueItemInDB.model_validate(item).model_dump(mode="json") for item in active_queue]
    background_tasks.add_task(
        ws_manager.broadcast,
        {"event": "queue_update", "payload": queue_payload},
        "queue"
    )

    # Broadcast analytics update
    from app.schemas.analytics import AnalyticsInDB
    analytics_payload = AnalyticsInDB.model_validate(analytics_record).model_dump(mode="json")
    background_tasks.add_task(
        ws_manager.broadcast,
        {"event": "analytics_update", "payload": analytics_payload},
        "analytics"
    )

    return result

@router.get("/latest", response_model=FocusScoreInDB)
def get_latest_focus_score(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    score = focus_service.get_latest_score(db, user_id=current_user.id)
    if not score:
        # Generate baseline default if no record exists
        return focus_service.calculate_next_score(
            db,
            user_id=current_user.id,
            current_velocity=75.0,
            prev_score=75
        )
    return score

@router.get("/history", response_model=List[FocusScoreInDB])
def get_focus_score_history(
    limit: int = 15,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return focus_service.get_history(db, user_id=current_user.id, limit=limit)
