import json
from datetime import datetime, date, time, timedelta
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import cast, Date
from app.models.timeline import TimelineEvent

class TimelineService:
    def create_event(
        self,
        db: Session,
        user_id: str,
        event_type: str,
        title: str,
        description: Optional[str] = None,
        timestamp: Optional[datetime] = None,
        metadata_dict: Optional[Dict[str, Any]] = None
    ) -> TimelineEvent:
        event = TimelineEvent(
            user_id=user_id,
            event_type=event_type,
            title=title,
            description=description,
            timestamp=timestamp or datetime.utcnow(),
            metadata_json=json.dumps(metadata_dict) if metadata_dict is not None else None
        )
        db.add(event)
        db.commit()
        db.refresh(event)
        return event

    def get_events(
        self,
        db: Session,
        user_id: Optional[str] = None,
        event_type: Optional[str] = None,
        event_date: Optional[date] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[TimelineEvent]:
        query = db.query(TimelineEvent).filter(TimelineEvent.deleted_at.is_(None))
        
        if user_id:
            query = query.filter(TimelineEvent.user_id == user_id)
        if event_type:
            query = query.filter(TimelineEvent.event_type == event_type)
        if event_date:
            query = query.filter(cast(TimelineEvent.timestamp, Date) == event_date)
            
        return query.order_by(TimelineEvent.timestamp.desc()).offset(offset).limit(limit).all()

    def get_events_today(self, db: Session, user_id: str) -> List[TimelineEvent]:
        today = datetime.utcnow().date()
        today_start = datetime.combine(today, time.min)
        today_end = datetime.combine(today, time.max)
        return db.query(TimelineEvent).filter(
            TimelineEvent.deleted_at.is_(None),
            TimelineEvent.user_id == user_id,
            TimelineEvent.timestamp >= today_start,
            TimelineEvent.timestamp <= today_end
        ).order_by(TimelineEvent.timestamp.desc()).all()

    def get_events_week(self, db: Session, user_id: str) -> List[TimelineEvent]:
        today = datetime.utcnow().date()
        week_start = datetime.combine(today - timedelta(days=7), time.min)
        return db.query(TimelineEvent).filter(
            TimelineEvent.deleted_at.is_(None),
            TimelineEvent.user_id == user_id,
            TimelineEvent.timestamp >= week_start
        ).order_by(TimelineEvent.timestamp.desc()).all()

    def get_events_demo(self, db: Session, user_id: str) -> List[TimelineEvent]:
        # Filter events for demo simulation
        demo_types = [
            "Demo Started", 
            "Demo Finished", 
            "Coding Started", 
            "Coding Stopped", 
            "Focus Score Changed", 
            "Velocity Changed", 
            "Notification Received", 
            "Notification Allowed", 
            "Notification Queued", 
            "Queue Released", 
            "Queue Cleared", 
            "Digest Generated"
        ]
        return db.query(TimelineEvent).filter(
            TimelineEvent.deleted_at.is_(None),
            TimelineEvent.user_id == user_id,
            TimelineEvent.event_type.in_(demo_types)
        ).order_by(TimelineEvent.timestamp.desc()).all()

    def map_to_response(self, event: TimelineEvent) -> dict:
        return {
            "id": event.id,
            "user_id": event.user_id,
            "event_type": event.event_type,
            "title": event.title,
            "description": event.description,
            "timestamp": event.timestamp,
            "metadata_json": event.metadata_json,
            "created_at": event.created_at,
        }

timeline_service = TimelineService()
