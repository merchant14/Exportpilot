import logging
import re
from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit, urlunsplit

from exportpilot.connectors.scraping.firecrawl import (
    FirecrawlScrapeError,
    ScrapedPage,
    scrape_website,
)

logger = logging.getLogger(__name__)

_LINK_PATTERN = re.compile(r"\[([^\]]{2,120})\]\((https?://[^)\s]+)\)")
_COMPANY_SUFFIX_PATTERN = re.compile(
    r"\b([A-Z][\w&.'-]*(?:\s+[A-Z][\w&.'-]*){0,5}\s+"
    r"(?:Inc\.?|LLC|Ltd\.?|Limited|Corp\.?|Corporation|PLC|GmbH|S\.A\.|"
    r"AG|B\.V\.|Pty\.?\s+Ltd\.?))\b"
)
_GENERIC_LINKS = {
    "about", "about us", "contact", "contact us", "home", "learn more",
    "more", "next", "previous", "read more", "website",
}
_ARTICLE_TERMS = (
    "article", "news", "press release", "announced", "report", "journal",
    "editorial", "published",
)
_ASSOCIATION_TERMS = (
    "association", "chamber of commerce", "member directory", "our members",
    "members directory", "membership directory",
)
_DIRECTORY_TERMS = (
    "business directory", "company directory", "supplier directory",
    "directory of", "find a supplier", "business listings", "browse businesses",
    "companies directory",
)
_BUSINESS_TERMS = (
    "products", "services", "solutions", "manufacturer", "supplier", "exporter",
    "distributor", "wholesaler", "retailer", "roaster", "company", "business",
    "we offer", "our products",
)


def _normalized_url(url: str) -> str:
    parsed = urlsplit(url.strip())
    scheme = parsed.scheme.lower()
    hostname = (parsed.hostname or "").lower()
    if ":" in hostname and not hostname.startswith("["):
        hostname = f"[{hostname}]"
    port = parsed.port
    if port is not None and not (
        (scheme == "https" and port == 443)
        or (scheme == "http" and port == 80)
    ):
        hostname = f"{hostname}:{port}"
    path = re.sub(r"/+", "/", parsed.path).rstrip("/") or "/"
    query = urlencode(sorted(parse_qsl(parsed.query, keep_blank_values=True)))
    return urlunsplit(
        (scheme, hostname, path, query, "")
    )


def _metadata_value(metadata: dict, *names: str) -> str:
    normalized = {str(key).lower(): value for key, value in metadata.items()}
    for name in names:
        value = normalized.get(name.lower())
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


def _plain_text(value: str) -> str:
    value = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", value)
    value = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", value)
    value = re.sub(r"[#>*`_~]", " ", value)
    return " ".join(value.split()).strip(" -|:")


def _page_text(page: ScrapedPage) -> str:
    return " ".join(
        filter(
            None,
            (
                page.title,
                page.markdown[:30_000],
                _metadata_value(page.metadata, "description", "ogDescription"),
            ),
        )
    ).lower()


def classify_page(page: ScrapedPage) -> dict:
    """Classify a page using visible page content and metadata only."""
    text = _page_text(page)
    if not page.markdown.strip() and not page.title.strip():
        return {"website_type": "unknown", "confidence": 0.0}

    article_heading = any(term in page.title.lower() for term in _ARTICLE_TERMS)
    has_association_directory = any(term in text for term in _ASSOCIATION_TERMS)
    has_business_directory = any(term in text for term in _DIRECTORY_TERMS)

    if has_association_directory and not article_heading:
        website_type, confidence = "association_directory", 0.91
    elif has_business_directory and not article_heading:
        website_type, confidence = "business_directory", 0.9
    elif article_heading or any(term in text for term in _ARTICLE_TERMS):
        website_type, confidence = "article_or_news", 0.78 if article_heading else 0.66
    elif any(term in text for term in _BUSINESS_TERMS):
        website_type, confidence = "company_website", 0.76
    elif len(page.markdown.strip()) < 80:
        website_type, confidence = "unknown", 0.4
    else:
        website_type, confidence = "irrelevant", 0.72

    return {"website_type": website_type, "confidence": confidence}


def _company_name(page: ScrapedPage) -> str:
    heading = re.search(r"(?m)^\s*#\s+(.+?)\s*#*\s*$", page.markdown)
    name = heading.group(1) if heading else ""
    if not name:
        name = _metadata_value(page.metadata, "og:site_name", "siteName", "title")
    if not name:
        name = page.title
    name = _plain_text(name)
    name = re.split(r"\s+[|–—-]\s+", name, maxsplit=1)[0].strip()
    if name.lower() in {"home", "welcome", "homepage", "untitled"}:
        return ""
    return name[:255]


def _location(text: str) -> str | None:
    match = re.search(
        r"\b(?:location|address|headquarters|based in)\s*[:\-]\s*([^|;\n]{2,120})",
        text,
        re.IGNORECASE,
    )
    return _plain_text(match.group(1))[:200] if match else None


