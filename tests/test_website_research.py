from unittest.mock import patch

from fastapi.testclient import TestClient

from exportpilot.connectors.scraping.firecrawl import (
    FirecrawlScrapeError,
    ScrapedPage,
    scrape_website,
)
from exportpilot.main import app
from exportpilot.services.website_research import classify_page, research_websites

client = TestClient(app)


def page(url, title, markdown, metadata=None):
    return ScrapedPage(
        url=url,
        title=title,
        markdown=markdown,
        metadata=metadata or {},
    )


@patch("exportpilot.services.website_research.scrape_website")
def test_research_extracts_a_company_website(mock_scrape):
    mock_scrape.return_value = page(
        "https://acme.example",
        "Acme Foods",
        "# Acme Foods\n\nWe are a specialty coffee supplier.\n"
        "Location: Berlin, Germany\n\n## Products\nOrganic coffee",
        {"description": "Coffee exporter", "og:url": "https://acme.example"},
    )

    result = research_websites(["https://acme.example"])

    assert result["status"] == "research_completed"
    assert result["pages"][0]["classification"]["website_type"] == "company_website"
    company = result["companies"][0]
    assert company["company_name"] == "Acme Foods"
    assert company["website"] == "https://acme.example"
    assert company["location"] == "Berlin, Germany"
    assert company["products_services"] == "Organic coffee"
    assert company["verification_status"] == "unverified"


@patch("exportpilot.services.website_research.scrape_website")
def test_business_directory_researches_limited_profiles(mock_scrape):
    directory = page(
        "https://directory.example/coffee",
        "Coffee suppliers",
        "# Coffee supplier business directory\n\n"
        "* [Acme Beans](https://directory.example/members/acme) - Berlin coffee roaster\n"
        "* [Best Coffee](https://directory.example/members/best) - Hamburg importer",
    )
    profile = page(
        "https://directory.example/members/acme",
        "Acme Beans profile",
        "# Acme Beans\n\nSpecialty coffee roaster.\nLocation: Berlin",
    )
    mock_scrape.side_effect = [directory, profile]

    result = research_websites(
        ["https://directory.example/coffee"],
        max_profiles_per_directory=1,
    )

    assert result["status"] == "research_completed"
    assert [item["classification"]["website_type"] for item in result["pages"]] == [
        "business_directory",
        "company_website",
    ]
    assert {company["company_name"] for company in result["companies"]} == {
        "Acme Beans",
        "Best Coffee",
    }
    acme = next(item for item in result["companies"] if item["company_name"] == "Acme Beans")
    assert acme["source_type"] == "business_directory"
    assert acme["source_url"] == "https://directory.example/members/acme"
    assert acme["location"] == "Berlin"
    assert mock_scrape.call_count == 2


@patch("exportpilot.services.website_research.scrape_website")
def test_association_directory_extracts_individual_members(mock_scrape):
    mock_scrape.return_value = page(
        "https://trade.example/members",
        "Member directory",
        "# Association member directory\n"
        "[Northstar Ltd](https://northstar.example/about)\n"
        "[Pioneer GmbH](https://pioneer.example/company)",
    )

    result = research_websites(["https://trade.example/members"], max_profiles_per_directory=0)

    assert result["pages"][0]["classification"]["website_type"] == "association_directory"
    assert {company["company_name"] for company in result["companies"]} == {
        "Northstar Ltd",
        "Pioneer GmbH",
    }
    assert all(
        company["source_type"] == "association_directory"
        and company["verification_status"] == "unverified"
        for company in result["companies"]
    )
    mock_scrape.assert_called_once()


@patch("exportpilot.services.website_research.scrape_website")
def test_article_companies_are_unverified_leads(mock_scrape):
    mock_scrape.return_value = page(
        "https://news.example/coffee",
        "Coffee industry news",
        "# Coffee industry news\n\n"
        "Northstar Trading Ltd announced a new product.\n"
        "[Acme Beans](https://acme.example/company) joined the export program.",
    )

    result = research_websites(["https://news.example/coffee"])

    assert result["pages"][0]["classification"]["website_type"] == "article_or_news"
    assert {company["company_name"] for company in result["companies"]} == {
        "Northstar Trading Ltd",
        "Acme Beans",
    }
    assert all(
        company["source_type"] == "article_or_news"
        and company["verification_status"] == "unverified"
        for company in result["companies"]
    )


def test_page_classification_distinguishes_irrelevant_and_unknown():
    assert classify_page(page("https://example.org", "", "")) == {
        "website_type": "unknown",
        "confidence": 0.0,
    }
    unrelated = page("https://example.org", "Weather", "Local weather forecast " * 10)
    assert classify_page(unrelated)["website_type"] == "irrelevant"


