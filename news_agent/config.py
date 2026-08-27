"""
Configuration settings and constants for the US Political News ADK Agent.
"""

import os
from typing import List, Dict

# Model Configuration
DEFAULT_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-3.7-flash")
APP_NAME: str = "us_political_news_analyzer"
DEFAULT_USER_ID: str = "analyst_user"
DEFAULT_SESSION_ID: str = "main_news_session"

# Cache Configuration
CACHE_TTL_SECONDS: int = 3600  # 1 Hour TTL for session memory cache
TOP_NEWS_COUNT: int = 10
MEDIA_EXAMPLES_COUNT: int = 3
KEY_POINTS_PER_EXAMPLE: int = 3

# Media Outlets Reference
CONSERVATIVE_OUTLETS: List[Dict[str, str]] = [
    {"name": "National Review", "domain": "nationalreview.com", "slant": "Conservative"},
    {"name": "Fox News", "domain": "foxnews.com", "slant": "Conservative"},
    {"name": "The Wall Street Journal Editorial", "domain": "wsj.com", "slant": "Conservative/Free Market"},
    {"name": "Daily Wire", "domain": "dailywire.com", "slant": "Conservative"},
    {"name": "Washington Examiner", "domain": "washingtonexaminer.com", "slant": "Conservative"},
    {"name": "The Federalist", "domain": "thefederalist.com", "slant": "Conservative"},
    {"name": "New York Post", "domain": "nypost.com", "slant": "Conservative"},
]

PROGRESSIVE_OUTLETS: List[Dict[str, str]] = [
    {"name": "MSNBC", "domain": "msnbc.com", "slant": "Progressive/Liberal"},
    {"name": "The Nation", "domain": "thenation.com", "slant": "Progressive"},
    {"name": "Mother Jones", "domain": "motherjones.com", "slant": "Progressive"},
    {"name": "The Guardian US", "domain": "theguardian.com/us-news", "slant": "Liberal/Progressive"},
    {"name": "Slate", "domain": "slate.com", "slant": "Liberal/Progressive"},
    {"name": "Vox", "domain": "vox.com", "slant": "Liberal/Progressive"},
    {"name": "The New Republic", "domain": "newrepublic.com", "slant": "Progressive"},
    {"name": "HuffPost", "domain": "huffpost.com", "slant": "Liberal/Progressive"},
]

# Session State Keys
KEY_NEWS_CACHE: str = "top_10_political_news"
KEY_NEWS_CACHED_AT: str = "news_cached_at"
KEY_SELECTED_STORY: str = "selected_story"
KEY_CONSERVATIVE_ANALYSIS: str = "conservative_analysis"
KEY_PROGRESSIVE_ANALYSIS: str = "progressive_analysis"
KEY_DIFF_ANALYSIS: str = "diff_analysis"
KEY_ANALYSIS_HISTORY: str = "analysis_history"
