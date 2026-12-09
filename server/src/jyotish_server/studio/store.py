"""Rule versions and releases in the database (ADR-0014).

Every release goes through :func:`jyotish_interpret.rules.build_rule_set`, exactly like the rule
files, so a release that loads is a release that passed every check (blocks, texts, examples).
"""

import datetime as dt
import threading
import uuid
from collections.abc import Iterable
from pathlib import Path

import structlog
import yaml
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from jyotish_interpret.rules import (
    EXAMPLES_DIR,
    LANGUAGE,
    RULES_DIR,
    TEXTS_DIR,
    RuleError,
    RuleSet,
    build_rule_set,
    default_rule_set,
    read_sources,
)
from jyotish_server.db import AuditLog, RuleSetRelease, RuleVersion

log = structlog.get_logger()


def _examples() -> dict[str, str]:
    """Example charts stay in code (ADR-0014)."""
    return read_sources(EXAMPLES_DIR, "*.yaml")


def _rule_set(versions: Iterable[RuleVersion]) -> RuleSet:
    rows = list(versions)
    return build_rule_set(
        {f"{v.rule_id}.yaml": v.content for v in rows},
        {f"{v.text_key}.md": v.texts[LANGUAGE] for v in rows},
        _examples(),
    )


def latest_versions(session: Session, *, status: str | None = None) -> list[RuleVersion]:
    """The newest version of every rule (optionally only among those with ``status``)."""
    query = select(RuleVersion)
    if status is not None:
        query = query.where(RuleVersion.status == status)
    newest: dict[str, RuleVersion] = {}
    for row in session.scalars(query.order_by(RuleVersion.rule_id, RuleVersion.version)):
        newest[row.rule_id] = row
    return list(newest.values())


def next_version(session: Session, rule_id: str) -> int:
    newest = session.scalar(
        select(func.max(RuleVersion.version)).where(RuleVersion.rule_id == rule_id)
    )
    return (newest or 0) + 1


def archive_older(session: Session, published: RuleVersion) -> None:
    """``published`` replaces the rule's earlier published versions (releases keep them)."""
    session.execute(
        update(RuleVersion)
        .where(
            RuleVersion.rule_id == published.rule_id,
            RuleVersion.status == "published",
            RuleVersion.id != published.id,
        )
        .values(status="archived")
    )


def build_release(
    session: Session, versions: list[RuleVersion], *, actor: str, now: dt.datetime
) -> RuleSetRelease:
    """Validate a set of rule versions and store it as a release (reused if identical)."""
    rule_set = _rule_set(versions)  # raises RuleError if anything is wrong
    existing = session.scalars(
        select(RuleSetRelease).where(RuleSetRelease.version == rule_set.version)
    ).one_or_none()
    if existing is not None:
        return existing
    release = RuleSetRelease(
        id=uuid.uuid4(), version=rule_set.version, is_active=False, created_by=actor, created_at=now
    )
    release.rules = list(versions)
    session.add(release)
    session.flush()
    return release


def activate(session: Session, release: RuleSetRelease, *, actor: str, now: dt.datetime) -> None:
    """Make ``release`` the one reports use (one transaction; the previous one is kept).

    Its rule versions become the published ones and every other published version is archived,
    so the next change builds on exactly what is live, also after rolling back.
    """
    session.execute(update(RuleSetRelease).where(RuleSetRelease.is_active).values(is_active=False))
    ids = [v.id for v in release.rules]
    session.execute(
        update(RuleVersion)
        .where(RuleVersion.status == "published", RuleVersion.id.not_in(ids))
        .values(status="archived")
    )
    session.execute(update(RuleVersion).where(RuleVersion.id.in_(ids)).values(status="published"))
    session.flush()
    for version in release.rules:
        session.refresh(version)
    release.is_active, release.activated_at = True, now
    session.add(AuditLog(actor=actor, action=f"rules_activated:{release.version}"))
    log.info("rule_release_activated", version=release.version)


IMPORT_NOTE = "imported from the repository"


class ImportConflictError(RuntimeError):
    """The database has published Rule Studio work that is not in the files."""

    def __init__(self, rule_ids: list[str]) -> None:
        shown = ", ".join(rule_ids[:10]) + (
            f" and {len(rule_ids) - 10} more" if len(rule_ids) > 10 else ""
        )
        super().__init__(
            f"Published Rule Studio changes are not in the files ({shown}). Importing would undo "
            "them. Run `make rules-export` first (then review and commit), or import with --force "
            "to discard them."
        )
        self.rule_ids = rule_ids


