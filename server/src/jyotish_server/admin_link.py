"""Print a single-use Rule Studio sign-in link, for when there is no email service.

Run on the server (scripts/admin-login.sh does it over SSH from your computer)::

    python -m jyotish_server.admin_link [address]

The address defaults to the first of ADMIN_EMAILS. Only someone who can log in to the server can
run this, which is what keeps it safe; the link itself works exactly like an emailed one (single
use, valid 15 minutes, allow-listed address only).
"""

import datetime as dt
import sys

from sqlalchemy.orm import Session

from jyotish_server.admin_auth import AdminAuth
from jyotish_server.db import make_engine
from jyotish_server.delivery import MemorySender
from jyotish_server.settings import Settings


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    settings = Settings()
    if not settings.admin_emails:
        print(
            "ADMIN_EMAILS is empty: add the admin addresses to the settings first.", file=sys.stderr
        )
        return 1
    email = args[0] if args else settings.admin_emails[0]
    auth = AdminAuth(
        admins=frozenset(settings.admin_emails),
        envelope=settings.envelope(),
        indexer=settings.blind_indexer(),
        sender=MemorySender(),  # nothing is sent
        mail=settings.mail(),
        clock=lambda: dt.datetime.now(dt.UTC),
    )
    with Session(make_engine(settings.database_url.get_secret_value())) as session:
        url = auth.issue_link(session, email)
        if url is None:
            print("That address is not in ADMIN_EMAILS.", file=sys.stderr)
            return 1
        session.commit()
    print(url)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
