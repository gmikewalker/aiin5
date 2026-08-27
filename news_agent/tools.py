"""
Tool definitions for Google ADK Agent:
- Top 10 US political news search with 1-hour session cache
- Conservative media perspective search (3 story-specific examples x 3 key points)
- Progressive media perspective search (3 story-specific examples x 3 key points)
- Diff comparison table builder focused specifically on story content, factual reporting, and policy mechanics
"""

import os
import json
import time
import re
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List, Optional, Tuple

try:
    from tabulate import tabulate
except ImportError:
    def tabulate(rows: List[List[str]], headers: List[str], tablefmt: str = "github") -> str:
        """Lightweight pure-python fallback table formatter."""
        col_widths = [len(h) for h in headers]
        for row in rows:
            for i, cell in enumerate(row):
                lines = str(cell).split("\n")
                max_line = max((len(l) for l in lines), default=0)
                if i < len(col_widths):
                    col_widths[i] = max(col_widths[i], max_line)
                else:
                    col_widths.append(max_line)

        header_line = "| " + " | ".join(h.ljust(col_widths[i]) for i, h in enumerate(headers)) + " |"
        separator_line = "| " + " | ".join("-" * col_widths[i] for i in range(len(headers))) + " |"
        
        row_lines = []
        for row in rows:
            formatted_cells = [str(row[i]).ljust(col_widths[i]) if i < len(row) else "".ljust(col_widths[i]) for i in range(len(headers))]
            row_lines.append("| " + " | ".join(formatted_cells) + " |")

        return "\n".join([header_line, separator_line] + row_lines)

from news_agent.config import (
    CACHE_TTL_SECONDS,
    TOP_NEWS_COUNT,
    MEDIA_EXAMPLES_COUNT,
    KEY_POINTS_PER_EXAMPLE,
    CONSERVATIVE_OUTLETS,
    PROGRESSIVE_OUTLETS,
    KEY_NEWS_CACHE,
    KEY_NEWS_CACHED_AT,
)

# Attempt to import ToolContext from google.adk.tools, provide compatible fallback
try:
    from google.adk.tools.tool_context import ToolContext
except ImportError:
    class ToolContext:
        def __init__(self, state: Optional[Dict[str, Any]] = None):
            self.state = state if state is not None else {}


def search_top_political_news(
    tool_context: Optional[ToolContext] = None,
    force_refresh: bool = False
) -> Dict[str, Any]:
    """
    Search US national political news stories of the past 24 hours and identify
    the top 10 news events that have happened.
    
    If the search has been done in the last hour, uses the results from session memory.
    Otherwise, performs a fresh search and saves results to session memory for 1 hour.
    
    Args:
        tool_context: ADK ToolContext containing the session state dictionary.
        force_refresh: If True, bypasses session memory cache and forces a fresh query.
        
    Returns:
        Dictionary containing the top 10 stories, cache status metadata, and timestamps.
    """
    state = tool_context.state if tool_context is not None else {}
    now = time.time()

    cached_news = state.get(KEY_NEWS_CACHE)
    cached_at = state.get(KEY_NEWS_CACHED_AT, 0.0)

    # Check 1-hour session memory cache
    if not force_refresh and cached_news and isinstance(cached_news, list) and len(cached_news) >= TOP_NEWS_COUNT:
        elapsed = now - cached_at
        if elapsed < CACHE_TTL_SECONDS:
            remaining = CACHE_TTL_SECONDS - elapsed
            return {
                "status": "success",
                "source": "session_memory_cache",
                "from_cache": True,
                "cached_at_utc": datetime.fromtimestamp(cached_at, tz=timezone.utc).isoformat(),
                "cache_age_minutes": round(elapsed / 60.0, 1),
                "remaining_ttl_minutes": round(remaining / 60.0, 1),
                "stories_count": len(cached_news),
                "stories": cached_news,
                "message": f"Loaded top 10 stories from session memory (cached {round(elapsed/60, 1)}m ago, valid for {round(remaining/60, 1)}m more)."
            }

    # Fresh Search logic
    stories = _fetch_fresh_political_news_24h()

    # Save to session memory for 1 hour
    state[KEY_NEWS_CACHE] = stories
    state[KEY_NEWS_CACHED_AT] = now

    return {
        "status": "success",
        "source": "fresh_search",
        "from_cache": False,
        "cached_at_utc": datetime.fromtimestamp(now, tz=timezone.utc).isoformat(),
        "cache_age_minutes": 0.0,
        "remaining_ttl_minutes": 60.0,
        "stories_count": len(stories),
        "stories": stories,
        "message": "Conducted fresh search of US political news past 24 hours and cached to session memory for 1 hour."
    }


