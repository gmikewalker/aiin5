"""
ADK Agent Entrypoint for standard ADK CLI discovery (e.g. adk web, adk run).
Exposes root_agent and sub_agents.
"""

from news_agent.agents import (
    root_coordinator_agent as root_agent,
    news_search_agent,
    conservative_views_agent,
    progressive_views_agent,
    diff_agent,
    political_analysis_workflow,
)

__all__ = [
    "root_agent",
    "news_search_agent",
    "conservative_views_agent",
    "progressive_views_agent",
    "diff_agent",
    "political_analysis_workflow",
]
