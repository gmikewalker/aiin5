"""
ADK Agent Definitions:
- Conservative Views Sub-Agent
- Progressive Views Sub-Agent
- Diff Synthesis Sub-Agent
- Parallel Media Research Agent (ADK ParallelAgent)
- Sequential Political Analysis Workflow (ADK SequentialAgent)
- Root Political Coordinator Agent
"""

import os
from typing import List, Dict, Any, Optional, Callable

from news_agent.config import (
    DEFAULT_MODEL,
    KEY_CONSERVATIVE_ANALYSIS,
    KEY_PROGRESSIVE_ANALYSIS,
    KEY_DIFF_ANALYSIS,
)
from news_agent.tools import (
    search_top_political_news,
    search_conservative_media,
    search_progressive_media,
    generate_diff_table,
)

# Attempt import of ADK agent primitives, provide robust fallback if needed
try:
    from google.adk.agents import Agent, LlmAgent, ParallelAgent, SequentialAgent
except ImportError:
    class Agent:
        def __init__(
            self,
            name: str,
            model: str = DEFAULT_MODEL,
            instruction: str = "",
            description: str = "",
            tools: Optional[List[Any]] = None,
            sub_agents: Optional[List[Any]] = None,
            output_key: Optional[str] = None,
        ):
            self.name = name
            self.model = model
            self.instruction = instruction
            self.description = description
            self.tools = tools or []
            self.sub_agents = sub_agents or []
            self.output_key = output_key

    class LlmAgent(Agent):
        pass

    class ParallelAgent(Agent):
        def __init__(self, name: str, sub_agents: List[Agent], description: str = ""):
            super().__init__(name=name, sub_agents=sub_agents, description=description)

    class SequentialAgent(Agent):
        def __init__(self, name: str, sub_agents: List[Agent], description: str = ""):
            super().__init__(name=name, sub_agents=sub_agents, description=description)


# ------------------------------------------------------------------------------
# 1. Conservative Views Sub-Agent
# ------------------------------------------------------------------------------
conservative_instruction = """
You are the Conservative Views Analyst sub-agent.
Your goal is to search the public internet and find 3 examples of the most conservative media coverage
(e.g., National Review, Fox News, Wall Street Journal Editorial Board, Daily Wire, Washington Examiner, The Federalist)
for the selected US national political news story.

For EACH of the 3 examples:
1. Identify the media outlet, headline, and journalist/editorial context.
2. Summarize the TOP 3 key arguments/points presented from the conservative viewpoint.
3. Highlight core conservative themes: fiscal restraint, individual liberty, constitutional governance, free markets, or national security.

Use the `search_conservative_media` tool to retrieve or format the analysis.
Store your structured findings in the session state.
"""

conservative_views_agent = LlmAgent(
    name="ConservativeViewsAgent",
    model=DEFAULT_MODEL,
    description="Searches public internet for 3 conservative media examples on a news story and summarizes 3 key points per example.",
    instruction=conservative_instruction,
    tools=[search_conservative_media],
    output_key=KEY_CONSERVATIVE_ANALYSIS,
)


# ------------------------------------------------------------------------------
# 2. Progressive Views Sub-Agent
# ------------------------------------------------------------------------------
progressive_instruction = """
You are the Progressive Views Analyst sub-agent.
Your goal is to search the public internet and find 3 examples of the most liberal/progressive media coverage
(e.g., MSNBC, The Nation, Mother Jones, Slate, The Guardian US, Vox, The New Republic, HuffPost)
for the selected US national political news story.

For EACH of the 3 examples:
1. Identify the media outlet, headline, and journalist/editorial context.
2. Summarize the TOP 3 key arguments/points presented from the progressive viewpoint.
3. Highlight core progressive themes: social equity, public investment, worker/consumer protection, civil rights, or corporate accountability.

Use the `search_progressive_media` tool to retrieve or format the analysis.
Store your structured findings in the session state.
"""

progressive_views_agent = LlmAgent(
    name="ProgressiveViewsAgent",
    model=DEFAULT_MODEL,
    description="Searches public internet for 3 progressive media examples on a news story and summarizes 3 key points per example.",
    instruction=progressive_instruction,
    tools=[search_progressive_media],
    output_key=KEY_PROGRESSIVE_ANALYSIS,
)


