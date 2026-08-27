#!/usr/bin/env python3
"""
ADK Web UI Server - Visual Development & Preview Interface for Google ADK Agents.
Provides a local web interface to test, inspect, and preview the Political News Multi-Agent System.
"""

import sys
import os
import json
import time
import argparse
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

from news_agent.runner import PoliticalNewsWorkflowEngine
from news_agent.config import DEFAULT_MODEL, APP_NAME

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Google ADK Web UI - Political News Multi-Agent Preview</title>
    <style>
        :root {
            --primary: #1a73e8;
            --primary-dark: #1557b0;
            --surface: #ffffff;
            --background: #f8f9fa;
            --text-main: #202124;
            --text-muted: #5f6368;
            --border: #dadce0;
            --conservative-color: #d93025;
            --progressive-color: #1a73e8;
            --diff-color: #188038;
            --card-shadow: 0 1px 3px rgba(60,64,67,0.3), 0 4px 8px 3px rgba(60,64,67,0.15);
        }
        * { box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; }
        body { background: var(--background); color: var(--text-main); display: flex; flex-direction: column; min-height: 100vh; }
        
        /* Top App Bar */
        header {
            background: #ffffff;
            border-bottom: 1px solid var(--border);
            padding: 12px 24px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            position: sticky;
            top: 0;
            z-index: 100;
        }
        .logo-area { display: flex; align-items: center; gap: 12px; }
        .logo-badge {
            background: #e8f0fe;
            color: var(--primary);
            font-weight: 700;
            font-size: 14px;
            padding: 4px 8px;
            border-radius: 4px;
            letter-spacing: 0.5px;
        }
        .logo-title { font-size: 18px; font-weight: 600; color: #1f1f1f; }
        .session-badge {
            display: flex;
            align-items: center;
            gap: 16px;
            font-size: 13px;
            color: var(--text-muted);
        }
        .status-pill {
            background: #e6f4ea;
            color: #137333;
            padding: 4px 10px;
            border-radius: 12px;
            font-weight: 500;
            display: inline-flex;
            align-items: center;
            gap: 6px;
        }
        .status-dot { width: 8px; height: 8px; background: #137333; border-radius: 50%; }

        /* Main Container */
        .container {
            max-width: 1400px;
            width: 100%;
            margin: 0 auto;
            padding: 24px;
            display: grid;
            grid-template-columns: 380px 1fr;
            gap: 24px;
            flex: 1;
        }

        /* Sidebar Panels */
        .sidebar { display: flex; flex-direction: column; gap: 20px; }
        .card {
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: 8px;
            padding: 16px;
            box-shadow: 0 1px 2px rgba(0,0,0,0.05);
        }
        .card-header {
            font-size: 15px;
            font-weight: 600;
            margin-bottom: 12px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            border-bottom: 1px solid var(--border);
            padding-bottom: 8px;
        }
        .btn {
            background: var(--primary);
            color: #ffffff;
            border: none;
            padding: 8px 14px;
            border-radius: 6px;
            font-size: 13px;
            font-weight: 500;
            cursor: pointer;
            transition: background 0.2s;
        }
        .btn:hover { background: var(--primary-dark); }
        .btn-outline {
            background: transparent;
            color: var(--primary);
            border: 1px solid var(--border);
        }
        .btn-outline:hover { background: #f1f3f4; }
        .btn-sm { padding: 4px 8px; font-size: 12px; }

        /* News List */
        .news-list { display: flex; flex-direction: column; gap: 10px; max-height: 600px; overflow-y: auto; }
        .news-item {
            border: 1px solid var(--border);
            border-radius: 6px;
            padding: 10px;
            cursor: pointer;
            transition: all 0.2s;
            background: #ffffff;
        }
        .news-item:hover, .news-item.active {
            border-color: var(--primary);
            background: #f8fbff;
        }
        .news-num {
            display: inline-block;
            background: #e8f0fe;
            color: var(--primary);
            font-size: 11px;
            font-weight: 700;
            padding: 2px 6px;
            border-radius: 4px;
            margin-right: 6px;
        }
        .news-category { font-size: 11px; color: var(--text-muted); text-transform: uppercase; letter-spacing: 0.5px; }
        .news-title { font-size: 13px; font-weight: 600; margin: 4px 0; line-height: 1.4; color: #1a0dab; }
        .news-summary { font-size: 12px; color: var(--text-muted); line-height: 1.3; }

        /* Main Workspace */
        .workspace { display: flex; flex-direction: column; gap: 20px; }
        
        /* Agent Hierarchy Banner */
        .agents-tree {
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 12px;
        }
        .agent-node {
            background: #ffffff;
            border: 1px solid var(--border);
            border-radius: 6px;
            padding: 12px;
            text-align: center;
        }
        .agent-node.active { border-color: var(--primary); background: #e8f0fe; }
        .agent-role { font-size: 11px; font-weight: 700; text-transform: uppercase; color: var(--text-muted); margin-bottom: 4px; }
        .agent-name { font-size: 13px; font-weight: 600; }

        /* Output Sections */
        .output-panel { display: flex; flex-direction: column; gap: 16px; }
        .perspective-grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 16px;
        }
        .perspective-card {
            background: #ffffff;
            border: 1px solid var(--border);
            border-radius: 8px;
            padding: 16px;
        }
        .perspective-card.conservative { border-top: 4px solid var(--conservative-color); }
        .perspective-card.progressive { border-top: 4px solid var(--progressive-color); }
        .perspective-title { font-size: 14px; font-weight: 700; margin-bottom: 12px; display: flex; align-items: center; justify-content: space-between; }
        .media-example {
            border-bottom: 1px solid #f1f3f4;
            padding-bottom: 10px;
            margin-bottom: 10px;
        }
        .media-example:last-child { border-bottom: none; padding-bottom: 0; margin-bottom: 0; }
        .media-outlet { font-weight: 600; font-size: 13px; color: #202124; }
        .media-headline { font-size: 12px; font-style: italic; color: #3c4043; margin: 2px 0 6px 0; }
        .key-points-list { list-style: none; padding-left: 0; }
        .key-points-list li {
            font-size: 12px;
            color: #3c4043;
            margin-bottom: 4px;
            position: relative;
            padding-left: 14px;
            line-height: 1.35;
        }
        .key-points-list li::before {
            content: "•";
            position: absolute;
            left: 0;
            color: var(--text-muted);
            font-weight: bold;
        }

        /* Diff Table */
        .diff-container {
            background: #ffffff;
            border: 1px solid var(--border);
            border-top: 4px solid var(--diff-color);
            border-radius: 8px;
            padding: 16px;
        }
        .diff-table {
            width: 100%;
            border-collapse: collapse;
            font-size: 12.5px;
            margin-top: 12px;
        }
        .diff-table th {
            background: #f1f3f4;
            padding: 10px 12px;
            text-align: left;
            font-weight: 600;
            border-bottom: 2px solid var(--border);
        }
        .diff-table td {
            padding: 10px 12px;
            border-bottom: 1px solid var(--border);
            vertical-align: top;
            line-height: 1.4;
        }
        .diff-table tr:hover { background: #fafafa; }
        .col-dimension { font-weight: 600; width: 18%; color: #202124; }
        .col-prog { width: 27%; color: #185abc; }
        .col-cons { width: 27%; color: #c5221f; }
        .col-diff { width: 28%; font-weight: 500; color: #137333; background: #f6fbf7; }

        .loading-overlay {
            display: none;
            text-align: center;
            padding: 40px;
            color: var(--text-muted);
            font-size: 14px;
        }
        .spinner {
            border: 3px solid #f3f3f3;
            border-top: 3px solid var(--primary);
            border-radius: 50%;
            width: 28px;
            height: 28px;
            animation: spin 1s linear infinite;
            margin: 0 auto 12px auto;
        }
        @keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }
    </style>
</head>
<body>
    <header>
        <div class="logo-area">
            <span class="logo-badge">ADK 2.0</span>
            <span class="logo-title">US Political News Multi-Agent System</span>
        </div>
        <div class="session-badge">
            <span id="cache-indicator" class="status-pill">
                <span class="status-dot"></span>
                <span id="cache-text">Session Memory Cache: Active (1h TTL)</span>
            </span>
            <span>App: <strong>us_political_news_analyzer</strong></span>
            <span>Model: <strong>gemini-3.7-flash</strong></span>
        </div>
    </header>

    <div class="container">
        <!-- Sidebar: News Discovery & Cache Control -->
        <div class="sidebar">
            <div class="card">
                <div class="card-header">
                    <span>📰 Top 10 News (Past 24h)</span>
                    <button class="btn btn-outline btn-sm" onclick="fetchNews(true)">🔄 Force Refresh</button>
                </div>
                <div id="cache-details" style="font-size: 12px; color: var(--text-muted); margin-bottom: 10px;">
                    Checking session memory...
                </div>
                <div id="news-list" class="news-list">
                    <!-- News stories loaded here -->
                </div>
            </div>

            <div class="card">
                <div class="card-header">
                    <span>⚙️ Session Memory Inspector</span>
                </div>
                <div id="session-info" style="font-size: 12px; line-height: 1.6; color: #3c4043;">
                    Loading session metrics...
                </div>
            </div>
        </div>

        <!-- Main Content Area -->
        <div class="workspace">
            <!-- ADK Multi-Agent Architecture Nodes -->
            <div class="agents-tree">
                <div class="agent-node active">
                    <div class="agent-role">Coordinator</div>
                    <div class="agent-name">RootPoliticalCoordinator</div>
                </div>
                <div class="agent-node">
                    <div class="agent-role">Sub-Agent 1</div>
                    <div class="agent-name">ConservativeViewsAgent</div>
                </div>
                <div class="agent-node">
                    <div class="agent-role">Sub-Agent 2</div>
                    <div class="agent-name">ProgressiveViewsAgent</div>
                </div>
                <div class="agent-node">
                    <div class="agent-role">Sub-Agent 3</div>
                    <div class="agent-name">DiffSynthesisAgent</div>
                </div>
            </div>

            <!-- Loading Spinner -->
            <div id="loading" class="loading-overlay">
                <div class="spinner"></div>
                <div id="loading-text">Orchestrating ADK Sub-Agents...</div>
            </div>

            <!-- Analysis Output Panels -->
            <div id="output-area" class="output-panel">
                <div id="welcome-message" class="card" style="text-align: center; padding: 48px;">
                    <h2 style="margin-bottom: 8px; color: #202124;">Select a Political News Story to Analyze</h2>
                    <p style="color: var(--text-muted); font-size: 14px; max-width: 600px; margin: 0 auto;">
                        Select any of the top 10 news events from the left sidebar to invoke the <strong>Conservative</strong>, <strong>Progressive</strong>, and <strong>Diff</strong> sub-agents for side-by-side comparative analysis.
                    </p>
                </div>

                <div id="results-container" style="display: none; flex-direction: column; gap: 20px;">
                    <!-- Active Story Title -->
                    <div class="card" style="border-left: 4px solid var(--primary);">
                        <h2 id="active-story-title" style="font-size: 18px; margin-bottom: 6px;"></h2>
                        <p id="active-story-summary" style="font-size: 13px; color: var(--text-muted);"></p>
                    </div>

                    <!-- Side-by-Side Perspectives Grid -->
                    <div class="perspective-grid">
                        <!-- Conservative Views -->
                        <div class="perspective-card conservative">
                            <div class="perspective-title">
                                <span style="color: var(--conservative-color);">🔴 Conservative Views Sub-Agent</span>
                                <span style="font-size: 11px; font-weight: normal; color: var(--text-muted);">3 Examples · 3 Points Each</span>
                            </div>
                            <div id="conservative-examples"></div>
                        </div>

                        <!-- Progressive Views -->
                        <div class="perspective-card progressive">
                            <div class="perspective-title">
                                <span style="color: var(--progressive-color);">🔵 Progressive Views Sub-Agent</span>
                                <span style="font-size: 11px; font-weight: normal; color: var(--text-muted);">3 Examples · 3 Points Each</span>
                            </div>
                            <div id="progressive-examples"></div>
                        </div>
                    </div>

                    <!-- Diff & Contrast Table -->
                    <div class="diff-container">
                        <div style="font-size: 15px; font-weight: 700; color: var(--diff-color); margin-bottom: 6px;">
                            ⚖️ Diff Sub-Agent: Comparative Breakdown & Key Contrasts
                        </div>
                        <p id="diff-summary-text" style="font-size: 13px; color: var(--text-muted); margin-bottom: 12px;"></p>
                        <table class="diff-table">
                            <thead>
                                <tr>
                                    <th>Topic / Dimension</th>
                                    <th>Progressive Viewpoints</th>
                                    <th>Conservative Viewpoints</th>
                                    <th>Key Differences</th>
                                </tr>
                            </thead>
                            <tbody id="diff-table-body"></tbody>
                        </table>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <script>
        let currentStories = [];
        let activeStoryId = null;

        async function fetchNews(forceRefresh = false) {
            document.getElementById('loading').style.display = 'block';
            document.getElementById('loading-text').innerText = forceRefresh ? 'Bypassing cache and conducting fresh search...' : 'Querying 1-hour session memory cache...';

            try {
                const endpoint = forceRefresh ? '/api/news?force_refresh=true' : '/api/news';
                const response = await fetch(endpoint);
                const data = await response.json();

                currentStories = data.stories || [];
                renderNewsList(currentStories);

                // Update Cache Status Banner
                const cacheText = data.from_cache 
                    ? `Session Memory Cache (Cached ${data.cache_age_minutes}m ago, ${data.remaining_ttl_minutes}m left)`
                    : 'Session Memory Cache: Freshly Saved (1h TTL)';
                document.getElementById('cache-text').innerText = cacheText;
                document.getElementById('cache-details').innerText = data.message || '';

                updateSessionMetrics();
            } catch (err) {
                console.error("Error fetching news:", err);
            } finally {
                document.getElementById('loading').style.display = 'none';
            }
        }

        function renderNewsList(stories) {
            const listContainer = document.getElementById('news-list');
            listContainer.innerHTML = '';

            stories.forEach(story => {
                const item = document.createElement('div');
                item.className = 'news-item' + (story.id === activeStoryId ? ' active' : '');
                item.onclick = () => selectStory(story.id);

                item.innerHTML = `
                    <div>
                        <span class="news-num">#${story.id}</span>
                        <span class="news-category">${story.category}</span>
                    </div>
                    <div class="news-title">${story.headline}</div>
                    <div class="news-summary">${story.summary}</div>
                `;
                listContainer.appendChild(item);
            });
        }

        async function selectStory(storyId) {
            activeStoryId = storyId;
            renderNewsList(currentStories);

            const story = currentStories.find(s => s.id === storyId);
            if (!story) return;

            document.getElementById('welcome-message').style.display = 'none';
            document.getElementById('results-container').style.display = 'none';
            document.getElementById('loading').style.display = 'block';
            document.getElementById('loading-text').innerText = `Running Conservative, Progressive, and Diff Sub-Agents for Story #${storyId}...`;

            try {
                const response = await fetch('/api/analyze', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ story_id: storyId })
                });
                const result = await response.json();
                renderAnalysis(result);
            } catch (err) {
                console.error("Error analyzing story:", err);
            } finally {
                document.getElementById('loading').style.display = 'none';
            }
        }

        function renderAnalysis(data) {
            document.getElementById('results-container').style.display = 'flex';
            document.getElementById('active-story-title').innerText = data.story.headline;
            document.getElementById('active-story-summary').innerText = `Category: ${data.story.category} | ${data.story.summary}`;

            // Render Conservative Examples
            const consContainer = document.getElementById('conservative-examples');
            consContainer.innerHTML = (data.conservative.examples || []).map((ex, idx) => `
                <div class="media-example">
                    <div class="media-outlet">#${idx + 1}. ${ex.outlet}</div>
                    <div class="media-headline">"${ex.headline}"</div>
                    <ul class="key-points-list">
                        ${ex.key_points.map(pt => `<li>${pt}</li>`).join('')}
                    </ul>
                </div>
            `).join('');

            // Render Progressive Examples
            const progContainer = document.getElementById('progressive-examples');
            progContainer.innerHTML = (data.progressive.examples || []).map((ex, idx) => `
                <div class="media-example">
                    <div class="media-outlet">#${idx + 1}. ${ex.outlet}</div>
                    <div class="media-headline">"${ex.headline}"</div>
                    <ul class="key-points-list">
                        ${ex.key_points.map(pt => `<li>${pt}</li>`).join('')}
                    </ul>
                </div>
            `).join('');

            // Render Diff Table
            document.getElementById('diff-summary-text').innerText = data.diff.summary || '';
            const tbody = document.getElementById('diff-table-body');
            tbody.innerHTML = (data.diff.dimensions || []).map(dim => `
                <tr>
                    <td class="col-dimension">${dim.dimension}</td>
                    <td class="col-prog">${dim.progressive_view}</td>
                    <td class="col-cons">${dim.conservative_view}</td>
                    <td class="col-diff">${dim.key_difference}</td>
                </tr>
            `).join('');

            updateSessionMetrics();
        }

        async function updateSessionMetrics() {
            try {
                const res = await fetch('/api/cache/status');
                const metrics = await res.json();
                document.getElementById('session-info').innerHTML = `
                    <div>• <strong>Cache Valid:</strong> ${metrics.is_valid ? 'Yes (within 1 hour)' : 'Expired'}</div>
                    <div>• <strong>Cached Stories:</strong> ${metrics.item_count}</div>
                    <div>• <strong>Elapsed:</strong> ${metrics.elapsed_minutes} min</div>
                    <div>• <strong>TTL Remaining:</strong> ${metrics.remaining_minutes} min</div>
                    <div>• <strong>Timestamp:</strong> ${metrics.cached_at_str}</div>
                `;
            } catch (e) {
                console.error(e);
            }
        }

        // Initialize on load
        fetchNews();
    </script>
</body>
</html>
"""


class ADKWebHandler(BaseHTTPRequestHandler):
    engine: PoliticalNewsWorkflowEngine = None

    def _set_headers(self, status: int = 200, content_type: str = "application/json"):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_OPTIONS(self):
        self._set_headers(204)

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)

        if path == "/" or path == "/index.html":
            self._set_headers(200, "text/html")
            self.wfile.write(HTML_TEMPLATE.encode("utf-8"))
            return

        if path == "/api/news":
            force_refresh = query.get("force_refresh", ["false"])[0].lower() in ["true", "1"]
            data = self.engine.get_top_10_news(force_refresh=force_refresh)
            self._set_headers(200, "application/json")
            self.wfile.write(json.dumps(data).encode("utf-8"))
            return

        if path == "/api/cache/status":
            status = self.engine.get_cache_status()
            self._set_headers(200, "application/json")
            self.wfile.write(json.dumps(status).encode("utf-8"))
            return

        if path == "/api/agent/info":
            info = {
                "app_name": APP_NAME,
                "model": DEFAULT_MODEL,
                "agents": [
                    {"name": "RootPoliticalCoordinatorAgent", "role": "Coordinator"},
                    {"name": "NewsSearchAgent", "role": "News Search with 1h Cache"},
                    {"name": "ConservativeViewsAgent", "role": "Conservative Media Perspective"},
                    {"name": "ProgressiveViewsAgent", "role": "Progressive Media Perspective"},
                    {"name": "DiffAgent", "role": "Diff & Comparative Table Synthesis"},
                ]
            }
            self._set_headers(200, "application/json")
            self.wfile.write(json.dumps(info).encode("utf-8"))
            return

        self._set_headers(404, "application/json")
        self.wfile.write(json.dumps({"error": "Not Found"}).encode("utf-8"))

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path

        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length).decode("utf-8") if content_length > 0 else "{}"
        try:
            req_data = json.loads(body)
        except Exception:
            req_data = {}

        if path == "/api/analyze":
            story_id = req_data.get("story_id", 1)
            story = self.engine.select_story(story_id)
            if not story:
                self._set_headers(400, "application/json")
                self.wfile.write(json.dumps({"error": "Story not found"}).encode("utf-8"))
                return

            result = self.engine.run_subagent_analysis(story)
            self._set_headers(200, "application/json")
            self.wfile.write(json.dumps(result).encode("utf-8"))
            return

        if path == "/api/news/refresh":
            data = self.engine.get_top_10_news(force_refresh=True)
            self._set_headers(200, "application/json")
            self.wfile.write(json.dumps(data).encode("utf-8"))
            return

        self._set_headers(404, "application/json")
        self.wfile.write(json.dumps({"error": "Not Found"}).encode("utf-8"))

    def log_message(self, format, *args):
        # Clean logging
        sys.stderr.write(f"[ADK Web Server] {self.address_string()} - {format%args}\n")


def start_server(port: int = 8000):
    engine = PoliticalNewsWorkflowEngine()
    ADKWebHandler.engine = engine

    server_address = ("", port)
    httpd = HTTPServer(server_address, ADKWebHandler)
    print("=" * 80)
    print(f"🚀 Google ADK Web UI running at http://localhost:{port}")
    print(f"📱 Visual Development Interface: Previewing 'us_political_news_analyzer'")
    print(f"⏱️ 1-Hour Session Memory Cache Enabled")
    print("=" * 80)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping ADK Web Server.")
        httpd.server_close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Start ADK Web UI Server")
    parser.add_argument("--port", type=int, default=8000, help="Port to run web server on (default 8000)")
    args = parser.parse_args()
    start_server(args.port)
