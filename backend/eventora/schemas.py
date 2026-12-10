from pydantic import BaseModel, ConfigDict, EmailStr, Field, StrictInt

class RequestModel(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)

class Register(RequestModel):
    email: EmailStr
    password: str = Field(min_length=8,max_length=128)

class Login(RequestModel):
    email: EmailStr
    password: str = Field(min_length=1,max_length=128)

from datetime import datetime
from decimal import Decimal
from typing import Annotated
from pydantic import AwareDatetime

Money = Annotated[Decimal, Field(ge=0, le=10000000, max_digits=10, decimal_places=2)]
SeatCount = Annotated[StrictInt, Field(ge=0, le=10000000)]
PositiveCount = Annotated[StrictInt, Field(ge=1, le=10000000)]

class EventDetails(RequestModel):
    event_code: str = Field(min_length=1,max_length=64,pattern=r'^[A-Za-z0-9_-]+$')
    name: str = Field(min_length=1,max_length=150)
    venue: str = Field(min_length=1,max_length=150)
    category: str = Field(min_length=1,max_length=50)
    starts_at: AwareDatetime
    ticket_price: Money

class EventInput(EventDetails):
    seats_available: SeatCount

class EventUpdate(EventDetails):
    seats_available: SeatCount | None = None

class SeatInput(RequestModel):
    seats: PositiveCount

class BookingInput(RequestModel):
    tickets: PositiveCount