def _products_services(text: str) -> str | None:
    match = re.search(
        r"(?ims)^#{1,4}\s*(?:our\s+)?(?:products|services|what we do)\s*$"
        r"(.*?)(?=^#{1,4}\s|\Z)",
        text,
    )
    if not match:
        return None
    value = _plain_text(match.group(1))
    return value[:500] or None


def _description(page: ScrapedPage) -> str | None:
    description = _metadata_value(
        page.metadata,
        "description",
        "og:description",
        "ogDescription",
    )
    if not description:
        paragraphs = [
            _plain_text(line)
            for line in page.markdown.splitlines()
            if len(_plain_text(line)) >= 45 and not line.lstrip().startswith("#")
        ]
        description = " ".join(paragraphs[:2])
    return description[:2000] or None


def _company_record(
    *,
    name: str,
    website: str | None,
    location: str | None,
    products_services: str | None,
    description: str | None,
    source_url: str,
    source_type: str,
    confidence: float,
) -> dict:
    return {
        "company_name": name[:255],
        "website": website,
        "location": location,
        "products_services": products_services,
        "description": description,
        "source_url": source_url,
        "source_type": source_type,
        "extraction_confidence": confidence,
        "verification_status": "unverified",
    }


def _company_website(page: ScrapedPage) -> str:
    canonical = _metadata_value(
        page.metadata,
        "og:url",
        "ogUrl",
        "canonical",
        "sourceURL",
    )
    return canonical or page.url


def _profile_company_website(page: ScrapedPage) -> str | None:
    for match in _LINK_PATTERN.finditer(page.markdown):
        anchor = match.group(1).strip().lower()
        if anchor in {"website", "company website", "official website", "visit website"}:
            return match.group(2).strip()
    return None


def _is_profile_link(anchor: str, target: str, page_url: str) -> bool:
    if anchor.strip().lower() in _GENERIC_LINKS:
        return False
    try:
        parsed = urlsplit(target)
        source = urlsplit(page_url)
        if (
            parsed.scheme.lower() not in {"http", "https"}
            or not parsed.hostname
            or parsed.username
            or parsed.password
        ):
            return False
        port = parsed.port
        if port is not None and not 1 <= port <= 65535:
            return False
        if parsed.hostname.lower() in {
            "facebook.com", "instagram.com", "linkedin.com", "twitter.com",
            "x.com", "youtube.com",
        }:
            return False
        path_parts = [part.lower() for part in parsed.path.split("/") if part]
        if not path_parts and parsed.hostname.lower() == (source.hostname or "").lower():
            return False
        return _normalized_url(target) != _normalized_url(page_url) and (
            parsed.hostname.lower() != (source.hostname or "").lower()
            or bool(path_parts)
        )
    except (TypeError, ValueError):
        return False


def _directory_listings(page: ScrapedPage, website_type: str) -> list[dict]:
    listings: list[dict] = []
    seen: set[str] = set()
    for match in _LINK_PATTERN.finditer(page.markdown):
        name, target = match.group(1).strip(), urljoin(page.url, match.group(2).strip())
        if not _is_profile_link(name, target, page.url):
            continue
        key = _normalized_url(target)
        if key in seen:
            continue
        seen.add(key)
        line_start = page.markdown.rfind("\n", 0, match.start()) + 1
        line_end = page.markdown.find("\n", match.end())
        listing_text = page.markdown[line_start:line_end if line_end >= 0 else len(page.markdown)]
        listing_text = _plain_text(listing_text)
        listings.append(
            {
                "company_name": _plain_text(name)[:255],
                "profile_url": target,
                "location": _location(listing_text),
                "description": listing_text[:2000] or None,
                "products_services": _products_services(listing_text),
            }
        )
    return listings


def _article_companies(page: ScrapedPage) -> list[dict]:
    found: dict[str, dict] = {}
    for match in _COMPANY_SUFFIX_PATTERN.finditer(page.markdown):
        name = match.group(1).strip()
        found.setdefault(name.casefold(), {
            "name": name,
            "website": None,
            "confidence": 0.48,
        })

    for match in _LINK_PATTERN.finditer(page.markdown):
        name, target = match.group(1).strip(), match.group(2).strip()
        if name.lower() in _GENERIC_LINKS or not _is_profile_link(name, target, page.url):
            continue
        found.setdefault(name.casefold(), {
            "name": _plain_text(name),
            "website": target,
            "confidence": 0.52,
        })

    description = _description(page)
    return [
        _company_record(
            name=company["name"],
            website=company["website"],
            location=None,
            products_services=None,
            description=description,
            source_url=page.url,
            source_type="article_or_news",
            confidence=company["confidence"],
        )
        for company in found.values()
        if company["name"]
    ]


def _scraped_page_payload(page: ScrapedPage, classification: dict) -> dict:
    return {
        "url": page.url,
        "title": page.title,
        "markdown": page.markdown,
        "metadata": page.metadata,
        "classification": classification,
    }


