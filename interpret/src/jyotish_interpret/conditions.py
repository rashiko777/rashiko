"""Condition trees: ``all`` / ``any`` / ``not`` over building-block calls (ADR-0013).

Parsed strictly on load: an unknown block, a wrong parameter or an impossible value is reported
with its path in the rule (e.g. ``when.all[1]: unknown block 'planet_in_hous'``).
"""

from collections.abc import Mapping
from dataclasses import dataclass

from pydantic import ValidationError

from jyotish_interpret.blocks import REGISTRY, Block, Result
from jyotish_interpret.chart import ChartView


@dataclass(frozen=True)
class All:
    parts: tuple["Condition", ...]


@dataclass(frozen=True)
class AnyOf:
    parts: tuple["Condition", ...]


@dataclass(frozen=True)
class Not:
    part: "Condition"


@dataclass(frozen=True)
class Call:
    block: Block


Condition = All | AnyOf | Not | Call


class ConditionError(ValueError):
    pass


def parse_condition(raw: object, path: str = "when") -> Condition:
    if isinstance(raw, All | AnyOf | Not | Call):
        return raw
    if not isinstance(raw, Mapping):
        raise ConditionError(f"{path}: expected a mapping, got {type(raw).__name__}")
    if "block" in raw:
        name = raw["block"]
        block_type = REGISTRY.get(str(name))
        if block_type is None:
            known = ", ".join(sorted(REGISTRY))
            raise ConditionError(f"{path}: unknown block {name!r} (known: {known})")
        params = {k: v for k, v in raw.items() if k != "block"}
        try:
            return Call(block_type.model_validate(params))
        except ValidationError as exc:
            problems = "; ".join(
                f"{'.'.join(map(str, e['loc'])) or name}: {e['msg']}" for e in exc.errors()
            )
            raise ConditionError(f"{path} ({name}): {problems}") from exc
    keys = set(raw)
    if len(keys) != 1 or not keys <= {"all", "any", "not"}:
        raise ConditionError(f"{path}: use exactly one of 'all', 'any', 'not' or a 'block'")
    (key,) = keys
    value = raw[key]
    if key == "not":
        return Not(parse_condition(value, f"{path}.not"))
    if not isinstance(value, list) or not value:
        raise ConditionError(f"{path}.{key}: expected a non-empty list")
    parts = tuple(parse_condition(item, f"{path}.{key}[{i}]") for i, item in enumerate(value))
    return All(parts) if key == "all" else AnyOf(parts)


def evaluate(condition: Condition, chart: ChartView) -> Result:
    """Whether the condition holds, with the evidence behind the outcome."""
    match condition:
        case Call(block):
            return block.check(chart)
        case Not(part):
            inner = evaluate(part, chart)
            return Result(holds=not inner.holds, evidence=inner.evidence)
        case All(parts):
            results = [evaluate(p, chart) for p in parts]
            return Result(
                holds=all(r.holds for r in results),
                evidence=tuple(e for r in results for e in r.evidence),
            )
        case AnyOf(parts):
            results = [evaluate(p, chart) for p in parts]
            holding = [r for r in results if r.holds]
            shown = holding or results
            return Result(holds=bool(holding), evidence=tuple(e for r in shown for e in r.evidence))
    raise TypeError(f"not a condition: {condition!r}")  # pragma: no cover
