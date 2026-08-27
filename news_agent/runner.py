"""
ADK Workflow Execution Engine and Orchestrator.
Coordinates the multi-agent pipeline, manages session memory, and executes sub-agents.
"""

import time
from typing import Dict, Any, List, Optional, Union

from news_agent.config import (
    APP_NAME,
    DEFAULT_USER_ID,
    DEFAULT_SESSION_ID,
    KEY_NEWS_CACHE,
    KEY_NEWS_CACHED_AT,
    KEY_SELECTED_STORY,
    KEY_CONSERVATIVE_ANALYSIS,
    KEY_PROGRESSIVE_ANALYSIS,
    KEY_DIFF_ANALYSIS,
)
from news_agent.session import SessionMemoryManager, Session
from news_agent.tools import (
    search_top_political_news,
    search_conservative_media,
    search_progressive_media,
    generate_diff_table,
    ToolContext,
)
from news_agent.agents import (
    root_coordinator_agent,
    news_search_agent,
    conservative_views_agent,
    progressive_views_agent,
    diff_agent,
    political_analysis_workflow,
)

# Attempt to import ADK Runner, provide compatible fallback
try:
    from google.adk.runners import Runner
except ImportError:
    class Runner:
        def __init__(self, agent: Any, app_name: str, session_service: Any):
            self.agent = agent
            self.app_name = app_name
            self.session_service = session_service


class PoliticalNewsWorkflowEngine:
    """
    High-level orchestrator that drives the ADK multi-agent news analysis workflow.
    """

    def __init__(
        self,
        app_name: str = APP_NAME,
        user_id: str = DEFAULT_USER_ID,
        session_id: str = DEFAULT_SESSION_ID,
    ):
        self.app_name = app_name
        self.user_id = user_id
        self.session_id = session_id

        self.session_manager = SessionMemoryManager()
        self.session = self.session_manager.get_or_create_session(
            app_name=self.app_name,
            user_id=self.user_id,
            session_id=self.session_id,
        )

        self.runner = Runner(
            agent=root_coordinator_agent,
            app_name=self.app_name,
            session_service=self.session_manager.session_service,
        )

    # --------------------------------------------------------------------------
    # Step 1: News Retrieval (1-Hour Session Memory Cache Aware)
    # --------------------------------------------------------------------------
    def get_top_10_news(self, force_refresh: bool = False) -> Dict[str, Any]:
        """
        Retrieves top 10 US political news of past 24 hours.
        Checks 1-hour session memory cache first.
        """
        tool_ctx = ToolContext(state=self.session.state)
        result = search_top_political_news(tool_context=tool_ctx, force_refresh=force_refresh)
        return result

    # --------------------------------------------------------------------------
    # Step 2: Story Selection
    # --------------------------------------------------------------------------
    def select_story(self, selection: Union[int, str]) -> Optional[Dict[str, Any]]:
        """
        Selects a story by 1-based index (1-10) or by headline match from the current cached news.
        """
        stories = self.session.state.get(KEY_NEWS_CACHE, [])
        if not stories:
            # Trigger retrieval if not loaded
            res = self.get_top_10_news()
            stories = res.get("stories", [])

        selected_story = None

        if isinstance(selection, int) or (isinstance(selection, str) and selection.strip().isdigit()):
            idx = int(selection) - 1
            if 0 <= idx < len(stories):
                selected_story = stories[idx]
        elif isinstance(selection, str):
            query = selection.strip().lower()
            for s in stories:
                if query in s.get("headline", "").lower() or query in s.get("category", "").lower():
                    selected_story = s
                    break

        if selected_story:
            self.session_manager.set_selected_story(selected_story)

        return selected_story

    # --------------------------------------------------------------------------
    # Step 3 & 4: Sub-Agent Execution (Conservative, Progressive, Diff)
    # --------------------------------------------------------------------------
    def run_subagent_analysis(
        self, story: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Executes the sub-agents pipeline for the selected story:
        1. Conservative Views Sub-Agent (3 examples x 3 key points)
        2. Progressive Views Sub-Agent (3 examples x 3 key points)
        3. Diff Sub-Agent (Comprehensive comparison table)
        """
        target_story = story or self.session_manager.get_selected_story()
        if not target_story:
            raise ValueError("No story selected. Please select a story first.")

        headline = target_story.get("headline", "US Political Event")
        summary = target_story.get("summary", "")
        category = target_story.get("category", "Politics")

        # 1. Execute Conservative Views Sub-Agent
        conservative_output = search_conservative_media(
            story_title=headline,
            story_summary=summary,
            story_category=category,
        )

        # 2. Execute Progressive Views Sub-Agent
        progressive_output = search_progressive_media(
            story_title=headline,
            story_summary=summary,
            story_category=category,
        )

        # 3. Execute Diff Sub-Agent
        diff_output = generate_diff_table(
            topic=headline,
            conservative_data=conservative_output,
            progressive_data=progressive_output,
        )

        # Save to Session State History
        self.session_manager.record_analysis_result(
            story=target_story,
            conservative_data=conservative_output,
            progressive_data=progressive_output,
            diff_data=diff_output,
        )

        return {
            "story": target_story,
            "conservative": conservative_output,
            "progressive": progressive_output,
            "diff": diff_output,
        }

    # --------------------------------------------------------------------------
    # Utility Methods
    # --------------------------------------------------------------------------
    def get_cache_status(self) -> Dict[str, Any]:
        """Returns metadata about 1-hour session cache."""
        return self.session_manager.get_cache_status()

    def clear_cache(self) -> None:
        """Forces cache invalidation in session memory."""
        self.session_manager.clear_news_cache()
