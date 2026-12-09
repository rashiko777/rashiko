"""Changing a rule or its text in the Rule Studio (ADR-0014, Phases 4b.4 and 4b.5).

A change moves ``draft`` -> ``in_review`` -> ``published``. A second admin approves: whoever last
edited a change cannot publish it. Publishing builds and activates a new release in the same
transaction, so it is validated exactly like the rule files and takes effect for the next report.
"""

import datetime as dt
import uuid
from collections.abc import Mapping
from typing import Any

import structlog
import yaml
from sqlalchemy import select
from sqlalchemy.orm import Session

from jyotish_interpret.forms import rule_to_data
from jyotish_interpret.rules import (
    LANGUAGE,
    ExampleChart,
    Rule,
    RuleError,
    example_problems,
    parse_rule,
)
from jyotish_server.admin_auth import Admin
from jyotish_server.db import AuditLog, RuleSetRelease, RuleVersion
from jyotish_server.studio.store import (
    activate,
    archive_older,
    build_release,
    latest_versions,
    next_version,
)

log = structlog.get_logger()

MAX_TEXT = 4000
OPEN = ("draft", "in_review")


class StudioError(Exception):
    def __init__(self, code: str, message: str, http_status: int = 409) -> None:
        super().__init__(message)
        self.code, self.http_status = code, http_status


def open_change(session: Session, rule_id: str) -> RuleVersion | None:
    return session.scalars(
        select(RuleVersion).where(RuleVersion.rule_id == rule_id, RuleVersion.status.in_(OPEN))
    ).one_or_none()


def published(session: Session, rule_id: str) -> RuleVersion | None:
    return session.scalars(
        select(RuleVersion)
        .where(RuleVersion.rule_id == rule_id, RuleVersion.status == "published")
        .order_by(RuleVersion.version.desc())
        .limit(1)
    ).one_or_none()


def _words(text: str) -> list[str]:
    """Line wrapping and spacing are not a change of text."""
    return text.split()


def actor_of(admin: Admin) -> str:
    return f"admin:{str(admin.session_id)[:8]}"


def _audit(session: Session, admin: Admin, action: str, rule_id: str) -> None:
    session.add(AuditLog(actor=actor_of(admin), action=f"{action}:{rule_id}"[:64]))


def _require(change: RuleVersion | None, status: str, rule_id: str) -> RuleVersion:
    if change is None or change.status != status:
        state = (
            "no change" if change is None else f"its change is {change.status.replace('_', ' ')}"
        )
        raise StudioError("wrong_state", f"{rule_id} cannot do this now: {state}.")
    return change


def stored_rule(content: str) -> Rule:
    """A stored version's YAML as a rule (stored versions were validated when saved)."""
    return parse_rule(yaml.safe_load(content))


def comparable(rule: Rule) -> dict[str, Any]:
    """Rule data without the version number, to tell whether anything really changed."""
    data = rule_to_data(rule)
    data.pop("version")
    return data


def _start(session: Session, rule_id: str, *, admin: Admin, now: dt.datetime) -> RuleVersion:
    """The open draft, or a new one copied from the published version."""
    change = open_change(session, rule_id)
    if change is not None and change.status == "in_review":
        raise StudioError("in_review", "This change is waiting for review; send it back first.")
    if change is not None:
        change.author, change.updated_at = admin.email[:64], now
        return change
    base = published(session, rule_id)
    if base is None:
        raise StudioError(
            "not_stored", "Rules are not in the database yet: run make rules-import.", 409
        )
    change = RuleVersion(
        id=uuid.uuid4(),
        rule_id=rule_id,
        version=next_version(session, rule_id),
        status="draft",
        content=base.content,
        text_key=base.text_key,
        texts=dict(base.texts),
        author=admin.email[:64],
        based_on=base.version,
        created_at=now,
        updated_at=now,
    )
    session.add(change)
    return change


