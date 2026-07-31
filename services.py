"""API-facing services for Tavily search and Groq text generation."""

import logging
import os
from typing import Dict, List

import requests
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from pydantic import BaseModel, Field

from utils import CATEGORIES, get_source_name


logger = logging.getLogger(__name__)


class Settings(BaseModel):
    """Environment configuration kept in one beginner-friendly place."""

    tavily_api_key: str = ""
    groq_api_key: str = ""
    groq_model: str = "llama-3.1-8b-instant"
    max_results: int = Field(default=6, ge=1, le=15)


def get_settings() -> Settings:
    """Load local .env values and return typed project settings."""
    load_dotenv()
    return Settings(
        tavily_api_key=os.getenv("TAVILY_API_KEY", ""),
        groq_api_key=os.getenv("GROQ_API_KEY", ""),
        groq_model=os.getenv("GROQ_MODEL", "llama-3.1-8b-instant"),
        max_results=os.getenv("MAX_RESULTS", "6"),
    )


def validate_api_keys(settings: Settings) -> None:
    """Raise a clear message before attempting a network request."""
    missing_keys = []
    if not settings.tavily_api_key or settings.tavily_api_key.startswith("your_"):
        missing_keys.append("TAVILY_API_KEY")
    if not settings.groq_api_key or settings.groq_api_key.startswith("your_"):
        missing_keys.append("GROQ_API_KEY")
    if missing_keys:
        raise ValueError(f"Add these values to .env: {', '.join(missing_keys)}")


class TavilyNewsService:
    """Fetch current articles from Tavily's news search endpoint."""

    SEARCH_URL = "https://api.tavily.com/search"

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def search_news(self, query: str, time_range: str = "day") -> List[Dict[str, str]]:
        """Return a consistent article shape regardless of Tavily's response gaps."""
        if not self.settings.tavily_api_key:
            raise ValueError("TAVILY_API_KEY is missing.")
        if time_range not in {"day", "week", "month"}:
            raise ValueError("Time range must be day, week, or month.")

        payload = {
            "query": query,
            "topic": "news",
            "search_depth": "basic",
            "time_range": time_range,
            "max_results": self.settings.max_results,
            "include_answer": False,
            "include_raw_content": False,
        }
        headers = {"Authorization": f"Bearer {self.settings.tavily_api_key}"}

        try:
            response = requests.post(
                self.SEARCH_URL,
                json=payload,
                headers=headers,
                timeout=20,
            )
            response.raise_for_status()
            raw_results = response.json().get("results", [])
        except requests.RequestException as error:
            logger.exception("Tavily search failed")
            raise RuntimeError("Tavily could not fetch news right now.") from error
        except ValueError as error:
            logger.exception("Tavily returned an unreadable response")
            raise RuntimeError("Tavily returned an unreadable response.") from error

        articles: List[Dict[str, str]] = []
        for result in raw_results:
            url = str(result.get("url", "")).strip()
            title = str(result.get("title", "")).strip()
            if not title or not url:
                continue
            articles.append(
                {
                    "title": title,
                    "url": url,
                    "content": str(result.get("content", "")).strip(),
                    "source": get_source_name(url),
                    "published_date": str(result.get("published_date") or "Not available"),
                }
            )

        logger.info(
            "Tavily returned %d usable articles for '%s' in the last %s",
            len(articles),
            query,
            time_range,
        )
        return articles


class GroqNewsService:
    """Generate concise news summaries and one of the permitted categories."""

    def __init__(self, settings: Settings) -> None:
        if not settings.groq_api_key:
            raise ValueError("GROQ_API_KEY is missing.")
        self.model = ChatGroq(
            api_key=settings.groq_api_key,
            model=settings.groq_model,
            temperature=0,
            max_tokens=120,
        )

    @staticmethod
    def _article_text(article: Dict[str, str]) -> str:
        """Keep the prompt short while retaining the useful article context."""
        content = article.get("content", "")[:1200]
        return f"Headline: {article.get('title', '')}\nArticle snippet: {content}"

    def summarise_and_categorise(self, article: Dict[str, str]) -> tuple[str, str]:
        """Create the summary and category in one small, rate-limit-friendly call."""
        allowed_categories = ", ".join(CATEGORIES)
        prompt = (
            "Read this news article and return exactly these two lines:\n"
            f"Category: one label from [{allowed_categories}]\n"
            "Summary: a factual summary in at most two short sentences.\n"
            "Do not add information not in the article.\n\n"
            f"{self._article_text(article)}"
        )
        response = self.model.invoke(prompt)
        response_text = str(response.content).strip()
        category = ""
        summary_parts: List[str] = []
        reading_summary = False

        for line in response_text.splitlines():
            label, separator, value = line.partition(":")
            if separator and label.strip().lower() == "category":
                category = value.strip()
            elif separator and label.strip().lower() == "summary":
                summary_parts.append(value.strip())
                reading_summary = True
            elif reading_summary:
                summary_parts.append(line.strip())

        summary = " ".join(part for part in summary_parts if part).strip()
        return summary or response_text, category
