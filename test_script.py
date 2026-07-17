import sys
import os
import json
from datetime import datetime

sys.path.append(os.path.join(os.path.dirname(__file__), "app"))

from app.database.session import SessionLocal, engine
from app.models.base import Base
from app.models.user import User
from app.models.queue import QueueItem
from app.models.timeline import TimelineEvent
from app.services.digest_service import digest_service

def run_tests():
    db = SessionLocal()
    try:
        test_user = db.query(User).first()
        if not test_user:
            print("FAIL: No users in database to test with.")
            return

        user_id = test_user.id

        # Clean up existing data for this user
        db.query(QueueItem).filter_by(user_id=user_id).delete()
        db.query(TimelineEvent).filter_by(user_id=user_id).delete()
        db.commit()

        print("=== TEST 3: COMPLETELY NEW USER ===")
        digest = digest_service.generate_digest(db, user_id=user_id)
        assert digest is not None, "Digest is None!"
        assert "No meaningful activity has been collected yet" in digest.summary, "Empty fallback failed"
        print("PASS: Empty queue + no timeline produced friendly digest")

        print("=== TEST 1: EMPTY QUEUE + EXISTING TELEMETRY ===")
        db.query(TimelineEvent).filter_by(user_id=user_id).delete()
        
        from datetime import date, time
        today_start = datetime.combine(date.today(), time.min)
        te = TimelineEvent(user_id=user_id, event_type="Focus Score Changed", title="Focus", timestamp=today_start)
        db.add(te)
        db.commit()
        
        digest2 = digest_service.generate_digest(db, user_id=user_id)
        assert digest2 is not None
        assert "Protected your flow" in digest2.summary, "Telemetry fallback failed"
        print("PASS: Empty queue + existing telemetry produced telemetry digest")

        print("=== TEST 2: QUEUED NOTIFICATIONS ===")
        nq = QueueItem(user_id=user_id, app_name="Slack", sender="Alice", title="Hi", message="Hi", urgency_score=0.9, focus_score_at_arrival=100, queue_position=1, status="Queued")
        db.add(nq)
        db.commit()

        digest3 = digest_service.generate_digest(db, user_id=user_id)
        assert digest3 is not None
        assert "You received 1 notifications while in Deep Focus" in digest3.summary, "Queue digest failed"
        print("PASS: Queued notifications produced queue digest")

    except Exception as e:
        print(f"FAIL: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    run_tests()
