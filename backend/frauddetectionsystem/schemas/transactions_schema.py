from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
)

from .feature_schema import validate_feature_map

NonBlankString = Annotated[str, StringConstraints(min_length=1, strip_whitespace=True)]


class AlertReview(BaseModel):
    outcome: str = Field(pattern=r"^(confirmed_fraud|false_positive)$")


class RiskThresholds(BaseModel):
    review_threshold: float = Field(ge=0, lt=1, allow_inf_nan=False)
    block_threshold: float = Field(gt=0, le=1, allow_inf_nan=False)

    @model_validator(mode="after")
    def review_precedes_block(self):
        if self.review_threshold >= self.block_threshold:
            raise ValueError("review_threshold must be lower than block_threshold")
        return self


class Transaction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    account_id: NonBlankString
    amount: float = Field(gt=0, allow_inf_nan=False)
    merchant: NonBlankString
    card_id: str | None = Field(default=None, pattern=r"^card_[a-f0-9]{64}$")
    merchant_category: NonBlankString | None = None
    country_code: str | None = Field(default=None, pattern=r"^[A-Z]{2}$")
    timestamp: AwareDatetime = Field(default_factory=lambda: datetime.now(UTC))
    features: dict[str, float] | None = None

    @model_validator(mode="after")
    def features_have_expected_shape(self):
        validate_feature_map(self.features)
        return self


class TransactionEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_id: UUID
    submitted_by_user_id: UUID | None = None
    account_id: NonBlankString | None = None
    card_id: str | None = Field(default=None, pattern=r"^card_[a-f0-9]{64}$")
    amount: float = Field(ge=0, allow_inf_nan=False)
    merchant: NonBlankString | None = None
    merchant_category: NonBlankString | None = None
    country_code: str | None = Field(default=None, pattern=r"^[A-Z]{2}$")
    timestamp: AwareDatetime | None = None
    relative_time_seconds: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    features: dict[str, float] | None = None
    actual_is_fraud: bool | None = None
    is_fraud: bool | None = None
    fraud_score: float | None = Field(default=None, ge=0, le=1, allow_inf_nan=False)
    decision: str | None = Field(default=None, pattern=r"^(approve|review|block)$")
    decision_reason: str | None = None

    @model_validator(mode="after")
    def features_have_expected_shape(self):
        validate_feature_map(self.features)
        return self

    @model_validator(mode="after")
    def has_time_value(self):
        if self.timestamp is None and self.relative_time_seconds is None:
            raise ValueError("timestamp or relative_time_seconds is required")
        return self
