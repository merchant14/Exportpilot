
from typing import Annotated, Any, Literal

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


WebsiteType = Literal[
    "company_website",
    "business_directory",
    "association_directory",
    "article_or_news",
    "irrelevant",
    "unknown",
]


class WebsiteResearchRequest(BaseModel):
    urls: list[Annotated[str, StringConstraints(min_length=1, max_length=2048)]] = Field(
        min_length=1,
        max_length=50,
    )
    max_profiles_per_directory: int = Field(default=10, ge=0, le=50)


class WebsiteClassification(BaseModel):
    website_type: WebsiteType
    confidence: float = Field(ge=0, le=1)


class ResearchedPage(BaseModel):
    url: str
    title: str
    markdown: str
    metadata: dict[str, Any] = Field(default_factory=dict)
    classification: WebsiteClassification


class ResearchedCompany(BaseModel):
    company_name: str = Field(min_length=1, max_length=255)
    website: str | None = None
    location: str | None = None
    products_services: str | None = None
    description: str | None = None
    source_url: str
    source_type: WebsiteType
    extraction_confidence: float = Field(ge=0, le=1)
    verification_status: Literal["unverified"] = "unverified"


class FailedResearchURL(BaseModel):
    url: str
    error: str


class WebsiteResearchResponse(BaseModel):
    status: Literal[
        "research_completed",
        "partial_research_completed",
        "research_failed",
    ]
    pages: list[ResearchedPage]
    companies: list[ResearchedCompany]
    failed_urls: list[FailedResearchURL]


class SearchQueryOutput(BaseModel):
    queries: list[str] = Field(
        min_length=8,
        max_length=12,
        description="Relevant business discovery search queries."
    )