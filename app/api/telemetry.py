from typing import List
from fastapi import APIRouter, Depends, status, BackgroundTasks
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.schemas.telemetry import TelemetryBase, TelemetryInDB
from app.services.telemetry_service import telemetry_service
from app.auth.jwt_handler import get_current_user
from app.models.user import User

router = APIRouter(prefix="/telemetry", tags=["Telemetry"])

@router.post("", response_model=TelemetryInDB, status_code=status.HTTP_201_CREATED)
def post_telemetry(
    telemetry_in: TelemetryBase,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = telemetry_service.process_telemetry(
        db,
        user_id=current_user.id,
        typing_speed=telemetry_in.typing_speed,
        code_changes=telemetry_in.code_changes,
        window_consistency=telemetry_in.window_consistency,
        mouse_activity=telemetry_in.mouse_activity,
        active_window=telemetry_in.active_window,
        timestamp=telemetry_in.timestamp
    )

    # Calculate next focus score immediately after telemetry ingestion
    from app.services.focus_service import focus_service
    
    prev_score_record = focus_service.get_latest_score(db, user_id=current_user.id)
    prev_score = prev_score_record.focus_score if prev_score_record else 75
    
    new_score_record = focus_service.calculate_next_score(
        db,
        user_id=current_user.id,
        current_velocity=result.velocity,
        prev_score=prev_score
    )

    # Aggregate daily analytics metrics after calculation
    from app.services.analytics_service import analytics_service
    from datetime import date
    analytics_record = analytics_service.aggregate_daily_metrics(
        db, user_id=current_user.id, report_date=date.today()
    )

    # Temporary logging
    print("=========================================")
    print(f"Incoming telemetry: typing_speed={telemetry_in.typing_speed}, code_changes={telemetry_in.code_changes}, window_consistency={telemetry_in.window_consistency}, mouse_activity={telemetry_in.mouse_activity}, active_window='{telemetry_in.active_window}'")
    print(f"Previous score: {prev_score}")
    print(f"Calculated score: {new_score_record.focus_score}")
    print(f"Broadcast score: {new_score_record.focus_score}")
    print(f"Analytics Productivity: {analytics_record.productivity_score}%, Stability: {analytics_record.attention_stability}%")
    print("=========================================")

    # Broadcast telemetry update to connected clients
    from app.websocket.manager import ws_manager
    payload = TelemetryInDB.model_validate(result).model_dump(mode="json")
    background_tasks.add_task(
        ws_manager.broadcast,
        {"event": "telemetry_update", "payload": payload},
        "telemetry"
    )

    # Broadcast focus score update (with payload formatted as {"focus_score": value})
    background_tasks.add_task(
        ws_manager.broadcast,
        {"event": "focus_update", "payload": {"focus_score": new_score_record.focus_score}},
        "focus"
    )

    # Broadcast queue update (since focus calculations can trigger auto-release)
    from app.repositories.queue import queue_repository
    from app.schemas.queue import QueueItemInDB
    active_queue = queue_repository.get_active_queue(db, user_id=current_user.id)
    queue_payload = [QueueItemInDB.model_validate(item).model_dump(mode="json") for item in active_queue]
    background_tasks.add_task(
        ws_manager.broadcast,
        {"event": "queue_update", "payload": queue_payload},
        "queue"
    )

    # Broadcast notifications if changed
    from app.repositories.notification import notification_repository
    from app.schemas.notification import NotificationInDB
    recent_notifications = notification_repository.get_by_user_id(db, user_id=current_user.id, limit=30)
    notifications_payload = [NotificationInDB.model_validate(n).model_dump(mode="json") for n in recent_notifications]
    background_tasks.add_task(
        ws_manager.broadcast,
        {"event": "notification_update", "payload": notifications_payload},
        "notifications"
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

@router.get("/history", response_model=List[TelemetryInDB])
def get_telemetry_history(
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return telemetry_service.get_user_logs(db, user_id=current_user.id, limit=limit)