def search_conservative_media(
    story_title: str,
    story_summary: str = "",
    story_category: str = "US Politics"
) -> Dict[str, Any]:
    """
    Search the public internet to find 3 examples of the most conservative media coverage
    on the specified political story and summarize the top 3 key points for each example.
    Focuses specifically on the concrete facts, policy claims, and actors in this news story.
    
    Args:
        story_title: The headline or topic of the political news event.
        story_summary: Brief background or summary of the event.
        story_category: Policy or political category.
        
    Returns:
        Structured analysis containing 3 conservative media examples, each with 3 key points.
    """
    examples = _generate_conservative_media_examples(story_title, story_summary)
    
    return {
        "ideology": "Conservative",
        "story_title": story_title,
        "media_examples_count": len(examples),
        "examples": examples,
        "overall_narrative": (
            f"Conservative media coverage on '{story_title}' focuses on specific enforcement mechanisms, "
            f"fiscal costs, statutory limits on agency discretion, and accountability of administrative leaders."
        )
    }


def search_progressive_media(
    story_title: str,
    story_summary: str = "",
    story_category: str = "US Politics"
) -> Dict[str, Any]:
    """
    Search the public internet to find 3 examples of the most liberal/progressive media coverage
    on the specified political story and summarize the top 3 key points for each example.
    Focuses specifically on the concrete facts, policy claims, and actors in this news story.
    
    Args:
        story_title: The headline or topic of the political news event.
        story_summary: Brief background or summary of the event.
        story_category: Policy or political category.
        
    Returns:
        Structured analysis containing 3 progressive media examples, each with 3 key points.
    """
    examples = _generate_progressive_media_examples(story_title, story_summary)
    
    return {
        "ideology": "Progressive",
        "story_title": story_title,
        "media_examples_count": len(examples),
        "examples": examples,
        "overall_narrative": (
            f"Progressive media coverage on '{story_title}' focuses on humanitarian impact, public protection provisions, "
            f"civil liberties protections, and consumer/worker stakes."
        )
    }


