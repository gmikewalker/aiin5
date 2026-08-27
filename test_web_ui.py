"""
Test ADK Web UI endpoints and handler logic.
"""

import json
from io import BytesIO
from unittest.mock import MagicMock
from web_ui import ADKWebHandler, PoliticalNewsWorkflowEngine


def test_web_handler():
    engine = PoliticalNewsWorkflowEngine()
    ADKWebHandler.engine = engine

    # 1. Test GET /api/agent/info
    handler = ADKWebHandler.__new__(ADKWebHandler)
    handler.path = "/api/agent/info"
    handler.command = "GET"
    handler.headers = {}
    handler.rfile = BytesIO()
    handler.wfile = BytesIO()
    handler.send_response = MagicMock()
    handler.send_header = MagicMock()
    handler.end_headers = MagicMock()

    handler.do_GET()
    output = json.loads(handler.wfile.getvalue().decode())
    assert output["app_name"] == "us_political_news_analyzer"
    assert len(output["agents"]) == 5

    # 2. Test GET /api/news
    handler.path = "/api/news"
    handler.wfile = BytesIO()
    handler.do_GET()
    news_output = json.loads(handler.wfile.getvalue().decode())
    assert news_output["status"] == "success"
    assert len(news_output["stories"]) == 10

    # 3. Test POST /api/analyze
    handler.path = "/api/analyze"
    handler.command = "POST"
    req_body = json.dumps({"story_id": 1}).encode()
    handler.headers = {"Content-Length": str(len(req_body))}
    handler.rfile = BytesIO(req_body)
    handler.wfile = BytesIO()
    handler.do_POST()
    analysis_output = json.loads(handler.wfile.getvalue().decode())
    assert analysis_output["story"]["id"] == 1
    assert len(analysis_output["conservative"]["examples"]) == 3
    assert len(analysis_output["progressive"]["examples"]) == 3
    assert len(analysis_output["diff"]["rows"]) >= 4

    print("All ADK Web UI endpoint tests passed successfully!")


if __name__ == "__main__":
    test_web_handler()
