#!/usr/bin/env python3
"""
Interactive CLI for the US Political News Analysis ADK Agent.

Implements the full multi-agent workflow:
1. Search US national political news of past 24 hours (Top 10 events).
2. Check/re-use 1-hour session memory cache.
3. Present top 10 stories for user selection.
4. Run sub-agents: Conservative Views (3 examples x 3 key points),
   Progressive Views (3 examples x 3 key points), and Diff (Comparison table).
5. Seamlessly return to Step 1.
"""

import sys
import time
import argparse
from typing import Dict, Any, List

from news_agent.runner import PoliticalNewsWorkflowEngine
from news_agent.config import CACHE_TTL_SECONDS


def print_banner():
    banner = """
================================================================================
          US POLITICAL NEWS MULTI-AGENT ANALYZER (GOOGLE ADK)
   Powered by Google Agent Development Kit & Gemini Multi-Agent Architecture
================================================================================
"""
    print(banner)


def display_top_10_stories(news_data: Dict[str, Any]):
    stories = news_data.get("stories", [])
    from_cache = news_data.get("from_cache", False)
    cache_age = news_data.get("cache_age_minutes", 0.0)
    remaining_ttl = news_data.get("remaining_ttl_minutes", 60.0)

    print("\n" + "=" * 80)
    if from_cache:
        print(f" [SESSION MEMORY] Top 10 Stories retrieved from Session Memory Cache")
        print(f" [CACHE STATUS]   Cached {cache_age} min ago | Valid for {remaining_ttl} min remaining")
    else:
        print(" [LIVE SEARCH]    Fresh search conducted for US Political News (Past 24h)")
        print(" [CACHE SAVED]   Results saved to Session Memory (TTL: 1 hour / 60 minutes)")
    print("=" * 80)
    print(f"\nTOP 10 US NATIONAL POLITICAL NEWS EVENTS (Past 24 Hours):\n")

    for i, s in enumerate(stories, 1):
        headline = s.get("headline", "Untitled")
        category = s.get("category", "Politics")
        summary = s.get("summary", "")
        pub_time = s.get("published_at", "")
        print(f"  [{i:2d}] {headline}")
        print(f"       Category : {category} | Published: {pub_time}")
        print(f"       Summary  : {summary}")
        print("-" * 80)


def display_subagent_results(results: Dict[str, Any]):
    story = results["story"]
    conservative = results["conservative"]
    progressive = results["progressive"]
    diff = results["diff"]

    print("\n" + "#" * 80)
    print(f" DEEP-DIVE MULTI-AGENT ANALYSIS: {story['headline']}")
    print("#" * 80)

    # 1. Conservative Views Sub-Agent Output
    print("\n" + "=" * 80)
    print(" [SUB-AGENT 1: CONSERVATIVE VIEWS]")
    print(f" Target: 3 Conservative Media Examples | 3 Key Points per Example")
    print("=" * 80)
    for idx, ex in enumerate(conservative.get("examples", []), 1):
        print(f"\n Example #{idx}: {ex['outlet']}")
        print(f" Article: \"{ex['headline']}\"")
        print(f" Link   : {ex['url']}")
        print(" Top 3 Key Arguments / Points:")
        for pt_idx, pt in enumerate(ex.get("key_points", []), 1):
            print(f"   {pt_idx}. {pt}")

    # 2. Progressive Views Sub-Agent Output
    print("\n" + "=" * 80)
    print(" [SUB-AGENT 2: PROGRESSIVE VIEWS]")
    print(f" Target: 3 Progressive Media Examples | 3 Key Points per Example")
    print("=" * 80)
    for idx, ex in enumerate(progressive.get("examples", []), 1):
        print(f"\n Example #{idx}: {ex['outlet']}")
        print(f" Article: \"{ex['headline']}\"")
        print(f" Link   : {ex['url']}")
        print(" Top 3 Key Arguments / Points:")
        for pt_idx, pt in enumerate(ex.get("key_points", []), 1):
            print(f"   {pt_idx}. {pt}")

    # 3. Diff Sub-Agent Output (Comparison Table)
    print("\n" + "=" * 80)
    print(" [SUB-AGENT 3: DIFF & CONTRAST ANALYSIS TABLE]")
    print(" Comparison of Progressive vs. Conservative Coverage and Core Differences")
    print("=" * 80 + "\n")
    print(diff.get("grid_table", diff.get("markdown_table", "")))
    print("\n [SYNTHESIS SUMMARY]:")
    print(f" {diff.get('summary', '')}")
    print("=" * 80)


