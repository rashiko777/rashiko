"""Rules as form data for the Rule Studio (Phase 4b.5).

* :func:`block_fields` describes each building block's parameters as form fields (dropdowns,
  checkboxes, numbers), read from the block's own types, so a new block gets a form for free.
* :func:`rule_to_data` turns a parsed rule into plain data, which :func:`parse_rule` (and the YAML
  loader) accepts again: signs and nakshatras by English name, every parameter explicit.
"""

from enum import Enum
from typing import Annotated, Any, Literal, get_args, get_origin

from annotated_types import Ge, Le, MinLen
from pydantic import BaseModel, ConfigDict
from pydantic.fields import FieldInfo

from jyotish_engine.domain import Rashi
from jyotish_engine.nakshatra import Nakshatra
from jyotish_interpret.blocks import REGISTRY, Block
from jyotish_interpret.conditions import All, AnyOf, Call, Condition, Not

LABELS = {
    "from": "Counted from",
    "houses": "Houses",
    "house": "House",
    "houses_a": "Lords of houses",
    "houses_b": "Related to lords of houses",
    "relations": "Related by",
    "distinct": "Must be different planets",
    "groups": "Rules a house from each group",
    "sign_of": "Lord of",
    "division": "Division (D-number)",
    "by": "Aspected by",
    "ignore": "Not counting",
    "at_least": "At least (planets)",
    "at_most": "At most (planets)",
    "side": "Side of the nodes",
}


class FieldSpec(BaseModel):
    model_config = ConfigDict(frozen=True)

    name: str
    label: str
    kind: Literal["choice", "multi", "number", "flag", "groups"]
    options: list[str | int] = []
    minimum: int | None = None
    maximum: int | None = None
    min_items: int = 0
    default: Any = None
    required: bool = True


class BlockSpec(BaseModel):
    model_config = ConfigDict(frozen=True)

    name: str
    description: str
    fields: list[FieldSpec]


def _strip(annotation: Any) -> tuple[Any, list[Any]]:
    """Unwrap ``Annotated`` layers, collecting their constraints."""
    metadata: list[Any] = []
    while get_origin(annotation) is Annotated:
        annotation, *extra = get_args(annotation)
        for item in extra:
            metadata.extend(item.metadata if isinstance(item, FieldInfo) else [item])
    return annotation, metadata


def _options(annotation: Any) -> list[str | int] | None:
    if annotation is Rashi:
        return [r.english for r in Rashi]
    if annotation is Nakshatra:
        return [n.english for n in Nakshatra]
    if isinstance(annotation, type) and issubclass(annotation, Enum):
        return [m.value for m in annotation]
    if get_origin(annotation) is Literal:
        return list(get_args(annotation))
    return None


def _bounds(metadata: list[Any]) -> tuple[int | None, int | None]:
    low = next((int(m.ge) for m in metadata if isinstance(m, Ge)), None)  # type: ignore[call-overload]
    high = next((int(m.le) for m in metadata if isinstance(m, Le)), None)  # type: ignore[call-overload]
    return low, high


def _choices_for_int(metadata: list[Any]) -> list[str | int] | None:
    low, high = _bounds(metadata)
    return list(range(low, high + 1)) if low is not None and high is not None else None


def _field(name: str, info: FieldInfo) -> FieldSpec:
    label = LABELS.get(name, name.replace("_", " ").capitalize())
    annotation, metadata = _strip(info.annotation)
    metadata = [*metadata, *info.metadata]
    min_items = next((m.min_length for m in metadata if isinstance(m, MinLen)), 0)
    default = None if info.is_required() else _plain(info.default)
    common: dict[str, Any] = {
        "name": name, "label": label, "default": default, "required": info.is_required(),
    }  # fmt: skip
    if get_origin(annotation) is tuple:
        inner, inner_meta = _strip(get_args(annotation)[0])
        if get_origin(inner) is tuple:  # groups of houses
            _item, item_meta = _strip(get_args(inner)[0])
            return FieldSpec(**common, kind="groups", options=_choices_for_int(item_meta) or [],
                             min_items=min_items)  # fmt: skip
        options = _options(inner) or _choices_for_int(inner_meta)
        if options is None:
            raise TypeError(f"no form for {name}: {annotation}")
        return FieldSpec(**common, kind="multi", options=options, min_items=min_items)
    if annotation is bool:
        return FieldSpec(**common, kind="flag")
    options = _options(annotation)
    if options is not None:
        return FieldSpec(**common, kind="choice", options=options)
    if annotation is int:
        low, high = _bounds(metadata)
        return FieldSpec(**common, kind="number", minimum=low, maximum=high)
    raise TypeError(f"no form for {name}: {annotation}")


def block_fields(block_type: type[Block]) -> BlockSpec:
    fields = [_field(info.alias or name, info) for name, info in block_type.model_fields.items()]
    return BlockSpec(name=block_type.name, description=block_type.description, fields=fields)


def all_block_specs() -> list[BlockSpec]:
    return [block_fields(REGISTRY[name]) for name in sorted(REGISTRY)]


def _plain(value: Any) -> Any:
    """A parameter value as rule data: names for signs and nakshatras, lists for tuples."""
    if isinstance(value, Rashi | Nakshatra):
        return value.english
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, tuple | list):
        return [_plain(v) for v in value]
    return value


def condition_to_data(condition: Condition) -> dict[str, Any]:
    match condition:
        case All(parts):
            return {"all": [condition_to_data(p) for p in parts]}
        case AnyOf(parts):
            return {"any": [condition_to_data(p) for p in parts]}
        case Not(part):
            return {"not": condition_to_data(part)}
        case Call(block):
            data: dict[str, Any] = {"block": block.name}
            for name, info in type(block).model_fields.items():
                data[info.alias or name] = _plain(getattr(block, name))
            return data
    raise TypeError(condition)  # pragma: no cover


def rule_to_data(rule: Any) -> dict[str, Any]:
    """A :class:`~jyotish_interpret.rules.Rule` as plain data in rule-file order."""
    data: dict[str, Any] = rule.model_dump(mode="json", exclude={"when"}, exclude_none=True)
    ordered: dict[str, Any] = {
        k: data[k] for k in ("id", "version", "name", "kind", "source", "school") if k in data
    }
    if "variant" in data:
        ordered["variant"] = data["variant"]
    ordered["when"] = condition_to_data(rule.when)
    ordered |= {k: data[k] for k in ("effect", "text", "examples")}
    return ordered
