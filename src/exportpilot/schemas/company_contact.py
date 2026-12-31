
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, HttpUrl


class CompanyContactBase(BaseModel):
    full_name: str | None = Field(default=None, max_length=255)

    designation: str | None = Field(default=None, max_length=150)
    department: str | None = Field(default=None, max_length=100)

    business_email: EmailStr | None = None
    phone_number: str | None = Field(default=None, max_length=50)

    linkedin_url: HttpUrl | None = None

    is_decision_maker: bool = False


class CompanyContactCreate(CompanyContactBase):
    pass


class CompanyContactUpdate(BaseModel):
    full_name: str | None = None
    designation: str | None = None
    department: str | None = None
    business_email: EmailStr | None = None
    phone_number: str | None = None
    linkedin_url: HttpUrl | None = None
    is_decision_maker: bool | None = None


class CompanyContactResponse(CompanyContactBase):
    id: UUID
    company_id: UUID
    verification_status: str
    source_url: str | None
    discovered_at: datetime

    model_config = ConfigDict(from_attributes=True)
