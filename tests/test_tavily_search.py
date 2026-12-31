from unittest.mock import patch

from exportpilot.agents.buyer_discovery.nodes import search_businesses
from exportpilot.connectors.search.tavily import (
    TavilySearchError,
    tavily_search,
)


@patch("exportpilot.connectors.search.tavily.settings")
@patch("exportpilot.connectors.search.tavily.TavilyClient")
def test_tavily_connector_success(mock_client, mock_settings):
    mock_settings.tavily_api_key = "test-key"
    mock_client.return_value.search.return_value = {
        "results": [{"title": "Example", "url": "https://example.com"}],
    }

    result = tavily_search("coffee importers", max_results=5)

    assert result["results"][0]["title"] == "Example"
    mock_client.assert_called_once_with(api_key="test-key")
    mock_client.return_value.search.assert_called_once_with(
        query="coffee importers",
        max_results=5,
    )


@patch("exportpilot.connectors.search.tavily.settings")
@patch("exportpilot.connectors.search.tavily.TavilyClient")
def test_tavily_connector_missing_key(mock_client, mock_settings):
    mock_settings.tavily_api_key = ""

    try:
        tavily_search("coffee importers")
    except TavilySearchError as exc:
        assert "API key" in str(exc)
    else:
        raise AssertionError("TavilySearchError was not raised")

    mock_client.assert_not_called()


@patch("exportpilot.connectors.search.tavily.settings")
@patch("exportpilot.connectors.search.tavily.TavilyClient")
def test_tavily_connector_provider_failure(mock_client, mock_settings):
    mock_settings.tavily_api_key = "test-key"
    mock_client.return_value.search.side_effect = RuntimeError("provider unavailable")

    try:
        tavily_search("coffee importers")
    except TavilySearchError as exc:
        assert "provider" in str(exc).lower()
    else:
        raise AssertionError("TavilySearchError was not raised")


@patch("exportpilot.agents.buyer_discovery.nodes.tavily_search")
def test_search_businesses_success(mock_search):
    mock_search.return_value = {
        "results": [
            {
                "title": "Kenya Equipment",
                "url": "https://example.com/equipment",
                "content": "Agricultural equipment supplier",
                "score": 0.91,
            }
        ]
    }

    result = search_businesses({
        "search_queries": ["Agricultural machinery distributors in Kenya"],
        "max_results_per_query": 10,
    })

    assert result["status"] == "search_completed"
    assert result["total_results"] == 1
    assert result["raw_search_results"][0]["url"] == "https://example.com/equipment"


@patch("exportpilot.agents.buyer_discovery.nodes.tavily_search")
def test_search_businesses_multiple_queries(mock_search):
    mock_search.side_effect = [
        {"results": [{"title": "Kenya", "url": "https://example.com/kenya"}]},
        {"results": [{"title": "Tanzania", "url": "https://example.com/tanzania"}]},
    ]

    result = search_businesses({
        "search_queries": ["Kenya distributors", "Tanzania wholesalers"],
    })

    assert result["total_results"] == 2
    assert mock_search.call_count == 2


@patch("exportpilot.agents.buyer_discovery.nodes.tavily_search")
def test_search_businesses_removes_duplicate_urls(mock_search):
    mock_search.side_effect = [
        {"results": [{"title": "First", "url": "https://example.com/product"}]},
        {"results": [{"title": "Duplicate", "url": "https://EXAMPLE.com/product"}]},
    ]

    result = search_businesses({
        "search_queries": ["First query", "Second query"],
    })

    assert result["total_results"] == 1
    assert result["raw_search_results"][0]["title"] == "First"


def test_search_businesses_empty_queries():
    result = search_businesses({"search_queries": []})

    assert result["status"] == "search_failed"
    assert result["total_results"] == 0
    assert "No search queries" in result["errors"][0]


@patch("exportpilot.agents.buyer_discovery.nodes.tavily_search")
def test_search_businesses_missing_api_key(mock_search):
    mock_search.side_effect = TavilySearchError("Tavily API key is not configured")

    result = search_businesses({
        "search_queries": ["Coffee importers"],
    })

    assert result["status"] == "search_failed"
    assert result["total_results"] == 0


@patch("exportpilot.agents.buyer_discovery.nodes.tavily_search")
def test_search_businesses_provider_failure(mock_search):
    mock_search.side_effect = TavilySearchError("Tavily search provider request failed")

    result = search_businesses({
        "search_queries": ["Coffee importers"],
    })

    assert result["status"] == "search_failed"
    assert "Coffee importers" in result["errors"][0]


@patch("exportpilot.agents.buyer_discovery.nodes.tavily_search")
def test_search_businesses_partial_failure(mock_search):
    def search(query, max_results):
        if query == "Kenya distributors":
            return {
                "results": [
                    {"title": "Kenya", "url": "https://example.com/kenya"},
                ]
            }
        raise TavilySearchError("Tavily search provider request failed")

    mock_search.side_effect = search

    result = search_businesses({
        "search_queries": ["Kenya distributors", "Tanzania wholesalers"],
    })

    assert result["status"] == "partial_search_completed"
    assert result["total_results"] == 1
    assert len(result["errors"]) == 1
    assert "Tanzania wholesalers" in result["errors"][0]