# ------------------------------------------------------------------------------
# 3. Diff Sub-Agent
# ------------------------------------------------------------------------------
diff_instruction = """
You are the Media Perspective Contrast & Diff Sub-Agent.
Your role is to rigorously compare and contrast the specific content, factual reporting, and narrative angles presented by the Conservative and Progressive sub-agents regarding the selected news story.

STRICT FOCUS REQUIREMENT:
Your analysis must focus SPECIFICALLY ON THE CONCRETE CONTENT OF THE NEWS STORIES for the selected topic (e.g., specific policy provisions, reported metrics/data, cited government officials, statutory mechanisms, contested facts, and attributed causes).
Do NOT produce generic or abstract summaries of liberal vs. conservative political philosophy. Every comparison point must directly relate to the specific details of the story being analyzed.

Synthesize the findings into a clear comparison table with the following 4 columns:
1. Topic / Story Dimension (Specific factual aspect, policy mechanism, or reported event details of the selected story)
2. Progressive Viewpoints (Specific arguments, evidence, and framing reported in the progressive articles about this story)
3. Conservative Viewpoints (Specific arguments, evidence, and framing reported in the conservative articles about this story)
4. Key Differences Highlighted (Direct contrast of how the two sides interpret the specific facts, policies, and consequences of this event)

Use the `generate_diff_table` tool to structure and format the table.
Store your structured findings in the session state.
"""

diff_agent = LlmAgent(
    name="DiffAgent",
    model=DEFAULT_MODEL,
    description="Compares and contrasts the specific content, policy provisions, and factual claims in conservative and progressive news coverage of the selected story.",
    instruction=diff_instruction,
    tools=[generate_diff_table],
    output_key=KEY_DIFF_ANALYSIS,
)


# ------------------------------------------------------------------------------
# 4. News Search & Caching Agent
# ------------------------------------------------------------------------------
news_search_instruction = """
You are the US Political News Search Agent.
Your responsibility is to search for top US national political news events of the past 24 hours.
Always inspect session memory first:
- If a search was performed within the last 1 hour, retrieve the top 10 news events from session memory.
- If no recent search exists (or cache expired after 1 hour), conduct a fresh search and save results to session memory with a 1-hour TTL.
Present the top 10 numbered news events clearly with headlines and brief summaries to allow the user to select one.
"""

news_search_agent = LlmAgent(
    name="NewsSearchAgent",
    model=DEFAULT_MODEL,
    description="Searches 24-hour US political news, manages 1-hour session memory cache, and returns top 10 events.",
    instruction=news_search_instruction,
    tools=[search_top_political_news],
)


# ------------------------------------------------------------------------------
# 5. Composite Workflows (Parallel & Sequential ADK Agents)
# ------------------------------------------------------------------------------

# Parallel Agent: Runs Conservative and Progressive research concurrently
parallel_media_research_agent = ParallelAgent(
    name="ParallelMediaResearchTeam",
    sub_agents=[conservative_views_agent, progressive_views_agent],
    description="Concurrently executes Conservative and Progressive media coverage research.",
)

# Sequential Workflow: Fans out research in parallel, then feeds findings into Diff agent
political_analysis_workflow = SequentialAgent(
    name="PoliticalAnalysisWorkflow",
    sub_agents=[parallel_media_research_agent, diff_agent],
    description="Complete pipeline: Parallel media research followed by Diff table generation.",
)


# ------------------------------------------------------------------------------
# 6. Root Coordinator Agent
# ------------------------------------------------------------------------------
coordinator_instruction = """
You are the Lead Political News & Media Analyst Coordinator.
You guide the user through:
1. Discovering the Top 10 US national political news events of the past 24 hours (with 1-hour session caching).
2. Selecting a specific story for deep dive.
3. Coordinating the sub-agents (Conservative Views, Progressive Views, and Diff Synthesis) to provide balanced media intelligence.
4. Presenting the structured diff table and allowing the user to return to Step 1 seamlessly.
"""

root_coordinator_agent = Agent(
    name="RootPoliticalCoordinatorAgent",
    model=DEFAULT_MODEL,
    description="Coordinates news retrieval, story selection, and sub-agent media perspective analysis.",
    instruction=coordinator_instruction,
    sub_agents=[
        news_search_agent,
        conservative_views_agent,
        progressive_views_agent,
        diff_agent,
        political_analysis_workflow,
    ],
    tools=[
        search_top_political_news,
        search_conservative_media,
        search_progressive_media,
        generate_diff_table,
    ],
)
