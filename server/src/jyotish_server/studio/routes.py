"""Rule Studio API: browse rules, preview them on the example charts, and change their texts.

Every route needs a signed-in admin; changes also need the admin write header (ADR-0014).
"""

from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select

from jyotish_interpret.conditions import All, AnyOf, Call, Condition, Not, evaluate
from jyotish_interpret.forms import BlockSpec, all_block_specs, condition_to_data, rule_to_data
from jyotish_interpret.quick import QuickPattern, build, patterns
from jyotish_interpret.rules import LANGUAGE, Domain, Kind, Rule, RuleError
from jyotish_server.admin_auth import Admin
from jyotish_server.api.deps import Db, Svc, admin_write, current_admin
from jyotish_server.db import RuleSetRelease, RuleVersion
from jyotish_server.reports import life_config
from jyotish_server.studio import changes
from jyotish_server.studio.changes import MAX_TEXT
from jyotish_server.studio.store import activate, latest_versions, validate_release

router = APIRouter(prefix="/api/admin/rules", dependencies=[Depends(current_admin)])
CurrentAdmin = Annotated[Admin, Depends(current_admin)]
Writer = Annotated[Admin, Depends(admin_write)]


class RuleSummary(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    name: str
    kind: Kind
    domains: list[Domain]
    version: int
    status: str


class Preview(BaseModel):
    chart_id: str
    note: str
    holds: bool
    evidence: list[str]
    expected: Literal["fires", "does_not_fire"] | None


class VersionInfo(BaseModel):
    version: int
    status: str
    author: str
    note: str | None
    created_at: str
    text: str


class ChangeInfo(BaseModel):
    """The rule's open change (draft or in review), if any."""

    form: dict[str, Any]
    """The changed rule as form data."""
    condition: dict[str, Any]
    rule_changed: bool
    """The rule itself differs from the published one (not only its text)."""
    version: int
    status: Literal["draft", "in_review"]
    text: str
    author: str
    note: str | None
    updated_at: str
    mine: bool
    """Last edited by the signed-in admin (who therefore cannot approve it)."""


class TextIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str = Field(max_length=MAX_TEXT + 200)


class RuleIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rule: dict[str, Any]
    """The whole rule as form data (as in a rule file)."""


class NewRuleIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rule: dict[str, Any]
    text: str = Field(max_length=MAX_TEXT + 200)


class ExampleInfo(BaseModel):
    id: str
    note: str


class ReleaseInfo(BaseModel):
    version: str
    is_active: bool
    created_by: str
    created_at: str
    activated_at: str | None
    rule_count: int
    added: list[str]
    changed: list[str]
    removed: list[str]
    """Compared with the release before it."""


class CheckResult(BaseModel):
    problems: list[str]
    """Empty when the rule can be saved."""
    preview: list[Preview] | None
    """The rule on every example chart (None when it could not be read)."""


class NoteIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    note: str | None = Field(default=None, max_length=500)


class RuleDetail(BaseModel):
    id: str
    name: str
    kind: Kind
    variant: str | None
    school: str
    source: dict[str, Any]
    effect: dict[str, Any]
    condition: dict[str, Any]
    text: str
    content: str | None
    """The rule's YAML as stored (None when the database has no release yet)."""
    is_new: bool
    """A new rule not yet published: ``text`` is empty and everything is in ``change``."""
    editable: bool
    """The rule is stored in the database, so it and its text can be changed."""
    form: dict[str, Any]
    """The published rule as form data, the starting point of an edit."""
    change: ChangeInfo | None
    versions: list[VersionInfo]
    preview: list[Preview]


def describe(condition: Condition) -> dict[str, Any]:
    """The condition as a tree a form can show: blocks with their description and settings."""
    match condition:
        case All(parts):
            return {"op": "all", "parts": [describe(p) for p in parts]}
        case AnyOf(parts):
            return {"op": "any", "parts": [describe(p) for p in parts]}
        case Not(part):
            return {"op": "not", "part": describe(part)}
        case Call(block):
            params = condition_to_data(condition)
            params.pop("block")
            return {
                "op": "block",
                "block": block.name,
                "description": block.description,
                "params": params,
            }
    raise TypeError(condition)  # pragma: no cover


@router.get("")
def list_rules(
    svc: Svc,
    db: Db,
    kind: Kind | None = None,
    domain: Domain | None = None,
    q: Annotated[str | None, Query(max_length=100)] = None,
    in_review: bool = False,
) -> list[RuleSummary]:
    rule_set = svc.rule_sets(db)
    stored = {v.rule_id: v for v in latest_versions(db)}
    live = {r.id for r in rule_set.rules}
    new_rules = [
        changes.stored_rule(v.content)
        for v in stored.values()
        if v.rule_id not in live and v.status in changes.OPEN and v.based_on is None
    ]
    needle = (q or "").casefold().strip()
    result = []
    every = [*rule_set.rules, *new_rules]
    for rule in sorted(every, key=lambda r: (r.kind != Kind.YOGA, r.kind, r.name)):
        if kind and rule.kind != kind:
            continue
        if domain and domain not in rule.effect.domains:
            continue
        if needle and needle not in f"{rule.id} {rule.name}".casefold():
            continue
        row = stored.get(rule.id)
        if in_review and (row is None or row.status != "in_review"):
            continue
        result.append(
            RuleSummary(
                id=rule.id,
                name=rule.name,
                kind=rule.kind,
                domains=list(rule.effect.domains),
                version=row.version if row else rule.version,
                status=row.status if row else "published",
            )
        )
    return result


def _preview(rule: Rule, svc: Svc, db: Db) -> list[Preview]:
    rule_set = svc.rule_sets(db)  # example charts stay in code (ADR-0014)
    result = []
    for chart_id, chart in sorted(rule_set.examples.items()):
        outcome = evaluate(rule.when, chart.view())
        expected: Literal["fires", "does_not_fire"] | None = (
            "fires"
            if chart_id in rule.examples.fires_on
            else "does_not_fire"
            if chart_id in rule.examples.not_on
            else None
        )
        result.append(
            Preview(
                chart_id=chart_id,
                note=chart.note,
                holds=outcome.holds,
                evidence=list(outcome.evidence),
                expected=expected,
            )
        )
    return result


@router.get("/{rule_id}")
def get_rule(svc: Svc, db: Db, rule_id: str, admin: CurrentAdmin) -> RuleDetail:
    rule, published_text, is_new = _rule_or_new(svc, db, rule_id)
    versions = list(
        db.scalars(
            select(RuleVersion)
            .where(RuleVersion.rule_id == rule_id)
            .order_by(RuleVersion.version.desc())
        )
    )
    return RuleDetail(
        id=rule.id,
        name=rule.name,
        kind=rule.kind,
        variant=rule.variant,
        school=rule.school,
        source=rule.source.model_dump(),
        effect=rule.effect.model_dump(mode="json"),
        condition=describe(rule.when),
        text=published_text,
        is_new=is_new,
        content=next((v.content for v in versions if v.status == "published"), None),
        editable=is_new or any(v.status == "published" for v in versions),
        form=rule_to_data(rule),
        change=_change_info(versions, admin, rule),
        versions=[
            VersionInfo(
                version=v.version,
                status=v.status,
                author=v.author,
                note=v.note,
                created_at=v.created_at.isoformat(),
                text=v.texts.get(LANGUAGE, "").strip(),
            )
            for v in versions
            if v.status in ("published", "archived")
        ],
        preview=_preview(rule, svc, db),
    )


def _change_info(
    versions: list[RuleVersion], admin: Admin, published_rule: Rule
) -> ChangeInfo | None:
    change = next((v for v in versions if v.status in changes.OPEN), None)
    if change is None:
        return None
    changed_rule = changes.stored_rule(change.content)
    return ChangeInfo(
        form=rule_to_data(changed_rule),
        condition=describe(changed_rule.when),
        rule_changed=changes.comparable(changed_rule) != changes.comparable(published_rule),
        version=change.version,
        status="draft" if change.status == "draft" else "in_review",
        text=change.texts.get(LANGUAGE, "").strip(),
        author=change.author,
        note=change.note,
        updated_at=change.updated_at.isoformat(),
        mine=change.author.casefold() == admin.email[:64].casefold(),
    )


def _known(svc: Svc, db: Db, rule_id: str) -> None:
    _rule_or_new(svc, db, rule_id)  # 404 for an unknown rule


@router.put("/{rule_id}/change/text")
def save_text(svc: Svc, db: Db, rule_id: str, body: TextIn, admin: Writer) -> dict[str, int]:
    """Start a change with a new text, or update the open draft."""
    _known(svc, db, rule_id)
    change = changes.save_text(db, rule_id, body.text, admin=admin, now=svc.clock())
    return {"version": change.version}


@router.post("/{rule_id}/change/submit")
def submit_change(svc: Svc, db: Db, rule_id: str, body: NoteIn, admin: Writer) -> dict[str, str]:
    changes.submit(db, rule_id, body.note, admin=admin, now=svc.clock())
    return {"status": "in_review"}


@router.post("/{rule_id}/change/send-back")
def send_back_change(svc: Svc, db: Db, rule_id: str, admin: Writer) -> dict[str, str]:
    changes.send_back(db, rule_id, admin=admin, now=svc.clock())
    return {"status": "draft"}


@router.post("/{rule_id}/change/publish")
def publish_change(svc: Svc, db: Db, rule_id: str, admin: Writer) -> dict[str, str]:
    release = changes.publish(db, rule_id, admin=admin, now=svc.clock())
    return {"status": "published", "release": release.version}


@router.delete("/{rule_id}/change")
def discard_change(db: Db, rule_id: str, admin: Writer) -> dict[str, str]:
    changes.discard(db, rule_id, admin=admin)
    return {"status": "discarded"}


def _rule_or_new(svc: Svc, db: Db, rule_id: str) -> tuple[Rule, str, bool]:
    """The live rule and its text, or a new rule's draft (with no live text)."""
    rule_set = svc.rule_sets(db)
    rule = next((r for r in rule_set.rules if r.id == rule_id), None)
    if rule is not None:
        return rule, rule_set.texts[rule.text], False
    draft = changes.new_rule_draft(db, rule_id)
    if draft is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "rule not found")
    return changes.stored_rule(draft.content), "", True


