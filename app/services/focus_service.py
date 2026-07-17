import math
from typing import List, Optional
from sqlalchemy.orm import Session
from app.repositories.focus_score import focus_score_repository
from app.repositories.telemetry import telemetry_repository
from app.models.focus_score import FocusScore
from app.schemas.focus_score import FocusScoreCreate

class FocusService:
    def calculate_next_score(
        self,
        db: Session,
        user_id: str,
        current_velocity: float,
        prev_score: int = 80,
        lambda_val: float = 0.15,
        delta_t: float = 1.0
    ) -> FocusScore:
        # Normalize velocity (0.0 to 250.0) to a target focus score (0.0 to 100.0)
        normalized_velocity = max(0.0, min(current_velocity, 250.0))
        target_score = (normalized_velocity / 250.0) * 100.0

        # FS = FS_prev * exp(-lambda*dt) + (1 - exp(-lambda*dt)) * target_score
        exp_term = math.exp(-lambda_val * delta_t)
        new_fs_val = prev_score * exp_term + (1 - exp_term) * target_score

        # Avoid getting stuck due to integer rounding
        if target_score > prev_score:
            rounded_fs = math.ceil(new_fs_val)
            rounded_fs = min(rounded_fs, round(target_score))
        elif target_score < prev_score:
            rounded_fs = math.floor(new_fs_val)
            rounded_fs = max(rounded_fs, round(target_score))
        # Add a tiny micro-fluctuation (+/- 1) when score is stable to prevent flatlining and keep the graph moving
        import random
        if rounded_fs == prev_score:
            rounded_fs += random.choice([-1, 1])

        rounded_fs = max(0, min(100, rounded_fs))

        # State classification
        if rounded_fs >= 80:
            state = "Deep Focus"
        elif rounded_fs >= 60:
            state = "Focused"
        elif rounded_fs >= 40:
            state = "Normal"
        elif rounded_fs >= 20:
            state = "Distracted"
        else:
            state = "Idle"

        score_in = FocusScoreCreate(
            user_id=user_id,
            focus_score=rounded_fs,
            focus_state=state
        )
        created_score = focus_score_repository.create(db, obj_in=score_in)

        # Log Focus Score Changed to timeline
        from app.services.timeline_service import timeline_service
        timeline_service.create_event(
            db,
            user_id=user_id,
            event_type="Focus Score Changed",
            title=f"Focus Score: {rounded_fs} ({state})",
            description=f"Attention protection adjusted to {state} state.",
            metadata_dict={"focus_score": rounded_fs, "state": state}
        )

        # Trigger auto release check
        from app.services.queue_service import queue_service
        queue_service.check_and_release(db, user_id, rounded_fs)

        return created_score

    def get_latest_score(self, db: Session, user_id: str) -> Optional[FocusScore]:
        scores = focus_score_repository.get_by_user_id(db, user_id, limit=1)
        return scores[0] if scores else None

    def get_history(self, db: Session, user_id: str, limit: int = 15) -> List[FocusScore]:
        return focus_score_repository.get_by_user_id(db, user_id, limit=limit)

focus_service = FocusService()
