"""Small helper functions shared by the dashboard and workflow."""

import re
from datetime import datetime
from typing import Dict, Iterable, List
from urllib.parse import urlparse


CATEGORIES = [
    "Technology",
    "Business",
    "Sports",
    "Politics",
    "Entertainment",
    "Health",
    "Science",
    "Other",
]


def normalise_title(title: str) -> str:
    """Make titles comparable without changing the title shown to a user."""
    cleaned = re.sub(r"[^a-z0-9 ]", " ", title.lower())
    return " ".join(cleaned.split())


def remove_duplicate_titles(articles: Iterable[Dict[str, str]]) -> List[Dict[str, str]]:
    """Keep the first article for each normalised title."""
    unique_articles: List[Dict[str, str]] = []
    seen_titles = set()

    for article in articles:
        title_key = normalise_title(article.get("title", ""))
        # Articles with no useful title are ignored because they cannot be compared.
        if not title_key or title_key in seen_titles:
            continue
        seen_titles.add(title_key)
        unique_articles.append(article)

    return unique_articles


def article_published_timestamp(article: Dict[str, str]) -> float:
    """Return a sortable timestamp; undated articles belong at the end."""
    published_date = article.get("published_date", "").strip()
    if not published_date or published_date == "Not available":
        return float("-inf")

    try:
        # Tavily normally returns ISO timestamps. ``Z`` needs this replacement
        # for compatibility with older Python versions.
        return datetime.fromisoformat(published_date.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return float("-inf")


def sort_articles_by_date(articles: Iterable[Dict[str, str]]) -> List[Dict[str, str]]:
    """Put the most recently published articles first in the dashboard."""
    return sorted(articles, key=article_published_timestamp, reverse=True)


def get_source_name(url: str) -> str:
    """Turn a URL into a readable source name such as 'bbc.com'."""
    domain = urlparse(url).netloc.lower().removeprefix("www.")
    return domain or "Unknown source"


def fallback_summary(article: Dict[str, str]) -> str:
    """Use Tavily's article snippet if a model response is unavailable."""
    snippet = article.get("content", "").strip()
    if not snippet:
        return "A summary is not available for this article."
    if len(snippet) <= 320:
        return snippet
    return f"{snippet[:317].rstrip()}..."


def keyword_category(article: Dict[str, str]) -> str:
    """Provide a dependable category when the model cannot be reached."""
    text = f"{article.get('title', '')} {article.get('content', '')}".lower()
    category_keywords = {
        "Sports": ["cricket", "ipl", "football", "sport", "match", "tournament", "olympic"],
        "Politics": ["election", "government", "minister", "parliament", "policy", "political"],
        "Health": ["health", "hospital", "disease", "medical", "vaccine", "doctor"],
        "Science": ["space", "isro", "nasa", "science", "research", "astronomy", "climate"],
        "Entertainment": ["movie", "film", "actor", "music", "celebrity", "series", "bollywood"],
        "Business": ["market", "stock", "revenue", "finance", "bank", "economy", "startup"],
        "Technology": ["ai", "artificial intelligence", "software", "technology", "apple", "tesla", "cyber"],
    }

    for category, keywords in category_keywords.items():
        if any(keyword in text for keyword in keywords):
            return category
    return "Other"


def clean_model_category(response: str, article: Dict[str, str]) -> str:
    """Validate a category returned by Groq and safely fall back if needed."""
    answer = response.strip().lower()
    for category in CATEGORIES:
        if answer == category.lower():
            return category
    return keyword_category(article)
