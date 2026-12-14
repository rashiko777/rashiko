"""Server configuration from environment variables / ``.env`` (documented in ``.env.example``)."""

from functools import cache
from pathlib import Path
from typing import Literal

from pydantic import SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import Engine

from jyotish_server.delivery.email import (
    EmailSender,
    LogSender,
    MailpitSender,
    MailSettings,
    MemorySender,
    ProviderSender,
)
from jyotish_server.payments import FakeGateway, PaymentGateway, RazorpayGateway
from jyotish_server.privacy import BlindIndexer, Envelope, KeyConfigError, KeyRing, decode_key
from jyotish_server.storage import BlobStore, DbBlobStore, LocalBlobStore


class DatabaseSettings(BaseSettings):
    """Just the database: enough for migrations and test setup, which need no other secrets."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore", frozen=True)

    database_url: SecretStr
    """SQLAlchemy URL, e.g. postgresql+psycopg://user:pass@host:5432/db. Secret: never logged.
    A plain postgres:// or postgresql:// URL (as hosting platforms give it) is accepted too."""

    @field_validator("database_url", mode="before")
    @classmethod
    def _psycopg_driver(cls, value: object) -> object:
        raw = value.get_secret_value() if isinstance(value, SecretStr) else value
        if isinstance(raw, str):
            for prefix in ("postgres://", "postgresql://"):
                if raw.startswith(prefix):
                    return "postgresql+psycopg://" + raw[len(prefix) :]
        return value