@router.post("/{rule_id}/check")
def check_rule(svc: Svc, db: Db, rule_id: str, body: RuleIn) -> CheckResult:
    """Validate form data and preview it on the example charts, without saving anything."""
    base, _text, _new = _rule_or_new(svc, db, rule_id)
    examples = svc.rule_sets(db).examples
    rule, problems = changes.check_rule(rule_id, body.rule, examples, base=base)
    return CheckResult(problems=problems, preview=None if rule is None else _preview(rule, svc, db))


@router.put("/{rule_id}/change/rule")
def save_rule(svc: Svc, db: Db, rule_id: str, body: RuleIn, admin: Writer) -> dict[str, int]:
    """Change the rule itself in the open draft. Refused unless every check passes."""
    _rule_or_new(svc, db, rule_id)
    change = changes.save_rule(
        db, rule_id, body.rule, svc.rule_sets(db).examples, admin=admin, now=svc.clock()
    )
    return {"version": change.version}


blocks_router = APIRouter(prefix="/api/admin", dependencies=[Depends(current_admin)])


@blocks_router.get("/blocks")
def list_blocks() -> list[BlockSpec]:
    """Every building block with its parameters as form fields."""
    return all_block_specs()


@router.post("", status_code=status.HTTP_201_CREATED)
def create_rule(svc: Svc, db: Db, body: NewRuleIn, admin: Writer) -> dict[str, str]:
    """Start a new rule as a draft; it is reviewed and published like any change."""
    rule_set = svc.rule_sets(db)
    change = changes.create_rule(
        db,
        body.rule,
        body.text,
        rule_set.examples,
        {r.id for r in rule_set.rules},
        admin=admin,
        now=svc.clock(),
    )
    return {"id": change.rule_id}


