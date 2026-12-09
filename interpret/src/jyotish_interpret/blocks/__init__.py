"""Building blocks. Importing this package registers every block."""

from jyotish_interpret.blocks import (  # noqa: F401  (registers)
    jaimini,
    lordship,
    placement,
    relations,
)
from jyotish_interpret.blocks.base import REGISTRY, Block, Result

__all__ = ["REGISTRY", "Block", "Result"]
