from typing import Literal, Annotated
from pydantic import BaseModel, ConfigDict, StringConstraints, Field, field_validator

class TicketInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    text: Annotated[str, StringConstraints(strict=True, min_length=1, max_length=2000)]

    @field_validator("text")
    @classmethod
    def not_blank(cls, value):
        if not value.strip():
            raise ValueError("Text must not be blank")
        return value.strip()

class TicketOutput(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    category: Literal['billing', 'bug', 'feature', 'other']
    urgency: Literal['low', 'normal', 'high']
    confidence: Annotated[float, Field(ge=0, le=1, allow_inf_nan=False)]
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=240)]