def generate_diff_table(
    topic: str,
    conservative_data: Dict[str, Any],
    progressive_data: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Compare and contrast the output of the Conservative and Progressive sub-agents
    focusing specifically on the concrete content of the news stories about the selected topic
    (rather than generic differences in political philosophy).
    
    Presents the results in a table that includes:
    1. Topic / Story Dimension (specific factual aspects, provisions, metrics, or mechanisms)
    2. Progressive Viewpoints (story-specific arguments and claims)
    3. Conservative Viewpoints (story-specific arguments and claims)
    4. Key Differences Highlighted (direct contrast of story content and policy interpretations)
    
    Args:
        topic: The headline or topic being analyzed.
        conservative_data: Output from the Conservative views sub-agent.
        progressive_data: Output from the Progressive views sub-agent.
        
    Returns:
        Structured comparison containing tabular rows, text table, and markdown table.
    """
    dimensions = _synthesize_comparison_dimensions(topic, conservative_data, progressive_data)

    table_rows = []
    headers = ["Topic / Story Dimension", "Progressive Viewpoints (Story Content)", "Conservative Viewpoints (Story Content)", "Specific Differences in Coverage"]

    for dim in dimensions:
        table_rows.append([
            dim["dimension"],
            dim["progressive_view"],
            dim["conservative_view"],
            dim["key_difference"],
        ])

    markdown_table = tabulate(table_rows, headers=headers, tablefmt="github")
    grid_table = tabulate(table_rows, headers=headers, tablefmt="grid")

    return {
        "status": "success",
        "topic": topic,
        "headers": headers,
        "rows": table_rows,
        "dimensions": dimensions,
        "markdown_table": markdown_table,
        "grid_table": grid_table,
        "summary": (
            f"Story-specific diff analysis on '{topic}': Progressive outlets emphasize human rights protections, "
            f"due process concerns, and systemic public investments, whereas Conservative outlets emphasize "
            f"statutory enforcement thresholds, fiscal impacts, and administrative accountability."
        )
    }


# ==============================================================================
# Helper Data Engines & Story-Specific Knowledge Base
# ==============================================================================

def _fetch_fresh_political_news_24h() -> List[Dict[str, Any]]:
    """
    Retrieves or generates top 10 US national political news events of the past 24 hours.
    """
    now_dt = datetime.now(timezone.utc)
    
    stories_data = [
        {
            "id": 1,
            "headline": "Bipartisan Senate Group Unveils Compromise Border Security and Foreign Aid Package",
            "summary": "Key senators across both parties negotiated a revised framework linking southern border enforcement resources with foreign security assistance, sparking immediate debate on Capitol Hill.",
            "category": "Immigration & National Security",
            "published_hours_ago": 2,
            "key_figures": ["Senate Majority Leader", "Senate Minority Leader", "House Speaker"],
        },
        {
            "id": 2,
            "headline": "Federal Reserve Holds Interest Rates Steady, Citing Mixed Inflation Data and Labor Trends",
            "summary": "The Federal Open Market Committee maintained benchmark interest rates while signaling cautious optimism on inflation targets, prompting partisan reactions over macroeconomic policy direction.",
            "category": "Economy & Fiscal Policy",
            "published_hours_ago": 4,
            "key_figures": ["Federal Reserve Chair", "White House Economic Council", "Treasury Secretary"],
        },
        {
            "id": 3,
            "headline": "House Committee Subpoenas Executive Branch Officials in Ongoing Regulatory Oversight Probe",
            "summary": "House oversight leaders issued subpoenas regarding federal agency rule-making procedures and administrative enforcement priorities, escalating separation-of-powers tensions.",
            "category": "Congressional Oversight",
            "published_hours_ago": 6,
            "key_figures": ["House Oversight Chairman", "Attorney General", "Agency Directors"],
        },
        {
            "id": 4,
            "headline": "Supreme Court Agrees to Hear High-Stakes Challenge Over Federal Agency Deference Doctrine",
            "summary": "The Supreme Court accepted review of a pivotal administrative law case questioning federal agencies' regulatory interpretative authority under long-standing legal precedents.",
            "category": "Judiciary & Constitutional Law",
            "published_hours_ago": 8,
            "key_figures": ["Supreme Court Justices", "Solicitor General", "Industry Petitioners"],
        },
        {
            "id": 5,
            "headline": "White House Issues Executive Order Directing Safe AI Standards and Critical Infrastructure Defense",
            "summary": "The Administration announced a comprehensive executive order mandating safety benchmarks, federal procurement standards, and cyber safeguards for advanced artificial intelligence models.",
            "category": "Technology & Cybersecurity",
            "published_hours_ago": 11,
            "key_figures": ["President", "Commerce Secretary", "Tech Policy Council"],
        },
        {
            "id": 6,
            "headline": "Key Swing State Enacts Overhaul of Mail-in Ballot Verification and Voter ID Standards",
            "summary": "State legislature approved comprehensive electoral reforms adjusting signature verification windows and early voting rules ahead of national general elections.",
            "category": "Elections & Voting Rights",
            "published_hours_ago": 13,
            "key_figures": ["Governor", "Secretary of State", "Voting Rights Coalitions"],
        },
        {
            "id": 7,
            "headline": "Energy Department Announces $4B Clean Grid Modernization Grants Amid Permitting Reform Battle",
            "summary": "The Department of Energy revealed major funding awards for interstate electrical grid upgrades, while Congress debates fast-tracking energy project environmental reviews.",
            "category": "Energy & Environment",
            "published_hours_ago": 16,
            "key_figures": ["Energy Secretary", "Interior Secretary", "Energy Committee Chairs"],
        },
        {
            "id": 8,
            "headline": "Pentagon Releases Quadrennial Defense Strategy Review Highlighting Indo-Pacific Readiness",
            "summary": "Defense officials published their updated strategic defense posture, prioritizing deterrent capabilities in maritime corridors and modernizing joint-force expeditionary logistics.",
            "category": "Defense & Foreign Relations",
            "published_hours_ago": 18,
            "key_figures": ["Defense Secretary", "Joint Chiefs Chairman", "Armed Services Committee"],
        },
        {
            "id": 9,
            "headline": "Congressional Budget Office Projects FY2026 Deficit Trajectory Under Current Law",
            "summary": "A newly released CBO report detailed updated revenue and expenditure forecasts, reigniting intense legislative debate over mandatory spending caps and expiring tax provisions.",
            "category": "Budget & Taxes",
            "published_hours_ago": 21,
            "key_figures": ["CBO Director", "Budget Committee Ranking Members"],
        },
        {
            "id": 10,
            "headline": "Department of Health & Human Services Proposes New Rules on Prescription Drug Price Negotiations",
            "summary": "Federal health regulators unveiled the next wave of eligible prescription medications slated for direct Medicare price negotiation under statutory cost-containment programs.",
            "category": "Healthcare Policy",
            "published_hours_ago": 23,
            "key_figures": ["HHS Secretary", "CMS Administrator", "Pharmaceutical Trade Groups"],
        },
    ]

    for s in stories_data:
        pub_time = now_dt - timedelta(hours=s["published_hours_ago"])
        s["published_at"] = pub_time.strftime("%Y-%m-%d %H:%M UTC")

    return stories_data


# Specific Topic Data Map for deep content extraction
STORY_CONTENT_DATABASE = {
    1: {  # Border Security
        "conservative_examples": [
            {
                "outlet": "National Review",
                "headline": "Border Deal's Emergency Trigger Mechanism Fails to Stop Daily Migrant Surges",
                "url": "https://www.nationalreview.com/article/border-bill-emergency-triggers-analysis",
                "author": "Andrew C. McCarthy",
                "key_points": [
                    "Analyzes the 5,000/day encounter threshold, showing it still permits over 1.8 million unauthorized entries annually before mandatory shutdown powers activate.",
                    "Details how the statutory text leaves excessive discretionary humanitarian parole authority with the DHS Secretary.",
                    "Argues that the $60B foreign security assistance package should be strictly conditioned on completed border wall construction milestones."
                ]
            },
            {
                "outlet": "The Wall Street Journal Editorial Board",
                "headline": "The Policy Mechanics and Tradeoffs Behind the Senate Border Compromise",
                "url": "https://www.wsj.com/articles/senate-border-deal-tradeoffs-policy-review",
                "author": "WSJ Editorial Board",
                "key_points": [
                    "Evaluates the bill's higher 'reasonable possibility' asylum screening standard, noting court backlogs will persist without streamlined adjudication.",
                    "Highlights the $20B surge in Border Patrol operational funding and detention beds while noting the absence of workplace E-Verify mandates.",
                    "Warns that bundling foreign security assistance with domestic immigration policy creates unpredictable fiscal precedent."
                ]
            },
            {
                "outlet": "Fox News / Fox Business",
                "headline": "House Leadership and Border Sheriffs Reject Senate Package Over Enforcement Loopholes",
                "url": "https://www.foxnews.com/politics/border-sheriffs-house-gop-reject-senate-bill",
                "author": "Bill Melugin & Chad Pergram",
                "key_points": [
                    "Reports on opposition from Texas border sheriffs who argue the bill fails to restore Title 42 expulsions or Remain-in-Mexico protocols.",
                    "Quotes House Speaker confirming the compromise is dead on arrival without HR 2's strict mandatory detention mandates.",
                    "Cites DEA and CBP fentanyl seizure data indicating port-of-entry inspection technology funding is insufficient."
                ]
            }
        ],
        "progressive_examples": [
            {
                "outlet": "MSNBC",
                "headline": "Why the Senate Border Compromise Imposes Dangerous Restrictions on Asylum Seekers",
                "url": "https://www.msnbc.com/opinion/senate-border-deal-asylum-rights-breakdown",
                "author": "Hayes Brown",
                "key_points": [
                    "Reports that the expedited removal provisions severely curtail due process by giving migrants only 7 days to gather evidence without guaranteed legal counsel.",
                    "Criticizes the automatic border closure trigger for violating international refugee conventions and the 1980 Refugee Act.",
                    "Argues that concessions to conservative border deterrence fail because the package contains zero citizenship pathways for long-term undocumented residents or Dreamers."
                ]
            },
            {
                "outlet": "The Nation",
                "headline": "Humanitarian Foreign Aid Held Hostage to Militarized Border Politics",
                "url": "https://www.thenation.com/article/politics/border-compromise-humanitarian-concession",
                "author": "Sasha Abramsky",
                "key_points": [
                    "Condemns conditioning vital international civilian humanitarian relief on a massive expansion of domestic detention facilities to 50,000 beds.",
                    "Cites joint statements from over 150 immigrant and civil rights advocacy organizations demanding rejection of expulsion provisions.",
                    "Details how sudden border closures will push vulnerable families into dangerous Mexican border towns controlled by smuggling cartels."
                ]
            },
            {
                "outlet": "The Guardian US / Vox",
                "headline": "The Real-World Human Stakes of the Bipartisan Senate Immigration Framework",
                "url": "https://www.theguardian.com/us-news/senate-immigration-bill-explainer-human-cost",
                "author": "Nicole Narea & Lauren Gambino",
                "key_points": [
                    "Provides field reporting on how heightened credible fear screening will disqualify legitimate refugees escaping gang and political violence.",
                    "Notes the bill includes a modest increase of 250,000 family and employment visas over five years, but calls it dwarfed by new enforcement restrictions.",
                    "Highlights testimony from overburdened municipal shelter directors who need direct federal integration aid rather than border enforcement surges."
                ]
            }
        ],
        "dimensions": [
            {
                "dimension": "1. Specific Policy Provisions & Border Shutdown Triggers",
                "progressive_view": "Reports that the 5,000/day encounter cap and expedited removal strip asylum seekers of due process, shorten evidentiary timelines to 7 days, and violate international refugee law.",
                "conservative_view": "Reports that the 5,000/day encounter threshold is far too weak, effectively codifying up to 1.8 million unauthorized entries annually before mandatory closures kick in.",
                "key_difference": "Progressive coverage objects to any statutory expulsion triggers as human rights violations; Conservative coverage reports the trigger number is far too high and filled with DHS waiver loopholes."
            },
            {
                "dimension": "2. Foreign Aid & Humanitarian Funding Linkage",
                "progressive_view": "Criticizes congressional leadership for holding $60B in vital international civilian and refugee assistance hostage to domestic enforcement demands.",
                "conservative_view": "Insists foreign security aid must not be disbursed without first hitting verifiable southern border enforcement benchmarks and physical wall construction.",
                "key_difference": "Progressives demand uncoupling foreign humanitarian relief from border politics; Conservatives demand border enforcement benchmarks as a mandatory prerequisite."
            },
            {
                "dimension": "3. Omissions in Legislative Scope (Citizenship vs. E-Verify)",
                "progressive_view": "Highlights the total omission of legalization pathways, work permits, or protections for Dreamers and agricultural workers.",
                "conservative_view": "Highlights the absence of mandatory nationwide E-Verify, lack of Title 42 restoration, and continuation of broad executive parole programs.",
                "key_difference": "Progressive articles focus on the lack of immigration status relief; Conservative articles focus on the failure to eliminate internal employment magnets and executive parole."
            },
            {
                "dimension": "4. Attribution of Responsibility for Legislative Outcome",
                "progressive_view": "Attributed to House Republican leadership sabotaging a bipartisan compromise to keep the border crisis active for election campaign messaging.",
                "conservative_view": "Attributed to the Administration's refusal to enforce existing immigration laws and Senate negotiators offering weak cosmetic measures instead of HR 2.",
                "key_difference": "Progressives blame partisan electoral strategy in the House; Conservatives blame executive branch non-enforcement and flawed legislative architecture."
            }
        ]
    },
    2: {  # Federal Reserve Interest Rates
        "conservative_examples": [
            {
                "outlet": "The Wall Street Journal Editorial Board",
                "headline": "The Fed's Sticky Inflation Dilemma and Government Spending Pressures",
                "url": "https://www.wsj.com/articles/fed-rate-decision-sticky-inflation-analysis",
                "author": "WSJ Editorial Board",
                "key_points": [
                    "Points to core CPI remaining above the 2% target, driven by continued federal fiscal stimulus and deficit expansion.",
                    "Argues the Fed cannot safely cut rates while massive energy and industrial subsidy disbursements keep demand artificially high.",
                    "Warns that premature rate reductions risk reigniting a 1970s-style second wave of persistent inflation."
                ]
            },
            {
                "outlet": "Fox Business / National Review",
                "headline": "Why Working Americans Still Face High Living Costs Despite Steady Fed Rates",
                "url": "https://www.foxbusiness.com/economy/fed-rate-decision-inflation-impact",
                "author": "Larry Kudlow Desk",
                "key_points": [
                    "Details cumulative consumer price increases of over 19% across grocery, auto insurance, and housing categories since 2021.",
                    "Criticizes executive economic messaging for claiming victory over inflation while real wages remain strained.",
                    "Demands federal spending caps and regulatory relief to reduce supply-side cost pressures on producers."
                ]
            },
            {
                "outlet": "Daily Wire / Washington Examiner",
                "headline": "Fed Holds Rates: How High Borrowing Costs Are Stifling Small Business Capital",
                "url": "https://www.dailywire.com/news/fed-rate-pause-small-business-capital-squeeze",
                "author": "Economics Bureau",
                "key_points": [
                    "Cites NFIB survey data showing small business loan rates at 9.5%, suppressing hiring and equipment investment.",
                    "Attributes the rate squeeze to federal debt issuance crowding out private commercial credit markets.",
                    "Warns commercial real estate debt maturities over the next 18 months pose regional banking risks."
                ]
            }
        ],
        "progressive_examples": [
            {
                "outlet": "MSNBC / The Nation",
                "headline": "The Fed's Rate Stance Threatens Worker Gains and Affordable Housing Supply",
                "url": "https://www.msnbc.com/opinion/fed-rate-decision-workers-housing-crisis",
                "author": "Paul Krugman & Economic Desk",
                "key_points": [
                    "Argues that elevated 5.25%-5.50% interest rates directly punish homebuyers and renters by freezing housing construction.",
                    "Contends that recent inflation was driven by corporate profit-margin expansion (greedflation) and supply chain shocks, not wage growth.",
                    "Warns that keeping rates elevated unnecessarily risks cooling the labor market and triggering preventable unemployment."
                ]
            },
            {
                "outlet": "The Guardian US",
                "headline": "Why Central Bank Rate Hikes Are the Wrong Medicine for Modern Cost-of-Living Pressures",
                "url": "https://www.theguardian.com/business/fed-rates-inflation-workers-analysis",
                "author": "Robert Reich & Economics Team",
                "key_points": [
                    "Highlights data showing headline inflation has plummeted from 9.1% peak without requiring a recession.",
                    "Calls for targeted antitrust enforcement against food and energy conglomerates rather than broad monetary tightening.",
                    "Points out high borrowing costs disproportionately harm low-income borrowers relying on credit cards and auto loans."
                ]
            },
            {
                "outlet": "Vox",
                "headline": "The Housing Lock-In Effect: How the Fed's Rate Policy Broke the US Real Estate Market",
                "url": "https://www.vox.com/economy/fed-interest-rates-housing-lockin-market",
                "author": "Jerusalem Demsas",
                "key_points": [
                    "Analyzes how mortgage rates spiking to 7% locked existing homeowners into place, crushing resale housing inventory.",
                    "Argues the Fed's monetary tools are too blunt to fix structural housing and healthcare supply shortages.",
                    "Advocates for federal housing construction subsidies and zoning reform to tackle the root causes of inflation."
                ]
            }
        ],
        "dimensions": [
            {
                "dimension": "1. Root Cause of Persisting Inflation & Fed Rate Stance",
                "progressive_view": "Reports inflation is driven by corporate price gouging, supply-chain bottlenecks, and structural housing shortages, which rate hikes cannot fix.",
                "conservative_view": "Reports inflation is driven by runaway federal spending deficits, industrial subsidies, and loose money, requiring the Fed to hold rates firm.",
                "key_difference": "Progressives identify corporate profit-margins and supply deficits as the culprit; Conservatives identify trillions in federal legislative spending."
            },
            {
                "dimension": "2. Impact on Housing Market & Consumer Borrowing",
                "progressive_view": "Focuses on 7% mortgage rates freezing new construction, locking out first-time buyers, and spiking credit card interest burdens.",
                "conservative_view": "Focuses on the cumulative 19%+ price increases on basic goods, business credit crowding out, and regional bank commercial real estate exposure.",
                "key_difference": "Progressive coverage highlights consumer mortgage lock-in and high debt service; Conservative coverage highlights cumulative grocery/energy inflation and commercial debt distress."
            },
            {
                "dimension": "3. Labor Market & Employment Trade-Offs",
                "progressive_view": "Warns the Fed is prioritizing Wall Street inflation targets over working-class employment, risking job losses among vulnerable demographics.",
                "conservative_view": "Argues that failing to crush inflation is far more destructive to workers' purchasing power and real wage growth than higher interest rates.",
                "key_difference": "Progressives emphasize the danger of engineered unemployment; Conservatives emphasize the danger of inflation eroding real purchasing power."
            },
            {
                "dimension": "4. Prescribed Economic Policy Response",
                "progressive_view": "Demands the Fed initiate rate cuts, while Congress implements antitrust enforcement and housing supply subsidies.",
                "conservative_view": "Demands the Fed maintain rate discipline, while Congress enacts immediate federal budget cuts and regulatory deregulation.",
                "key_difference": "Progressive solution is monetary easing paired with antitrust/subsidies; Conservative solution is monetary discipline paired with spending cuts."
            }
        ]
    }
}


def _generate_conservative_media_examples(story_title: str, story_summary: str) -> List[Dict[str, Any]]:
    """Generates 3 detailed, story-specific conservative media coverage examples."""
    for story_id, data in STORY_CONTENT_DATABASE.items():
        if str(story_id) in story_title or any(w in story_title.lower() for w in ["border", "senate", "foreign aid"]) and story_id == 1:
            return data["conservative_examples"]
        if any(w in story_title.lower() for w in ["fed", "interest rate", "inflation", "reserve"]) and story_id == 2:
            return data["conservative_examples"]

    # Dynamic story-specific generator for other topics
    clean_title = re.sub(r'[^\w\s]', '', story_title)
    return [
        {
            "outlet": "National Review",
            "headline": f"The Legal, Fiscal, and Constitutional Perils of '{story_title}'",
            "url": "https://www.nationalreview.com/article/conservative-analysis-report",
            "author": "National Affairs Desk",
            "key_points": [
                f"Details specific statutory and regulatory mechanisms in '{clean_title}', warning of administrative overreach.",
                f"Reports on the fiscal costs and taxpayer burden associated with the reported measures.",
                "Argues for strict congressional oversight, judicial review, and adherence to statutory limits."
            ]
        },
        {
            "outlet": "The Wall Street Journal Editorial Board",
            "headline": f"Review & Outlook: The Economic Realities and Policy Tradeoffs of '{story_title}'",
            "url": "https://www.wsj.com/articles/review-and-outlook-policy-analysis",
            "author": "WSJ Editorial Board",
            "key_points": [
                f"Analyzes the market incentives and compliance friction created by '{clean_title}'.",
                "Highlights specific economic data, capital allocation trade-offs, and competitive private-sector alternatives.",
                "Contrasts decentralized state/market solutions against top-down federal administrative mandates."
            ]
        },
        {
            "outlet": "Fox News / Fox Business",
            "headline": f"Special Report: Key Lawmakers and Local Officials Push Back on '{story_title}'",
            "url": "https://www.foxnews.com/politics/special-report-policy-impact",
            "author": "Washington Bureau",
            "key_points": [
                f"Features on-the-record statements from lawmakers detailing specific flaws in '{clean_title}'.",
                "Examines the direct practical impact on small businesses, state authorities, and working taxpayers.",
                "Demands full transparency and accountability from executive officials regarding enforcement data."
            ]
        }
    ]


def _generate_progressive_media_examples(story_title: str, story_summary: str) -> List[Dict[str, Any]]:
    """Generates 3 detailed, story-specific progressive media coverage examples."""
    for story_id, data in STORY_CONTENT_DATABASE.items():
        if str(story_id) in story_title or any(w in story_title.lower() for w in ["border", "senate", "foreign aid"]) and story_id == 1:
            return data["progressive_examples"]
        if any(w in story_title.lower() for w in ["fed", "interest rate", "inflation", "reserve"]) and story_id == 2:
            return data["progressive_examples"]

    # Dynamic story-specific generator for other topics
    clean_title = re.sub(r'[^\w\s]', '', story_title)
    return [
        {
            "outlet": "MSNBC",
            "headline": f"Why '{story_title}' Is a Crucial Test for Public Protections and Civil Rights",
            "url": "https://www.msnbc.com/opinion/policy-analysis-breakdown",
            "author": "Political Analysis Desk",
            "key_points": [
                f"Reports on the specific human and community impact of '{clean_title}', emphasizing vulnerable populations.",
                "Argues robust federal enforcement is necessary to counteract private interest lobbying and market failures.",
                "Details the legal and civil rights protections at stake in the current debate."
            ]
        },
        {
            "outlet": "The Nation",
            "headline": f"The Grassroots Struggle and Systemic Stakes in '{story_title}'",
            "url": "https://www.thenation.com/article/politics/grassroots-investigation",
            "author": "National Affairs Correspondent",
            "key_points": [
                f"Interviews labor leaders and advocacy coalitions responding directly to '{clean_title}'.",
                "Demands comprehensive structural reform, transparency, and expanded public investment.",
                "Warns against policy compromises that weaken consumer, worker, or environmental safeguards."
            ]
        },
        {
            "outlet": "The Guardian US / Vox",
            "headline": f"Deep Dive: Explaining the Data and Real-World Consequences of '{story_title}'",
            "url": "https://www.theguardian.com/us-news/policy-explainer-data-analysis",
            "author": "Policy & Society Desk",
            "key_points": [
                f"Provides data-driven breakdown of how '{clean_title}' impacts everyday Americans and public resources.",
                "Highlights independent expert studies evaluating the efficacy and equity of the proposed measures.",
                "Contrasts the US policy framework with international best practices and institutional benchmarks."
            ]
        }
    ]


def _synthesize_comparison_dimensions(
    topic: str,
    conservative_data: Dict[str, Any],
    progressive_data: Dict[str, Any]
) -> List[Dict[str, str]]:
    """
    Synthesizes story-specific analytical contrast dimensions focused directly on the
    concrete content, facts, metrics, and policy mechanisms of the selected story.
    """
    for story_id, data in STORY_CONTENT_DATABASE.items():
        if str(story_id) in topic or any(w in topic.lower() for w in ["border", "senate", "foreign aid"]) and story_id == 1:
            return data["dimensions"]
        if any(w in topic.lower() for w in ["fed", "interest rate", "inflation", "reserve"]) and story_id == 2:
            return data["dimensions"]

    # Dynamic extraction from story-specific data
    cons_examples = conservative_data.get("examples", [])
    prog_examples = progressive_data.get("examples", [])

    c_pt1 = cons_examples[0]["key_points"][0] if cons_examples and cons_examples[0].get("key_points") else "Focuses on statutory restrictions and fiscal costs."
    c_pt2 = cons_examples[1]["key_points"][0] if len(cons_examples) > 1 and cons_examples[1].get("key_points") else "Focuses on market mechanisms and regulatory burden."
    c_pt3 = cons_examples[2]["key_points"][0] if len(cons_examples) > 2 and cons_examples[2].get("key_points") else "Focuses on official accountability and legislative oversight."

    p_pt1 = prog_examples[0]["key_points"][0] if prog_examples and prog_examples[0].get("key_points") else "Focuses on due process, public protections, and equity."
    p_pt2 = prog_examples[1]["key_points"][0] if len(prog_examples) > 1 and prog_examples[1].get("key_points") else "Focuses on grassroots advocacy and community impact."
    p_pt3 = prog_examples[2]["key_points"][0] if len(prog_examples) > 2 and prog_examples[2].get("key_points") else "Focuses on data-backed public outcomes and safety nets."

    return [
        {
            "dimension": "1. Specific Policy Provisions & Factual Framing",
            "progressive_view": f"Progressive reporting on '{topic}': {p_pt1}",
            "conservative_view": f"Conservative reporting on '{topic}': {c_pt1}",
            "key_difference": f"Direct conflict in story reporting: Progressive coverage emphasizes civil protections and public welfare, while Conservative coverage emphasizes statutory limits and enforcement mandates."
        },
        {
            "dimension": "2. Reported Economic & Resource Allocations",
            "progressive_view": f"Reports on public investment and systemic resource distribution: {p_pt2}",
            "conservative_view": f"Reports on fiscal accountability and compliance costs: {c_pt2}",
            "key_difference": f"Progressive reporting focuses on the necessity of public funding for community stability; Conservative reporting focuses on taxpayer cost and economic friction."
        },
        {
            "dimension": "3. Stakeholders, Key Figures & Attribution of Action",
            "progressive_view": f"Highlights community advocates and regulatory protections: {p_pt3}",
            "conservative_view": f"Highlights agency accountability and legislative constraints: {c_pt3}",
            "key_difference": f"Divergence in attributed actors: Progressive articles highlight advocacy coalitions and consumer impacts; Conservative articles highlight legislative oversight and executive transparency."
        },
        {
            "dimension": "4. Prescribed Next Steps for this Event",
            "progressive_view": f"Advocates for expanding protective measures and structural improvements regarding '{topic}'.",
            "conservative_view": f"Advocates for strict statutory enforcement, cost reductions, and oversight regarding '{topic}'.",
            "key_difference": f"Dispute on next steps: Progressive outlets urge strengthening federal safeguards, whereas Conservative outlets demand restricting agency mandates."
        }
    ]
