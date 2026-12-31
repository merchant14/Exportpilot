from unittest.mock import patch

from fastapi.testclient import TestClient

from exportpilot.main import app

client = TestClient(app)


def valid_payload():
    return {
        "business_name": "Atlas Foods",
        "products_services": "organic coffee",
        "business_description": "Exporter of specialty coffee",
        "target_countries": ["Germany", "France"],
        "target_cities": ["Berlin", "Hamburg", "Paris"],
        "target_industries": ["Retail", "Food service"],
        "buyer_types": ["Importer", "Distributor"],
        "keywords": ["fair trade", "specialty"],
    }


@patch("exportpilot.api.v1.endpoints.buyer_discovery.generate_search_queries")
def test_generate_queries_success(mock_generate):
    mock_generate.return_value = {
        "status": "search_queries_generated",
        "search_queries": [
            "Berlin specialty coffee importers",
            "Hamburg organic coffee distributors",
        ],
    }

    response = client.post(
        "/api/v1/buyer-discovery/generate-queries",
        json=valid_payload(),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "search_queries_generated"
    assert len(response.json()["search_queries"]) == 2
    state = mock_generate.call_args.args[0]
    assert state["product"] == "organic coffee"
    assert state["target_countries"] == ["Germany", "France"]


def test_generate_queries_missing_product():
    payload = valid_payload()
    del payload["products_services"]

    response = client.post(
        "/api/v1/buyer-discovery/generate-queries",
        json=payload,
    )

    assert response.status_code == 422


def test_generate_queries_missing_target_countries():
    payload = valid_payload()
    del payload["target_countries"]

    response = client.post(
        "/api/v1/buyer-discovery/generate-queries",
        json=payload,
    )

    assert response.status_code == 422


def test_generate_queries_invalid_request_data():
    payload = valid_payload()
    payload["products_services"] = "x"
    payload["target_countries"] = []

    response = client.post(
        "/api/v1/buyer-discovery/generate-queries",
        json=payload,
    )

    assert response.status_code == 422


@patch("exportpilot.api.v1.endpoints.buyer_discovery.generate_search_queries")
def test_generate_queries_llm_generation_failure(mock_generate):
    mock_generate.return_value = {
        "status": "query_generation_failed",
        "search_queries": [],
        "errors": ["Gemini search query generation failed"],
    }

    response = client.post(
        "/api/v1/buyer-discovery/generate-queries",
        json=valid_payload(),
    )

    assert response.status_code == 503
    assert "unavailable" in response.json()["detail"].lower()
