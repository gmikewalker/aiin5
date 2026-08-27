"""
US Political News Multi-Agent Analysis System built on Google Agent Development Kit (ADK).
"""

from news_agent.agent import (
    root_agent,
    news_search_agent,
    conservative_views_agent,
    progressive_views_agent,
    diff_agent,
    political_analysis_workflow,
)

__version__ = "1.0.0"
__all__ = [
    "root_agent",
    "news_search_agent",
    "conservative_views_agent",
    "progressive_views_agent",
    "diff_agent",
    "political_analysis_workflow",
]
