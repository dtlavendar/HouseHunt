from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


ListingType = Literal["rent", "sale"]


class Envelope(BaseModel):
    data: Any = None
    meta: dict[str, Any] | None = None
    error: str | None = None


class ListingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    source: str
    listing_type: str
    title: str | None
    address_raw: str | None
    city: str
    state: str
    zip: str
    lat: float | None
    lng: float | None
    price: int
    bedrooms: int | None
    bathrooms: float | None
    sqft: int | None
    amenities: dict | None
    photos: list[str] | None
    is_active: bool
    listed_at: datetime | None
    expires_at: datetime | None
    price_score: float | None
    price_score_label: str | None = None


class ListingDetail(ListingOut):
    description: str | None
    contact_method: str | None
    street: str | None


class ListingSubmitIn(BaseModel):
    listing_type: ListingType
    address: str = Field(min_length=5, max_length=500)
    city: str = Field(min_length=1, max_length=100)
    state: str = Field(min_length=2, max_length=2)
    zip: str = Field(min_length=5, max_length=10)
    price: int = Field(ge=0, le=10_000_000_00)
    bedrooms: int | None = Field(default=None, ge=0, le=20)
    bathrooms: float | None = Field(default=None, ge=0, le=20)
    sqft: int | None = Field(default=None, ge=0, le=100_000)
    amenities: dict[str, bool] | None = None
    description: str | None = Field(default=None, max_length=4000)
    photos: list[str] = Field(default_factory=list, max_length=8)
    contact_method: str = Field(min_length=3, max_length=200)
    honeypot: str | None = None  # must be empty for human submissions

    @field_validator("state")
    @classmethod
    def upper_state(cls, v: str) -> str:
        return v.upper()


class ReportIn(BaseModel):
    reason: str = Field(min_length=3, max_length=500)


class ComparableOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    zip: str
    listing_type: str
    bedrooms: int | None
    median_price: int | None
    sample_size: int | None
    computed_at: datetime
