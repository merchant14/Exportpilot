from types import SimpleNamespace
from unittest.mock import Mock, patch

from exportpilot.agents.buyer_discovery.nodes import generate_search_queries
from exportpilot.agents.buyer_discovery.schemas import SearchQueryOutput


def buyer_state():
    return {
        "business_name": "Atlas Foods",
        "product": "organic coffee",
        "products_services": "organic coffee",
        "business_description": "Exporter of specialty coffee",
        "target_countries": ["Germany", "France"],
        "target_cities": ["Berlin", "Hamburg", "Paris"],
        "target_industries": ["Retail", "Food service"],
        "buyer_types": ["Importer", "Distributor"],
        "keywords": ["fair trade", "specialty"],
    }


@patch("exportpilot.agents.buyer_discovery.nodes.settings")
@patch("exportpilot.agents.buyer_discovery.nodes.ChatGoogleGenerativeAI")
def test_generate_search_queries_updates_state(mock_chat, mock_settings):
    mock_settings.google_api_key = "test-key"
    mock_settings.gemini_model = "gemini-test"

    queries = [f"coffee importer in Germany {index}" for index in range(8)]
    mock_llm = Mock()
    structured_llm = Mock()
    structured_llm.invoke.return_value = SearchQueryOutput(queries=queries)
    mock_llm.with_structured_output.return_value = structured_llm
    mock_chat.return_value = mock_llm

    result = generate_search_queries(buyer_state())

    assert result["search_queries"] == queries
    assert result["status"] == "search_queries_generated"
    mock_chat.assert_called_once_with(
        model="gemini-test",
        temperature=0.2,
        api_key="test-key",
    )
    mock_llm.with_structured_output.assert_called_once_with(SearchQueryOutput)


@patch("exportpilot.agents.buyer_discovery.nodes.settings")
@patch("exportpilot.agents.buyer_discovery.nodes.ChatGoogleGenerativeAI")
def test_generate_search_queries_handles_api_error(mock_chat, mock_settings):
    mock_settings.google_api_key = "test-key"
    mock_settings.gemini_model = "gemini-test"

    mock_llm = Mock()
    mock_llm.with_structured_output.return_value.invoke.side_effect = RuntimeError("API unavailable")
    mock_chat.return_value = mock_llm

    result = generate_search_queries(buyer_state())

    assert result["search_queries"] == []
    assert result["status"] == "query_generation_failed"
    assert len(result["errors"]) == 1
    assert "API unavailable" in result["errors"][0]


@patch("exportpilot.agents.buyer_discovery.nodes.settings")
@patch("exportpilot.agents.buyer_discovery.nodes.ChatGoogleGenerativeAI")
def test_generate_search_queries_handles_invalid_response(mock_chat, mock_settings):
    mock_settings.google_api_key = "test-key"
    mock_settings.gemini_model = "gemini-test"

    mock_llm = Mock()
    structured_llm = Mock()
    structured_llm.invoke.return_value = SimpleNamespace(queries=["too few"])
    mock_llm.with_structured_output.return_value = structured_llm
    mock_chat.return_value = mock_llm

    result = generate_search_queries(buyer_state())

    assert result["search_queries"] == []
    assert result["status"] == "query_generation_failed"
    assert "Invalid Gemini" in result["errors"][0]


@patch("exportpilot.agents.buyer_discovery.nodes.ChatGoogleGenerativeAI")
def test_generate_search_queries_handles_missing_input(mock_chat):
    result = generate_search_queries({"target_countries": ["Germany"]})

    assert result["search_queries"] == []
    assert result["status"] == "query_generation_failed"
    assert "product" in result["errors"][0].lower()
    mock_chat.assert_not_called()
