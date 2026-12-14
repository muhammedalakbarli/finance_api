"""Pydantic models: what the API accepts and what it returns."""

import datetime as dt
import re
from typing import Annotated, Literal

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field


def require_iso_format(value: object) -> object:
    """Allow only YYYY-MM-DD text.

    On its own, Pydantic also turns numbers such as 1765756800 (a timestamp)
    into a date, which the API must not accept.
    """
    if isinstance(value, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return value
    raise ValueError("date must use the format YYYY-MM-DD")


class RecordCreate(BaseModel):
    """Body of POST /records. There is no id: the database creates it."""

    model_config = ConfigDict(
        str_strip_whitespace=True,
        json_schema_extra={
            "example": {
                "title": "Weekly groceries",
                "amount": 45.50,
                "type": "expense",
                "date": "2026-12-15",
                "category": "food",
            }
        },
    )

    title: Annotated[str, Field(min_length=3, max_length=100)]
    # strict: only real numbers, so true or "45.50" (text) is rejected.
    amount: Annotated[float, Field(gt=0, strict=True, allow_inf_nan=False)]
    type: Literal["income", "expense"]
    date: Annotated[dt.date, BeforeValidator(require_iso_format)]
    category: Annotated[str, Field(min_length=1)]


class RecordResponse(BaseModel):
    """A saved record as the API returns it, including its id."""

    id: int
    title: str
    amount: float
    type: Literal["income", "expense"]
    date: dt.date
    category: str


class MessageResponse(BaseModel):
    """A short confirmation, returned after a delete."""

    message: str
