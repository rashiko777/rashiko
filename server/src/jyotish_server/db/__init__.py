"""Database access: SQLAlchemy 2.0 (sync) on PostgreSQL via psycopg 3. Schema via Alembic."""

from sqlalchemy import Engine, create_engine

from jyotish_server.db.models import (
    AdminLoginLink,
    AdminMember,
    AdminSession,
    AnalyticsEvent,
    AuditLog,
    Base,
    ChartSnapshot,
    DeletionRequest,
    DeliveryAttempt,
    Job,
    Order,
    OrderContact,
    OrderSubject,
    Payment,
    Place,
    PlaceName,
    RateLimitWindow,
    ReportFile,
    RuleSetRelease,
    RuleVersion,
    WebhookEvent,
)

__all__ = [
    "AdminLoginLink",
    "AdminMember",
    "AdminSession",
    "AnalyticsEvent",
    "AuditLog",
    "Base",
    "ChartSnapshot",
    "DeletionRequest",
    "DeliveryAttempt",
    "Job",
    "Order",
    "OrderContact",
    "OrderSubject",
    "Payment",
    "Place",
    "PlaceName",
    "RateLimitWindow",
    "ReportFile",
    "RuleSetRelease",
    "RuleVersion",
    "WebhookEvent",
    "make_engine",
]


def make_engine(database_url: str) -> Engine:
    """Engine with connection health checks. Never echoes SQL: statements can hold personal data."""
    return create_engine(database_url, pool_pre_ping=True, echo=False)
