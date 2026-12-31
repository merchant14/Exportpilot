
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from exportpilot.api.dependencies import get_db
from exportpilot.schemas.company import (
    CompanyCreate,
    CompanyResponse,
)
from exportpilot.services.company_service import CompanyService

router = APIRouter(prefix="/companies", tags=["Companies"])

company_service = CompanyService()


@router.post("/", response_model=CompanyResponse, status_code=201)
def create_company(
    payload: CompanyCreate,
    db: Session = Depends(get_db),
):
    try:
        company = company_service.create_company(
            db,
            payload.model_dump(mode="json"),
        )
        return company

    except ValueError as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc),
        ) from exc


@router.get("/", response_model=list[CompanyResponse])
def list_companies(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    return company_service.list_companies(
        db,
        limit=limit,
        offset=offset,
    )


@router.get("/search", response_model=list[CompanyResponse])
def search_companies(
    name: str = Query(min_length=2),
    db: Session = Depends(get_db),
):
    return company_service.search_companies(db, name)


@router.get("/{company_id}", response_model=CompanyResponse)
def get_company(
    company_id: UUID,
    db: Session = Depends(get_db),
):
    company = company_service.get_company(db, company_id)

    if not company:
        raise HTTPException(
            status_code=404,
            detail="Company not found",
        )

    return company
