
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

ShortText = Annotated[str, StringConstraints(min_length=1, max_length=200)]
ProductText = Annotated[str, StringConstraints(min_length=2, max_length=500)]
DescriptionText = Annotated[str, StringConstraints(max_length=2000)]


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


class GenerateSearchQueriesRequest(BaseModel):
    business_name: ShortText | None = None
    products_services: ProductText
    business_description: DescriptionText | None = None
    target_countries: list[ShortText] = Field(min_length=1, max_length=50)
    target_cities: list[ShortText] = Field(default_factory=list, max_length=100)
    target_industries: list[ShortText] = Field(default_factory=list, max_length=100)
    buyer_types: list[ShortText] = Field(default_factory=list, max_length=100)
    keywords: list[ShortText] = Field(default_factory=list, max_length=100)


class GenerateSearchQueriesResponse(BaseModel):
    status: str
    search_queries: list[str]


class SearchBusinessRequest(BaseModel):
    search_queries: list[ShortText] = Field(min_length=1, max_length=50)
    max_results_per_query: int = Field(default=10, ge=1, le=100)


class SearchResult(BaseModel):
    title: str = Field(min_length=1, max_length=1000)
    url: str = Field(min_length=1, max_length=2048)
    content: str = Field(default="", max_length=10000)
    score: float | None = None
    search_query: str = Field(min_length=1, max_length=500)


class SearchBusinessResponse(BaseModel):
    status: str
    total_results: int
    raw_search_results: list[SearchResult]


class SearchQueryOutput(BaseModel):
    queries: list[str] = Field(
        min_length=8,
        max_length=12,
        description="Relevant business discovery search queries."
    )