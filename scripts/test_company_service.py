
from exportpilot.core.database import SessionLocal
from exportpilot.services.company_service import CompanyService


def main():
    service = CompanyService()

    website = "https://demo-imports.example"

    with SessionLocal() as db:
        company = service.company_repository.get_by_website(
            db,
            website,
        )
        db.commit()

        if company:
            print("Company already exists:", company.company_name)
        else:
            company = service.create_company(
                db,
                {
                    "company_name": "ExportPilot Demo Imports",
                    "website": website,
                    "country": "Kenya",
                    "city": "Nairobi",
                    "industry": "Agriculture",
                    "buyer_type": "Importer",
                },
            )
            print("Company created:", company.company_name)

        company_id = company.id
        contacts = service.contact_repository.get_by_company(
            db,
            company_id,
        )
        db.commit()

        if contacts:
            print("Contact already exists:", contacts[0].full_name)
        else:
            contact = service.add_company_contact(
                db,
                company_id,
                {
                    "full_name": "Demo Procurement Manager",
                    "designation": "Procurement Manager",
                    "business_email": "demo@example.com",
                },
            )
            print("Contact created:", contact.full_name)


if __name__ == "__main__":
    main()