class Settings(DatabaseSettings):
    """Everything the running server needs. Refuses to start with missing or malformed keys."""

    app_env: Literal["dev", "test", "prod"] = "dev"
    encryption_keys: SecretStr
    """Key encryption keys, "id:base64,id:base64" (32 bytes each). Generate with `make keys`."""
    encryption_active_key: str
    """Id of the key that encrypts new data."""
    blind_index_key: SecretStr
    """Separate 32-byte base64 key for searchable fingerprints (e.g. email -> orders)."""
    payment_gateway: Literal["fake", "razorpay"] = "fake"
    """"fake" for development and tests (refused in prod); "razorpay" needs the three keys below."""
    razorpay_key_id: str = ""
    """rzp_test_... outside production (live keys are refused there), rzp_live_... in production."""
    razorpay_key_secret: SecretStr = SecretStr("")
    razorpay_webhook_secret: SecretStr = SecretStr("")
    jyotish_ephe_path: Path = Path(".ephe")
    """Pinned Swiss Ephemeris files (`make ephe`). Never use SE_EPHE_PATH (see .env.example)."""
    blob_dir: Path = Path("var/blobs")
    geoip_path: Path | None = None
    """DB-IP's City Lite database (``scripts/fetch_geoip.py``), for the approximate city of each
    visit in the analytics; unset (development, tests): no cities."""
    """Where encrypted report files are stored (BLOB_BACKEND=files)."""
    blob_backend: Literal["files", "db"] = "files"
    """files (a disk that persists) or db (in Postgres: hosts whose disks are wiped on restart)."""
    free_orders: bool = False
    """The free site: orders cost nothing, need no payment and no email, and the report is
    downloaded from the order's page (no payment gateway or email provider needed)."""
    mail_backend: Literal["memory", "mailpit", "provider", "log"] = "mailpit"
    """memory (tests), mailpit (local catcher), provider (real email; see ADR-0012), log (no
    email service: admin sign-in links go to the server log; only with FREE_ORDERS)."""
    mail_from: str = "Rashiko <reports@rashiko.local>"
    mail_brand: str = "Rashiko"
    public_base_url: str = "http://localhost:3000"
    """The website's address, used in links inside emails."""
    smtp_host: str = "127.0.0.1"
    smtp_port: int = 1025
    smtp_username: str = ""
    smtp_password: SecretStr = SecretStr("")
    mail_allow_real_send: bool = False
    """Outside production: allow the provider backend for an explicitly requested test."""
    mail_test_recipients: list[str] = []
    """Outside production: the only addresses the provider backend may send to."""
    mail_daily_limit: int = 500
    """Production safety net: at most this many report emails per 24 hours."""
    admin_emails: list[str] = []
    """Addresses allowed to sign in to the Rule Studio (JSON list)."""
    rate_limits_enabled: bool = True
    """Abuse protection on public actions (see api/ratelimit.py). Browser tests turn it off."""
    unreleased_products_orderable: bool = False
    """Development only: allow ordering products that are built but not on sale yet (e.g. the
    Life Report before its review), to test them end to end. Refused in production."""
    orders_open: bool = True
    """False before launch: the site is live (e.g. for the payment provider's review) but every
    tier shows as coming and nothing can be ordered, so production may run without payment keys."""
    calculation_profile: str = "jh-default"
    """Engine calculation profile used for new orders (recorded on each order)."""
    cors_origins: list[str] = []
    """Browser origins allowed to call the API, e.g. ["http://localhost:3000"] (JSON list)."""
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    log_format: Literal["json", "console"] = "json"

    @model_validator(mode="after")
    def _keys_are_valid(self) -> "Settings":
        ring = self.key_ring()
        index_key = decode_key(self.blind_index_key.get_secret_value(), "BLIND_INDEX_KEY")
        if index_key in ring.keys.values():
            raise KeyConfigError("BLIND_INDEX_KEY must differ from every encryption key")
        self._check_payments()
        if self.app_env == "prod" and self.mail_backend not in ("provider", "log"):
            raise ValueError("production must use MAIL_BACKEND=provider (or log, when free)")
        if self.mail_backend == "log" and not self.free_orders:
            raise ValueError("MAIL_BACKEND=log needs FREE_ORDERS=true (paid reports are emailed)")
        if self.app_env == "prod" and self.unreleased_products_orderable:
            raise ValueError("UNRELEASED_PRODUCTS_ORDERABLE is not allowed in production")
        return self

    @property
    def secure_cookies(self) -> bool:
        """Mark cookies Secure (sent over https only) whenever the site is served over https:
        always in production, and when shared through ngrok. Plain http://localhost cannot use
        them: Safari drops Secure cookies there (Chrome makes an exception), so sign-in failed."""
        return self.app_env == "prod" or self.public_base_url.startswith("https://")

    def mail(self) -> MailSettings:
        return MailSettings(
            sender_address=self.mail_from,
            brand=self.mail_brand,
            public_base_url=self.public_base_url,
            daily_limit=self.mail_daily_limit if self.app_env == "prod" else None,
        )

    def email_sender(self) -> EmailSender:
        if self.mail_backend == "memory":
            return MemorySender()
        if self.mail_backend == "mailpit":
            return MailpitSender(self.smtp_host, self.smtp_port)
        if self.mail_backend == "log":
            return LogSender(frozenset(self.admin_emails))
        return ProviderSender(
            host=self.smtp_host,
            port=self.smtp_port,
            username=self.smtp_username,
            password=self.smtp_password.get_secret_value(),
            production=self.app_env == "prod",
            allow_real_send=self.mail_allow_real_send,
            test_recipients=frozenset(self.mail_test_recipients),
        )

    def _check_payments(self) -> None:
        if self.payment_gateway == "fake":
            if self.app_env == "prod" and self.orders_open and not self.free_orders:
                raise ValueError(
                    "PAYMENT_GATEWAY=fake is not allowed in production (unless ORDERS_OPEN=false)"
                )
            return
        missing = [
            name
            for name, value in (
                ("RAZORPAY_KEY_ID", self.razorpay_key_id),
                ("RAZORPAY_KEY_SECRET", self.razorpay_key_secret.get_secret_value()),
                ("RAZORPAY_WEBHOOK_SECRET", self.razorpay_webhook_secret.get_secret_value()),
            )
            if not value
        ]
        if missing:
            raise ValueError(f"PAYMENT_GATEWAY=razorpay needs {', '.join(missing)}")
        live = self.razorpay_key_id.startswith("rzp_live_")
        if live and self.app_env != "prod":
            raise ValueError("live Razorpay keys are only allowed in production (APP_ENV=prod)")
        if not live and self.app_env == "prod":
            raise ValueError("production needs live Razorpay keys (rzp_live_...)")

    def payment_gateway_adapter(self) -> PaymentGateway:
        if self.payment_gateway == "fake":
            return FakeGateway()
        return RazorpayGateway(
            self.razorpay_key_id,
            self.razorpay_key_secret.get_secret_value(),
            self.razorpay_webhook_secret.get_secret_value(),
        )

    def blob_store(self, engine: Engine) -> BlobStore:
        if self.blob_backend == "db":
            return DbBlobStore(engine)
        return LocalBlobStore(self.blob_dir)

    def key_ring(self) -> KeyRing:
        return KeyRing.parse(self.encryption_keys.get_secret_value(), self.encryption_active_key)

    def envelope(self) -> Envelope:
        return Envelope(self.key_ring())

    def blind_indexer(self) -> BlindIndexer:
        return BlindIndexer(decode_key(self.blind_index_key.get_secret_value(), "BLIND_INDEX_KEY"))


@cache
def get_settings() -> Settings:
    """Settings for the running process (read once). Tests construct :class:`Settings` directly."""
    return Settings()
