
from uuid import UUID

from sqlalchemy.orm import Session

from exportpilot.database.repositories import (
    CompanyContactRepository,
    CompanyRepository,
)


class CompanyService:

    def __init__(self):
        self.company_repository = CompanyRepository()
        self.contact_repository = CompanyContactRepository()

    def create_company(
        self,
        db: Session,
        company_data: dict,
    ):
        website = company_data.get("website")

        with db.begin():
            if website:
                existing = self.company_repository.get_by_website(
                    db,
                    website,
                )

                if existing:
                    raise ValueError(
                        "Company with this website already exists"
                    )

            company = self.company_repository.create(
                db,
                company_data,
            )

        return company

    def get_company(
        self,
        db: Session,
        company_id: UUID,
    ):
        return self.company_repository.get_by_id(
            db,
            company_id,
        )

    def list_companies(
        self,
        db: Session,
        limit: int = 50,
        offset: int = 0,
    ):
        return self.company_repository.get_all(
            db,
            limit=limit,
            offset=offset,
        )

    def search_companies(
        self,
        db: Session,
        name: str,
    ):
        return self.company_repository.search_by_name(
            db,
            name,
        )

    def get_company_contacts(
        self,
        db: Session,
        company_id: UUID,
    ):
        return self.contact_repository.get_by_company(
            db,
            company_id,
        )

    def add_company_contact(
        self,
        db: Session,
        company_id: UUID,
        contact_data: dict,
    ):
        with db.begin():
            company = self.company_repository.get_by_id(
                db,
                company_id,
            )

            if not company:
                raise ValueError("Company not found")

            contact = self.contact_repository.create(
                db,
                {
                    **contact_data,
                    "company_id": company_id,
                },
            )

            # The repository receives company_id explicitly.
            # Ensure it is included in contact_data.
        return contact
