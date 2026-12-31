
import operator
from typing import Annotated, Any, TypedDict


class BuyerDiscoveryState(TypedDict, total=False):

    # Search configuration (single writer)
    business_name: str
    business_description: str
    product: str
    products_services: str
    target_countries: list[str]
    target_cities: list[str]
    target_industries: list[str]
    buyer_types: list[str]
    keywords: list[str]

    # Query generation
    search_queries: list[str]
    max_results_per_query: int

    # Parallel search results (multiple writers)
    raw_search_results: Annotated[
        list[dict[str, Any]],
        operator.add
    ]

    # Research results
    researched_companies: Annotated[
        list[dict[str, Any]],
        operator.add
    ]

    # Qualification results
    qualified_companies: Annotated[
        list[dict[str, Any]],
        operator.add
    ]

    rejected_companies: Annotated[
        list[dict[str, Any]],
        operator.add
    ]

    # Execution tracking
    total_results: int
    total_qualified: int
    errors: Annotated[list[str], operator.add]
    status: str
