import json
from typing import List, Optional
from sqlalchemy.orm import Session
from app.models.digest import NotificationDigest
from app.repositories.queue import queue_repository

class DigestService:
    def generate_digest(self, db: Session, user_id: str) -> Optional[NotificationDigest]:
        # 1. Fetch active queued items
        active_items = queue_repository.get_active_queue(db, user_id)
        if not active_items:
            from app.services.timeline_service import timeline_service
            today_events = timeline_service.get_events_today(db, user_id)
            if not today_events:
                return self._generate_empty_digest(db, user_id)
            return self._generate_telemetry_digest(db, user_id, today_events)

        # 2. Group by app and calculate statistics
        app_counts = {}
        highest_urgency = 0.0
        most_important_sender = ""
        most_important_title = ""

        for item in active_items:
            app_counts[item.app_name] = app_counts.get(item.app_name, 0) + 1
            if item.urgency_score > highest_urgency:
                highest_urgency = item.urgency_score
                most_important_sender = item.sender
                most_important_title = item.title

        # Each blocked/queued item saves about 2 minutes of attention context-switching time
        time_saved = len(active_items) * 2

        # 3. Generate concise summaries
        summary_lines = [
            f"You received {len(active_items)} notifications while in Deep Focus.",
            ""
        ]
        for app, count in app_counts.items():
            summary_lines.append(f"• {app} — {count} message{'s' if count > 1 else ''}")

        if most_important_title:
            summary_lines.extend([
                "",
                "Most important:",
                f"{most_important_sender}: {most_important_title}"
            ])

        summary_text = "\n".join(summary_lines)

        # 4. Save digest details to DB
        digest_db = NotificationDigest(
            user_id=user_id,
            summary=summary_text,
            notification_count=len(active_items),
            highest_urgency=highest_urgency,
            time_saved_minutes=time_saved,
            app_grouping_json=json.dumps(app_counts)
        )
        db.add(digest_db)

        # 5. Clear all queue items (mark status as Released)
        for item in active_items:
            item.status = "Released"
            db.add(item)

        db.commit()
        db.refresh(digest_db)

        # Log timeline event
        from app.services.timeline_service import timeline_service
        timeline_service.create_event(
            db,
            user_id=user_id,
            event_type="Digest Generated",
            title="AI Digest Generated",
            description=f"Compiled AI summary for {digest_db.notification_count} notifications. Saved {digest_db.time_saved_minutes} minutes.",
            metadata_dict={"digest_id": digest_db.id, "notification_count": digest_db.notification_count, "time_saved_minutes": digest_db.time_saved_minutes}
        )

        return digest_db

    def _generate_telemetry_digest(self, db: Session, user_id: str, events: list) -> NotificationDigest:
        focus_events = [e for e in events if e.event_type == "Focus Score Changed"]
        coding_events = [e for e in events if e.event_type in ("Coding Started", "Velocity Changed")]
        
        summary_lines = [
            "Your AI Digest for today's focus session.",
            ""
        ]
        
        if focus_events:
            summary_lines.append(f"• Protected your flow through {len(focus_events)} focus level transitions.")
        if coding_events:
            summary_lines.append(f"• Analyzed {len(coding_events)} telemetry points to detect your deep work.")
            
        if not focus_events and not coding_events:
            summary_lines.append("• Recorded basic telemetry for today's activity.")
            
        summary_lines.extend([
            "",
            "Most important:",
            "Maintained consistent cognitive protection throughout the day."
        ])
        
        summary_text = "\n".join(summary_lines)
        
        digest_db = NotificationDigest(
            user_id=user_id,
            summary=summary_text,
            notification_count=0,
            highest_urgency=0.0,
            time_saved_minutes=0,
            app_grouping_json="{}"
        )
        db.add(digest_db)
        db.commit()
        db.refresh(digest_db)
        
        from app.services.timeline_service import timeline_service
        timeline_service.create_event(
            db,
            user_id=user_id,
            event_type="Digest Generated",
            title="AI Digest Generated",
            description="Compiled AI summary for today's telemetry.",
            metadata_dict={"digest_id": digest_db.id}
        )
        return digest_db

    def _generate_empty_digest(self, db: Session, user_id: str) -> NotificationDigest:
        summary_text = (
            "No meaningful activity has been collected yet.\n\n"
            "Continue using Cognitive Shield and generate another digest later.\n"
            "Your workspace is actively being monitored for interruptions.\n\n"
            "Most important:\nSystem is actively protecting your focus."
        )
        digest_db = NotificationDigest(
            user_id=user_id,
            summary=summary_text,
            notification_count=0,
            highest_urgency=0.0,
            time_saved_minutes=0,
            app_grouping_json="{}"
        )
        db.add(digest_db)
        db.commit()
        db.refresh(digest_db)
        
        from app.services.timeline_service import timeline_service
        timeline_service.create_event(
            db,
            user_id=user_id,
            event_type="Digest Generated",
            title="AI Digest Generated",
            description="Compiled AI summary for empty queue.",
            metadata_dict={"digest_id": digest_db.id}
        )
        return digest_db

    def get_latest(self, db: Session, user_id: str) -> Optional[NotificationDigest]:
        return db.query(NotificationDigest).filter(
            NotificationDigest.user_id == user_id,
            NotificationDigest.deleted_at.is_(None)
        ).order_by(NotificationDigest.created_at.desc()).first()

    def get_history(self, db: Session, user_id: str, limit: int = 20) -> List[NotificationDigest]:
        return db.query(NotificationDigest).filter(
            NotificationDigest.user_id == user_id,
            NotificationDigest.deleted_at.is_(None)
        ).order_by(NotificationDigest.created_at.desc()).limit(limit).all()

    def map_to_response(self, digest: NotificationDigest) -> dict:
        """Helper to serialize database digest instance into schema format."""
        try:
            app_grouping = json.loads(digest.app_grouping_json)
        except Exception:
            app_grouping = {}

        return {
            "id": digest.id,
            "user_id": digest.user_id,
            "summary": digest.summary,
            "notification_count": digest.notification_count,
            "highest_urgency": digest.highest_urgency,
            "time_saved_minutes": digest.time_saved_minutes,
            "app_grouping": app_grouping,
            "created_at": digest.created_at,
            "updated_at": digest.updated_at
        }

digest_service = DigestService()
