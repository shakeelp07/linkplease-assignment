from sqlalchemy import Boolean, Column, Integer, String, DateTime, Text, Enum
from database import Base
import datetime
import enum

class DMStatus(str, enum.Enum):
    QUEUED = "queued"
    SENT = "sent"
    DELIVERED = "delivered"
    FAILED = "failed"
    CANCELED = "canceled"

class Rule(Base):
    __tablename__ = "rules"

    id = Column(String, primary_key=True, index=True)
    keyword = Column(String, index=True)
    dm_message = Column(Text)

class Event(Base):
    __tablename__ = "events"

    event_id = Column(String, primary_key=True, index=True)
    event_type = Column(String, index=True)
    payload = Column(Text)
    processed = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

class DM(Base):
    __tablename__ = "dms"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    dm_id = Column(String, unique=True, index=True, nullable=True)
    rule_id = Column(String, index=True)
    event_id = Column(String, index=True)
    comment_id = Column(String, index=True)
    recipient_user_id = Column(String, index=True)
    message = Column(Text)
    status = Column(String, default=DMStatus.QUEUED.value)
    next_retry_at = Column(DateTime, default=datetime.datetime.utcnow)
    retries_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

class DuplicateBlock(Base):
    __tablename__ = "duplicate_blocks"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    rule_id = Column(String, index=True)
    recipient_user_id = Column(String, index=True)
    event_id = Column(String)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
