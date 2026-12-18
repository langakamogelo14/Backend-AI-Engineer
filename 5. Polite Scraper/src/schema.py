"""Stage 4: normalize and validate before writing JSON."""
import re
from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator
from .fetcher import allowed_url


def normalize_price(price_text):
    if not isinstance(price_text, str) or not re.fullmatch(r"£\d+\.\d{2}", price_text.strip()):
        raise ValueError(f"Invalid GBP price: {price_text!r}")
    return float(price_text.strip()[1:])


class Book(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    title: str = Field(min_length=1)
    product_url: str
    price_text: str
    availability_text: str = Field(min_length=1)
    rating_text: Literal["One", "Two", "Three", "Four", "Five"]
    description: str | None
    source_page: str
    fetched_at: str
    price_gbp: float = Field(ge=0, allow_inf_nan=False)

    @field_validator("product_url", "source_page")
    @classmethod
    def validate_url(cls, value):
        if not allowed_url(value):
            raise ValueError("Expected absolute HTTPS sandbox URL")
        return value

    @field_validator("fetched_at")
    @classmethod
    def validate_timestamp(cls, value):
        stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if stamp.tzinfo is None:
            raise ValueError("Expected timezone-aware timestamp")
        return value


def validate_book(raw):
    return Book.model_validate({**raw, "price_gbp": normalize_price(raw["price_text"])}).model_dump(mode="json")
