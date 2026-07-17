from sqlalchemy.orm import Session
from app.repositories.notification import notification_repository
from app.models.notification import Notification
from app.schemas.notification import NotificationCreate
from app.services.queue_service import queue_service

class NotificationService:
    def classify_and_route(
        self,
        db: Session,
        user_id: str,
        sender: str,
        app_name: str,
        title: str,
        message: str,
        urgency_score: float,
        focus_score: int
    ) -> Notification:
        # Classifier decision thresholds
        critical_threshold = 0.85
        urgency_threshold = 0.50

        # AI neural classifications logic
        if urgency_score >= critical_threshold:
            status = "Critical"
            decision_text = f"Allowed as CRITICAL since Urgency Score ({urgency_score}) exceeds the {critical_threshold} critical threshold."
        elif urgency_score >= urgency_threshold:
            # Check if focus is moderate or high
            if focus_score >= 75:
                status = "Queued"
                decision_text = f"Queued to buffer because user was focused. Decision: Urgency ({urgency_score}) < Focus Threshold."
            else:
                status = "Allowed"
                decision_text = f"Allowed: Focus Score ({focus_score}) was below baseline. Urgency ({urgency_score}) meets access criteria."
        else:
            status = "Blocked"
            decision_text = f"Blocked because user Focus Score was {focus_score} and incoming Urgency Score was only {urgency_score}."

        # If decision is Queued, add to Queue table
        if status == "Queued":
            queue_service.add_to_queue(
                db,
                user_id=user_id,
                sender=sender,
                app_name=app_name,
                title=title,
                message=message,
                urgency_score=urgency_score,
                focus_score_at_arrival=focus_score
            )

        notif_in = NotificationCreate(
            user_id=user_id,
            sender=sender,
            app_name=app_name,
            title=title,
            message=message,
            urgency_score=urgency_score,
            focus_score_at_arrival=focus_score,
            status=status if status != "Queued" else "Blocked", # Map Queued status logically to Intercepted/Blocked logs
            decision_text=decision_text
        )
        return notification_repository.create(db, obj_in=notif_in)

    def decide_and_route(
        self,
        db: Session,
        user_id: str,
        app_name: str,
        sender: str,
        title: str,
        message: str,
        urgency_score: float,
        focus_score: int
    ) -> Notification:
        from app.services.timeline_service import timeline_service
        # 1. Log Notification Received
        timeline_service.create_event(
            db,
            user_id=user_id,
            event_type="Notification Received",
            title=f"Notification from {sender}",
            description=f"Received incoming notification '{title}' via {app_name}.",
            metadata_dict={"app_name": app_name, "sender": sender, "title": title, "urgency_score": urgency_score}
        )

        if focus_score >= 75 and urgency_score < 0.85:
            status = "QUEUE"
            decision_text = f"Queued: Focus Score ({focus_score}) is high (>=75) and Urgency ({urgency_score}) is below critical threshold (<0.85)"
            # Add to Queue
            queue_service.add_to_queue(
                db,
                user_id=user_id,
                sender=sender,
                app_name=app_name,
                title=title,
                message=message,
                urgency_score=urgency_score,
                focus_score_at_arrival=focus_score
            )
            # 2. Log Notification Queued
            timeline_service.create_event(
                db,
                user_id=user_id,
                event_type="Notification Queued",
                title=f"Queued notification: {title}",
                description=f"Notification from {sender} was queued due to focus level {focus_score} and urgency {urgency_score}.",
                metadata_dict={"app_name": app_name, "sender": sender, "title": title, "urgency_score": urgency_score, "focus_score": focus_score}
            )
        else:
            status = "ALLOW"
            decision_text = f"Allowed: Focus Score ({focus_score}) is low (<75) or Urgency ({urgency_score}) is critical (>=0.85)"
            # 2. Log Notification Allowed
            timeline_service.create_event(
                db,
                user_id=user_id,
                event_type="Notification Allowed",
                title=f"Allowed notification: {title}",
                description=f"Notification from {sender} was delivered to the user directly.",
                metadata_dict={"app_name": app_name, "sender": sender, "title": title, "urgency_score": urgency_score, "focus_score": focus_score}
            )

        notif_in = NotificationCreate(
            user_id=user_id,
            sender=sender,
            app_name=app_name,
            title=title,
            message=message,
            urgency_score=urgency_score,
            focus_score_at_arrival=focus_score,
            status=status,
            decision_text=decision_text
        )
        return notification_repository.create(db, obj_in=notif_in)

    def get_logs(self, db: Session, user_id: str, *, status: str = None, limit: int = 100):
        return notification_repository.get_by_user_id(db, user_id, status=status, limit=limit)

notification_service = NotificationService()
