"""Pydantic schemas for every LLM output. Enums keep the model inside the taxonomy."""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

Category = Literal["flight", "baggage", "ticket", "passenger_service", "accessibility", "out_of_scope"]
Subcategory = Literal[
    "delay", "cancellation", "denied_boarding", "downgrade", "schedule_change",
    "lost", "delayed", "damaged",
    "refund", "change_fee", "overbooking_or_booking_error", "price_dispute",
    "staff_conduct", "catering", "seating", "information_provision",
    "reduced_mobility_assistance",
    "out_of_scope",
]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="ignore")


class Classification(_Strict):
    category: Category
    subcategory: Subcategory
    carrier: Optional[str] = Field(None, description="carrier name exactly as written, or null")
    flight_number: Optional[str] = None
    flight_date: Optional[str] = Field(None, description="YYYY-MM-DD if stated, else null")
    origin: Optional[str] = None
    destination: Optional[str] = None
    delay_hours: Optional[float] = None
    what_happened: str = Field(..., description="one short Arabic sentence")
    passenger_request: Optional[str] = Field(None, description="what the passenger asks for, short Arabic")
    care_not_provided: bool = Field(False, description="passenger says food/water/hotel was NOT provided")
    confidence: float = Field(..., ge=0, le=1)


class ArticleChoice(_Strict):
    article_ids: list[str] = Field(..., description="ids chosen ONLY from the provided list")
    reason_ar: str = Field(..., description="one Arabic sentence")
    confidence: float = Field(..., ge=0, le=1)


class DraftReply(_Strict):
    reply_ar: str
