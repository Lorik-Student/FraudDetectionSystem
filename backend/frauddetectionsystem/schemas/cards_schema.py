from typing import Literal

from pydantic import BaseModel, Field


class CardReport(BaseModel):
    card_id: str = Field(pattern=r"^card_[a-f0-9]{64}$")
    reason: Literal["stolen", "lost", "compromised"]
    note: str | None = Field(default=None, max_length=300)
