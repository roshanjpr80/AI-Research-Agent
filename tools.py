from langchain.tools import tool
import requests
from bs4 import BeautifulSoup
from tavily import TavilyClient
from dotenv import load_dotenv
import os
import time





load_dotenv()

TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

if not TAVILY_API_KEY:
    raise ValueError("TAVILY_API_KEY is missing in .env file")

tavily = TavilyClient(api_key=TAVILY_API_KEY)





@tool
def web_search(query: str) -> str:
    """
    Perform web search using Tavily and return clean structured results.
    Search the web for recent and reliable information on a topic . Returns Titles , URLs and snippets.
    """

    try:
        response = tavily.search(query=query, max_results=5)

        results = response.get("results", [])

        if not results:
            return "No results found."

        formatted_results = []

        for r in results:
            title = r.get("title", "No Title")
            url = r.get("url", "No URL")
            snippet = r.get("content", "")

            formatted_results.append(
                f"TITLE: {title}\n"
                f"URL: {url}\n"
                f"SNIPPET: {snippet[:300]}"
            )

        return "\n\n---\n\n".join(formatted_results)

    except Exception as e:
        return f"[ERROR] Web search failed: {str(e)}"
    





@tool
def scrape_url(url: str) -> str:
    """
    Scrape webpage content and return clean readable text.
    Scrape and return clean text content from a given URL for deeper reading.
    """

    try:
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0 Safari/537.36"
            )
        }

        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")

        # Remove noisy elements
        for tag in soup(["script", "style", "nav", "footer", "header", "aside", "form"]):
            tag.decompose()

        # Extract text
        text = soup.get_text(separator=" ", strip=True)

        # Clean whitespace
        clean_text = " ".join(text.split())

        # Limit size for LLM context safety
        return clean_text[:4000]

    except requests.exceptions.RequestException as e:
        return f"[ERROR] Request failed: {str(e)}"

    except Exception as e:
        return f"[ERROR] Scraping failed: {str(e)}"


