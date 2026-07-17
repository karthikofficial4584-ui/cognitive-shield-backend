import asyncio
from datetime import date, datetime
from sqlalchemy.orm import Session
from app.database.session import SessionLocal
from app.services.notification_service import notification_service
from app.services.queue_service import queue_service
from app.services.analytics_service import analytics_service
from app.websocket.manager import ws_manager
from app.repositories.telemetry import telemetry_repository
from app.repositories.focus_score import focus_score_repository
from app.schemas.telemetry import TelemetryCreate, TelemetryInDB
from app.schemas.focus_score import FocusScoreCreate, FocusScoreInDB
from app.schemas.notification import NotificationInDB
from app.schemas.queue import QueueItemInDB

import logging

logger = logging.getLogger("shield_api")

# Configurable constants for demo simulation
DEMO_STEP_DELAY = 4.0        # Seconds between simulation steps (3-5s)
DEMO_AUTO_RELEASE = True     # Whether to automatically release queue items at the end
DEMO_RELEASE_DELAY = 25.0    # Seconds to keep queue items visible before auto-release in step 7

class DemoService:
    def __init__(self):
        self._running_tasks = {}  # user_id -> Task
        self._current_steps = {}  # user_id -> int
        self._status = {}         # user_id -> str

    def get_status(self, user_id: str) -> dict:
        is_running = user_id in self._running_tasks and not self._running_tasks[user_id].done()
        step = self._current_steps.get(user_id, 0)
        status_str = self._status.get(user_id, "Idle")
        return {
            "is_running": is_running,
            "current_step": step,
            "status": status_str
        }

    def start_simulation(self, user_id: str):
        # If already running, do nothing
        if user_id in self._running_tasks and not self._running_tasks[user_id].done():
            return
        
        self._status[user_id] = "Running"
        self._current_steps[user_id] = 0

        # Log timeline event
        db = SessionLocal()
        try:
            from app.services.timeline_service import timeline_service
            timeline_service.create_event(
                db,
                user_id=user_id,
                event_type="Demo Started",
                title="Demo Started",
                description="Developer demo simulation started.",
                metadata_dict={"status": "started"}
            )
            db.commit()
        finally:
            db.close()
        
        task = asyncio.create_task(self._run_simulation(user_id))
        self._running_tasks[user_id] = task

    def reset_simulation(self, user_id: str):
        if user_id in self._running_tasks:
            self._running_tasks[user_id].cancel()
            del self._running_tasks[user_id]
        
        self._status[user_id] = "Idle"
        self._current_steps[user_id] = 0
        
        db = SessionLocal()
        try:
            queue_service.clear_queue(db, user_id)
            db.commit()
        finally:
            db.close()

    async def _run_simulation(self, user_id: str):
        logger.info(f"[Demo Simulation] Starting simulation run for user_id={user_id} (Step Delay: {DEMO_STEP_DELAY}s, Auto Release: {DEMO_AUTO_RELEASE}, Release Delay: {DEMO_RELEASE_DELAY}s)")
        db = SessionLocal()
        try:
            from app.models.queue import QueueItem
            from app.models.timeline import TimelineEvent

            async def broadcast_queue(db: Session, user_id: str):
                from app.repositories.queue import queue_repository
                active = queue_repository.get_active_queue(db, user_id)
                payload = [QueueItemInDB.model_validate(q).model_dump(mode="json") for q in active]
                await ws_manager.broadcast({"event": "queue_update", "payload": payload}, "queue")

            async def broadcast_analytics(db: Session, user_id: str):
                today_start = datetime.combine(date.today(), datetime.min.time())
                today_end = datetime.combine(date.today(), datetime.max.time())
                stats = analytics_service.get_chart_analytics(db, user_id, today_start, today_end)
                await ws_manager.broadcast({"event": "analytics_update", "payload": stats}, "analytics")

            # Step 1: Start Coding (Score 20)
            self._current_steps[user_id] = 1
            tel_1 = telemetry_repository.create(db, obj_in=TelemetryCreate(
                user_id=user_id, typing_speed=10, code_changes=10, window_consistency=20, mouse_activity=10, active_window="VSCode"
            ))
            fs_1 = focus_score_repository.create(db, obj_in=FocusScoreCreate(
                user_id=user_id, focus_score=20, focus_state="Distracted"
            ))
            db.commit()
            q_count = db.query(QueueItem).filter(QueueItem.user_id == user_id).count()
            tl_count = db.query(TimelineEvent).filter(TimelineEvent.user_id == user_id).count()
            logger.info(f"[Demo Simulation] Step 1: Start Coding. Focus Score: 20. Commit: Success. Queue Items: {q_count}, Timeline Events: {tl_count}")
            
            await ws_manager.broadcast({"event": "telemetry_update", "payload": TelemetryInDB.model_validate(tel_1).model_dump(mode="json")}, "telemetry")
            await ws_manager.broadcast({"event": "focus_update", "payload": {"focus_score": fs_1.focus_score}}, "focus")
            await broadcast_queue(db, user_id)
            await broadcast_analytics(db, user_id)
            
            await asyncio.sleep(DEMO_STEP_DELAY)

            # Step 2: Speed increases (Score 45)
            self._current_steps[user_id] = 2
            tel_2 = telemetry_repository.create(db, obj_in=TelemetryCreate(
                user_id=user_id, typing_speed=40, code_changes=30, window_consistency=50, mouse_activity=30, active_window="VSCode"
            ))
            fs_2 = focus_score_repository.create(db, obj_in=FocusScoreCreate(
                user_id=user_id, focus_score=45, focus_state="Normal"
            ))
            db.commit()
            q_count = db.query(QueueItem).filter(QueueItem.user_id == user_id).count()
            tl_count = db.query(TimelineEvent).filter(TimelineEvent.user_id == user_id).count()
            logger.info(f"[Demo Simulation] Step 2: Speed Increase. Focus Score: 45. Commit: Success. Queue Items: {q_count}, Timeline Events: {tl_count}")
            
            await ws_manager.broadcast({"event": "telemetry_update", "payload": TelemetryInDB.model_validate(tel_2).model_dump(mode="json")}, "telemetry")
            await ws_manager.broadcast({"event": "focus_update", "payload": {"focus_score": fs_2.focus_score}}, "focus")
            await broadcast_queue(db, user_id)
            await broadcast_analytics(db, user_id)

            await asyncio.sleep(DEMO_STEP_DELAY)

            # Step 3: Velocity increases (Score 72)
            self._current_steps[user_id] = 3
            tel_3 = telemetry_repository.create(db, obj_in=TelemetryCreate(
                user_id=user_id, typing_speed=80, code_changes=70, window_consistency=80, mouse_activity=70, active_window="VSCode"
            ))
            fs_3 = focus_score_repository.create(db, obj_in=FocusScoreCreate(
                user_id=user_id, focus_score=72, focus_state="Focused"
            ))
            db.commit()
            q_count = db.query(QueueItem).filter(QueueItem.user_id == user_id).count()
            tl_count = db.query(TimelineEvent).filter(TimelineEvent.user_id == user_id).count()
            logger.info(f"[Demo Simulation] Step 3: Velocity Increase. Focus Score: 72. Commit: Success. Queue Items: {q_count}, Timeline Events: {tl_count}")
            
            await ws_manager.broadcast({"event": "telemetry_update", "payload": TelemetryInDB.model_validate(tel_3).model_dump(mode="json")}, "telemetry")
            await ws_manager.broadcast({"event": "focus_update", "payload": {"focus_score": fs_3.focus_score}}, "focus")
            await broadcast_queue(db, user_id)
            await broadcast_analytics(db, user_id)

            await asyncio.sleep(DEMO_STEP_DELAY)

            # Step 4: High Focus Coding (Score 88)
            self._current_steps[user_id] = 4
            tel_4 = telemetry_repository.create(db, obj_in=TelemetryCreate(
                user_id=user_id, typing_speed=110, code_changes=95, window_consistency=95, mouse_activity=90, active_window="VSCode"
            ))
            fs_4 = focus_score_repository.create(db, obj_in=FocusScoreCreate(
                user_id=user_id, focus_score=88, focus_state="Deep Focus"
            ))
            db.commit()
            q_count = db.query(QueueItem).filter(QueueItem.user_id == user_id).count()
            tl_count = db.query(TimelineEvent).filter(TimelineEvent.user_id == user_id).count()
            logger.info(f"[Demo Simulation] Step 4: Deep Focus. Focus Score: 88. Commit: Success. Queue Items: {q_count}, Timeline Events: {tl_count}")
            
            await ws_manager.broadcast({"event": "telemetry_update", "payload": TelemetryInDB.model_validate(tel_4).model_dump(mode="json")}, "telemetry")
            await ws_manager.broadcast({"event": "focus_update", "payload": {"focus_score": fs_4.focus_score}}, "focus")
            await broadcast_queue(db, user_id)
            await broadcast_analytics(db, user_id)

            await asyncio.sleep(DEMO_STEP_DELAY)

            # Step 5: Receive Notification "Lunch?" -> QUEUE
            self._current_steps[user_id] = 5
            n1 = notification_service.decide_and_route(
                db, user_id=user_id, app_name="Slack", sender="Alice", title="Lunch?", message="Wanna grab food?", urgency_score=0.4, focus_score=88
            )
            db.commit()
            q_count = db.query(QueueItem).filter(QueueItem.user_id == user_id).count()
            tl_count = db.query(TimelineEvent).filter(TimelineEvent.user_id == user_id).count()
            logger.info(f"[Demo Simulation] Step 5: Intercept 'Lunch?' notification. Commit: Success. Queue Items: {q_count}, Timeline Events: {tl_count}")
            
            await ws_manager.broadcast({"event": "notification_update", "payload": NotificationInDB.model_validate(n1).model_dump(mode="json")}, "notifications")
            await broadcast_queue(db, user_id)
            await broadcast_analytics(db, user_id)

            await asyncio.sleep(DEMO_STEP_DELAY)

            # Step 6: Receive "Stand-up Reminder" -> QUEUE
            self._current_steps[user_id] = 6
            n2 = notification_service.decide_and_route(
                db, user_id=user_id, app_name="Slack", sender="Manager", title="Stand-up Reminder", message="Stand-up starts in 5m", urgency_score=0.5, focus_score=88
            )
            db.commit()
            q_count = db.query(QueueItem).filter(QueueItem.user_id == user_id).count()
            tl_count = db.query(TimelineEvent).filter(TimelineEvent.user_id == user_id).count()
            logger.info(f"[Demo Simulation] Step 6: Intercept 'Stand-up' reminder. Commit: Success. Queue Items: {q_count}, Timeline Events: {tl_count}")
            
            await ws_manager.broadcast({"event": "notification_update", "payload": NotificationInDB.model_validate(n2).model_dump(mode="json")}, "notifications")
            await broadcast_queue(db, user_id)
            await broadcast_analytics(db, user_id)

            await asyncio.sleep(DEMO_STEP_DELAY)

            # Step 7: Receive "Production Server Down" -> ALLOW & Focus Drops
            self._current_steps[user_id] = 7
            n3 = notification_service.decide_and_route(
                db, user_id=user_id, app_name="PagerDuty", sender="System", title="Production Server Down", message="Production db is unresponsive!", urgency_score=0.95, focus_score=88
            )
            fs_5 = focus_score_repository.create(db, obj_in=FocusScoreCreate(
                user_id=user_id, focus_score=35, focus_state="Distracted"
            ))
            analytics_service.aggregate_daily_metrics(db, user_id, date.today())
            db.commit()
            
            await ws_manager.broadcast({"event": "notification_update", "payload": NotificationInDB.model_validate(n3).model_dump(mode="json")}, "notifications")
            await ws_manager.broadcast({"event": "focus_update", "payload": {"focus_score": fs_5.focus_score}}, "focus")
            await broadcast_queue(db, user_id)
            await broadcast_analytics(db, user_id)

            q_count = db.query(QueueItem).filter(QueueItem.user_id == user_id).count()
            tl_count = db.query(TimelineEvent).filter(TimelineEvent.user_id == user_id).count()
            logger.info(f"[Demo Simulation] Step 7: Critical Alarm Bypass. Focus Score: 35. Commit: Success. Queue Items: {q_count}, Timeline Events: {tl_count}")

            # Keep queued items visible for manual action/AI Digest before auto-release
            if DEMO_AUTO_RELEASE:
                logger.info(f"[Demo Simulation] Step 7: Delaying queue release for {DEMO_RELEASE_DELAY} seconds to allow manual interactions...")
                await asyncio.sleep(DEMO_RELEASE_DELAY)
                
                # Check active queue before releasing to ensure they weren't already manually released/cleared
                active_items = db.query(QueueItem).filter(QueueItem.user_id == user_id, QueueItem.status == "Queued").all()
                if active_items:
                    logger.info(f"[Demo Simulation] Step 7: Auto-releasing {len(active_items)} remaining queued items.")
                    queue_service.release_all(db, user_id)
                    analytics_service.aggregate_daily_metrics(db, user_id, date.today())
                    db.commit()
                    
                    await broadcast_queue(db, user_id)
                    await broadcast_analytics(db, user_id)
                else:
                    logger.info("[Demo Simulation] Step 7: No items left in active queue to release.")
            else:
                logger.info("[Demo Simulation] Step 7: Auto-release disabled. Queue items remain in active state.")

            self._status[user_id] = "Completed"
            
            # Log timeline event
            from app.services.timeline_service import timeline_service
            timeline_service.create_event(
                db,
                user_id=user_id,
                event_type="Demo Finished",
                title="Demo Finished",
                description="Developer demo simulation finished successfully.",
                metadata_dict={"status": "completed"}
            )
            db.commit()
            q_count = db.query(QueueItem).filter(QueueItem.user_id == user_id).count()
            tl_count = db.query(TimelineEvent).filter(TimelineEvent.user_id == user_id).count()
            logger.info(f"[Demo Simulation] Step 7 Finished: Commit: Success. Queue Items: {q_count}, Timeline Events: {tl_count}")

        except asyncio.CancelledError:
            self._status[user_id] = "Cancelled"
            logger.info(f"[Demo Simulation] Simulation for user_id={user_id} was cancelled.")
        except Exception as e:
            self._status[user_id] = f"Error: {str(e)}"
            logger.error(f"[Demo Simulation] Critical Error in simulation for user_id={user_id}: {str(e)}", exc_info=True)
        finally:
            db.close()

demo_service = DemoService()
