from typing import List
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.schemas.queue import QueueItemInDB, QueueStats
from app.services.queue_service import queue_service
from app.repositories.queue import queue_repository
from app.auth.jwt_handler import get_current_user
from app.models.user import User

router = APIRouter(prefix="/queue", tags=["Queue Manager"])

def broadcast_queue_update(db: Session, user_id: str, background_tasks: BackgroundTasks):
    """Asynchronously broadcasts the current active queue payload to the WS channel."""
    from app.websocket.manager import ws_manager
    from app.schemas.queue import QueueItemInDB
    active_queue = queue_repository.get_active_queue(db, user_id=user_id)
    queue_payload = [QueueItemInDB.model_validate(item).model_dump(mode="json") for item in active_queue]
    background_tasks.add_task(
        ws_manager.broadcast,
        {"event": "queue_update", "payload": queue_payload},
        "queue"
    )

@router.get("", response_model=List[QueueItemInDB])
def get_active_queue(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return queue_repository.get_active_queue(db, user_id=current_user.id)

@router.get("/stats", response_model=QueueStats)
def get_queue_statistics(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return queue_service.get_stats(db, user_id=current_user.id)

@router.post("/release/{item_id}", response_model=QueueItemInDB)
def release_queue_item(
    item_id: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    released = queue_service.release_one(db, user_id=current_user.id, item_id=item_id)
    if not released:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Item not found in active queue"
        )
    broadcast_queue_update(db, current_user.id, background_tasks)
    return released

@router.post("/release-top", response_model=QueueItemInDB)
def release_top_item(
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    released = queue_service.release_top(db, user_id=current_user.id)
    if not released:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No items in queue to release"
        )
    broadcast_queue_update(db, current_user.id, background_tasks)
    return released

@router.post("/release-all", response_model=List[QueueItemInDB])
def release_all_items(
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    released = queue_service.release_all(db, user_id=current_user.id)
    broadcast_queue_update(db, current_user.id, background_tasks)
    return released

@router.post("/pause", status_code=status.HTTP_200_OK)
def pause_queue_manager(
    current_user: User = Depends(get_current_user)
):
    queue_service.pause_queue(user_id=current_user.id)
    return {"status": "Queue paused", "paused": True}

@router.post("/resume", status_code=status.HTTP_200_OK)
def resume_queue_manager(
    current_user: User = Depends(get_current_user)
):
    queue_service.resume_queue(user_id=current_user.id)
    return {"status": "Queue active", "paused": False}

@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
def clear_all_queue(
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    queue_service.clear_queue(db, user_id=current_user.id)
    broadcast_queue_update(db, current_user.id, background_tasks)
    return None

@router.delete("/{item_id}", response_model=QueueItemInDB)
def delete_queue_item(
    item_id: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    deleted = queue_service.delete_item(db, user_id=current_user.id, item_id=item_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Item not found in queue"
        )
    broadcast_queue_update(db, current_user.id, background_tasks)
    return deleted
