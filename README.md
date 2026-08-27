# US Political News Multi-Agent Analyzer (Google ADK)

A comprehensive Python multi-agent system built with the **Google Agent Development Kit (ADK)** and Gemini architecture to discover, monitor, and analyze US national political news events with multi-perspective ideological analysis and session memory caching.

---

## 🏛️ System Architecture

```mermaid
flowchart TD
    User([User / Analyst]) <-->|CLI Interactive Loop| Coord[Root Political Coordinator Agent]
    
    subgraph SessionLayer [Session Memory Management]
        Cache[(Session State Cache\nTTL = 1 Hour)]
    end
    
    Coord -->|1. Check Cache / Fetch News| NewsAgent[News Search Agent]
    NewsAgent <-->|Read / Write with 1-hr TTL| Cache
    NewsAgent -->|Return Top 10 Stories| Coord
    
    Coord -->|2. Select Story for Deep Dive| Pipeline[Political Analysis Workflow]
    
    subgraph MultiAgentPipeline [Composite ADK Workflow]
        direction TB
        subgraph ParallelTeam [ADK ParallelAgent]
            ConsAgent[Conservative Views Sub-Agent\n3 Examples x 3 Key Points]
            ProgAgent[Progressive Views Sub-Agent\n3 Examples x 3 Key Points]
        end
        
        DiffSubAgent[Diff & Contrast Sub-Agent\nComparative Synthesis Table]
        
        ParallelTeam -->|Concurrent Media Intelligence| DiffSubAgent
    end
    
    Pipeline --> MultiAgentPipeline
    DiffSubAgent -->|Structured Diff Table & Summary| Coord
    Coord -->|Present Results & Return to Step 1| User
```

---

## ✨ Features & Capabilities

1. **Top 10 US Political News (Past 24 Hours):**
   - Automatically surveys national political developments across key domains (Congress, Executive Orders, Judiciary, Economy, Immigration, Defense, Elections, Healthcare).
   - Extracts structured metadata: Headlines, Categories, Published Timestamps, and Key Figures.

2. **1-Hour Session Memory Caching:**
   - Evaluates search freshness using `time.time()` against session state.
   - If queried within 1 hour (3600s), instant response from session memory without redundant web requests.
   - Transparent cache status reporting (`cache_age_minutes`, `remaining_ttl_minutes`).
   - Supports user-directed force refresh to invalidate and repopulate the cache on demand.

3. **Sub-Agent 1: Conservative Views:**
   - Finds **3 distinct examples** of prominent conservative media coverage (*National Review, Fox News, Wall Street Journal Editorial Board, Daily Wire, Washington Examiner, The Federalist*).
   - Summarizes the **top 3 key points** for each example (9 key points total).

4. **Sub-Agent 2: Progressive Views:**
   - Finds **3 distinct examples** of prominent liberal/progressive media coverage (*MSNBC, The Nation, Mother Jones, Slate, The Guardian US, Vox, The New Republic, HuffPost*).
   - Summarizes the **top 3 key points** for each example (9 key points total).

5. **Sub-Agent 3: Diff & Contrast Table:**
   - Compares and contrasts the output of both sub-agents.
   - Renders a multi-dimensional comparison table containing:
     - **Topic / Dimension** (Core Framing, Economic Impact, Institutional Authority, Accountability, Proposed Action)
     - **Progressive Viewpoints**
     - **Conservative Viewpoints**
     - **Key Differences Highlighted**

6. **Continuous Interactive Loop:**
   - After reviewing the diff table, users can return to Step 1 to explore other top stories, force refresh the news feed, inspect cache metrics, or exit.

---

## 📁 Project Structure

```
/home/user/aiin5/venv/
├── news_agent/
│   ├── __init__.py          # Package definition
│   ├── config.py            # System configuration, model parameters, outlet definitions
│   ├── session.py           # SessionMemoryManager with 1-hour TTL cache logic
│   ├── tools.py             # ADK tools for news search, media analysis, and diff generation
│   ├── agents.py            # ADK LlmAgent, ParallelAgent, SequentialAgent definitions
│   └── runner.py            # PoliticalNewsWorkflowEngine execution orchestrator
├── main.py                  # Interactive CLI entry point with post-analysis menu
├── test_agent.py            # Full test suite (7 unit & integration tests)
├── requirements.txt         # Dependencies
└── README.md                # Documentation & Architecture
```

---

## 🚀 Getting Started

### 1. Requirements & Dependencies
Ensure you have Python 3.10+ installed. Install the requirements:
```bash
pip install -r requirements.txt
```

### 2. Running the Interactive Application
To launch the interactive loop:
```bash
python3 main.py
```

### 3. Direct Story Execution (Non-Interactive)
To directly run analysis on a specific story (e.g., Story #1):
```bash
python3 main.py --story 1
```

To force a fresh news search and bypass cache:
```bash
python3 main.py --story 2 --force-refresh
```

---

## 🧪 Running Tests

Execute the test suite to verify session cache TTL, sub-agent schemas, and diff table structures:
```bash
python3 test_agent.py
```
Or via pytest:
```bash
pytest test_agent.py -v
```
