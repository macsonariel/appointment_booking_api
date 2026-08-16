from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field, model_validator
from models import BookingStatus

class ServiceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    duration_minutes: int = Field(gt=0, le=480)

class ServiceRead(ServiceCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int

class StaffCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)

class StaffRead(StaffCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int

class AvailabilityCreate(BaseModel):
    starts_at: datetime
    ends_at: datetime

    @model_validator(mode="after")
    def validate_time_range(self):
        if self.ends_at <= self.starts_at:
            raise ValueError("ends_at must be greater than starts_at")

        return self

class AvailabilityRead(AvailabilityCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    staff_id: int

class BookingCreate(BaseModel):
    customer_name: str = Field(min_length=1, max_length=100)
    customer_email: str = Field(min_length=3, max_length=255)
    staff_id: int = Field(gt=0)
    service_id: int = Field(gt=0)
    starts_at: datetime

class BookingRead(BookingCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ends_at: datetime
    status: BookingStatus