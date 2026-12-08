
import os
import time
import requests

from datetime import datetime, timezone
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

from bs4 import BeautifulSoup
from tavily import TavilyClient
from dotenv import load_dotenv


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

load_dotenv()

HEADERS = {
    "User-Agent": "ImpactreeESGResearchBot/1.0 (ESG research project)"
}

REQUEST_TIMEOUT = 20


# --------------------------------------------------
# WEB SEARCH USING TAVILY
# --------------------------------------------------

def search_esg_web(query, max_results=5):
    """
    Search the web for ESG information using Tavily.
    Returns genuine search results with source URLs.
    """

    if not query or not query.strip():
        raise ValueError("Search query cannot be empty.")

    api_key = os.getenv("TAVILY_API_KEY")

    if not api_key:
        raise ValueError(
            "TAVILY_API_KEY is missing. "
            "Add your Tavily API key to the .env file."
        )

    if not 1 <= max_results <= 20:
        raise ValueError(
            "max_results must be between 1 and 20."
        )

    client = TavilyClient(api_key=api_key)

    try:
        response = client.search(
            query=query,
            search_depth="basic",
            max_results=max_results,
            include_answer=False
        )

        results = []

        for item in response.get("results", []):

            results.append({
                "title": item.get("title", ""),
                "url": item.get("url", ""),
                "snippet": item.get("content", ""),
                "score": item.get("score"),
                "retrieved_at": datetime.now(
                    timezone.utc
                ).isoformat()
            })

        return {
            "query": query,
            "provider": "Tavily",
            "total_results": len(results),
            "results": results
        }

    except Exception as error:
        raise RuntimeError(
            f"Tavily search failed: {str(error)}"
        ) from error


# --------------------------------------------------
# ROBOTS.TXT CHECK
# --------------------------------------------------

def is_allowed_to_scrape(url):
    """
    Check whether robots.txt permits this crawler
    to access the requested webpage.
    """

    parsed = urlparse(url)

    if parsed.scheme not in ["http", "https"]:
        return False

    robots_url = (
        f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    )

    parser = RobotFileParser()

    try:
        response = requests.get(
            robots_url,
            headers=HEADERS,
            timeout=10
        )

        if response.status_code == 404:
            return True

        response.raise_for_status()

        parser.parse(response.text.splitlines())

        return parser.can_fetch(
            HEADERS["User-Agent"],
            url
        )

    except requests.RequestException:
        # Do not scrape when permission cannot be verified
        return False


# --------------------------------------------------
# WEB PAGE SCRAPING
# --------------------------------------------------

def scrape_esg_page(url):
    """
    Extract readable text from an allowed ESG webpage.
    Preserves source URL and retrieval timestamp.
    """

    if not url or not url.startswith(
        ("http://", "https://")
    ):
        raise ValueError(
            "A valid HTTP or HTTPS URL is required."
        )

    parsed_url = urlparse(url)

    if not parsed_url.netloc:
        raise ValueError("Invalid webpage URL.")

    # Step 1: Check robots.txt
    if not is_allowed_to_scrape(url):

        return {
            "status": "blocked",
            "url": url,
            "message": (
                "Scraping is not permitted or "
                "robots.txt could not be checked."
            )
        }

    # Step 2: Respect a delay between requests
    time.sleep(1)

    try:
        # Step 3: Retrieve webpage
        response = requests.get(
            url,
            headers=HEADERS,
            timeout=REQUEST_TIMEOUT
        )

        response.raise_for_status()

        content_type = response.headers.get(
            "Content-Type", ""
        ).lower()

        if "text/html" not in content_type:
            return {
                "status": "unsupported",
                "url": response.url,
                "message": (
                    "The requested resource is not an HTML page."
                )
            }

        # Step 4: Parse webpage
        soup = BeautifulSoup(
            response.text,
            "html.parser"
        )

        # Step 5: Remove unnecessary elements
        for element in soup([
            "script",
            "style",
            "nav",
            "footer",
            "header",
            "noscript",
            "iframe"
        ]):
            element.decompose()

        # Step 6: Extract title
        title = (
            soup.title.get_text(strip=True)
            if soup.title else ""
        )

        # Step 7: Extract readable content
        content = soup.get_text(
            separator=" ",
            strip=True
        )

        return {
            "status": "success",
            "title": title,
            "url": response.url,
            "content": content[:15000],
            "content_length": len(content),
            "retrieved_at": datetime.now(
                timezone.utc
            ).isoformat()
        }

    except requests.RequestException as error:

        return {
            "status": "error",
            "url": url,
            "message": str(error)
        }