@patch("exportpilot.services.website_research.scrape_website")
def test_duplicate_urls_are_scraped_once(mock_scrape):
    mock_scrape.return_value = page(
        "https://acme.example",
        "Acme Foods",
        "# Acme Foods\nOur products are specialty coffee.",
    )

    result = research_websites(
        [
            "https://ACME.example/",
            "https://acme.example/#top",
            "https://acme.example:443",
        ]
    )

    assert mock_scrape.call_count == 1
    assert len(result["pages"]) == 1
    assert len(result["companies"]) == 1


@patch("exportpilot.connectors.scraping.firecrawl.settings")
@patch("exportpilot.connectors.scraping.firecrawl.Firecrawl")
def test_scrape_website_missing_api_key(mock_client, mock_settings):
    mock_settings.firecrawl_api_key = ""

    try:
        scrape_website("https://example.com")
    except FirecrawlScrapeError as exc:
        assert exc.code == "missing_api_key"
        assert "API key" in str(exc)
    else:
        raise AssertionError("FirecrawlScrapeError was not raised")

    mock_client.assert_not_called()


@patch("exportpilot.connectors.scraping.firecrawl.settings")
@patch("exportpilot.connectors.scraping.firecrawl.Firecrawl")
def test_scrape_website_returns_markdown_and_metadata(mock_client, mock_settings):
    mock_settings.firecrawl_api_key = "test-key"
    mock_client.return_value.scrape.return_value = {
        "url": "https://example.com",
        "markdown": "# Example",
        "metadata": {"title": "Example", "description": "A business"},
    }

    result = scrape_website("https://example.com")

    assert result.url == "https://example.com"
    assert result.title == "Example"
    assert result.markdown == "# Example"
    assert result.metadata["description"] == "A business"
    mock_client.assert_called_once_with(api_key="test-key", timeout=30, max_retries=0)
    mock_client.return_value.scrape.assert_called_once_with(
        "https://example.com",
        formats=["markdown"],
        timeout=30_000,
    )


@patch("exportpilot.connectors.scraping.firecrawl.settings")
@patch("exportpilot.connectors.scraping.firecrawl.Firecrawl")
def test_scrape_website_sanitizes_provider_errors(mock_client, mock_settings):
    mock_settings.firecrawl_api_key = "test-secret"
    mock_client.return_value.scrape.side_effect = RuntimeError("test-secret rejected")

    try:
        scrape_website("https://example.com")
    except FirecrawlScrapeError as exc:
        assert exc.code == "provider_error"
        assert "test-secret" not in str(exc)
    else:
        raise AssertionError("FirecrawlScrapeError was not raised")


@patch("exportpilot.connectors.scraping.firecrawl.settings")
@patch("exportpilot.connectors.scraping.firecrawl.Firecrawl")
def test_scrape_website_reports_timeouts(mock_client, mock_settings):
    mock_settings.firecrawl_api_key = "test-key"
    mock_client.return_value.scrape.side_effect = TimeoutError

    try:
        scrape_website("https://example.com")
    except FirecrawlScrapeError as exc:
        assert exc.code == "timeout"
        assert "timed out" in str(exc)
    else:
        raise AssertionError("FirecrawlScrapeError was not raised")


@patch("exportpilot.services.website_research.scrape_website")
def test_research_preserves_partial_success_and_failed_urls(mock_scrape):
    mock_scrape.side_effect = [
        page(
            "https://directory.example",
            "Supplier directory",
            "# Business directory\n[Acme](https://directory.example/acme)",
        ),
        FirecrawlScrapeError("Firecrawl request timed out", code="timeout"),
        FirecrawlScrapeError("Firecrawl scrape provider request failed"),
    ]

    result = research_websites(
        ["https://directory.example", "https://broken.example"],
    )

    assert result["status"] == "partial_research_completed"
    assert len(result["companies"]) == 1
    assert result["companies"][0]["company_name"] == "Acme"
    assert {failure["url"] for failure in result["failed_urls"]} == {
        "https://directory.example/acme",
        "https://broken.example",
    }
    assert all(failure["error"] for failure in result["failed_urls"])


def test_research_api_returns_structured_results():
    with patch(
        "exportpilot.api.v1.endpoints.buyer_discovery.research_websites",
        return_value={
            "status": "research_failed",
            "pages": [],
            "companies": [],
            "failed_urls": [
                {"url": "https://example.com", "error": "Firecrawl API key is not configured"}
            ],
        },
    ) as mock_research:
        response = client.post(
            "/api/v1/buyer-discovery/research",
            json={
                "urls": ["https://example.com"],
                "max_profiles_per_directory": 4,
            },
        )

    assert response.status_code == 200
    assert response.json()["failed_urls"][0]["error"] == (
        "Firecrawl API key is not configured"
    )
    assert mock_research.call_args.kwargs["max_profiles_per_directory"] == 4


@patch("exportpilot.services.website_research.scrape_website")
def test_invalid_url_is_recorded_without_scraping(mock_scrape):
    result = research_websites(["not a url"])

    assert result["status"] == "research_failed"
    assert result["failed_urls"] == [
        {"url": "not a url", "error": "Invalid website URL"}
    ]
    mock_scrape.assert_not_called()
