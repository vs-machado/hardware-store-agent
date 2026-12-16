"""Define the counter chat contract independently of the generation provider."""

from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

Question = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)
]


class ChatTurn(BaseModel):
    """Supply prior conversation as unverified context."""

    question: Question
    answer: Annotated[str, StringConstraints(max_length=4000)]


class ChatRequest(BaseModel):
    """Accept a bounded question and up to ten prior turns."""

    question: Question
    history: list[ChatTurn] = Field(default_factory=list, max_length=10)


class ChatProduct(BaseModel):
    """Serialize ERP prices and quantities as decimal strings."""

    code: str
    name: str
    price: Decimal
    quantity: Decimal = Field(gt=0)
    unit: str | None


class ChatResponse(BaseModel):
    """Return up to five eligible products with an inventory date when available."""

    action: Literal["show", "clarify", "no_match"]
    answer: str
    products: list[ChatProduct] = Field(default_factory=list, max_length=5)
    snapshot_date: date | None = None