def studio_changes_not_in_files(
    session: Session, rules: dict[str, str], texts: dict[str, str]
) -> list[str]:
    """Rules whose published version came from the Studio and differs from (or is missing in)
    the repository files."""
    pending = []
    for version in latest_versions(session, status="published"):
        if version.note == IMPORT_NOTE:
            continue  # came from the files
        content = rules.get(f"{version.rule_id}.yaml")
        text = texts.get(f"{version.text_key}.md")
        if content != version.content or text != version.texts.get(LANGUAGE):
            pending.append(version.rule_id)
    return sorted(pending)


def import_seed(
    session: Session,
    *,
    now: dt.datetime,
    actor: str = "seed",
    activate_release: bool = True,
    force: bool = False,
) -> RuleSetRelease:
    """Store the repository's rule files as published versions and release them.

    Running it again only adds versions for rules whose file or text changed. It refuses
    (:class:`ImportConflictError`) when published Studio work is not in the files, unless
    ``force`` discards it.
    """
    rules = read_sources(RULES_DIR, "*.yaml")
    texts = read_sources(TEXTS_DIR / LANGUAGE, "*.md")
    build_rule_set(rules, texts, _examples())  # validate the files before touching the database
    if not force and (pending := studio_changes_not_in_files(session, rules, texts)):
        raise ImportConflictError(pending)
    current = {v.rule_id: v for v in latest_versions(session, status="published")}
    versions: list[RuleVersion] = []
    for name, content in rules.items():
        rule_id = name.removesuffix(".yaml")
        text_key = str(yaml.safe_load(content)["text"])
        text = texts[f"{text_key}.md"]
        row = current.get(rule_id)
        if row is None or row.content != content or row.texts.get(LANGUAGE) != text:
            row = RuleVersion(
                id=uuid.uuid4(),
                rule_id=rule_id,
                version=next_version(session, rule_id),
                status="published",
                content=content,
                text_key=text_key,
                texts={LANGUAGE: text},
                author=actor,
                note=IMPORT_NOTE,
                created_at=now,
                updated_at=now,
            )
            session.add(row)
            session.flush()
            archive_older(session, row)
        versions.append(row)
    session.flush()
    release = build_release(session, versions, actor=actor, now=now)
    if activate_release and not release.is_active:
        activate(session, release, actor=actor, now=now)
    return release


class ActiveRuleSet:
    """The rule set reports use: the active release, cached by version.

    Without any release (a fresh development database) the repository's rules are used.
    """

    def __init__(self) -> None:
        self._cache: dict[str, RuleSet] = {}
        self._lock = threading.Lock()

    def __call__(self, session: Session) -> RuleSet:
        release = session.scalars(
            select(RuleSetRelease).where(RuleSetRelease.is_active)
        ).one_or_none()
        if release is None:
            log.warning("no_active_rule_release_using_repository_rules")
            return default_rule_set()
        with self._lock:
            cached = self._cache.get(release.version)
        if cached is not None:
            return cached
        rule_set = _rule_set(release.rules)
        if rule_set.version != release.version:
            raise RuleError(
                f"release {release.version} rebuilt as {rule_set.version}: stored data changed"
            )
        with self._lock:
            self._cache[release.version] = rule_set
        return rule_set


def validate_release(release: RuleSetRelease) -> RuleSet:
    """Rebuild a stored release with today's blocks and examples; it must still pass and hash
    to the same version (otherwise it cannot be activated again)."""
    rule_set = _rule_set(release.rules)
    if rule_set.version != release.version:
        raise RuleError(
            f"release {release.version} rebuilt as {rule_set.version}: stored data changed"
        )
    return rule_set


def release_sources(release: RuleSetRelease) -> tuple[dict[str, str], dict[str, str]]:
    """A release as rule files and text files (name -> content), as in the repository."""
    rules = {f"{v.rule_id}.yaml": v.content for v in release.rules}
    texts = {f"{v.text_key}.md": v.texts[LANGUAGE] for v in release.rules}
    return rules, texts


def export_release(
    release: RuleSetRelease, rules_dir: Path = RULES_DIR, texts_dir: Path = TEXTS_DIR / LANGUAGE
) -> tuple[int, int]:
    """Write a release as the repository's rule and text files (ADR-0014): the files then load
    as the same version. Files of rules that are not in the release are removed.
    Returns (files written, files removed)."""
    rules, texts = release_sources(release)
    removed = 0
    for directory, wanted, pattern in ((rules_dir, rules, "*.yaml"), (texts_dir, texts, "*.md")):
        directory.mkdir(parents=True, exist_ok=True)
        for stale in directory.glob(pattern):
            if stale.name not in wanted:
                stale.unlink()
                removed += 1
        for name, content in wanted.items():
            (directory / name).write_text(content, encoding="utf-8")
    return len(rules) + len(texts), removed


def active_release(session: Session) -> RuleSetRelease | None:
    return session.scalars(select(RuleSetRelease).where(RuleSetRelease.is_active)).one_or_none()


def release_count(session: Session) -> int:
    return session.scalar(select(func.count()).select_from(RuleSetRelease)) or 0
