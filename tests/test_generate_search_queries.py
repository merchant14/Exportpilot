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

    queries = [
        "Berlin specialty coffee importers",
        "Hamburg coffee distributors",
        "Paris food service coffee buyers",
        "Germany organic coffee wholesalers",
        "France specialty coffee retailers",
        "Berlin fair trade coffee dealers",
        "Hamburg hotel coffee suppliers",
        "Paris organic coffee cafes",
    ]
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


@patch("exportpilot.agents.buyer_discovery.nodes.settings")
@patch("exportpilot.agents.buyer_discovery.nodes.ChatGoogleGenerativeAI")
def test_generate_search_queries_handles_missing_api_key(mock_chat, mock_settings):
    mock_settings.google_api_key = ""

    result = generate_search_queries(buyer_state())

    assert result["search_queries"] == []
    assert result["status"] == "query_generation_failed"
    assert "API key" in result["errors"][0]
    mock_chat.assert_not_called()


@patch("exportpilot.agents.buyer_discovery.nodes.settings")
@patch("exportpilot.agents.buyer_discovery.nodes.ChatGoogleGenerativeAI")
def test_generate_search_queries_uses_default_model(mock_chat, mock_settings):
    mock_settings.google_api_key = "test-key"
    mock_settings.gemini_model = ""

    queries = [
        "Berlin specialty coffee importers",
        "Hamburg coffee distributors",
        "Paris food service coffee buyers",
        "Germany organic coffee wholesalers",
        "France specialty coffee retailers",
        "Berlin fair trade coffee dealers",
        "Hamburg hotel coffee suppliers",
        "Paris organic coffee cafes",
    ]
    mock_llm = Mock()
    structured_llm = Mock()
    structured_llm.invoke.return_value = SearchQueryOutput(queries=queries)
    mock_llm.with_structured_output.return_value = structured_llm
    mock_chat.return_value = mock_llm

    result = generate_search_queries(buyer_state())

    assert result["status"] == "search_queries_generated"
    mock_chat.assert_called_once_with(
        model="gemini-2.5-flash-lite",
        temperature=0.2,
        api_key="test-key",
    )


@patch("exportpilot.agents.buyer_discovery.nodes.settings")
@patch("exportpilot.agents.buyer_discovery.nodes.ChatGoogleGenerativeAI")
def test_generate_search_queries_removes_duplicate_queries(mock_chat, mock_settings):
    mock_settings.google_api_key = "test-key"
    mock_settings.gemini_model = "gemini-test"

    queries = [
        "Berlin specialty coffee importers",
        "Berlin specialty coffee importer",
        "Hamburg coffee distributors",
        "Paris food service buyers",
        "Germany organic coffee wholesalers",
        "France organic coffee retailers",
        "Berlin fair trade coffee dealers",
        "Hamburg specialty coffee buyers",
        "Berlin organic coffee retailers",
    ]
    mock_llm = Mock()
    structured_llm = Mock()
    structured_llm.invoke.return_value = SearchQueryOutput(queries=queries)
    mock_llm.with_structured_output.return_value = structured_llm
    mock_chat.return_value = mock_llm

    result = generate_search_queries(buyer_state())

    assert len(result["search_queries"]) == 8
    assert result["search_queries"][0] == "Berlin specialty coffee importers"
    assert "Berlin specialty coffee importer" not in result["search_queries"]
