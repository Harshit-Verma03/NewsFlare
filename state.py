"""Shared state definition for the NewsFlare LangGraph workflow."""

from typing import Dict, List, TypedDict


Article = Dict[str, str]


class NewsState(TypedDict):
    """Data passed from one workflow node to the next.

    The lists use the same order: ``summaries[0]`` and ``categories[0]``
    belong to ``articles[0]``.
    """

    search_query: str
    time_range: str
    articles: List[Article]
    summaries: List[str]
    categories: List[str]
