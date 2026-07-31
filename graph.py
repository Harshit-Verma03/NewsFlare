"""The small LangGraph workflow that prepares news for the dashboard."""

import logging
from typing import Dict, List

from langgraph.graph import END, START, StateGraph

from services import GroqNewsService, TavilyNewsService, get_settings
from state import NewsState
from utils import (
    clean_model_category,
    fallback_summary,
    remove_duplicate_titles,
    sort_articles_by_date,
)


logger = logging.getLogger(__name__)


def search_news(state: NewsState) -> Dict[str, List[Dict[str, str]]]:
    """Node 1: search Tavily for the selected recent-news period."""
    settings = get_settings()
    query = state["search_query"].strip() or "latest news"
    articles = TavilyNewsService(settings).search_news(query, state["time_range"])
    return {"articles": articles}


def remove_duplicates(state: NewsState) -> Dict[str, List[Dict[str, str]]]:
    """Node 2: remove duplicate titles and order remaining articles by date."""
    before_count = len(state["articles"])
    unique_articles = sort_articles_by_date(remove_duplicate_titles(state["articles"]))
    logger.info("Removed %d duplicate articles", before_count - len(unique_articles))
    return {"articles": unique_articles}


def summarise_articles(state: NewsState) -> Dict[str, List[str]]:
    """Node 3: ask Groq for a summary and a suggested category per article."""
    settings = get_settings()
    client = GroqNewsService(settings)
    summaries: List[str] = []
    suggested_categories: List[str] = []

    for article in state["articles"]:
        try:
            summary, category = client.summarise_and_categorise(article)
            summaries.append(summary or fallback_summary(article))
            suggested_categories.append(category)
        except Exception:
            # A failed model call should not hide the other search results.
            logger.exception("Could not summarise article: %s", article.get("title"))
            summaries.append(fallback_summary(article))
            suggested_categories.append("")

    return {"summaries": summaries, "categories": suggested_categories}


def categorise_articles(state: NewsState) -> Dict[str, List[str]]:
    """Node 4: validate Groq's label and use keyword matching as a fallback."""
    categories: List[str] = []

    for index, article in enumerate(state["articles"]):
        suggested_category = state["categories"][index] if index < len(state["categories"]) else ""
        categories.append(clean_model_category(suggested_category, article))

    return {"categories": categories}


def display_results(state: NewsState) -> Dict[str, List[Dict[str, str]]]:
    """Node 5: final workflow checkpoint before Streamlit renders the state.

    Streamlit owns the visible UI, while this explicit node makes the graph's
    final 'Display Results' step easy to see and explain in a portfolio demo.
    """
    logger.info("Workflow completed with %d articles", len(state["articles"]))
    return {"articles": state["articles"]}


def build_news_graph():
    """Create START → search → dedupe → summarise → categorise → display → END."""
    workflow = StateGraph(NewsState)
    workflow.add_node("search_news", search_news)
    workflow.add_node("remove_duplicates", remove_duplicates)
    workflow.add_node("summarise_articles", summarise_articles)
    workflow.add_node("categorise_articles", categorise_articles)
    workflow.add_node("display_results", display_results)

    workflow.add_edge(START, "search_news")
    workflow.add_edge("search_news", "remove_duplicates")
    workflow.add_edge("remove_duplicates", "summarise_articles")
    workflow.add_edge("summarise_articles", "categorise_articles")
    workflow.add_edge("categorise_articles", "display_results")
    workflow.add_edge("display_results", END)
    return workflow.compile()


news_graph = build_news_graph()


def run_news_workflow(search_query: str, time_range: str = "day") -> NewsState:
    """Run the compiled graph with a query and a small time-window setting."""
    initial_state: NewsState = {
        "search_query": search_query,
        "time_range": time_range,
        "articles": [],
        "summaries": [],
        "categories": [],
    }
    return news_graph.invoke(initial_state)
