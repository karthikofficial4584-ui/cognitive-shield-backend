from typing import Optional
from datetime import datetime
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from app.repositories.telemetry import telemetry_repository
from app.models.telemetry import Telemetry
from app.schemas.telemetry import TelemetryCreate

class TelemetryService:
    def process_telemetry(
        self,
        db: Session,
        user_id: str,
        typing_speed: int,
        code_changes: int,
        window_consistency: int,
        mouse_activity: int,
        active_window: str,
        timestamp: Optional[datetime] = None,
        w_k: float = 0.3,
        w_c: float = 0.5,
        w_a: float = 0.2
    ) -> Telemetry:
        # Validate inputs
        if typing_speed is not None and typing_speed < 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Typing speed cannot be negative"
            )
        if code_changes is not None and code_changes < 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Code changes cannot be negative"
            )
        if window_consistency is not None and not (0 <= window_consistency <= 100):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Window consistency must be between 0 and 100"
            )
        if mouse_activity is not None and mouse_activity < 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Mouse activity cannot be negative"
            )

        # Compute weighted cognitive components
        typing_comp = (typing_speed / 100.0) * 100.0
        consistency_comp = float(window_consistency)
        code_comp = (code_changes / 250.0) * 100.0
        mouse_comp = (mouse_activity / 5.0) * 100.0 if mouse_activity is not None else 0.0

        # Compute velocity with custom cognitive weights: 30% typing, 30% consistency, 20% code, 20% mouse
        velocity = (0.30 * typing_comp + 0.30 * consistency_comp + 0.20 * code_comp + 0.20 * mouse_comp)
        rounded_velocity = round(velocity, 1)

        telemetry_in = TelemetryCreate(
            user_id=user_id,
            typing_speed=typing_speed,
            code_changes=code_changes,
            window_consistency=window_consistency,
            mouse_activity=mouse_activity,
            active_window=active_window,
            velocity=rounded_velocity,
            created_at=timestamp
        )
        created_tel = telemetry_repository.create(db, obj_in=telemetry_in)

        # Get latest telemetry before this one
        latest_tel = self.get_latest_telemetry(db, user_id)
        from app.services.timeline_service import timeline_service

        if latest_tel:
            prev_active = (latest_tel.typing_speed > 0 or latest_tel.code_changes > 0)
            curr_active = (typing_speed > 0 or code_changes > 0)
            if curr_active and not prev_active:
                timeline_service.create_event(
                    db,
                    user_id=user_id,
                    event_type="Coding Started",
                    title="Coding Started",
                    description=f"Developer started typing (WPM: {typing_speed}) and editing files.",
                    metadata_dict={"wpm": typing_speed, "code_changes": code_changes}
                )
            elif not curr_active and prev_active:
                timeline_service.create_event(
                    db,
                    user_id=user_id,
                    event_type="Coding Stopped",
                    title="Coding Stopped",
                    description="No coding activity detected for this interval.",
                    metadata_dict={"wpm": typing_speed, "code_changes": code_changes}
                )

        timeline_service.create_event(
            db,
            user_id=user_id,
            event_type="Velocity Changed",
            title=f"Velocity: {rounded_velocity}%",
            description=f"Development speed is now at {rounded_velocity}% with WPM: {typing_speed}, active window: '{active_window}'.",
            metadata_dict={"velocity": rounded_velocity, "wpm": typing_speed, "active_window": active_window}
        )

        return created_tel

    def get_user_logs(self, db: Session, user_id: str, limit: int = 100):
        return telemetry_repository.get_by_user_id(db, user_id, limit=limit)

    def get_latest_telemetry(self, db: Session, user_id: str) -> Optional[Telemetry]:
        logs = telemetry_repository.get_by_user_id(db, user_id, limit=1)
        return logs[0] if logs else None

telemetry_service = TelemetryService()
