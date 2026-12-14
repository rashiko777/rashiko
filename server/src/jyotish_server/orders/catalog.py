"""The product catalogue (``products.yaml``): what can be bought, at what price."""

from functools import cache
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

_STRICT = ConfigDict(extra="forbid", frozen=True)


class Product(BaseModel):
    model_config = _STRICT

    id: str = Field(pattern=r"^[a-z0-9-]+$")
    name: str
    description: str
    amount: int = Field(gt=0)
    """Price in the currency's minor unit (paise for INR). 0 only on the free site (``free()``)."""
    report: str | None = None
    """The report it produces; None for a tier that is announced but not built yet."""
    available: bool
    """On sale to customers."""
    people: Literal[1, 2] = 1
    """How many people's birth details the order needs (2 for Kundali Milan)."""
    highlights: tuple[str, ...] = ()
    """Short lines for the website's tier card."""
    coming_note: str | None = None
    """For a tier not on sale: what it is waiting for (shown on the website)."""
    free_release: bool = False
    """On the free site (FREE_ORDERS=true), offered even though it is not on sale yet."""
    beta_note: str | None = None
    """On the free site: what is still being checked (shown on the website)."""
    list_amount: int | None = Field(default=None, gt=0)
    """The usual price, shown struck through beside ``amount`` (the offer)."""
    offer_amount: int | None = None
    """On the free site (``free()``): the price it will have, shown beside "free for now"."""
    group: Literal["main", "focused"] = "main"
    """Where the reports page lists it: the main tiers (also on the home page), the reports on
    one part of life."""
    pages: str | None = None
    """Its length, e.g. "About 40 pages"."""

    @model_validator(mode="after")
    def _sellable_has_report(self) -> "Product":
        if self.available and self.report is None:
            raise ValueError(f"{self.id}: a product on sale needs a report")
        if self.list_amount is not None and self.list_amount <= self.amount:
            raise ValueError(f"{self.id}: the usual price must be above the offer")
        return self


class SkyPlace(BaseModel):
    model_config = _STRICT

    label: str
    latitude: float = Field(gt=-90, lt=90)
    longitude: float = Field(ge=-180, le=180)
    timezone: str


class Catalog(BaseModel):
    model_config = _STRICT

    currency: str = Field(pattern=r"^[A-Z]{3}$")
    retention_days: int = Field(ge=1, le=3650)
    unpaid_expiry_hours: int = Field(ge=1, le=24 * 30)
    expired_retention_days: int = Field(ge=0, le=365)
    free_retention_days: int = Field(ge=1, le=3650)
    """On the free site: personal data and reports are deleted this long after the order."""
    prefer_country: str = Field(pattern=r"^[A-Z]{2}$")
    sky_place: SkyPlace
    products: tuple[Product, ...]

    @model_validator(mode="after")
    def _unique_ids(self) -> "Catalog":
        ids = [p.id for p in self.products]
        if len(ids) != len(set(ids)):
            raise ValueError("product ids must be unique")
        return self

    def closed(self) -> "Catalog":
        """The same tiers, none on sale (the site before launch, ORDERS_OPEN=false)."""
        closed = tuple(p.model_copy(update={"available": False}) for p in self.products)
        return self.model_copy(update={"products": closed})

    def free(self) -> "Catalog":
        """The free site (FREE_ORDERS=true): every built tier on sale, or released for the free
        site, costs nothing; the report is downloaded, not emailed."""
        free = tuple(
            p.model_copy(
                update={
                    "amount": 0,
                    "offer_amount": p.amount,
                    "available": p.report is not None and (p.available or p.free_release),
                }
            )
            for p in self.products
        )
        return self.model_copy(
            update={"products": free, "retention_days": self.free_retention_days}
        )

    def available(self) -> tuple[Product, ...]:
        return tuple(p for p in self.products if p.available)

    def orderable(self, product_id: str, *, allow_unreleased: bool = False) -> Product | None:
        """The product if it can be ordered: on sale, or (development only) built but unreleased."""
        product = self.get(product_id)
        if product is None or product.report is None:
            return None
        return product if product.available or allow_unreleased else None

    def get(self, product_id: str) -> Product | None:
        return next((p for p in self.products if p.id == product_id), None)


@cache
def load_catalog(path: Path = Path(__file__).parent / "products.yaml") -> Catalog:
    return Catalog.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