def interactive_loop(engine: PoliticalNewsWorkflowEngine):
    """Main interactive execution loop."""
    print_banner()

    while True:
        # Step 1: Fetch Top 10 News (Uses 1-Hour Session Memory Cache if available)
        print("\n--> Step 1: Retrieving Top 10 US Political News Stories...")
        news_data = engine.get_top_10_news()
        display_top_10_stories(news_data)

        # Step 2: Story Selection
        stories = news_data.get("stories", [])
        selected_story = None

        while selected_story is None:
            user_input = input("\nEnter story number to analyze (1-10), [R] to Force Refresh, or [Q] to Quit: ").strip()
            
            if user_input.lower() in ["q", "quit", "exit"]:
                print("\nThank you for using the US Political News ADK Analyzer. Goodbye!\n")
                return
            elif user_input.lower() in ["r", "refresh"]:
                print("\n[FORCING REFRESH] Bypassing session memory cache...")
                news_data = engine.get_top_10_news(force_refresh=True)
                display_top_10_stories(news_data)
                stories = news_data.get("stories", [])
                continue
            
            selected_story = engine.select_story(user_input)
            if selected_story is None:
                print("Invalid selection. Please enter a number between 1 and 10.")

        # Step 3, 4, 5: Run Sub-Agents (Conservative, Progressive, Diff)
        print(f"\n[ORCHESTRATING SUB-AGENTS] Running analysis on: '{selected_story['headline']}'...")
        print("  --> Invoking Conservative Views Sub-Agent (3 examples x 3 key points)...")
        print("  --> Invoking Progressive Views Sub-Agent (3 examples x 3 key points)...")
        print("  --> Invoking Diff Sub-Agent to synthesize comparison table...")
        
        results = engine.run_subagent_analysis(selected_story)
        display_subagent_results(results)

        # Step 6: Post-Analysis Options / Return to Step 1
        print("\n" + "-" * 80)
        print("Post-Analysis Menu:")
        print("  [1] Return to Step 1 (View Top 10 Stories - Uses 1-Hour Session Cache)")
        print("  [2] Force Refresh Top 10 News (Bypass Cache)")
        print("  [3] Check Session Memory Cache Status")
        print("  [4] Exit")
        print("-" * 80)

        while True:
            post_choice = input("Select an option (1-4): ").strip()
            if post_choice == "1":
                print("\nReturning to Step 1...")
                break
            elif post_choice == "2":
                print("\nInvalidating cache and returning to Step 1 with fresh news search...")
                engine.clear_cache()
                break
            elif post_choice == "3":
                cache_status = engine.get_cache_status()
                print("\n" + "=" * 50)
                print(" SESSION MEMORY CACHE STATUS")
                print("=" * 50)
                for k, v in cache_status.items():
                    print(f"  {k:20s}: {v}")
                print("=" * 50)
            elif post_choice in ["4", "q", "quit", "exit"]:
                print("\nThank you for using the US Political News ADK Analyzer. Goodbye!\n")
                return
            else:
                print("Please enter 1, 2, 3, or 4.")


def main():
    parser = argparse.ArgumentParser(description="US Political News Multi-Agent ADK Analyzer")
    parser.add_argument("--story", type=int, default=None, help="Directly analyze a story by index (1-10) without prompt")
    parser.add_argument("--force-refresh", action="store_true", help="Force fresh search bypassing session memory cache")
    args = parser.parse_args()

    engine = PoliticalNewsWorkflowEngine()

    if args.story is not None:
        print_banner()
        news_data = engine.get_top_10_news(force_refresh=args.force_refresh)
        display_top_10_stories(news_data)
        selected = engine.select_story(args.story)
        if not selected:
            print(f"Error: Story #{args.story} not found.")
            sys.exit(1)
        results = engine.run_subagent_analysis(selected)
        display_subagent_results(results)
    else:
        interactive_loop(engine)


if __name__ == "__main__":
    main()
