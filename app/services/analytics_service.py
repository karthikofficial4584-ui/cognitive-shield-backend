from datetime import date, datetime
from sqlalchemy.orm import Session
from app.repositories.analytics import analytics_repository
from app.repositories.notification import notification_repository
from app.repositories.focus_score import focus_score_repository
from app.models.analytics import Analytics
from app.schemas.analytics import AnalyticsCreate, AnalyticsUpdate

class AnalyticsService:
    def get_or_create_daily(self, db: Session, user_id: str, report_date: date) -> Analytics:
        existing = analytics_repository.get_by_date(db, user_id, report_date)
        if existing:
            return existing

        # Create base empty report if not found
        report_in = AnalyticsCreate(
            user_id=user_id,
            date=report_date,
            productivity_score=75,
            deep_focus_minutes=0,
            prevented_interactions=0,
            saved_minutes=0,
            focus_efficiency=75,
            allowed_notif=0,
            blocked_notif=0,
            critical_alerts=0,
            queued_notif=0,
            released_notif=0
        )
        return analytics_repository.create(db, obj_in=report_in)

    def aggregate_daily_metrics(self, db: Session, user_id: str, report_date: date) -> Analytics:
        report = self.get_or_create_daily(db, user_id, report_date)

        # Pull notification metrics
        all_notifs = notification_repository.get_by_user_id(db, user_id, limit=500)
        
        # Filter for today
        today_notifs = [
            n for n in all_notifs 
            if n.created_at.date() == report_date
        ]

        allowed = sum(1 for n in today_notifs if n.status == "Allowed")
        blocked = sum(1 for n in today_notifs if n.status == "Blocked")
        critical = sum(1 for n in today_notifs if n.status == "Critical")

        # Pull Focus historical averages
        scores = focus_score_repository.get_by_user_id(db, user_id, limit=500)
        today_scores = [
            s for s in scores 
            if s.created_at.date() == report_date
        ]

        avg_score = 75
        deep_focus_mins = 0
        if today_scores:
            avg_score = round(sum(s.focus_score for s in today_scores) / len(today_scores))
            # Mock deep focus counting: every deep focus log represents 1 minute of session
            deep_focus_mins = sum(1 for s in today_scores if s.focus_state == "Deep Focus")

        # Calculate metrics
        switches_saved = blocked
        minutes_saved = blocked * 4 # Average developer recovery duration after context switch interruption
        productivity = min(100, max(0, 70 + (blocked * 2) - (allowed * 3)))

        update_data = AnalyticsUpdate(
            productivity_score=productivity,
            deep_focus_minutes=deep_focus_mins,
            prevented_interactions=switches_saved,
            saved_minutes=minutes_saved,
            focus_efficiency=avg_score,
            allowed_notif=allowed,
            blocked_notif=blocked,
            critical_alerts=critical,
            switches_prevented=switches_saved,
            attention_stability=min(100, max(0, 95 - (allowed * 5)))
        )

        return analytics_repository.update(db, db_obj=report, obj_in=update_data)

    def get_chart_analytics(self, db: Session, user_id: str, start_date: datetime, end_date: datetime) -> dict:
        from app.models.focus_score import FocusScore
        from app.models.notification import Notification
        from app.models.telemetry import Telemetry
        from app.models.queue import QueueItem

        # 1. Focus Scores & Distribution & History
        scores = db.query(FocusScore).filter(
            FocusScore.user_id == user_id,
            FocusScore.created_at >= start_date,
            FocusScore.created_at <= end_date,
            FocusScore.deleted_at.is_(None)
        ).order_by(FocusScore.created_at.asc()).all()

        total_score = 0.0
        avg_score = 75.0
        focus_dist = {"Deep Focus": 0, "Focused": 0, "Normal": 0, "Distracted": 0, "Idle": 0}
        focus_history = []

        if scores:
            for s in scores:
                total_score += s.focus_score
                state = s.focus_state or "Normal"
                if state in focus_dist:
                    focus_dist[state] += 1
                focus_history.append(s.focus_score)
            avg_score = total_score / len(scores)

        # Truncate focus history to the last 15 items for neat frontend display if too long
        focus_history = focus_history[-15:]

        # 2. Notifications Allowed, Queued, Blocked, Critical
        notifs = db.query(Notification).filter(
            Notification.user_id == user_id,
            Notification.created_at >= start_date,
            Notification.created_at <= end_date,
            Notification.deleted_at.is_(None)
        ).all()

        allowed = sum(1 for n in notifs if n.status in ["Allowed", "ALLOW"])
        queued = sum(1 for n in notifs if n.status in ["Queued", "QUEUE"])
        critical = sum(1 for n in notifs if n.status in ["Critical", "CRITICAL"])
        blocked = sum(1 for n in notifs if n.status in ["Blocked", "BLOCKED"])
        
        # Saved interruptions is queued + blocked
        saved_interruptions = queued + blocked

        # Calculate productivity score: base of 70 + (blocked * 2) - (allowed * 3), bounded [0, 100]
        # (This matches the formula in daily aggregation)
        productivity_score = min(100.0, max(0.0, 70.0 + (saved_interruptions * 2) - (allowed * 3)))

        # 3. Queue wait times and status
        queue_items = db.query(QueueItem).filter(
            QueueItem.user_id == user_id,
            QueueItem.created_at >= start_date,
            QueueItem.created_at <= end_date,
            QueueItem.deleted_at.is_(None)
        ).all()

        released_count = sum(1 for q in queue_items if q.status == "Released")
        
        # Calculate queue wait times (minutes)
        total_wait_mins = 0.0
        longest_wait_mins = 0.0
        
        for q in queue_items:
            if q.status == "Released":
                wait_time = (q.updated_at - q.created_at).total_seconds() / 60.0
            else:
                wait_time = (datetime.utcnow() - q.created_at).total_seconds() / 60.0
            
            total_wait_mins += wait_time
            if wait_time > longest_wait_mins:
                longest_wait_mins = wait_time
                
        avg_wait_mins = total_wait_mins / len(queue_items) if queue_items else 0.0

        # 4. Total Coding Sessions (telemetry logs count)
        telemetry_logs = db.query(Telemetry).filter(
            Telemetry.user_id == user_id,
            Telemetry.created_at >= start_date,
            Telemetry.created_at <= end_date,
            Telemetry.deleted_at.is_(None)
        ).all()
        
        total_sessions = len(telemetry_logs)

        # Deep Focus Minutes
        deep_focus_mins = focus_dist["Deep Focus"] # Every deep focus entry represents a minute of developer deep work

        return {
            "average_focus_score": round(avg_score, 1),
            "deep_focus_minutes": deep_focus_mins,
            "focus_distribution": focus_dist,
            "productivity_score": round(productivity_score, 1),
            "notifications_allowed": allowed,
            "notifications_queued": queued,
            "notifications_released": released_count,
            "critical_alerts": critical,
            "saved_interruptions": saved_interruptions,
            "average_queue_wait_time": round(avg_wait_mins, 1),
            "longest_queue_wait": round(longest_wait_mins, 1),
            "total_coding_sessions": total_sessions,
            "focus_history": focus_history
        }

analytics_service = AnalyticsService()
