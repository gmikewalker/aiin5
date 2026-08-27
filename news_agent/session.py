"""
Session state and memory management with 1-hour TTL caching for Google ADK.
"""

import time
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional, Tuple

from news_agent.config import (
    CACHE_TTL_SECONDS,
    KEY_NEWS_CACHE,
    KEY_NEWS_CACHED_AT,
    KEY_SELECTED_STORY,
    KEY_CONSERVATIVE_ANALYSIS,
    KEY_PROGRESSIVE_ANALYSIS,
    KEY_DIFF_ANALYSIS,
    KEY_ANALYSIS_HISTORY,
    APP_NAME,
    DEFAULT_USER_ID,
    DEFAULT_SESSION_ID,
)

# Attempt to import ADK InMemorySessionService, provide compatible fallback if needed
try:
    from google.adk.sessions import InMemorySessionService, Session
except ImportError:
    class Session:
        def __init__(self, id: str, app_name: str, user_id: str, state: Optional[Dict[str, Any]] = None):
            self.id = id
            self.app_name = app_name
            self.user_id = user_id
            self.state = state if state is not None else {}
            self.events = []

    class InMemorySessionService:
        def __init__(self):
            self._sessions: Dict[str, Session] = {}

        def create_session(self, app_name: str, user_id: str, session_id: Optional[str] = None, state: Optional[Dict[str, Any]] = None) -> Session:
            sid = session_id or f"session_{int(time.time())}"
            sess = Session(id=sid, app_name=app_name, user_id=user_id, state=state or {})
            self._sessions[sid] = sess
            return sess

        def get_session(self, app_name: str, user_id: str, session_id: str) -> Optional[Session]:
            return self._sessions.get(session_id)

        def update_session(self, session: Session) -> None:
            self._sessions[session.id] = session


class SessionMemoryManager:
    """
    Manages session state, conversation context, and the 1-hour TTL news cache
    within the ADK framework.
    """

    def __init__(self, session_service: Optional[InMemorySessionService] = None):
        self.session_service = session_service or InMemorySessionService()
        self._current_session: Optional[Session] = None

    def get_or_create_session(
        self,
        app_name: str = APP_NAME,
        user_id: str = DEFAULT_USER_ID,
        session_id: str = DEFAULT_SESSION_ID
    ) -> Session:
        """Retrieves an existing session or initializes a new one with clean state."""
        try:
            session = self.session_service.get_session(app_name=app_name, user_id=user_id, session_id=session_id)
        except Exception:
            session = None

        if session is None:
            session = self.session_service.create_session(
                app_name=app_name,
                user_id=user_id,
                session_id=session_id,
                state={
                    KEY_NEWS_CACHE: None,
                    KEY_NEWS_CACHED_AT: 0.0,
                    KEY_SELECTED_STORY: None,
                    KEY_CONSERVATIVE_ANALYSIS: None,
                    KEY_PROGRESSIVE_ANALYSIS: None,
                    KEY_DIFF_ANALYSIS: None,
                    KEY_ANALYSIS_HISTORY: [],
                }
            )
        self._current_session = session
        return session

    @property
    def current_session(self) -> Session:
        if self._current_session is None:
            return self.get_or_create_session()
        return self._current_session

    @property
    def state(self) -> Dict[str, Any]:
        return self.current_session.state

    def get_cached_news(self) -> Tuple[Optional[List[Dict[str, Any]]], float, bool]:
        """
        Checks session memory for cached top 10 news stories.
        Returns:
            (cached_news_list, remaining_ttl_seconds, is_valid)
        """
        state = self.state
        cached_news = state.get(KEY_NEWS_CACHE)
        cached_at = state.get(KEY_NEWS_CACHED_AT, 0.0)

        if not cached_news or not isinstance(cached_news, list) or len(cached_news) == 0:
            return None, 0.0, False

        now = time.time()
        elapsed = now - cached_at
        remaining = CACHE_TTL_SECONDS - elapsed

        if elapsed < CACHE_TTL_SECONDS:
            return cached_news, max(0.0, remaining), True
        else:
            return None, 0.0, False

    def save_news_to_cache(self, news_items: List[Dict[str, Any]]) -> float:
        """
        Saves the top news items into session memory with current timestamp for 1 hour.
        """
        now = time.time()
        self.state[KEY_NEWS_CACHE] = news_items
        self.state[KEY_NEWS_CACHED_AT] = now
        return now

    def clear_news_cache(self) -> None:
        """Forces invalidation of the news cache in session memory."""
        self.state[KEY_NEWS_CACHE] = None
        self.state[KEY_NEWS_CACHED_AT] = 0.0

    def get_cache_status(self) -> Dict[str, Any]:
        """Returns structured metadata about the current session news cache status."""
        state = self.state
        cached_news = state.get(KEY_NEWS_CACHE)
        cached_at = state.get(KEY_NEWS_CACHED_AT, 0.0)

        if not cached_news or cached_at == 0.0:
            return {
                "has_cache": False,
                "is_valid": False,
                "item_count": 0,
                "cached_at_str": "Never",
                "elapsed_minutes": 0.0,
                "remaining_minutes": 0.0,
            }

        now = time.time()
        elapsed = now - cached_at
        remaining = CACHE_TTL_SECONDS - elapsed
        is_valid = elapsed < CACHE_TTL_SECONDS

        cached_dt = datetime.fromtimestamp(cached_at, tz=timezone.utc)
        cached_str = cached_dt.strftime("%Y-%m-%d %H:%M:%S UTC")

        return {
            "has_cache": True,
            "is_valid": is_valid,
            "item_count": len(cached_news),
            "cached_at_str": cached_str,
            "elapsed_minutes": round(elapsed / 60.0, 1),
            "remaining_minutes": round(max(0.0, remaining) / 60.0, 1) if is_valid else 0.0,
        }

    def set_selected_story(self, story: Dict[str, Any]) -> None:
        """Sets the active story for sub-agent analysis."""
        self.state[KEY_SELECTED_STORY] = story

    def get_selected_story(self) -> Optional[Dict[str, Any]]:
        return self.state.get(KEY_SELECTED_STORY)

    def record_analysis_result(
        self,
        story: Dict[str, Any],
        conservative_data: Dict[str, Any],
        progressive_data: Dict[str, Any],
        diff_data: Dict[str, Any]
    ) -> None:
        """Saves completed analysis run into session state history."""
        self.state[KEY_CONSERVATIVE_ANALYSIS] = conservative_data
        self.state[KEY_PROGRESSIVE_ANALYSIS] = progressive_data
        self.state[KEY_DIFF_ANALYSIS] = diff_data

        record = {
            "timestamp": time.time(),
            "story": story,
            "conservative": conservative_data,
            "progressive": progressive_data,
            "diff": diff_data,
        }
        history = self.state.get(KEY_ANALYSIS_HISTORY, [])
        history.append(record)
        self.state[KEY_ANALYSIS_HISTORY] = history
