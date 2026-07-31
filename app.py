"""Streamlit dashboard for News Flare – AI News Aggregation Agent."""

import logging
from typing import Any, Dict, List

import streamlit as st

from graph import run_news_workflow
from services import get_settings, validate_api_keys
from utils import CATEGORIES


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

DEFAULT_QUERY = "latest news"
TIME_PERIODS = {
    "Latest (24 hours)": "day",
    "This week": "week",
    "This month": "month",
}


@st.cache_data(ttl=300, show_spinner=False)
def get_prepared_news(search_query: str, time_range: str) -> Dict[str, Any]:
    """Avoid repeating the same API-heavy search for five minutes."""
    return run_news_workflow(search_query, time_range)


def apply_dashboard_style() -> None:
    """Keep the dashboard polished while avoiding images and visual clutter."""
    st.markdown(
        """
        <style>
            .stApp {
                background: #f5f7fb;
                color: #111827;
            }
            [data-testid="stMain"] h1,
            [data-testid="stMain"] h2,
            [data-testid="stMain"] h3,
            [data-testid="stMain"] h4,
            [data-testid="stMain"] p,
            [data-testid="stMain"] label,
            [data-testid="stMain"] .stCaption {
                color: #111827 !important;
            }
            [data-testid="stSidebar"] {
                background: #10233f;
            }
            [data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3, [data-testid="stSidebar"] label, [data-testid="stSidebar"] p { color: #f8fafc; }
            [data-testid="stSidebar"] .stCaption {
                color: #cbd5e1;
            }
            .newsflare-hero {
                background: linear-gradient(115deg, #10233f 0%, #1c4b7a 100%);
                border-radius: 18px;
                color: #ffffff !important;
                margin: 0.25rem 0 2rem;
                padding: 2.25rem 2.4rem;
            }
            .newsflare-hero p { color: #dbeafe !important; font-size: 1.05rem; margin: 0.55rem 0 0; }
            .newsflare-hero h1 { color: #ffffff !important; font-size: 2.4rem; letter-spacing: -0.045em; margin: 0; }
            .section-label {
                color: #1c4b7a;
                font-size: 0.78rem;
                font-weight: 700;
                letter-spacing: 0.12em;
                margin-bottom: 0.35rem;
                text-transform: uppercase;
            }
            .category-chip { background: #e0efff; border-radius: 99px; color: #164a7b; display: inline-block; font-size: 0.8rem; font-weight: 700; margin-bottom: 0.45rem; padding: 0.24rem 0.7rem; }
            div[data-testid="stVerticalBlockBorderWrapper"] {
                background: #ffffff;
                border: 1px solid #e2e8f0;
                border-radius: 14px;
                color: #111827;
                box-shadow: 0 3px 12px rgba(15, 23, 42, 0.05);
            }
            div[data-testid="stVerticalBlockBorderWrapper"] p,
            div[data-testid="stVerticalBlockBorderWrapper"] h1,
            div[data-testid="stVerticalBlockBorderWrapper"] h2,
            div[data-testid="stVerticalBlockBorderWrapper"] h3,
            div[data-testid="stVerticalBlockBorderWrapper"] .stCaption {
                color: #111827 !important;
            }
            div[data-testid="stVerticalBlockBorderWrapper"] a {
                color: #105b9f !important;
                font-weight: 650;
            }
            div[data-testid="stVerticalBlockBorderWrapper"]:hover {
                border-color: #b8d5f2;
            }
            .stButton > button {
                background: #1670c9;
                border: 0;
                border-radius: 8px;
                color: #ffffff;
                font-weight: 650;
            }
            .stButton > button:hover {
                background: #105b9f;
                color: #ffffff;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def initialise_session() -> None:
    """Set up the default home page, which loads recent general news once."""
    if "news_state" not in st.session_state:
        st.session_state.news_state = None
    if "active_query" not in st.session_state:
        st.session_state.active_query = DEFAULT_QUERY
    if "active_period_label" not in st.session_state:
        st.session_state.active_period_label = "Latest (24 hours)"
    if "load_home_news" not in st.session_state:
        st.session_state.load_home_news = True


def make_article_rows(news_state: Dict[str, Any]) -> List[Dict[str, str]]:
    """Combine the graph's parallel article, summary, and category lists."""
    rows: List[Dict[str, str]] = []
    articles = news_state.get("articles", [])
    summaries = news_state.get("summaries", [])
    categories = news_state.get("categories", [])

    for index, article in enumerate(articles):
        rows.append(
            {
                **article,
                "summary": summaries[index] if index < len(summaries) else "Summary unavailable.",
                "category": categories[index] if index < len(categories) else "Other",
            }
        )
    return rows


def render_article(article: Dict[str, str]) -> None:
    """Render only the article details requested for the clean dashboard."""
    with st.container(border=True):
        st.markdown(f"<span class='category-chip'>{article['category']}</span>", unsafe_allow_html=True)
        st.subheader(article["title"])
        st.write(article["summary"])
        st.caption(
            f"Category: {article['category']}  |  Source: {article['source']}  |  "
            f"Published: {article['published_date']}"
        )
        st.markdown(f"[Read original article]({article['url']})")


def main() -> None:
    """Run the page and keep data retrieval separate from category filtering."""
    st.set_page_config(page_title="News Flare", layout="wide")
    initialise_session()
    apply_dashboard_style()

    with st.sidebar:
        st.header("Discover news")
        st.caption("Search a topic and choose how far back to look.")
        with st.form("news_search_form"):
            search_query = st.text_input(
                "Topic",
                value=st.session_state.active_query,
                placeholder="Try AI, ISRO, Cricket...",
            )
            selected_period_label = st.radio(
                "News period",
                options=list(TIME_PERIODS),
                index=list(TIME_PERIODS).index(st.session_state.active_period_label),
            )
            search_clicked = st.form_submit_button("Search News", use_container_width=True)
        st.caption("The home page starts with the latest general news.")

    st.markdown(
        """
        <section class="newsflare-hero">
            <h1>News Flare</h1>
            <p>Clear, current reporting—summarised and organised for quick reading.</p>
        </section>
        """,
        unsafe_allow_html=True,
    )

    should_fetch = st.session_state.load_home_news or search_clicked
    if should_fetch:
        requested_query = search_query.strip() or DEFAULT_QUERY
        requested_time_range = TIME_PERIODS[selected_period_label]
        st.session_state.active_query = requested_query
        st.session_state.active_period_label = selected_period_label
        st.session_state.load_home_news = False

        try:
            validate_api_keys(get_settings())
            with st.spinner(f"Preparing {selected_period_label.lower()} news about '{requested_query}'..."):
                st.session_state.news_state = get_prepared_news(
                    requested_query,
                    requested_time_range,
                )
        except (ValueError, RuntimeError) as error:
            logger.warning("Could not load news: %s", error)
            st.error(str(error))
        except Exception:
            logger.exception("Unexpected dashboard error")
            st.error("Something went wrong while preparing the news. Please try again.")

    state = st.session_state.news_state
    if not state:
        st.info("Add your API keys to `.env`, then refresh this page to load the latest news.")
        return

    st.markdown("<p class='section-label'>News desk</p>", unsafe_allow_html=True)
    st.markdown(f"### {st.session_state.active_query} · {st.session_state.active_period_label}")
    st.caption("Newest published articles appear first.")
    filter_column, _ = st.columns([1, 2])
    with filter_column:
        category_filter = st.selectbox("Article category", ["All Categories", *CATEGORIES])

    article_rows = make_article_rows(state)
    if category_filter != "All Categories":
        article_rows = [row for row in article_rows if row["category"] == category_filter]

    if not article_rows:
        st.warning("No articles match this category. Try another category or topic.")
        return

    for article in article_rows:
        render_article(article)


if __name__ == "__main__":
    main()
