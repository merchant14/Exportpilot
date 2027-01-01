import logging

from fastapi import APIRouter, HTTPException

from exportpilot.agents.buyer_discovery.nodes import (
    generate_search_queries,
    search_businesses,
)
from exportpilot.agents.buyer_discovery.schemas import (
    GenerateSearchQueriesRequest,
    GenerateSearchQueriesResponse,
    SearchBusinessRequest,
    SearchBusinessResponse,
    WebsiteResearchRequest,
    WebsiteResearchResponse,
)
from exportpilot.services.website_research import research_websites

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/buyer-discovery",
    tags=["Buyer Discovery"],
)


@router.post(
    "/generate-queries",
    response_model=GenerateSearchQueriesResponse,
)
def generate_buyer_search_queries(
    payload: GenerateSearchQueriesRequest,
) -> GenerateSearchQueriesResponse:
    state = {
        "business_name": payload.business_name or "",
        "products_services": payload.products_services,
        "business_description": payload.business_description or "",
        "target_countries": payload.target_countries,
        "target_cities": payload.target_cities,
        "target_industries": payload.target_industries,
        "buyer_types": payload.buyer_types,
        "keywords": payload.keywords,
        "product": payload.products_services,
    }

    try:
        result = generate_search_queries(state)
    except Exception as exc:
        logger.exception("Unexpected error in generate-queries endpoint")
        raise HTTPException(
            status_code=500,
            detail="Unexpected internal error while generating search queries.",
        ) from exc

    if result.get("status") != "search_queries_generated":
        logger.warning(
            "Buyer query generation failed with status=%s",
            result.get("status"),
        )
        raise HTTPException(
            status_code=503,
            detail="Search query generation is currently unavailable.",
        )

    return GenerateSearchQueriesResponse(
        status=result["status"],
        search_queries=result.get("search_queries", []),
    )


@router.post(
    "/search",
    response_model=SearchBusinessResponse,
)
def search_buyer_businesses(payload: SearchBusinessRequest) -> SearchBusinessResponse:
    state = {
        "search_queries": payload.search_queries,
        "max_results_per_query": payload.max_results_per_query,
    }

    try:
        result = search_businesses(state)
    except Exception as exc:
        logger.exception("Unexpected error in buyer search endpoint")
        raise HTTPException(
            status_code=500,
            detail="Unexpected internal error while searching for businesses.",
        ) from exc

    if result.get("status") == "search_failed":
        raise HTTPException(
            status_code=503,
            detail="Web search is currently unavailable.",
        )

    return SearchBusinessResponse(
        status=result["status"],
        total_results=result["total_results"],
        raw_search_results=result["raw_search_results"],
    )


@router.post(
    "/research",
    response_model=WebsiteResearchResponse,
)
def research_buyer_websites(
    payload: WebsiteResearchRequest,
) -> WebsiteResearchResponse:
    try:
        result = research_websites(
            payload.urls,
            max_profiles_per_directory=payload.max_profiles_per_directory,
        )
    except Exception as exc:
        logger.exception("Unexpected error in buyer website research endpoint")
        raise HTTPException(
            status_code=500,
            detail="Unexpected internal error while researching websites.",
        ) from exc

    return WebsiteResearchResponse.model_validate(result)
