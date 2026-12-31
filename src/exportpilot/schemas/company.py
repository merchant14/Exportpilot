
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class CompanyBase(BaseModel):
    company_name: str = Field(min_length=2, max_length=255)

    website: HttpUrl | None = None

    country: str | None = Field(default=None, max_length=100)
    city: str | None = Field(default=None, max_length=100)
    address: str | None = None

    industry: str | None = Field(default=None, max_length=150)
    buyer_type: str | None = Field(default=None, max_length=100)

    products_handled: str | None = None
    description: str | None = None


class CompanyCreate(CompanyBase):
    pass


class CompanyUpdate(BaseModel):
    company_name: str | None = Field(default=None, min_length=2, max_length=255)
    website: HttpUrl | None = None
    country: str | None = None
    city: str | None = None
    address: str | None = None
    industry: str | None = None
    buyer_type: str | None = None
    products_handled: str | None = None
    description: str | None = None


class CompanyResponse(CompanyBase):
    id: UUID
    qualification_status: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
