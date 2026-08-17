import time
import json
import datetime
import requests
from sqlalchemy.orm import Session
from database import SessionLocal
import models
from config import settings
import uuid

def process_events(db: Session):
    # Fetch unprocessed events
    events = db.query(models.Event).filter(models.Event.processed == False).order_by(models.Event.created_at.asc()).all()
    
    for event in events:
        if event.event_type == "comment.created":
            payload = json.loads(event.payload)
            text = payload.get("text", "")
            user_id = payload.get("from", {}).get("user_id")
            comment_id = payload.get("comment_id")
            
            # Find rules that match the text (case insensitive)
            rules = db.query(models.Rule).all()
            for rule in rules:
                if rule.keyword.lower() in text.lower():
                    # Check if user already got a DM for this rule
                    existing_dm = db.query(models.DM).filter(
                        models.DM.rule_id == rule.id,
                        models.DM.recipient_user_id == user_id
                    ).first()
                    
                    if existing_dm:
                        # Duplicate block
                        # Let's just track this via a separate blocked count or we can add it to rule
                        # For simplicity, we can just increment a global counter in stats table, but let's just create a blocked record
                        blocked_record = models.DuplicateBlock(
                            rule_id=rule.id,
                            recipient_user_id=user_id,
                            event_id=event.event_id
                        )
                        db.add(blocked_record)
                    else:
                        # Queue a DM
                        new_dm = models.DM(
                            rule_id=rule.id,
                            event_id=event.event_id,
                            comment_id=comment_id,
                            recipient_user_id=user_id,
                            message=rule.dm_message,
                            status=models.DMStatus.QUEUED.value
                        )
                        db.add(new_dm)
        
        elif event.event_type == "comment.deleted":
            payload = json.loads(event.payload)
            comment_id = payload.get("comment_id")
            queued_dms = db.query(models.DM).filter(
                models.DM.comment_id == comment_id,
                models.DM.status == models.DMStatus.QUEUED.value
            ).all()
            for dm in queued_dms:
                dm.status = models.DMStatus.CANCELED.value
            
        event.processed = True
        db.commit()

def send_dms(db: Session):
    now = datetime.datetime.utcnow()
    dms = db.query(models.DM).filter(
        models.DM.status == models.DMStatus.QUEUED.value,
        models.DM.next_retry_at <= now
    ).all()
    
    for dm in dms:
        comment_id = dm.comment_id
        
        headers = {
            "X-API-Key": settings.api_key,
            "Idempotency-Key": f"dm_{dm.id}_{dm.retries_count}"
        }
        data = {
            "recipient_user_id": dm.recipient_user_id,
            "message": dm.message,
            "comment_id": comment_id
        }
        
        try:
            resp = requests.post(f"{settings.api_base_url}/v1/dm/send", json=data, headers=headers, timeout=5)
            
            if resp.status_code == 202:
                resp_data = resp.json()
                dm.dm_id = resp_data.get("dm_id")
                dm.status = models.DMStatus.SENT.value
            elif resp.status_code == 429:
                retry_after = int(resp.headers.get("Retry-After", 5))
                dm.next_retry_at = datetime.datetime.utcnow() + datetime.timedelta(seconds=retry_after)
            elif resp.status_code == 500:
                dm.retries_count += 1
                dm.next_retry_at = datetime.datetime.utcnow() + datetime.timedelta(seconds=2 ** dm.retries_count)
            elif resp.status_code == 400:
                dm.status = models.DMStatus.FAILED.value
            else:
                dm.status = models.DMStatus.FAILED.value
                
        except Exception as e:
            dm.retries_count += 1
            dm.next_retry_at = datetime.datetime.utcnow() + datetime.timedelta(seconds=5)
            
        db.commit()

def reconcile_dms(db: Session):
    dms = db.query(models.DM).filter(
        models.DM.status == models.DMStatus.SENT.value
    ).all()
    
    for dm in dms:
        if not dm.dm_id:
            continue
            
        headers = {"X-API-Key": settings.api_key}
        try:
            resp = requests.get(f"{settings.api_base_url}/v1/dm/{dm.dm_id}", headers=headers, timeout=5)
            if resp.status_code == 200:
                resp_data = resp.json()
                status = resp_data.get("status")
                if status in ["delivered", "failed"]:
                    dm.status = status
            elif resp.status_code == 429:
                pass
        except Exception:
            pass
            
        db.commit()

def run_worker():
    print("Starting background worker...")
    while True:
        db = SessionLocal()
        try:
            process_events(db)
            send_dms(db)
            reconcile_dms(db)
        except Exception as e:
            print(f"Worker error: {e}")
        finally:
            db.close()
        time.sleep(1)

if __name__ == "__main__":
    run_worker()
