from datetime import datetime, date, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.services.analytics_service import analytics_service
from app.models.focus_score import FocusScore
from app.models.notification import Notification

class CoachService:
    def get_coach_insights(self, db: Session, user_id: str, start_date: datetime, end_date: datetime):
        # Base analytics
        analytics = analytics_service.get_chart_analytics(db, user_id, start_date, end_date)
        
        # Calculate Peak Focus Hours
        # Group FocusScore by hour where focus_score >= 80 or state == 'Deep Focus'
        scores = db.query(FocusScore).filter(
            FocusScore.user_id == user_id,
            FocusScore.created_at >= start_date,
            FocusScore.created_at <= end_date,
            FocusScore.deleted_at.is_(None)
        ).all()
        
        hour_counts = {}
        for s in scores:
            if s.focus_score >= 80 or s.focus_state == "Deep Focus":
                h = s.created_at.hour
                hour_counts[h] = hour_counts.get(h, 0) + 1
                
        sorted_hours = sorted(hour_counts.items(), key=lambda x: x[1], reverse=True)
        peak_hours = []
        for h, _ in sorted_hours[:2]: # top 2 peak hours
            start_h = f"{h:02d}:00"
            end_h = f"{(h+1)%24:02d}:00"
            peak_hours.append(f"{start_h} - {end_h}")
            
        # Most distracting apps
        notifs = db.query(Notification).filter(
            Notification.user_id == user_id,
            Notification.created_at >= start_date,
            Notification.created_at <= end_date,
            Notification.deleted_at.is_(None),
            Notification.status.in_(["Blocked", "BLOCKED", "Queued", "QUEUE"])
        ).all()
        
        app_counts = {}
        for n in notifs:
            app_counts[n.app_name] = app_counts.get(n.app_name, 0) + 1
            
        sorted_apps = sorted(app_counts.items(), key=lambda x: x[1], reverse=True)
        distracting_apps = [app for app, _ in sorted_apps[:3]]
        
        # Calculate scores and risks
        prod_score = int(analytics["productivity_score"])
        queue_eff = 100
        
        total_queued_blocked = analytics["notifications_queued"] + sum(1 for n in notifs if n.status in ["Blocked", "BLOCKED"])
        # Actually saved_interruptions is queued + blocked. Let's just use it:
        total_saved = analytics["saved_interruptions"]
        allowed = analytics["notifications_allowed"]
        
        if total_saved + allowed > 0:
            queue_eff = int((total_saved / (total_saved + allowed)) * 100)
            
        deep_work_mins = analytics["deep_focus_minutes"]
        
        burnout_risk = "Low"
        if deep_work_mins > 300: # 5 hours
            burnout_risk = "High"
        elif deep_work_mins > 180: # 3 hours
            burnout_risk = "Medium"
            
        # Focus trend logic - comparing first half and second half of focus_history
        history = analytics["focus_history"]
        focus_trend = "Stable"
        if len(history) >= 4:
            first_half = sum(history[:len(history)//2]) / (len(history)//2)
            second_half = sum(history[len(history)//2:]) / (len(history) - len(history)//2)
            if second_half > first_half + 5:
                focus_trend = "Improving"
            elif second_half < first_half - 5:
                focus_trend = "Declining"
                
        overall_score = int((prod_score + queue_eff + analytics["average_focus_score"]) / 3)
        
        # Rule-based recommendations
        recs = []
        if peak_hours:
            recs.append(f"Your most productive period is around {peak_hours[0]}.")
            recs.append("Consider scheduling meetings outside your peak focus hours.")
        if deep_work_mins > 120:
            recs.append("Take a short break after long deep-focus sessions.")
        if distracting_apps:
            recs.append(f"Reduce notifications from your most distracting application: {distracting_apps[0]}.")
            
        # Ensure fallback recs if empty
        if len(recs) < 2:
            recs.append("Stay hydrated and take regular breaks.")
            recs.append("Turn on deep focus mode during complex tasks.")
            
        return {
            "overall_ai_score": overall_score,
            "productivity_score": prod_score,
            "focus_trend": focus_trend,
            "burnout_risk": burnout_risk,
            "peak_focus_hours": peak_hours,
            "most_distracting_apps": distracting_apps,
            "deep_work_duration_minutes": deep_work_mins,
            "saved_interruptions": total_saved,
            "queue_efficiency": queue_eff,
            "ai_recommendations": recs
        }
        
coach_service = CoachService()
