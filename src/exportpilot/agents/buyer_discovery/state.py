
import operator
from typing import TypedDict, Any, Annotated


class BuyerDiscoveryState(TypedDict, total=False):

    # Search configuration (single writer)
    product: str
    target_countries: list[str]
    buyer_types: list[str]
    keywords: list[str]

    # Query generation
    search_queries: list[str]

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
