
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from exportpilot.database.models.company_contact import CompanyContact
from exportpilot.database.repositories.base_repository import BaseRepository


class CompanyContactRepository(BaseRepository[CompanyContact]):

    def __init__(self):
        super().__init__(CompanyContact)

    def get_by_company(
        self,
        db: Session,
        company_id: UUID,
    ) -> list[CompanyContact]:

        statement = select(CompanyContact).where(
            CompanyContact.company_id == company_id
        )

        return list(db.scalars(statement).all())

    def get_by_email(
        self,
        db: Session,
        email: str,
    ) -> CompanyContact | None:

        statement = select(CompanyContact).where(
            CompanyContact.business_email == email
        )

        return db.scalar(statement)

    def get_decision_makers(
        self,
        db: Session,
        company_id: UUID,
    ) -> list[CompanyContact]:

        statement = select(CompanyContact).where(
            CompanyContact.company_id == company_id,
            CompanyContact.is_decision_maker.is_(True),
        )

        return list(db.scalars(statement).all())

    def search_by_name(
        self,
        db: Session,
        name: str,
    ) -> list[CompanyContact]:

        statement = select(CompanyContact).where(
            CompanyContact.full_name.ilike(f"%{name}%")
        )

        return list(db.scalars(statement).all())
