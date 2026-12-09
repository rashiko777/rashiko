"""Evaluate a rule set on a chart: the findings a report is written from (ADR-0013)."""

from pydantic import BaseModel, ConfigDict

from jyotish_engine.classical import Citation
from jyotish_interpret.chart import ChartView
from jyotish_interpret.conditions import evaluate
from jyotish_interpret.rules import Effect, Kind, Rule, RuleSet

_KIND_ORDER = {Kind.YOGA: 0, Kind.DOSHA: 1, Kind.PLACEMENT: 2}


class Finding(BaseModel):
    """A rule that fired: what it means, where it comes from, and why it fired."""

    model_config = ConfigDict(frozen=True)

    rule_id: str
    rule_version: int
    name: str
    kind: Kind
    variant: str | None
    source: Citation
    effect: Effect
    text: str
    evidence: tuple[str, ...]


class Findings(BaseModel):
    model_config = ConfigDict(frozen=True)

    rule_set_version: str
    findings: tuple[Finding, ...]

    def ids(self) -> tuple[str, ...]:
        return tuple(f.rule_id for f in self.findings)


def needs_lagna(rule: Rule, chart: ChartView) -> bool:
    """Whether the rule's outcome for this chart changes if the Lagna were in another sign (so it
    cannot be read without the birth time). Every sign is tried; the planets stay as they are."""
    outcomes = {
        evaluate(rule.when, chart.model_copy(update={"lagna": (chart.lagna + 30 * k) % 360})).holds
        for k in range(12)
    }
    return len(outcomes) > 1


def find(rule_set: RuleSet, chart: ChartView, *, lagna_known: bool = True) -> Findings:
    """Every rule that holds for ``chart``, yogas first, then doshas, then placements, by name.
    Without a known Lagna (birth time unknown), rules that depend on it are left out."""
    fired = []
    for rule in rule_set.rules:
        if rule.kind in (Kind.PERIOD, Kind.TRANSIT):
            continue  # period and transit readings have sections of their own, not findings
        if not lagna_known and needs_lagna(rule, chart):
            continue
        result = evaluate(rule.when, chart)
        if result.holds:
            fired.append(
                Finding(
                    rule_id=rule.id,
                    rule_version=rule.version,
                    name=rule.name,
                    kind=rule.kind,
                    variant=rule.variant,
                    source=rule.source,
                    effect=rule.effect,
                    text=rule_set.texts[rule.text],
                    evidence=result.evidence,
                )
            )
    fired.sort(key=lambda f: (_KIND_ORDER[f.kind], f.name))
    return Findings(rule_set_version=rule_set.version, findings=tuple(fired))