def _unchanged(session: Session, change: RuleVersion) -> bool:
    base = published(session, change.rule_id)
    return (
        base is not None
        and _words(base.texts.get(LANGUAGE, "")) == _words(change.texts.get(LANGUAGE, ""))
        and comparable(stored_rule(base.content)) == comparable(stored_rule(change.content))
    )


def _keep_if_changed(session: Session, change: RuleVersion, what: str) -> RuleVersion:
    """A new draft identical to the published version is not kept (an open one may be)."""
    with session.no_autoflush:
        if change in session.new and _unchanged(session, change):
            session.expunge(change)
            raise StudioError("unchanged", f"The {what} is the same as the published one.", 422)
    session.flush()
    return change


def save_text(
    session: Session, rule_id: str, text: str, *, admin: Admin, now: dt.datetime
) -> RuleVersion:
    """Change the text in the rule's open draft (starting one if needed)."""
    text = text.strip()
    if not text:
        raise StudioError("invalid_text", "The text cannot be empty.", 422)
    if len(text) > MAX_TEXT:
        raise StudioError("invalid_text", f"The text is longer than {MAX_TEXT} characters.", 422)
    change = _start(session, rule_id, admin=admin, now=now)
    change.texts = {**change.texts, LANGUAGE: text + "\n"}  # stored like a text file
    _keep_if_changed(session, change, "text")
    _audit(session, admin, "text_draft_saved", rule_id)
    return change


def new_rule_draft(session: Session, rule_id: str) -> RuleVersion | None:
    """The open change of a rule that has never been published, if any."""
    change = open_change(session, rule_id)
    return change if change is not None and change.based_on is None else None


def rule_id_taken(session: Session, rule_id: str, known: set[str]) -> bool:
    exists = session.scalar(select(RuleVersion.id).where(RuleVersion.rule_id == rule_id).limit(1))
    return rule_id in known or exists is not None


def check_new_rule(
    session: Session,
    data: Mapping[str, Any],
    examples: Mapping[str, ExampleChart],
    known: set[str],
) -> tuple[Rule | None, list[str]]:
    """Validate a new rule: its id must be unused and its text key equal to its id."""
    try:
        rule = parse_rule(data)
    except RuleError as exc:
        return None, [p.strip() for p in str(exc).removeprefix("rule: ").split("; ")]
    problems = []
    if rule_id_taken(session, rule.id, known):
        problems.append(f"the id {rule.id!r} is already used by another rule")
    if rule.text != rule.id:
        problems.append("the text key must be the rule's id")
    return rule, problems + example_problems(rule, examples)


def create_rule(
    session: Session,
    data: Mapping[str, Any],
    text: str,
    examples: Mapping[str, ExampleChart],
    known: set[str],
    *,
    admin: Admin,
    now: dt.datetime,
) -> RuleVersion:
    """Start a new rule as a draft (version 1). It goes through review like any change."""
    text = text.strip()
    if not text:
        raise StudioError("invalid_text", "A new rule needs the text shown in reports.", 422)
    if len(text) > MAX_TEXT:
        raise StudioError("invalid_text", f"The text is longer than {MAX_TEXT} characters.", 422)
    rule, problems = check_new_rule(session, data, examples, known)
    if rule is None or problems:
        raise StudioError("invalid_rule", "; ".join(problems), 422)
    stored = rule_to_data(rule) | {"version": 1}
    change = RuleVersion(
        id=uuid.uuid4(),
        rule_id=rule.id,
        version=1,
        status="draft",
        content=yaml.safe_dump(stored, sort_keys=False, allow_unicode=True, width=100),
        text_key=rule.text,
        texts={LANGUAGE: text + "\n"},
        author=admin.email[:64],
        based_on=None,
        created_at=now,
        updated_at=now,
    )
    session.add(change)
    session.flush()
    _audit(session, admin, "rule_created", rule.id)
    return change


