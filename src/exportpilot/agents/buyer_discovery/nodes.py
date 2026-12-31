import logging
import re
from difflib import SequenceMatcher
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import ValidationError

from exportpilot.agents.buyer_discovery.prompts import QUERY_GENERATION_PROMPT
from exportpilot.agents.buyer_discovery.schemas import SearchQueryOutput
from exportpilot.agents.buyer_discovery.state import BuyerDiscoveryState
from exportpilot.connectors.search.tavily import TavilySearchError, tavily_search
from exportpilot.core.config import settings

logger = logging.getLogger(__name__)


def _format_list(value: object, fallback: str = "Not specified") -> str:
    if isinstance(value, (list, tuple, set)):
        items = [str(item).strip() for item in value if str(item).strip()]
        return ", ".join(items) if items else fallback
    if isinstance(value, str) and value.strip():
        return value.strip()
    return fallback


def _normalized_query(query: str) -> str:
    query = re.sub(r"[^\w\s]", " ", query.lower())
    return " ".join(query.split())


def _deduplicate_queries(queries: list[str]) -> list[str]:
    unique: list[str] = []
    normalized: list[str] = []

    for query in queries:
        cleaned = query.strip()
        candidate = _normalized_query(cleaned)
        if not candidate:
            continue
        if any(
            candidate == existing
            or SequenceMatcher(None, candidate, existing).ratio() >= 0.88
            for existing in normalized
        ):
            continue
        unique.append(cleaned)
        normalized.append(candidate)

    return unique


def _normalized_url(url: str) -> str:
    try:
        parsed = urlsplit(url.strip())
        scheme = parsed.scheme.lower()
        host = parsed.netloc.lower()
        path = re.sub(r"/+", "/", parsed.path).rstrip("/") or "/"
        query = urlencode(sorted(parse_qsl(parsed.query, keep_blank_values=True)))
        return urlunsplit((scheme, host, path, query, ""))
    except (TypeError, ValueError):
        return url.strip().lower()


def search_businesses(state: BuyerDiscoveryState) -> dict:
    """Search for businesses sequentially using Tavily."""

    search_queries = state.get("search_queries") or []
    search_queries = list(dict.fromkeys(
        query.strip()
        for query in search_queries
        if isinstance(query, str) and query.strip()
    ))

    if not search_queries:
        return {
            "raw_search_results": [],
            "total_results": 0,
            "status": "search_failed",
            "errors": ["No search queries provided"],
        }

    max_results = state.get("max_results_per_query", 10)
    raw_results: list[dict] = []
    seen_urls: set[str] = set()
    errors: list[str] = []

    for query in search_queries:
        try:
            response = tavily_search(query, max_results=max_results)
            provider_results = response.get("results", []) if isinstance(response, dict) else []

            for item in provider_results:
                if not isinstance(item, dict):
                    continue
                url = str(item.get("url") or "").strip()
                if not url:
                    continue
                normalized_url = _normalized_url(url)
                if normalized_url in seen_urls:
                    continue
                seen_urls.add(normalized_url)

                score = item.get("score")
                if not isinstance(score, (int, float)):
                    score = None

                raw_results.append({
                    "title": str(item.get("title") or "Untitled").strip(),
                    "url": url,
                    "content": str(item.get("content") or "").strip(),
                    "score": score,
                    "search_query": query,
                })
        except TavilySearchError as exc:
            logger.warning("Tavily search failed for query %r: %s", query, exc)
            errors.append(f"Tavily search failed for query '{query}'")
        except Exception:
            logger.exception("Unexpected Tavily search error for query %r", query)
            errors.append(f"Tavily search failed for query '{query}'")

    if not raw_results and errors:
        return {
            "raw_search_results": [],
            "total_results": 0,
            "status": "search_failed",
            "errors": errors,
        }

    if errors:
        status = "partial_search_completed"
    else:
        status = "search_completed"

    return {
        "raw_search_results": raw_results,
        "total_results": len(raw_results),
        "status": status,
        "errors": errors,
    }


def generate_search_queries(state: BuyerDiscoveryState) -> dict:
    """Generate B2B search queries for buyer discovery."""

    product = (
        state.get("product")
        or state.get("products_services")
        or ""
    )
    target_countries = state.get("target_countries") or []

    if not str(product).strip():
        return {
            "search_queries": [],
            "errors": ["Missing required business input: product or products/services"],
            "status": "query_generation_failed",
        }

    if not target_countries:
        return {
            "search_queries": [],
            "errors": ["Missing required business input: target_countries"],
            "status": "query_generation_failed",
        }

    if not settings.google_api_key:
        logger.error("Buyer search query generation failed: Gemini API key is missing")
        return {
            "search_queries": [],
            "errors": ["Gemini API key is not configured"],
            "status": "query_generation_failed",
        }

    prompt = QUERY_GENERATION_PROMPT.format(
        business_name=_format_list(state.get("business_name")),
        products_services=_format_list(product),
        business_description=_format_list(state.get("business_description")),
        target_industries=_format_list(state.get("target_industries")),
        customer_types=_format_list(state.get("buyer_types")),
        target_country=_format_list(target_countries),
        target_cities=_format_list(state.get("target_cities")),
        keywords=_format_list(state.get("keywords")),
    )

    try:
        model = settings.gemini_model.strip() or "gemini-2.5-flash-lite"
        llm = ChatGoogleGenerativeAI(
            model=model,
            temperature=0.2,
            api_key=settings.google_api_key,
        )
        structured_llm = llm.with_structured_output(SearchQueryOutput)
        response = structured_llm.invoke(prompt)

        if isinstance(response, SearchQueryOutput):
            output = response
        elif isinstance(response, dict):
            output = SearchQueryOutput.model_validate(response)
        else:
            output = SearchQueryOutput.model_validate(
                {"queries": getattr(response, "queries", None)}
            )

        queries = _deduplicate_queries(
            query.strip()
            for query in output.queries
            if isinstance(query, str) and query.strip()
        )

        if not 8 <= len(queries) <= 12:
            logger.warning(
                "Buyer search query generation returned %d valid queries",
                len(queries),
            )
            raise ValueError(
                f"Gemini returned {len(queries)} valid queries; expected 8 to 12"
            )

        logger.info(
            "Buyer search query generation succeeded with %d queries",
            len(queries),
        )
        return {
            "search_queries": queries,
            "status": "search_queries_generated",
        }
    except (ValidationError, ValueError, AttributeError, TypeError) as exc:
        logger.warning("Invalid Gemini search query response: %s", exc)
        return {
            "search_queries": [],
            "errors": [f"Invalid Gemini search query response: {exc}"],
            "status": "query_generation_failed",
        }
    except Exception as exc:
        logger.exception("Gemini search query generation provider error")
        return {
            "search_queries": [],
            "errors": [f"Gemini search query generation failed: {exc}"],
            "status": "query_generation_failed",
        }