
from exportpilot.core.database import SessionLocal
from exportpilot.database.repositories.company_repository import (
    CompanyRepository,
)


def main():
    with SessionLocal() as db:

        company = CompanyRepository.create_company(
            db,
            {
                "company_name": "Test Agriculture Imports",
                "country": "Kenya",
                "city": "Nairobi",
                "industry": "Agriculture",
                "buyer_type": "Importer",
                "description": "Test company for ExportPilot",
            },
        )

        print("Company created:", company.company_name)

        contact = CompanyRepository.add_contact(
            db,
            company.id,
            {
                "full_name": "John Doe",
                "designation": "Procurement Manager",
                "business_email": "john@example.com",
            },
        )

        print("Contact created:", contact.full_name)


if __name__ == "__main__":
    main()