@blocks_router.post("/new-rule/check")
def check_new_rule(svc: Svc, db: Db, body: RuleIn) -> CheckResult:
    """Validate a new rule and preview it on the example charts, without saving anything."""
    rule_set = svc.rule_sets(db)
    rule, problems = changes.check_new_rule(
        db, body.rule, rule_set.examples, {r.id for r in rule_set.rules}
    )
    return CheckResult(problems=problems, preview=None if rule is None else _preview(rule, svc, db))


class LifeArea(BaseModel):
    domain: Domain
    title: str
    """The report section a reading about this area appears in."""


class QuickInfo(BaseModel):
    patterns: list[QuickPattern]
    areas: list[LifeArea]


class QuickIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pattern: str = Field(max_length=40)
    choices: dict[str, str | int]


class QuickOut(BaseModel):
    id: str | None
    name: str | None
    when: dict[str, Any] | None
    exists: bool
    """A published reading with this id exists: edit its text instead of adding another."""
    problem: str | None


@blocks_router.get("/quick")
def quick_info() -> QuickInfo:
    """The simple form's kinds of reading, and the report sections readings can go into."""
    areas = [LifeArea(domain=s.domain, title=s.title) for s in life_config().sections]
    return QuickInfo(patterns=patterns(), areas=areas)


