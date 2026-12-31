
from pydantic import BaseModel, Field


class BuyerDiscoveryRequest(BaseModel):

    product: str = Field(
        min_length=2,
        max_length=200,
    )

    target_countries: list[str] = Field(
        min_length=1,
    )

    buyer_types: list[str] = Field(
        default_factory=lambda: [
            "Importer",
            "Distributor",
            "Wholesaler",
        ]
    )

    keywords: list[str] = Field(
        default_factory=list,
    )

    max_results_per_query: int = Field(
        default=10,
        ge=1,
        le=100,
    )
