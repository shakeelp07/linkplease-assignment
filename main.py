from fastapi import FastAPI, Request, Depends, HTTPException
from sqlalchemy.orm import Session
import json
import uuid
import hmac
import hashlib

from database import engine, get_db, Base
import models
import schemas
from config import settings

Base.metadata.create_all(bind=engine)

app = FastAPI()

@app.post("/rules", response_model=schemas.RuleResponse, status_code=201)
def create_rule(rule: schemas.RuleCreate, db: Session = Depends(get_db)):
    rule_id = str(uuid.uuid4())
    db_rule = models.Rule(id=rule_id, keyword=rule.keyword, dm_message=rule.dm_message)
    db.add(db_rule)
    db.commit()
    db.refresh(db_rule)
    return {"rule_id": db_rule.id, "keyword": db_rule.keyword, "dm_message": db_rule.dm_message}

@app.post("/webhook")
async def webhook(request: Request, payload: schemas.WebhookPayload, db: Session = Depends(get_db)):
    # Read raw body for HMAC verification
    body = await request.body()
    signature_header = request.headers.get("X-PseudoGram-Signature")
    
    if signature_header:
        if not signature_header.startswith("sha256="):
            raise HTTPException(status_code=400, detail="Invalid signature format")
        signature = signature_header.split("=")[1]
        
        # Verify HMAC
        expected_signature = hmac.new(
            settings.api_key.encode('utf-8'),
            body,
            hashlib.sha256
        ).hexdigest()
        
        if not hmac.compare_digest(expected_signature, signature):
            raise HTTPException(status_code=403, detail="Invalid signature")

    # Idempotency check
    existing_event = db.query(models.Event).filter(models.Event.event_id == payload.event_id).first()
    if existing_event:
        # It's a duplicate. We accept it but do nothing.
        return {"status": "ok"}
    
    # Store event for background processing
    db_event = models.Event(
        event_id=payload.event_id,
        event_type=payload.event_type,
        payload=json.dumps(payload.data)
    )
    db.add(db_event)
    try:
        db.commit()
    except Exception as e:
        db.rollback()
        # If it's a duplicate (IntegrityError), we just ignore it
        pass
    
    return {"status": "ok"}

@app.get("/stats", response_model=schemas.StatsResponse)
def get_stats(db: Session = Depends(get_db)):
    sent = db.query(models.DM).filter(models.DM.status == "delivered").count()
    failed = db.query(models.DM).filter(models.DM.status == "failed").count()
    queued = db.query(models.DM).filter(models.DM.status.in_(["queued", "sent"])).count()
    duplicates_blocked = db.query(models.DuplicateBlock).count()
    
    return schemas.StatsResponse(
        sent=sent,
        failed=failed,
        queued=queued,
        duplicates_blocked=duplicates_blocked
    )
