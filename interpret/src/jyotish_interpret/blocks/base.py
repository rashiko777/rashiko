"""Building blocks: typed, tested predicates over a ChartView (ADR-0009, ADR-0013).

A block is a Pydantic model whose fields are its parameters (what a Rule Studio form would offer)
and whose :meth:`Block.check` returns whether it holds plus human-readable evidence.
Blocks register themselves by name with :func:`register`.
"""

from collections.abc import Callable
from typing import Annotated, ClassVar, Literal, TypeVar

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field

from jyotish_engine.domain import Rashi
from jyotish_interpret.chart import REFERENCES, ChartView

House = Annotated[int, Field(ge=1, le=12)]
Sign = Annotated[Rashi, BeforeValidator(lambda v: Rashi.from_name(v) if isinstance(v, str) else v)]
"""A sign, written by name in rules ("Leo", "Simha", "Le")."""
Reference = Literal[REFERENCES]  # type: ignore[valid-type]
"""A point houses are counted from: "Lagna" or a graha name."""


class Result(BaseModel):
    model_config = ConfigDict(frozen=True)

    holds: bool
    evidence: tuple[str, ...] = ()
    """What was observed (for both outcomes): shown in reports and the Studio preview."""


class Block(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, populate_by_name=True)

    name: ClassVar[str]
    description: ClassVar[str]

    def check(self, chart: ChartView) -> Result:
        raise NotImplementedError


REGISTRY: dict[str, type[Block]] = {}

B = TypeVar("B", bound=type[Block])


def register(name: str, description: str) -> Callable[[B], B]:
    def decorate(cls: B) -> B:
        if name in REGISTRY:
            raise ValueError(f"block {name!r} registered twice")
        cls.name, cls.description = name, description
        REGISTRY[name] = cls
        return cls

    return decorate


def ordinal(n: int) -> str:
    return f"{n}{'tsnrhtdd'[(n // 10 % 10 != 1) * (n % 10 < 4) * n % 10 :: 4]}"


def from_text(reference: str) -> str:
    return (
        "the Lagna"
        if reference == "Lagna"
        else f"the {reference}"
        if reference in ("Sun", "Moon")
        else reference
    )