@blocks_router.post("/quick/draft")
def quick_draft(svc: Svc, db: Db, body: QuickIn) -> QuickOut:
    """The id, name and condition for the chosen sentence, and whether it already exists."""
    try:
        draft = build(body.pattern, dict(body.choices))
    except ValueError as error:
        return QuickOut(id=None, name=None, when=None, exists=False, problem=str(error))
    exists = draft.id in {r.id for r in svc.rule_sets(db).rules}
    return QuickOut(id=draft.id, name=draft.name, when=draft.when, exists=exists, problem=None)


@blocks_router.get("/examples")
def list_examples(svc: Svc, db: Db) -> list[ExampleInfo]:
    """The example charts rules are checked against (they live in code, ADR-0014)."""
    return [
        ExampleInfo(id=chart_id, note=chart.note)
        for chart_id, chart in sorted(svc.rule_sets(db).examples.items())
    ]


releases_router = APIRouter(prefix="/api/admin/releases", dependencies=[Depends(current_admin)])


@releases_router.get("")
def list_releases(db: Db) -> list[ReleaseInfo]:
    """Every release, newest first, with what changed compared with the one before it."""
    releases = list(db.scalars(select(RuleSetRelease).order_by(RuleSetRelease.created_at)))
    result: list[ReleaseInfo] = []
    previous: dict[str, int] = {}
    for release in releases:
        current = {v.rule_id: v.version for v in release.rules}
        result.append(
            ReleaseInfo(
                version=release.version,
                is_active=release.is_active,
                created_by=release.created_by,
                created_at=release.created_at.isoformat(),
                activated_at=release.activated_at.isoformat() if release.activated_at else None,
                rule_count=len(current),
                added=sorted(set(current) - set(previous)) if previous else [],
                changed=sorted(r for r in current if r in previous and previous[r] != current[r]),
                removed=sorted(set(previous) - set(current)),
            )
        )
        previous = current
    return result[::-1]


@releases_router.post("/{version}/activate")
def activate_release(svc: Svc, db: Db, version: str, admin: Writer) -> dict[str, str]:
    """Make an earlier (or later) release the one reports use: a rollback is one click."""
    release = db.scalars(
        select(RuleSetRelease).where(RuleSetRelease.version == version)
    ).one_or_none()
    if release is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "release not found")
    if release.is_active:
        raise changes.StudioError("already_active", "This release is already in use.")
    try:
        validate_release(release)
    except RuleError as exc:
        raise changes.StudioError("invalid_release", f"Cannot activate: {exc}", 422) from exc
    activate(db, release, actor=changes.actor_of(admin), now=svc.clock())
    return {"active": release.version}
