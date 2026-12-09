"""Rules (YAML data) and the versioned rule set (ADR-0009, ADR-0013)."""

import hashlib
from collections.abc import Mapping
from enum import StrEnum
from functools import cache
from pathlib import Path
from typing import Annotated, Any, Literal

import yaml
from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    ValidationError,
    model_validator,
)

from jyotish_engine.classical import Citation
from jyotish_interpret.chart import ChartView
from jyotish_interpret.conditions import Condition, evaluate, parse_condition

PACKAGE = Path(__file__).parent
RULES_DIR = PACKAGE / "rules"
TEXTS_DIR = PACKAGE / "texts"
EXAMPLES_DIR = PACKAGE / "examples"
LANGUAGE = "en"

_STRICT = ConfigDict(extra="forbid", frozen=True, arbitrary_types_allowed=True)
Slug = Annotated[str, Field(pattern=r"^[a-z0-9][a-z0-9-]*$", max_length=64)]


class RuleError(ValueError):
    """A rule, text or example chart is invalid; the message names the file."""


class Kind(StrEnum):
    YOGA = "yoga"
    DOSHA = "dosha"
    PLACEMENT = "placement"
    PERIOD = "period"
    """A dasha period reading: applies to every chart, used by the period section, never a
    finding (its condition is ``always``)."""
    TRANSIT = "transit"
    """A transit (gochara) reading, ``transit-<planet>-<house from the Moon>``: like a period
    reading, used by the timing sections and never a finding."""


class Domain(StrEnum):
    """Life areas a report is organised by."""

    PERSONALITY = "personality"
    EDUCATION = "education"
    CAREER = "career"
    WEALTH = "wealth"
    RELATIONSHIPS = "relationships"
    FAMILY = "family"
    WELLBEING = "wellbeing"
    SPIRITUALITY = "spirituality"


class Effect(BaseModel):
    model_config = _STRICT

    domains: Annotated[tuple[Domain, ...], Field(min_length=1)]
    polarity: Literal["positive", "negative", "mixed"]
    strength: Literal["weak", "medium", "strong"]


class Examples(BaseModel):
    model_config = _STRICT

    fires_on: tuple[Slug, ...] = ()
    not_on: tuple[Slug, ...] = ()


class Rule(BaseModel):
    model_config = _STRICT

    id: Slug
    version: int = Field(ge=1)
    name: str
    kind: Kind
    source: Citation
    school: str = "parashara"
    variant: str | None = None
    """Which definition, where schools differ (e.g. "houses 1, 2, 4, 7, 8, 12 from Lagna")."""
    when: Annotated[Condition, BeforeValidator(parse_condition)]
    effect: Effect
    text: Slug
    examples: Examples = Examples()

    @model_validator(mode="after")
    def _examples_for_combinations(self) -> "Rule":
        """Yogas and doshas combine conditions: they need charts where they must and must not fire.
        Placement rules are a single condition, checked against their file name by a test."""
        if self.kind in (Kind.YOGA, Kind.DOSHA) and not (
            self.examples.fires_on and self.examples.not_on
        ):
            raise ValueError("yogas and doshas need examples.fires_on and examples.not_on")
        return self


