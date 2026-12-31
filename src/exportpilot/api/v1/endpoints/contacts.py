
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from exportpilot.api.dependencies import get_db
from exportpilot.schemas.company_contact import (
    CompanyContactCreate,
    CompanyContactResponse,
)
from exportpilot.services.company_service import CompanyService

router = APIRouter(tags=["Company Contacts"])

company_service = CompanyService()


@router.post(
    "/companies/{company_id}/contacts",
    response_model=CompanyContactResponse,
    status_code=201,
)
def create_contact(
    company_id: UUID,
    payload: CompanyContactCreate,
    db: Session = Depends(get_db),
):
    try:
        contact = company_service.add_company_contact(
            db,
            company_id,
            payload.model_dump(mode="json"),
        )
        return contact

    except ValueError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc


@router.get(
    "/companies/{company_id}/contacts",
    response_model=list[CompanyContactResponse],
)
def list_company_contacts(
    company_id: UUID,
    db: Session = Depends(get_db),
):
    company = company_service.get_company(db, company_id)

    if not company:
        raise HTTPException(
            status_code=404,
            detail="Company not found",
        )

    return company_service.get_company_contacts(
        db,
        company_id,
    )
