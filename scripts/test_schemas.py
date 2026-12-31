
from exportpilot.schemas import (
    CompanyCreate,
    CompanyContactCreate,
)


company = CompanyCreate(
    company_name="ABC Agriculture Imports",
    website="https://example.com",
    country="Kenya",
    city="Nairobi",
    buyer_type="Importer",
)

contact = CompanyContactCreate(
    full_name="John Doe",
    designation="Procurement Manager",
    business_email="john@example.com",
)

print("Company schema:", company.model_dump())
print("Contact schema:", contact.model_dump())

print("All schemas validated successfully!")
