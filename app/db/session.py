from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import OperationalError
from app.config import settings

engine = create_engine(
    settings.database_url,
    future=True,
    echo=False,
    pool_pre_ping=True,
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


def get_db():
    with SessionLocal() as session:
        yield session


def init_db():
    from app.db.base import Base
    from app.models.partner_tenant import PartnerTenant
    from app.models.api_credential import ApiCredential
    from app.models.consent_context import ConsentContext
    from app.models.risk_decision import RiskDecision
    from app.models.audit_event import AuditEvent
    from app.models.partner_handoff import PartnerHandoff
    from app.models.idempotency_record import IdempotencyRecord
    from app.models.balance_snapshot import BalanceSnapshot
    from app.models.obligation import PaymentObligation, PaymentAttempt, NudgeEvent
    from app.models.policy import PartnerPolicy, PartnerBranding
    from app.models.intelligence import (
        MandateInput,
        Nudge,
        KnowledgeDocument,
        KnowledgeChunk,
        CopilotConversation,
        CopilotMessage,
    )

    if settings.allow_metadata_create_all:
        try:
            Base.metadata.create_all(bind=engine)
            return
        except OperationalError as exc:
            raise RuntimeError("Database initialization failed") from exc
    assert_alembic_current()


def assert_alembic_current() -> None:
    try:
        from alembic.config import Config
        from alembic.script import ScriptDirectory

        config = Config("alembic.ini")
        script = ScriptDirectory.from_config(config)
        expected_head = script.get_current_head()
        with engine.connect() as connection:
            actual = connection.execute(text("select version_num from alembic_version")).scalar_one_or_none()
    except Exception as exc:
        raise RuntimeError("Alembic migration state could not be verified") from exc
    if actual != expected_head:
        raise RuntimeError(f"Database migration mismatch: expected {expected_head}, found {actual}")
