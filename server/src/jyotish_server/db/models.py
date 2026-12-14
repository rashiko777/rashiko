"""Table definitions. Personal data never appears in clear in any table (architecture §7)."""

import datetime as dt
import uuid

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    String,
    Table,
    Text,
    UniqueConstraint,
    false,
    func,
    text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class AuditLog(Base):
    """Who did what to which order. Holds ids only, never personal data."""

    __tablename__ = "audit_log"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    actor: Mapped[str] = mapped_column(String(64), nullable=False)
    """"system", "worker", "admin:<id>", "customer" — never a name or email."""
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    order_id: Mapped[uuid.UUID | None] = mapped_column(nullable=True, index=True)


class Place(Base):
    """A city or town from GeoNames (public reference data, not personal data)."""

    __tablename__ = "places"
    __table_args__ = (Index("ix_places_position", "latitude", "longitude"),)

    geonames_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    label: Mapped[str] = mapped_column(Text, nullable=False)
    """Display form, e.g. "Pune, Maharashtra, India"."""
    country_code: Mapped[str] = mapped_column(String(2), nullable=False, index=True)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    timezone: Mapped[str] = mapped_column(Text, nullable=False)
    population: Mapped[int] = mapped_column(BigInteger, nullable=False)


class PlaceName(Base):
    """A normalised searchable name of a place (official name or a known alternate)."""

    __tablename__ = "place_names"
    __table_args__ = (
        Index(
            "ix_place_names_prefix", "name_norm", postgresql_ops={"name_norm": "text_pattern_ops"}
        ),
    )

    place_id: Mapped[int] = mapped_column(
        ForeignKey("places.geonames_id", ondelete="CASCADE"), primary_key=True
    )
    name_norm: Mapped[str] = mapped_column(Text, primary_key=True)
    is_primary: Mapped[bool] = mapped_column(Boolean, nullable=False)


class Order(Base):
    """One purchase. The unit of identity: two people with identical birth details are two orders.

    No personal data here; it lives encrypted in :class:`OrderSubject` and :class:`OrderContact`.
    """

    __tablename__ = "orders"
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending_payment', 'paid', 'generating', 'delivered', 'failed', "
            "'cancelled', 'expired', 'refunded')",
            name="ck_orders_status",
        ),
        CheckConstraint("chart_style IN ('north', 'south', 'both')", name="ck_orders_chart_style"),
        CheckConstraint("amount >= 0", name="ck_orders_amount"),  # 0: the free site
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    product_id: Mapped[str] = mapped_column(String(64), nullable=False)
    amount: Mapped[int] = mapped_column(Integer, nullable=False)
    """Minor currency unit (paise for INR)."""
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    chart_style: Mapped[str] = mapped_column(String(8), nullable=False)
    profile_id: Mapped[str] = mapped_column(String(64), nullable=False)
    status_token_hash: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    """SHA-256 of the secret in the customer's status link (the link itself is never stored)."""
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    purge_after: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )


class OrderSubject(Base):
    """The person the report is about: name, gender, birth details, place — one encrypted blob.
    For a matching (Kundali Milan) the second person is a second blob with its own context."""

    __tablename__ = "order_subject"

    order_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("orders.id", ondelete="CASCADE"), primary_key=True
    )
    ciphertext: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    partner_ciphertext: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)


class OrderContact(Base):
    """Where to deliver: encrypted email (and phone later) plus blind indexes for lookups."""

    __tablename__ = "order_contact"

    order_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("orders.id", ondelete="CASCADE"), primary_key=True
    )
    email_ct: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    email_index: Mapped[bytes] = mapped_column(LargeBinary, nullable=False, index=True)
    phone_ct: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    phone_index: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True, index=True)


