from datetime import datetime

from sqlalchemy import Column, DateTime, Float, ForeignKey, Index, Integer, JSON, String, Text, UniqueConstraint

from app.db.base import Base


class MandateInput(Base):
    __tablename__ = "mandate_inputs"

    id = Column(Integer, primary_key=True, index=True)
    partner_id = Column(String(64), ForeignKey("partner_tenants.partner_id"), nullable=False, index=True)
    decision_id = Column(String(128), nullable=False, index=True)
    payload = Column(JSON, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class Nudge(Base):
    __tablename__ = "nudges"

    id = Column(Integer, primary_key=True, index=True)
    partner_id = Column(String(64), ForeignKey("partner_tenants.partner_id"), nullable=False, index=True)
    nudge_id = Column(String(128), nullable=False, index=True)
    decision_id = Column(String(128), nullable=False, index=True)
    audience = Column(String(64), nullable=False)
    channel = Column(String(64), nullable=False)
    message = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        UniqueConstraint("partner_id", "nudge_id", name="uq_nudge_partner_nudge"),
        Index("ix_nudge_partner_decision", "partner_id", "decision_id"),
    )


class KnowledgeDocument(Base):
    __tablename__ = "knowledge_documents"

    id = Column(Integer, primary_key=True, index=True)
    partner_id = Column(String(64), nullable=False, index=True)
    document_id = Column(String(128), nullable=False, index=True)
    title = Column(String(256), nullable=False)
    source = Column(String(256), nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        UniqueConstraint("partner_id", "document_id", name="uq_knowledge_document_partner_document"),
    )


class KnowledgeChunk(Base):
    __tablename__ = "knowledge_chunks"

    id = Column(Integer, primary_key=True, index=True)
    partner_id = Column(String(64), nullable=False, index=True)
    document_id = Column(String(128), nullable=False, index=True)
    chunk_id = Column(String(128), nullable=False, index=True)
    text = Column(Text, nullable=False)
    embedding = Column(JSON, nullable=False)
    score_hint = Column(Float, nullable=False, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        UniqueConstraint("partner_id", "chunk_id", name="uq_knowledge_chunk_partner_chunk"),
        Index("ix_knowledge_chunk_partner_document", "partner_id", "document_id"),
    )


class CopilotConversation(Base):
    __tablename__ = "copilot_conversations"

    id = Column(Integer, primary_key=True, index=True)
    partner_id = Column(String(64), nullable=False, index=True)
    conversation_id = Column(String(128), nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        UniqueConstraint("partner_id", "conversation_id", name="uq_copilot_conversation_partner_conversation"),
    )


class CopilotMessage(Base):
    __tablename__ = "copilot_messages"

    id = Column(Integer, primary_key=True, index=True)
    partner_id = Column(String(64), nullable=False, index=True)
    conversation_id = Column(String(128), nullable=False, index=True)
    role = Column(String(32), nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
