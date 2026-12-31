from tavily import TavilyClient

from exportpilot.core.config import settings


class TavilySearchError(RuntimeError):
    pass


def tavily_search(query: str, max_results: int = 10) -> dict:
    if not settings.tavily_api_key:
        raise TavilySearchError("Tavily API key is not configured")

    try:
        client = TavilyClient(api_key=settings.tavily_api_key)
        return client.search(query=query, max_results=max_results)
    except Exception as exc:
        raise TavilySearchError("Tavily search provider request failed") from exc