def check_rule(
    rule_id: str, data: Mapping[str, Any], examples: Mapping[str, ExampleChart], *, base: Rule
) -> tuple[Rule | None, list[str]]:
    """Validate Studio form data for an existing rule: the rule, or the problems to show."""
    try:
        rule = parse_rule(data)
    except RuleError as exc:
        return None, [p.strip() for p in str(exc).removeprefix("rule: ").split("; ")]
    problems = []
    if rule.id != rule_id:
        problems.append("the rule's id cannot be changed")
    if rule.kind != base.kind:
        problems.append("the kind of rule cannot be changed")
    if rule.text != base.text:
        problems.append("the text key cannot be changed (edit the text instead)")
    return rule, problems + example_problems(rule, examples)


def save_rule(
    session: Session,
    rule_id: str,
    data: Mapping[str, Any],
    examples: Mapping[str, ExampleChart],
    *,
    admin: Admin,
    now: dt.datetime,
) -> RuleVersion:
    """Change the rule itself in the open draft (starting one if needed). Only a rule that
    passes every check, including its example charts, can be saved."""
    base = published(session, rule_id) or new_rule_draft(session, rule_id)
    if base is None:
        raise StudioError(
            "not_stored", "Rules are not in the database yet: run make rules-import.", 409
        )
    rule, problems = check_rule(rule_id, data, examples, base=stored_rule(base.content))
    if rule is None or problems:
        raise StudioError("invalid_rule", "; ".join(problems), 422)
    change = _start(session, rule_id, admin=admin, now=now)
    stored = rule_to_data(rule) | {"version": change.version}
    change.content = yaml.safe_dump(stored, sort_keys=False, allow_unicode=True, width=100)
    _keep_if_changed(session, change, "rule")
    _audit(session, admin, "rule_draft_saved", rule_id)
    return change


def submit(
    session: Session, rule_id: str, note: str | None, *, admin: Admin, now: dt.datetime
) -> RuleVersion:
    change = _require(open_change(session, rule_id), "draft", rule_id)
    change.status, change.note, change.updated_at = "in_review", (note or "").strip() or None, now
    if _unchanged(session, change):
        raise StudioError("unchanged", "Nothing differs from the published version.", 422)
    _audit(session, admin, "change_submitted", rule_id)
    return change


def send_back(session: Session, rule_id: str, *, admin: Admin, now: dt.datetime) -> RuleVersion:
    change = _require(open_change(session, rule_id), "in_review", rule_id)
    change.status, change.updated_at = "draft", now
    _audit(session, admin, "change_sent_back", rule_id)
    return change


def discard(session: Session, rule_id: str, *, admin: Admin) -> None:
    change = open_change(session, rule_id)
    if change is None:
        raise StudioError("wrong_state", f"{rule_id} has no open change.")
    session.delete(change)
    _audit(session, admin, "change_discarded", rule_id)


def publish(session: Session, rule_id: str, *, admin: Admin, now: dt.datetime) -> RuleSetRelease:
    """Approve the change in review and make it live in a new active release."""
    change = _require(open_change(session, rule_id), "in_review", rule_id)
    if change.author.casefold() == admin.email[:64].casefold():
        raise StudioError("own_change", "Another admin must approve your change.", 403)
    base = published(session, rule_id)
    if (base.version if base else None) != change.based_on:
        raise StudioError(
            "stale", "The rule changed after this draft was started; discard it and start again."
        )
    try:
        with session.begin_nested():  # nothing changes unless the whole release is valid
            change.status, change.updated_at = "published", now
            session.flush()
            archive_older(session, change)
            actor = actor_of(admin)
            release = build_release(
                session,
                latest_versions(session, status="published"),
                actor=admin.email[:64],  # shown on the releases page; the audit log keeps ids
                now=now,
            )
            activate(session, release, actor=actor, now=now)
    except RuleError as exc:
        raise StudioError("invalid_rule_set", f"Not published: {exc}", 422) from exc
    _audit(session, admin, "change_published", rule_id)
    log.info("rule_change_published", rule_id=rule_id, release=release.version)
    return release
