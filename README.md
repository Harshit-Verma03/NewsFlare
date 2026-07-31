## 📰 News Flare | 🌐 [Live Demo](https://hv-newsflare.streamlit.app/)

News Flare is a simple AI news dashboard built for learning and portfolio projects. It searches for current news using Tavily, removes duplicate headlines, uses Groq to produce short summaries and categories, and displays the result in Streamlit.

The home page automatically requests **latest news**. Use the sidebar to search for a topic such as `AI`, `Tesla`, `Cricket`, `ISRO`, or `IPL`, then use the category filter on the page to narrow the results.

## Features

- Tavily news search for a chosen topic or the latest general news
- Latest (24 hours), weekly, and monthly news-window choices
- Duplicate removal based on normalised article titles
- Newest-first ordering based on each article's published date
- One concise Groq call per article for both a factual summary and category suggestion
- Category validation: Technology, Business, Sports, Politics, Entertainment, Health, Science, or Other
- Simple LangGraph workflow:

  `START → Search News → Remove Duplicates → Summarize Articles → Categorize Articles → Display Results → END`

- Clean Streamlit dashboard with the headline, summary, category, source, publication date, and original link
- Error handling, logging, type hints, and a lightweight keyword fallback if one article's Groq call fails

## Project Structure

```text
NewsFlare/
├── app.py          # Streamlit dashboard
├── graph.py        # LangGraph nodes and workflow
├── state.py        # Shared workflow state
├── services.py     # Tavily and Groq integrations
├── utils.py        # Duplicate, source, category helpers
├── requirements.txt
├── .env
└── README.md
```

## Installation

1. Open a terminal in the `NewsFlare` directory.

2. Create and activate a virtual environment (recommended):

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   ```

   On Windows PowerShell, use:

   ```powershell
   .venv\Scripts\Activate.ps1
   ```

3. Install the packages:

   ```bash
   pip install -r requirements.txt
   ```

## API Key Setup

1. Create a Tavily API key at [Tavily](https://tavily.com/).
2. Create a Groq API key at [GroqCloud](https://console.groq.com/).
3. Open `.env` and replace the placeholders:

   ```env
   TAVILY_API_KEY=tvly_your_key_here
   GROQ_API_KEY=gsk_your_key_here
   ```

`GROQ_MODEL` and `MAX_RESULTS` are optional. The default model is `llama-3.1-8b-instant`, and the dashboard requests six articles per search. Keeping this number modest helps avoid Groq rate limits.

## Running the Project

From the `NewsFlare` directory, run:

```bash
streamlit run app.py
```

Streamlit will open the dashboard in your browser. It loads the latest general news on the home page. Enter a topic, choose **Latest (24 hours)**, **This week**, or **This month**, and select **Search News** whenever you want a different search.

## Deploy on Streamlit Community Cloud

The repository is ready to deploy because `app.py` and `requirements.txt` are in its root directory.

1. Sign in at [Streamlit Community Cloud](https://share.streamlit.io/) with GitHub.
2. Select **Create app**, then choose the `Harshit-Verma03/NewsFlare` repository.
3. Select the `main` branch and set the entrypoint file to `app.py`.
4. Open **Advanced settings**, choose Python 3.11, and add these secrets. Replace the placeholder values with your real keys:

   ```toml
   TAVILY_API_KEY = "your_tavily_key"
   GROQ_API_KEY = "your_groq_key"
   GROQ_MODEL = "llama-3.1-8b-instant"
   MAX_RESULTS = "6"
   ```

5. Select **Deploy** and wait for Streamlit to provide your public app URL.

Never add the keys to GitHub or commit `.env`. Both `.env` and `.streamlit/secrets.toml` are excluded by `.gitignore`.

## How the Workflow Works

The shared LangGraph state contains the four news-result fields plus one small time-window setting:

- `search_query`
- `time_range`
- `articles`
- `summaries`
- `categories`

Each graph node receives that state and adds or updates just the field it needs. This keeps the project easy to explain in an interview while still showing a practical agent-style workflow.
