from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status, BackgroundTasks
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.schemas.notification import (
    NotificationBase,
    NotificationInDB,
    DecisionRequest,
    DecisionResponse,
    DecisionLogResponse
)
from app.services.notification_service import notification_service
from app.auth.jwt_handler import get_current_user
from app.models.user import User

router = APIRouter(prefix="/notifications", tags=["Notification Center"])

class InterceptPayload(NotificationBase):
    pass

@router.post("/intercept", response_model=NotificationInDB, status_code=status.HTTP_201_CREATED)
def intercept_notification(
    payload: NotificationBase,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = notification_service.classify_and_route(
        db,
        user_id=current_user.id,
        sender=payload.sender,
        app_name=payload.app_name,
        title=payload.title,
        message=payload.message,
        urgency_score=payload.urgency_score,
        focus_score=payload.focus_score_at_arrival
    )

    # Broadcast notification update to connected WebSocket clients
    from app.websocket.manager import ws_manager
    payload_dict = NotificationInDB.model_validate(result).model_dump(mode="json")
    background_tasks.add_task(
        ws_manager.broadcast,
        {"event": "notification_update", "payload": payload_dict},
        "notifications"
    )

    # Broadcast queue update (since notifications routing can affect queue contents)
    from app.repositories.queue import queue_repository
    from app.schemas.queue import QueueItemInDB
    active_queue = queue_repository.get_active_queue(db, user_id=current_user.id)
    queue_payload = [QueueItemInDB.model_validate(item).model_dump(mode="json") for item in active_queue]
    background_tasks.add_task(
        ws_manager.broadcast,
        {"event": "queue_update", "payload": queue_payload},
        "queue"
    )

    return result

@router.get("/logs", response_model=List[NotificationInDB])
def get_intercept_logs(
    status_filter: Optional[str] = Query(None, alias="status", description="Filter logs by allowed, blocked, or critical decisions"),
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return notification_service.get_logs(db, user_id=current_user.id, status=status_filter, limit=limit)

@router.post("", response_model=DecisionResponse, status_code=status.HTTP_201_CREATED)
def post_decision(
    payload: DecisionRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    notif = notification_service.decide_and_route(
        db,
        user_id=current_user.id,
        app_name=payload.app_name,
        sender=payload.sender,
        title=payload.title,
        message=payload.message,
        urgency_score=payload.urgency_score,
        focus_score=payload.focus_score
    )

    # Broadcast notification update to connected WebSocket clients
    from app.websocket.manager import ws_manager
    payload_dict = NotificationInDB.model_validate(notif).model_dump(mode="json")
    background_tasks.add_task(
        ws_manager.broadcast,
        {"event": "notification_update", "payload": payload_dict},
        "notifications"
    )

    # Broadcast queue update (since decision logic can queue or release items)
    from app.repositories.queue import queue_repository
    from app.schemas.queue import QueueItemInDB
    active_queue = queue_repository.get_active_queue(db, user_id=current_user.id)
    queue_payload = [QueueItemInDB.model_validate(item).model_dump(mode="json") for item in active_queue]
    background_tasks.add_task(
        ws_manager.broadcast,
        {"event": "queue_update", "payload": queue_payload},
        "queue"
    )

    return DecisionResponse(
        decision=notif.status,
        reason=notif.decision_text or "",
        current_focus=notif.focus_score_at_arrival,
        urgency=notif.urgency_score,
        queue_status="Queued" if notif.status == "QUEUE" else "None"
    )

@router.get("", response_model=List[DecisionLogResponse])
def get_recent_decisions(
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    logs = notification_service.get_logs(db, user_id=current_user.id, limit=limit)
    return [
        DecisionLogResponse(
            id=l.id,
            app_name=l.app_name,
            sender=l.sender,
            title=l.title,
            message=l.message,
            decision=l.status,
            reason=l.decision_text or "",
            current_focus=l.focus_score_at_arrival,
            urgency=l.urgency_score,
            queue_status="Queued" if l.status == "QUEUE" else "None",
            created_at=l.created_at
        )
        for l in logs
    ]

@router.get("/history", response_model=List[DecisionLogResponse])
def get_decisions_history(
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    logs = notification_service.get_logs(db, user_id=current_user.id, limit=limit)
    return [
        DecisionLogResponse(
            id=l.id,
            app_name=l.app_name,
            sender=l.sender,
            title=l.title,
            message=l.message,
            decision=l.status,
            reason=l.decision_text or "",
            current_focus=l.focus_score_at_arrival,
            urgency=l.urgency_score,
            queue_status="Queued" if l.status == "QUEUE" else "None",
            created_at=l.created_at
        )
        for l in logs
    ]
