
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from exportpilot.database.models.company import Company
from exportpilot.database.models.company_contact import CompanyContact
from exportpilot.database.repositories.base_repository import BaseRepository


class CompanyRepository(BaseRepository[Company]):

    def __init__(self):
        super().__init__(Company)

    @staticmethod
    def create_company(
        db: Session,
        company_data: dict,
    ) -> Company:
        company = Company(**company_data)

        db.add(company)
        db.commit()
        db.refresh(company)

        return company

    @staticmethod
    def get_company(
        db: Session,
        company_id: UUID,
    ) -> Company | None:
        statement = select(Company).where(
            Company.id == company_id
        )

        return db.scalar(statement)

    @staticmethod
    def get_company_by_website(
        db: Session,
        website: str,
    ) -> Company | None:
        statement = select(Company).where(
            Company.website == website
        )

        return db.scalar(statement)

    @staticmethod
    def list_companies(
        db: Session,
        limit: int = 50,
    ) -> list[Company]:
        statement = select(Company).limit(limit)

        return list(db.scalars(statement).all())

    @staticmethod
    def add_contact(
        db: Session,
        company_id: UUID,
        contact_data: dict,
    ) -> CompanyContact:
        contact = CompanyContact(
            company_id=company_id,
            **contact_data,
        )

        db.add(contact)
        db.commit()
        db.refresh(contact)

        return contact

    def get_by_website(
        self,
        db: Session,
        website: str,
    ) -> Company | None:
        statement = select(Company).where(
            Company.website == website
        )
        return db.scalar(statement)

    def search_by_name(
        self,
        db: Session,
        name: str,
    ) -> list[Company]:
        statement = select(Company).where(
            Company.company_name.ilike(f"%{name}%")
        )
        return list(db.scalars(statement).all())