def _record_key(company: dict) -> str:
    website = company.get("website")
    if website:
        return _normalized_url(website)
    return " ".join(company["company_name"].casefold().split())


def _merge_record(existing: dict, updated: dict) -> None:
    for field in ("website", "location", "products_services", "description"):
        if updated.get(field):
            existing[field] = updated[field]
    existing["extraction_confidence"] = max(
        existing["extraction_confidence"],
        updated["extraction_confidence"],
    )


def research_websites(
    urls: list[str],
    *,
    max_profiles_per_directory: int = 10,
) -> dict:
    """Scrape, classify, and extract business leads from supplied public URLs."""
    pages: list[dict] = []
    companies: dict[str, dict] = {}
    failures: list[dict] = []
    unique_urls: dict[str, str] = {}

    for raw_url in urls:
        if not isinstance(raw_url, str):
            failures.append({"url": str(raw_url), "error": "Invalid website URL"})
            continue
        try:
            key = _normalized_url(raw_url)
            parsed = urlsplit(key)
            if parsed.scheme not in {"http", "https"} or not parsed.hostname:
                raise ValueError
            if parsed.username or parsed.password:
                raise ValueError
            port = parsed.port
            if port is not None and not 1 <= port <= 65535:
                raise ValueError
        except (TypeError, ValueError):
            failures.append({"url": raw_url, "error": "Invalid website URL"})
            continue
        unique_urls.setdefault(key, raw_url.strip())

    scraped_urls: set[str] = set()
    for url in unique_urls.values():
        try:
            page = scrape_website(url)
            scraped_urls.add(_normalized_url(page.url))
        except FirecrawlScrapeError as exc:
            logger.warning("Firecrawl failed for %s (%s)", url, exc.code)
            failures.append({"url": url, "error": str(exc)})
            continue
        except Exception:
            logger.exception("Unexpected website research failure for %s", url)
            failures.append(
                {"url": url, "error": "Unexpected website research failure"}
            )
            continue

        classification = classify_page(page)
        pages.append(_scraped_page_payload(page, classification))
        website_type = classification["website_type"]

        if website_type == "company_website":
            name = _company_name(page)
            if name:
                record = _company_record(
                    name=name,
                    website=_company_website(page),
                    location=_location(page.markdown),
                    products_services=_products_services(page.markdown),
                    description=_description(page),
                    source_url=page.url,
                    source_type=website_type,
                    confidence=classification["confidence"],
                )
                companies.setdefault(_record_key(record), record)
        elif website_type in {"business_directory", "association_directory"}:
            listings = _directory_listings(page, website_type)
            profile_candidates: list[tuple[dict, dict]] = []
            for listing in listings:
                record = _company_record(
                    name=listing["company_name"],
                    website=None,
                    location=listing["location"],
                    products_services=listing["products_services"],
                    description=listing["description"],
                    source_url=listing["profile_url"],
                    source_type=website_type,
                    confidence=min(classification["confidence"], 0.65),
                )
                key = _record_key(record)
                companies.setdefault(key, record)
                profile_candidates.append((listing, companies[key]))

            for listing, record in profile_candidates[:max_profiles_per_directory]:
                profile_url = listing["profile_url"]
                normalized_profile = _normalized_url(profile_url)
                if normalized_profile in scraped_urls:
                    continue
                scraped_urls.add(normalized_profile)
                try:
                    profile_page = scrape_website(profile_url)
                except FirecrawlScrapeError as exc:
                    logger.warning(
                        "Firecrawl profile research failed for %s (%s)",
                        profile_url,
                        exc.code,
                    )
                    failures.append({"url": profile_url, "error": str(exc)})
                    continue
                except Exception:
                    logger.exception("Unexpected profile research failure for %s", profile_url)
                    failures.append(
                        {
                            "url": profile_url,
                            "error": "Unexpected website research failure",
                        }
                    )
                    continue

                profile_classification = classify_page(profile_page)
                pages.append(_scraped_page_payload(profile_page, profile_classification))
                profile_name = _company_name(profile_page)
                if profile_name:
                    record["company_name"] = profile_name
                _merge_record(
                    record,
                    _company_record(
                        name=record["company_name"],
                        website=_profile_company_website(profile_page),
                        location=_location(profile_page.markdown),
                        products_services=_products_services(profile_page.markdown),
                        description=_description(profile_page),
                        source_url=profile_page.url,
                        source_type=website_type,
                        confidence=max(0.65, profile_classification["confidence"]),
                    ),
                )
                record["source_url"] = profile_page.url
        elif website_type == "article_or_news":
            for record in _article_companies(page):
                companies.setdefault(_record_key(record), record)

    if failures and pages:
        status = "partial_research_completed"
    elif failures:
        status = "research_failed"
    else:
        status = "research_completed"

    return {
        "status": status,
        "pages": pages,
        "companies": list(companies.values()),
        "failed_urls": failures,
    }
