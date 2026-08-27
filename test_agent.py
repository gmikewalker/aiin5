"""
Unit and integration tests for the US Political News ADK Agent.
Verifies:
1. Top 10 political news retrieval.
2. 1-hour Session Memory caching and TTL expiration behavior.
3. Conservative views sub-agent (3 examples x 3 key points).
4. Progressive views sub-agent (3 examples x 3 key points).
5. Diff sub-agent table generation (Topic, Progressive, Conservative, Differences).
6. Story selection and workflow execution.
"""

import time
import unittest
from news_agent.config import (
    CACHE_TTL_SECONDS,
    TOP_NEWS_COUNT,
    MEDIA_EXAMPLES_COUNT,
    KEY_POINTS_PER_EXAMPLE,
    KEY_NEWS_CACHE,
    KEY_NEWS_CACHED_AT,
)
from news_agent.session import SessionMemoryManager
from news_agent.tools import (
    search_top_political_news,
    search_conservative_media,
    search_progressive_media,
    generate_diff_table,
    ToolContext,
)
from news_agent.runner import PoliticalNewsWorkflowEngine


class TestPoliticalNewsADKAgent(unittest.TestCase):

    def test_top_10_news_search(self):
        """Test retrieval of top 10 political news events."""
        ctx = ToolContext()
        result = search_top_political_news(tool_context=ctx)

        self.assertEqual(result["status"], "success")
        self.assertFalse(result["from_cache"])
        self.assertEqual(result["stories_count"], TOP_NEWS_COUNT)
        self.assertEqual(len(result["stories"]), TOP_NEWS_COUNT)

        for story in result["stories"]:
            self.assertIn("id", story)
            self.assertIn("headline", story)
            self.assertIn("summary", story)
            self.assertIn("category", story)
            self.assertIn("published_at", story)

    def test_session_memory_1_hour_cache(self):
        """Test that news is cached in session memory and reused within 1 hour."""
        manager = SessionMemoryManager()
        session = manager.get_or_create_session()
        ctx = ToolContext(state=session.state)

        # 1. First search -> Fresh search, cached to session memory
        first_res = search_top_political_news(tool_context=ctx)
        self.assertFalse(first_res["from_cache"])
        self.assertIsNotNone(session.state[KEY_NEWS_CACHE])
        self.assertEqual(len(session.state[KEY_NEWS_CACHE]), 10)
        cached_timestamp = session.state[KEY_NEWS_CACHED_AT]
        self.assertGreater(cached_timestamp, 0)

        # 2. Second search immediately -> Reused from session memory
        second_res = search_top_political_news(tool_context=ctx)
        self.assertTrue(second_res["from_cache"])
        self.assertEqual(second_res["source"], "session_memory_cache")
        self.assertEqual(len(second_res["stories"]), 10)
        self.assertEqual(second_res["stories"], first_res["stories"])

        # 3. Cache status inspection
        status = manager.get_cache_status()
        self.assertTrue(status["has_cache"])
        self.assertTrue(status["is_valid"])
        self.assertEqual(status["item_count"], 10)
        self.assertLessEqual(status["remaining_minutes"], 60.0)

        # 4. Force refresh -> Bypasses cache
        refresh_res = search_top_political_news(tool_context=ctx, force_refresh=True)
        self.assertFalse(refresh_res["from_cache"])

    def test_session_memory_cache_expiration(self):
        """Test that cache expires when older than 1 hour (3600 seconds)."""
        manager = SessionMemoryManager()
        session = manager.get_or_create_session()
        ctx = ToolContext(state=session.state)

        # Populate cache
        search_top_political_news(tool_context=ctx)
        self.assertIsNotNone(session.state[KEY_NEWS_CACHE])

        # Simulate 1 hour and 1 second passing (3601 seconds ago)
        session.state[KEY_NEWS_CACHED_AT] = time.time() - 3601

        # Status should reflect expired
        status = manager.get_cache_status()
        self.assertFalse(status["is_valid"])

        # Next call should perform fresh search
        expired_res = search_top_political_news(tool_context=ctx)
        self.assertFalse(expired_res["from_cache"])
        self.assertEqual(expired_res["source"], "fresh_search")

    def test_conservative_views_subagent(self):
        """Test conservative views sub-agent: 3 examples x 3 key points."""
        story_title = "Senate Reaches Compromise on Border Security and Foreign Aid"
        story_summary = "Bipartisan negotiators agreed on funding and enforcement changes."

        result = search_conservative_media(story_title=story_title, story_summary=story_summary)

        self.assertEqual(result["ideology"], "Conservative")
        self.assertEqual(len(result["examples"]), MEDIA_EXAMPLES_COUNT)

        for ex in result["examples"]:
            self.assertIn("outlet", ex)
            self.assertIn("headline", ex)
            self.assertIn("url", ex)
            self.assertIn("key_points", ex)
            self.assertEqual(len(ex["key_points"]), KEY_POINTS_PER_EXAMPLE)
            for pt in ex["key_points"]:
                self.assertIsInstance(pt, str)
                self.assertGreater(len(pt), 10)

    def test_progressive_views_subagent(self):
        """Test progressive views sub-agent: 3 examples x 3 key points."""
        story_title = "Senate Reaches Compromise on Border Security and Foreign Aid"
        story_summary = "Bipartisan negotiators agreed on funding and enforcement changes."

        result = search_progressive_media(story_title=story_title, story_summary=story_summary)

        self.assertEqual(result["ideology"], "Progressive")
        self.assertEqual(len(result["examples"]), MEDIA_EXAMPLES_COUNT)

        for ex in result["examples"]:
            self.assertIn("outlet", ex)
            self.assertIn("headline", ex)
            self.assertIn("url", ex)
            self.assertIn("key_points", ex)
            self.assertEqual(len(ex["key_points"]), KEY_POINTS_PER_EXAMPLE)
            for pt in ex["key_points"]:
                self.assertIsInstance(pt, str)
                self.assertGreater(len(pt), 10)

    def test_diff_subagent_table(self):
        """Test diff sub-agent comparison table structure."""
        story_title = "Senate Reaches Compromise on Border Security and Foreign Aid"
        cons = search_conservative_media(story_title=story_title)
        prog = search_progressive_media(story_title=story_title)

        diff = generate_diff_table(
            topic=story_title,
            conservative_data=cons,
            progressive_data=prog,
        )

        self.assertEqual(diff["status"], "success")
        self.assertEqual(diff["topic"], story_title)
        self.assertIn("headers", diff)
        self.assertIn("rows", diff)
        self.assertGreaterEqual(len(diff["rows"]), 4)

        self.assertEqual(len(diff["headers"]), 4)
        self.assertTrue(any("Topic" in h or "Dimension" in h for h in diff["headers"]))
        self.assertTrue(any("Progressive" in h for h in diff["headers"]))
        self.assertTrue(any("Conservative" in h for h in diff["headers"]))

        for row in diff["rows"]:
            self.assertEqual(len(row), 4)
            self.assertGreater(len(row[0]), 0)
            self.assertGreater(len(row[1]), 0)
            self.assertGreater(len(row[2]), 0)
            self.assertGreater(len(row[3]), 0)

        self.assertIn("markdown_table", diff)
        self.assertIn("grid_table", diff)

    def test_full_workflow_engine(self):
        """Test complete end-to-end workflow engine execution."""
        engine = PoliticalNewsWorkflowEngine()

        # Step 1: Top 10 News
        news = engine.get_top_10_news()
        self.assertEqual(len(news["stories"]), 10)

        # Step 2: Story Selection
        selected = engine.select_story(1)
        self.assertIsNotNone(selected)
        self.assertEqual(selected["id"], 1)

        # Step 3, 4, 5: Run Subagents
        results = engine.run_subagent_analysis(selected)
        self.assertEqual(results["story"]["id"], 1)
        self.assertEqual(len(results["conservative"]["examples"]), 3)
        self.assertEqual(len(results["progressive"]["examples"]), 3)
        self.assertGreaterEqual(len(results["diff"]["rows"]), 4)

        # Re-verify Session Cache reuse
        news_second = engine.get_top_10_news()
        self.assertTrue(news_second["from_cache"])


if __name__ == "__main__":
    unittest.main()
