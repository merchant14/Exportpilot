import logging

from fastapi import APIRouter, HTTPException

from exportpilot.agents.buyer_discovery.nodes import generate_search_queries
from exportpilot.agents.buyer_discovery.schemas import (
    GenerateSearchQueriesRequest,
    GenerateSearchQueriesResponse,
)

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
