from typing import List, Optional
from datetime import datetime, date
from sqlalchemy.orm import Session
from app.repositories.queue import queue_repository
from app.models.queue import QueueItem
from app.schemas.queue import QueueItemCreate, QueueItemUpdate

class QueueService:
    def __init__(self):
        # In-memory store for pause status (user_id -> bool)
        self._paused_users = {}

    def pause_queue(self, user_id: str):
        self._paused_users[user_id] = True

    def resume_queue(self, user_id: str):
        self._paused_users[user_id] = False

    def is_queue_paused(self, user_id: str) -> bool:
        return self._paused_users.get(user_id, False)

    def add_to_queue(
        self,
        db: Session,
        user_id: str,
        sender: str,
        app_name: str,
        title: str,
        message: str,
        urgency_score: float,
        focus_score_at_arrival: int
    ) -> QueueItem:
        # Get active items count to resolve queue position
        current_items = queue_repository.get_active_queue(db, user_id)
        next_position = len(current_items) + 1

        queue_in = QueueItemCreate(
            user_id=user_id,
            sender=sender,
            app_name=app_name,
            title=title,
            message=message,
            urgency_score=urgency_score,
            focus_score_at_arrival=focus_score_at_arrival,
            queue_position=next_position,
            status="Queued",
            est_release_time=f"{next_position * 3 + 2} mins"
        )
        return queue_repository.create(db, obj_in=queue_in)

    def release_one(self, db: Session, user_id: str, item_id: str) -> Optional[QueueItem]:
        item = queue_repository.get(db, item_id)
        if not item or item.user_id != user_id or item.status != "Queued":
            return None

        # Update status to Released
        queue_repository.update(db, db_obj=item, obj_in={"status": "Released"})

        # Log timeline event
        from app.services.timeline_service import timeline_service
        timeline_service.create_event(
            db,
            user_id=user_id,
            event_type="Queue Released",
            title="Notification Released",
            description=f"Released notification '{item.title}' from queue.",
            metadata_dict={"item_id": item_id, "title": item.title, "sender": item.sender}
        )

        # Recalculate remaining positions
        self._reindex_queue(db, user_id)
        return item

    def release_top(self, db: Session, user_id: str) -> Optional[QueueItem]:
        next_item = queue_repository.get_next_item(db, user_id)
        if not next_item:
            return None

        # Update status to Released
        queue_repository.update(db, db_obj=next_item, obj_in={"status": "Released"})

        # Log timeline event
        from app.services.timeline_service import timeline_service
        timeline_service.create_event(
            db,
            user_id=user_id,
            event_type="Queue Released",
            title="Notification Released",
            description=f"Released notification '{next_item.title}' from queue.",
            metadata_dict={"item_id": next_item.id, "title": next_item.title, "sender": next_item.sender}
        )

        # Recalculate remaining positions
        self._reindex_queue(db, user_id)
        return next_item

    def release_all(self, db: Session, user_id: str) -> List[QueueItem]:
        active_items = queue_repository.get_active_queue(db, user_id)
        for item in active_items:
            queue_repository.update(db, db_obj=item, obj_in={"status": "Released"})
        
        if active_items:
            from app.services.timeline_service import timeline_service
            timeline_service.create_event(
                db,
                user_id=user_id,
                event_type="Queue Released",
                title="Queue Released",
                description=f"Released all {len(active_items)} notifications from queue.",
                metadata_dict={"count": len(active_items)}
            )
        return active_items

    def delete_item(self, db: Session, user_id: str, item_id: str) -> Optional[QueueItem]:
        item = queue_repository.get(db, item_id)
        if item and item.user_id == user_id:
            queue_repository.delete(db, id=item_id)
            self._reindex_queue(db, user_id)
        return item

    def clear_queue(self, db: Session, user_id: str):
        active_items = queue_repository.get_active_queue(db, user_id)
        for item in active_items:
            queue_repository.delete(db, id=item.id)

        if active_items:
            from app.services.timeline_service import timeline_service
            timeline_service.create_event(
                db,
                user_id=user_id,
                event_type="Queue Cleared",
                title="Queue Cleared",
                description=f"Cleared all {len(active_items)} pending notifications from the queue.",
                metadata_dict={"count": len(active_items)}
            )

    def check_and_release(self, db: Session, user_id: str, focus_score: int):
        # Auto-release if not paused, and auto-release is enabled, and focus drops below threshold
        if self.is_queue_paused(user_id):
            return

        from app.repositories.setting import setting_repository
        setting = setting_repository.get_by_user_id(db, user_id)
        
        threshold = setting.focus_threshold if setting else 75
        auto_release_enabled = setting.queue_auto_release if setting else True

        if auto_release_enabled and focus_score < threshold:
            self.release_all(db, user_id)

    def get_stats(self, db: Session, user_id: str) -> dict:
        active_items = queue_repository.get_active_queue(db, user_id)
        current_size = len(active_items)

        total_wait_mins = 0.0
        longest_wait_mins = 0.0
        now = datetime.utcnow()

        for item in active_items:
            wait_mins = (now - item.created_at).total_seconds() / 60.0
            total_wait_mins += wait_mins
            if wait_mins > longest_wait_mins:
                longest_wait_mins = wait_mins

        avg_wait_mins = total_wait_mins / current_size if current_size > 0 else 0.0

        # Calculate Released Today
        today = datetime.utcnow().date()
        all_released = db.query(QueueItem).filter(
            QueueItem.user_id == user_id,
            QueueItem.status == "Released",
            QueueItem.deleted_at.is_(None)
        ).all()
        released_today = sum(1 for item in all_released if item.updated_at.date() == today)

        # Calculate Saved Interruptions (Blocked / Queued today)
        from app.repositories.notification import notification_repository
        notifs = notification_repository.get_by_user_id(db, user_id, limit=500)
        saved_interruptions = sum(
            1 for n in notifs
            if n.created_at.date() == today and n.status in ["Blocked", "QUEUE", "Blocked (Queued)"]
        )

        return {
            "current_queue_size": current_size,
            "avg_wait_time": round(avg_wait_mins, 1),
            "longest_wait": round(longest_wait_mins, 1),
            "released_today": released_today,
            "saved_interruptions": saved_interruptions
        }

    def _reindex_queue(self, db: Session, user_id: str):
        # Refresh the positions of all active items
        active_items = queue_repository.get_active_queue(db, user_id)
        for idx, item in enumerate(active_items):
            new_pos = idx + 1
            queue_repository.update(
                db,
                db_obj=item,
                obj_in={
                    "queue_position": new_pos,
                    "est_release_time": f"{new_pos * 3 + 2} mins"
                }
            )

queue_service = QueueService()
