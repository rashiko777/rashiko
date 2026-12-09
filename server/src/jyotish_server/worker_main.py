"""Worker process: ``python -m jyotish_server.worker_main`` (or ``make worker``)."""

import datetime as dt
import threading

import structlog
from sqlalchemy.orm import Session

from jyotish_engine.ephemeris.swiss import SwissEphemeris
from jyotish_server.admin_auth import AdminAuth
from jyotish_server.db import make_engine
from jyotish_server.erasure import Erasure
from jyotish_server.fulfilment import Fulfilment
from jyotish_server.jobs import Worker, install_signal_handlers
from jyotish_server.logging import configure_logging
from jyotish_server.orders import load_catalog
from jyotish_server.payments.reconcile import Reconciler
from jyotish_server.reports import WeasyPrintRenderer, kundli_config
from jyotish_server.settings import Settings, get_settings
from jyotish_server.studio.store import ActiveRuleSet


def build_worker(settings: Settings) -> Worker:
    def clock() -> dt.datetime:
        return dt.datetime.now(dt.UTC)

    engine = make_engine(settings.database_url.get_secret_value())
    blobs = settings.blob_store(engine)
    sender = settings.email_sender()
    catalog = load_catalog().free() if settings.free_orders else load_catalog()
    fulfilment = Fulfilment(
        envelope=settings.envelope(),
        blobs=blobs,
        ephemeris=SwissEphemeris(settings.jyotish_ephe_path),
        renderer=WeasyPrintRenderer(),
        kundli=kundli_config(),
        rule_sets=ActiveRuleSet(),
        catalog=catalog,
        sender=sender,
        mail=settings.mail(),
        clock=clock,
    )
    erasure = Erasure(
        envelope=settings.envelope(),
        indexer=settings.blind_indexer(),
        blobs=blobs,
        sender=sender,
        mail=settings.mail(),
        catalog=catalog,
        clock=clock,
    )
    admin_auth = AdminAuth(
        admins=frozenset(settings.admin_emails),
        envelope=settings.envelope(),
        indexer=settings.blind_indexer(),
        sender=sender,
        mail=settings.mail(),
        clock=clock,
    )
    reconciler = Reconciler(gateway=settings.payment_gateway_adapter(), clock=clock)
    with Session(engine) as session:
        erasure.ensure_maintenance_scheduled(session)
        reconciler.ensure_scheduled(session)
        session.commit()
    kinds = fulfilment.kinds() | erasure.kinds() | admin_auth.kinds() | reconciler.kinds()
    return Worker(engine, kinds, clock=clock)


def check_pdf_rendering() -> None:
    """Fail at startup, not on every job, if the PDF system libraries are missing."""
    try:
        WeasyPrintRenderer().render("<p>startup check</p>")
    except OSError as exc:
        raise SystemExit(
            "PDF rendering unavailable (WeasyPrint cannot load pango). Install pango and start the "
            "worker with `make worker` (sets DYLD_FALLBACK_LIBRARY_PATH on macOS)."
        ) from exc


def main() -> None:
    settings = get_settings()
    configure_logging(settings.log_level, settings.log_format)
    check_pdf_rendering()
    stop = threading.Event()
    install_signal_handlers(stop)
    structlog.get_logger().info("worker_started")
    build_worker(settings).run_forever(stop)
    structlog.get_logger().info("worker_stopped")


if __name__ == "__main__":
    main()