class Payment(Base):
    """A payment attempt at a gateway. No personal data, so it can be kept for accounting after
    the order's personal data is deleted (the order link then becomes NULL)."""

    __tablename__ = "payments"
    __table_args__ = (
        CheckConstraint(
            "status IN ('created', 'paid', 'failed', 'refunded')", name="ck_payments_status"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    order_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("orders.id", ondelete="SET NULL"), nullable=True, index=True
    )
    gateway: Mapped[str] = mapped_column(String(32), nullable=False)
    gateway_order_id: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    gateway_payment_id: Mapped[str | None] = mapped_column(String(64), nullable=True, unique=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    amount: Mapped[int] = mapped_column(Integer, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class WebhookEvent(Base):
    """Gateway event ids already processed (webhooks can arrive more than once). Body not stored:
    gateway payloads include the payer's email and phone."""

    __tablename__ = "webhook_events"

    gateway: Mapped[str] = mapped_column(String(32), primary_key=True)
    event_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    received_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class Job(Base):
    """Background work, queued in the same transaction as the change that needs it (ADR-0007)."""

    __tablename__ = "jobs"
    __table_args__ = (
        CheckConstraint("status IN ('queued', 'running', 'done', 'failed')", name="ck_jobs_status"),
        Index("ix_jobs_ready", "status", "run_after"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    kind: Mapped[str] = mapped_column(String(64), nullable=False)
    order_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("orders.id", ondelete="CASCADE"), nullable=True, index=True
    )
    ref_id: Mapped[uuid.UUID | None] = mapped_column(nullable=True)
    """Another record the job is about (e.g. a deletion request), when it is not an order."""
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    max_attempts: Mapped[int] = mapped_column(Integer, nullable=False)
    run_after: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    locked_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    """Exception type and message only — must never contain personal data."""
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    finished_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ChartSnapshot(Base):
    """The exact ChartFacts a report was made from (encrypted), for audit and re-sending."""

    __tablename__ = "chart_snapshots"

    order_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("orders.id", ondelete="CASCADE"), primary_key=True
    )
    schema_version: Mapped[int] = mapped_column(Integer, nullable=False)
    engine_version: Mapped[str] = mapped_column(String(32), nullable=False)
    ciphertext: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class Blob(Base):
    """An encrypted file kept in the database (BLOB_BACKEND=db): for hosts whose disks are
    wiped on every restart. Already encrypted by the caller, like the files on disk."""

    __tablename__ = "blobs"

    key: Mapped[str] = mapped_column(String(128), primary_key=True)
    data: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class ReportFile(Base):
    """A generated PDF, stored encrypted in the blob store under ``blob_key``."""

    __tablename__ = "report_files"

    order_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("orders.id", ondelete="CASCADE"), primary_key=True
    )
    blob_key: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    """Of the PDF before encryption (integrity check when it is read back)."""
    rule_set_version: Mapped[str | None] = mapped_column(String(32), nullable=True)
    """Interpretation rules used (None for purely factual reports such as the Kundali)."""
    size: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class DeliveryAttempt(Base):
    """One attempt to deliver a report. Ids and outcome only — never the address."""

    __tablename__ = "delivery_attempts"
    __table_args__ = (
        CheckConstraint("status IN ('sent', 'failed')", name="ck_delivery_attempts_status"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    order_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("orders.id", ondelete="SET NULL"), nullable=True, index=True
    )
    channel: Mapped[str] = mapped_column(String(16), nullable=False)
    backend: Mapped[str] = mapped_column(String(16), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    message_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    error: Mapped[str | None] = mapped_column(String(255), nullable=True)
    at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)


class DeletionRequest(Base):
    """A customer asked to delete their data; confirmed by a single-use emailed link."""

    __tablename__ = "deletion_requests"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    email_index: Mapped[bytes] = mapped_column(LargeBinary, nullable=False, index=True)
    link_ct: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    """Encrypted address and link secret, kept only until the link is emailed; then cleared."""
    token_hash: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    completed_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    deleted_orders: Mapped[int | None] = mapped_column(Integer, nullable=True)


class AdminLoginLink(Base):
    """A single-use sign-in link for an allow-listed admin address."""

    __tablename__ = "admin_login_links"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    email_index: Mapped[bytes] = mapped_column(LargeBinary, nullable=False, index=True)
    link_ct: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    """Encrypted address and secret, kept only until the link is emailed."""
    token_hash: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class AdminSession(Base):
    """A signed-in admin. The cookie holds a random token; only its hash is stored."""

    __tablename__ = "admin_sessions"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    email_index: Mapped[bytes] = mapped_column(LargeBinary, nullable=False, index=True)
    email_ct: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    token_hash: Mapped[bytes] = mapped_column(LargeBinary, nullable=False, unique=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    trusted: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=false())
    """Signed in as a trusted device (90 days instead of 12 hours)."""
    device: Mapped[str | None] = mapped_column(String(60), nullable=True)
    """Browser and system, e.g. "Chrome on macOS", to tell devices apart (no IP is kept)."""
    last_seen_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class AdminMember(Base):
    """Someone given admin access from the dashboard (the owners are ADMIN_EMAILS, in the
    server's settings). The address is encrypted; the blind index finds it."""

    __tablename__ = "admin_members"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    email_index: Mapped[bytes] = mapped_column(LargeBinary, nullable=False, unique=True)
    email_ct: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    added_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    removed_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class RuleVersion(Base):
    """One version of one rule, in the ADR-0013 YAML format, with its texts (ADR-0014)."""

    __tablename__ = "rule_versions"
    __table_args__ = (
        UniqueConstraint("rule_id", "version", name="uq_rule_versions_rule_version"),
        CheckConstraint(
            "status IN ('draft', 'in_review', 'published', 'archived')",
            name="ck_rule_versions_status",
        ),
        Index(
            "uq_rule_versions_open",
            "rule_id",
            unique=True,
            postgresql_where=text("status IN ('draft', 'in_review')"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    rule_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    """The rule's YAML, exactly as a rule file would contain it."""
    text_key: Mapped[str] = mapped_column(String(64), nullable=False)
    texts: Mapped[dict[str, str]] = mapped_column(JSON, nullable=False)
    """Language code -> narrative text (Markdown file content)."""
    author: Mapped[str] = mapped_column(String(64), nullable=False)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    based_on: Mapped[int | None] = mapped_column(Integer, nullable=True)
    """For a change: the published version it was started from (stale changes cannot publish)."""
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), nullable=False)


release_rules = Table(
    "release_rules",
    Base.metadata,
    Column("release_id", ForeignKey("rule_set_releases.id", ondelete="CASCADE"), primary_key=True),
    Column("rule_version_id", ForeignKey("rule_versions.id"), primary_key=True),
)


class RuleSetRelease(Base):
    """An immutable set of rule versions. Exactly one is active; reports record its version."""

    __tablename__ = "rule_set_releases"
    __table_args__ = (
        Index(
            "uq_rule_set_releases_active",
            "is_active",
            unique=True,
            postgresql_where=text("is_active"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    version: Mapped[str] = mapped_column(String(32), nullable=False, unique=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_by: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    activated_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    rules: Mapped[list[RuleVersion]] = relationship(secondary=release_rules)


class RateLimitWindow(Base):
    """How many requests one client made to one action in one time window (fixed windows).
    The key is a keyed hash of the action, the client's address and the window length: no
    address is stored."""

    __tablename__ = "rate_limit_windows"
    __table_args__ = (Index("ix_rate_limit_windows_start", "window_start"),)

    key: Mapped[bytes] = mapped_column(LargeBinary, primary_key=True)
    window_start: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), primary_key=True)
    hits: Mapped[int] = mapped_column(Integer, nullable=False)


class AnalyticsEvent(Base):
    """One page view or action, for the admin dashboard (first-party analytics, ADR-0016). No IP
    address, name, birth detail, order or cookie: a random browser ID and coarse device facts."""

    __tablename__ = "analytics_events"
    __table_args__ = (Index("ix_analytics_events_occurred_at", "occurred_at"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    occurred_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    name: Mapped[str] = mapped_column(String(40), nullable=False)
    visitor_id: Mapped[uuid.UUID] = mapped_column(nullable=False)
    session_id: Mapped[uuid.UUID | None]
    path: Mapped[str | None] = mapped_column(String(200))
    referrer: Mapped[str | None] = mapped_column(String(100))
    device: Mapped[str | None] = mapped_column(String(10))
    browser: Mapped[str | None] = mapped_column(String(20))
    os: Mapped[str | None] = mapped_column(String(20))
    region: Mapped[str | None] = mapped_column(String(40))
    language: Mapped[str | None] = mapped_column(String(10))
    detail: Mapped[str | None] = mapped_column(String(60))
    city: Mapped[str | None] = mapped_column(String(80))
    """Approximate, from the IP address (which is not kept); see ``geoip``."""
    country_code: Mapped[str | None] = mapped_column(String(2))
    latitude: Mapped[float | None]
    """Of the city, to a tenth of a degree."""
    longitude: Mapped[float | None]