class ExampleChart(BaseModel):
    """A test chart for rule examples, written as sign and degree (no ephemeris needed)."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    id: Slug
    note: str = ""
    lagna: str
    planets: dict[str, str]

    def view(self) -> ChartView:
        return ChartView.from_positions(self.lagna, self.planets)


class RuleSet(BaseModel):
    model_config = ConfigDict(frozen=True, arbitrary_types_allowed=True)

    version: str
    """Content hash of every rule, text and example file: recorded on each report."""
    rules: tuple[Rule, ...]
    texts: dict[str, str]
    examples: dict[str, ExampleChart]


def _yaml(name: str, content: str) -> Any:
    try:
        return yaml.safe_load(content)
    except yaml.YAMLError as exc:
        raise RuleError(f"{name}: not valid YAML: {exc}") from exc


def _parse[M: BaseModel](model: type[M], name: str, content: str) -> M:
    return _validate(model, name, _yaml(name, content))  # raises RuleError naming the file


def _validate[M: BaseModel](model: type[M], name: str, data: Any) -> M:
    try:
        return model.model_validate(data)
    except ValidationError as exc:
        problems = []
        for error in exc.errors():
            where = ".".join(str(part) for part in error["loc"])
            message = str(error["msg"]).removeprefix("Value error, ")
            # Condition errors already say where they are ("when.all[0]: ...").
            problems.append(message if message.startswith(where) else f"{where}: {message}")
        raise RuleError(f"{name}: {'; '.join(problems)}") from exc


def parse_rule(data: Mapping[str, Any], name: str = "rule") -> Rule:
    """Validate rule data (a rule file's mapping, or Rule Studio form data)."""
    return _validate(Rule, name, data)


def example_problems(rule: Rule, examples: Mapping[str, ExampleChart]) -> list[str]:
    """Where the rule disagrees with its example charts (empty when it agrees everywhere)."""
    problems = []
    if set(rule.examples.fires_on) & set(rule.examples.not_on):
        problems.append("a chart cannot be both one it must fire on and one it must not")
    for chart_id, should_fire in (
        *((c, True) for c in rule.examples.fires_on),
        *((c, False) for c in rule.examples.not_on),
    ):
        if chart_id not in examples:
            problems.append(f"example chart {chart_id!r} not found")
            continue
        result = evaluate(rule.when, examples[chart_id].view())
        if result.holds != should_fire:
            verb = "should fire" if should_fire else "must not fire"
            problems.append(f"{verb} on {chart_id} ({'; '.join(result.evidence)})")
    return problems


def _check_examples(rule: Rule, examples: dict[str, ExampleChart]) -> None:
    problems = example_problems(rule, examples)
    if problems:
        raise RuleError(f"{rule.id}.yaml: {problems[0]}")


def build_rule_set(
    rules: Mapping[str, str], texts: Mapping[str, str], examples: Mapping[str, str]
) -> RuleSet:
    """Validate and assemble a rule set from file contents keyed by file name
    (``gajakesari.yaml``, ``gajakesari.md``, ``ex-....yaml``). Files and the database (ADR-0014)
    both go through here, so they are checked identically and hash to the same version.
    Any problem is a :class:`RuleError` naming the file."""
    parsed_examples: dict[str, ExampleChart] = {}
    for name in sorted(examples):
        example = _parse(ExampleChart, name, examples[name])
        if f"{example.id}.yaml" != name:
            raise RuleError(f"{name}: id {example.id!r} must match the file name")
        try:
            example.view()
        except ValueError as exc:
            raise RuleError(f"{name}: {exc}") from exc
        parsed_examples[example.id] = example

    text_by_key = {name.removesuffix(".md"): texts[name].strip() for name in sorted(texts)}
    parsed_rules = []
    for name in sorted(rules):
        rule = _parse(Rule, name, rules[name])
        if f"{rule.id}.yaml" != name:
            raise RuleError(f"{name}: id {rule.id!r} must match the file name")
        if rule.text not in text_by_key:
            raise RuleError(f"{name}: text {rule.text!r} missing in texts/{LANGUAGE}/")
        _check_examples(rule, parsed_examples)
        parsed_rules.append(rule)

    digest = hashlib.sha256()
    for group in (rules, examples, texts):
        for name in sorted(group):
            digest.update(name.encode() + b"\0" + group[name].encode() + b"\0")
    return RuleSet(
        version=digest.hexdigest()[:12],
        rules=tuple(parsed_rules),
        texts=text_by_key,
        examples=parsed_examples,
    )


def read_sources(directory: Path, pattern: str) -> dict[str, str]:
    return {f.name: f.read_text(encoding="utf-8") for f in sorted(directory.glob(pattern))}


def load_rule_set(
    rules_dir: Path = RULES_DIR, texts_dir: Path = TEXTS_DIR, examples_dir: Path = EXAMPLES_DIR
) -> RuleSet:
    """The rule set in the repository (the seed of the Rule Studio's first release)."""
    return build_rule_set(
        read_sources(rules_dir, "*.yaml"),
        read_sources(texts_dir / LANGUAGE, "*.md"),
        read_sources(examples_dir, "*.yaml"),
    )


@cache
def default_rule_set() -> RuleSet:
    return load_rule_set()
