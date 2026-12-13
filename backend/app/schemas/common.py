from datetime import date, datetime, time, timezone
from decimal import Decimal
import re
from typing import Annotated, ClassVar
from uuid import UUID

from pydantic import AfterValidator, AwareDatetime, BaseModel, BeforeValidator, ConfigDict, Field, StrictInt, model_validator

Text150 = Annotated[str, Field(min_length=1, max_length=150)]
Text100 = Annotated[str, Field(min_length=1, max_length=100)]
Text200 = Annotated[str, Field(min_length=1, max_length=200)]
Notes = Annotated[str, Field(max_length=10000)]
Budget = Annotated[Decimal, Field(gt=0, max_digits=14, decimal_places=2, allow_inf_nan=False)]
Bedrooms = Annotated[StrictInt, Field(ge=0, le=100)]

def phone_number(value: str) -> str:
    if not re.fullmatch(r"[+0-9 ()-]+", value) or value.count("+") > 1 or ("+" in value and not value.startswith("+")):
        raise ValueError("Phone must contain 10-15 digits, optionally a leading + and separators")
    result = re.sub(r"[ ()-]", "", value)
    if not re.fullmatch(r"[+]?[1-9][0-9]{9,14}", result):
        raise ValueError("Phone must contain 10-15 digits and cannot start with zero")
    return result

Phone = Annotated[str, Field(min_length=10, max_length=40), AfterValidator(phone_number)]

def date_only(value):
    if isinstance(value, datetime) or not isinstance(value, (str, date)):
        raise ValueError("Use a calendar date in YYYY-MM-DD format")
    if isinstance(value, str) and not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("Use a calendar date in YYYY-MM-DD format")
    return value

def local_time(value):
    if isinstance(value, str):
        if not re.fullmatch(r"[0-9]{2}:[0-9]{2}(:[0-9]{2}([.][0-9]{1,6})?)?", value):
            raise ValueError("Use local Indian time HH:MM[:SS], without a timezone")
    elif not isinstance(value, time) or value.tzinfo is not None:
        raise ValueError("Use local Indian time HH:MM[:SS], without a timezone")
    return value

def aware_input(value):
    if not isinstance(value, (str, datetime)) or (isinstance(value, str) and not re.match(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T", value)):
        raise ValueError("Use an ISO 8601 datetime with an explicit timezone offset")
    return value

CalendarDate = Annotated[date, BeforeValidator(date_only)]
LocalTime = Annotated[time, BeforeValidator(local_time)]
UTCInput = Annotated[AwareDatetime, BeforeValidator(aware_input), AfterValidator(lambda value: value.astimezone(timezone.utc))]

class InputSchema(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

class PatchSchema(InputSchema):
    nonnullable: ClassVar[frozenset[str]] = frozenset()

    @model_validator(mode="before")
    @classmethod
    def reject_required_nulls(cls, values):
        if isinstance(values, dict):
            for field in cls.nonnullable:
                if field in values and values[field] is None:
                    raise ValueError(f"{field} cannot be null")
        return values

class RecordResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    created_at: datetime
    updated_at: datetime

class ErrorDetail(BaseModel):
    code: str
    message: str
    details: list[dict] = Field(default_factory=list)

class ErrorResponse(BaseModel):
    error: ErrorDetail
