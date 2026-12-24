import uuid

from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    String,
    Integer,
    Boolean,
    Text,
    DateTime,
    ForeignKey,
    JSON,
    Numeric,
    UniqueConstraint
)

from database import Base


def generate_id():
    return str(uuid.uuid4())


def utc_now():
    return datetime.now(timezone.utc)


# TABLE 1: Shipments

class Shipment(Base):

    __tablename__ = "shipments"

    __table_args__ = (
        UniqueConstraint(
            "tenant_scope", "awb",
            name="uq_tenant_awb"
        ),
    )

    id = Column(
        String(36),
        primary_key=True,
        default=generate_id
    )

    tenant_scope = Column(
        String(64), nullable=False, index=True
    )

    awb = Column(
        String(100), nullable=False, index=True
    )

    brand = Column(String(100))

    status = Column(String(50))

    payment_mode = Column(String(20))

    cod_amount = Column(Numeric(12, 2))

    opted_out = Column(Boolean, default=False)

    created_at = Column(
        DateTime(timezone=True),
        default=utc_now
    )

    updated_at = Column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now
    )


# TABLE 2: NDR Events

class NDREvent(Base):

    __tablename__ = "ndr_events"

    __table_args__ = (
        UniqueConstraint(
            "shipment_id", "ndr_id",
            name="uq_shipment_ndr"
        ),
    )

    id = Column(
        String(36),
        primary_key=True,
        default=generate_id
    )

    ndr_id = Column(
        String(100), nullable=False, index=True
    )

    shipment_id = Column(
        String(36),
        ForeignKey("shipments.id"),
        nullable=False,
        index=True
    )

    reason_code = Column(
        String(100), nullable=False
    )

    status = Column(String(30), default="open")

    created_at = Column(
        DateTime(timezone=True),
        default=utc_now
    )


# TABLE 3: Conversations

class Conversation(Base):

    __tablename__ = "conversations"

    id = Column(
        String(36),
        primary_key=True,
        default=generate_id
    )

    shipment_id = Column(
        String(36),
        ForeignKey("shipments.id"),
        nullable=False,
        index=True
    )

    ndr_event_id = Column(
        String(36),
        ForeignKey("ndr_events.id"),
        nullable=False
    )

    language = Column(String(20), default="en")

    state = Column(
        String(50), default="started"
    )

    status = Column(
        String(30), default="active", index=True
    )

    outcome = Column(String(50))

    reminder_count = Column(Integer, default=0)

    human_takeover = Column(Boolean, default=False)

    context = Column(JSON, default=dict)

    created_at = Column(
        DateTime(timezone=True),
        default=utc_now
    )

    contacted_at = Column(DateTime(timezone=True))

    resolved_at = Column(DateTime(timezone=True))

    updated_at = Column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now
    )


# TABLE 4: Messages

class Message(Base):

    __tablename__ = "messages"

    id = Column(
        String(36),
        primary_key=True,
        default=generate_id
    )

    conversation_id = Column(
        String(36),
        ForeignKey("conversations.id"),
        nullable=False,
        index=True
    )

    role = Column(String(20), nullable=False)

    text = Column(Text, nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        default=utc_now
    )


# TABLE 5: TMS Actions

class TMSAction(Base):

    __tablename__ = "tms_actions"

    id = Column(
        String(36),
        primary_key=True,
        default=generate_id
    )

    conversation_id = Column(
        String(36),
        ForeignKey("conversations.id"),
        nullable=False,
        index=True
    )

    action_type = Column(
        String(50), nullable=False
    )

    idempotency_key = Column(
        String(150),
        unique=True,
        nullable=False
    )

    status = Column(
        String(30),
        default="pending",
        index=True
    )

    payload = Column(JSON, default=dict)

    result = Column(JSON, default=dict)

    attempts = Column(Integer, default=0)

    error_message = Column(Text)

    created_at = Column(
        DateTime(timezone=True),
        default=utc_now
    )

    completed_at = Column(
        DateTime(timezone=True)
    )


# TABLE 6: Audit Logs

class AuditLog(Base):

    __tablename__ = "audit_logs"

    id = Column(
        String(36),
        primary_key=True,
        default=generate_id
    )

    shipment_id = Column(
        String(36),
        ForeignKey("shipments.id"),
        nullable=False,
        index=True
    )

    event_type = Column(
        String(100), nullable=False
    )

    masked_details = Column(JSON, default=dict)

    created_at = Column(
        DateTime(timezone=True),
        default=utc_now
    )
