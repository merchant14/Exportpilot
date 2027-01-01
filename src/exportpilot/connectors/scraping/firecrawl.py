from dataclasses import dataclass
from urllib.parse import urlsplit

from firecrawl import Firecrawl, RequestTimeoutError

from exportpilot.core.config import settings


class FirecrawlScrapeError(RuntimeError):
    def __init__(self, message: str, *, code: str = "provider_error") -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class ScrapedPage:
    url: str
    title: str
    markdown: str
    metadata: dict


def _validate_url(url: str) -> str:
    try:
        parsed = urlsplit(url.strip())
        if (
            parsed.scheme.lower() not in {"http", "https"}
            or not parsed.hostname
            or parsed.username
            or parsed.password
        ):
            raise ValueError
        port = parsed.port
        if port is not None and not 1 <= port <= 65535:
            raise ValueError
    except (AttributeError, TypeError, ValueError) as exc:
        raise FirecrawlScrapeError("Invalid website URL", code="invalid_url") from exc
    return url.strip()


def scrape_website(url: str) -> ScrapedPage:
    """Scrape one public page as Markdown using Firecrawl."""
    url = _validate_url(url)
    api_key = settings.firecrawl_api_key
    if not api_key:
        raise FirecrawlScrapeError(
            "Firecrawl API key is not configured",
            code="missing_api_key",
        )

    try:
        client = Firecrawl(
            api_key=api_key,
            timeout=30,
            max_retries=0,
        )
        response = client.scrape(
            url,
            formats=["markdown"],
            timeout=30_000,
        )
        data = response.model_dump() if hasattr(response, "model_dump") else response
        if not isinstance(data, dict):
            raise TypeError("Unexpected Firecrawl response")

        metadata = data.get("metadata") or {}
        if hasattr(metadata, "model_dump"):
            metadata = metadata.model_dump(exclude_none=True)
        if not isinstance(metadata, dict):
            metadata = {}

        return ScrapedPage(
            url=str(metadata.get("sourceURL") or data.get("url") or url),
            title=str(metadata.get("title") or metadata.get("ogTitle") or "").strip(),
            markdown=str(data.get("markdown") or ""),
            metadata=metadata,
        )
    except (TimeoutError, RequestTimeoutError) as exc:
        raise FirecrawlScrapeError(
            "Firecrawl request timed out",
            code="timeout",
        ) from exc
    except FirecrawlScrapeError:
        raise
    except Exception as exc:
        raise FirecrawlScrapeError(
            "Firecrawl scrape provider request failed",
            code="provider_error",
        ) from exc
