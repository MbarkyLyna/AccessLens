import asyncio, json, sys
import httpx
import pytest
from fastapi.testclient import TestClient
from mcp import Client, StdioServerParameters
from mcp.client.stdio import stdio_client
from accesslens.api import create_app
from accesslens.core import load, risks
from accesslens.evaluate import evaluate
from accesslens import review

@pytest.fixture(autouse=True)
def no_key(monkeypatch):
    monkeypatch.delenv("LLM_API_KEY", raising=False)

def test_data_and_ranking():
    assert load("domino").shape == (79, 231) and load("firewall").shape == (365, 709)
    r = risks("domino")
    assert len(r) == load("domino").sum() and r[0]["score"] >= r[-1]["score"]

def test_detectors_beat_random():
    res = evaluate("domino", seeds=2)
    assert res["peer"][0] > res["random"][0]

def test_review_flow_survives_restart(tmp_path):
    db = str(tmp_path / "r.db")
    c = TestClient(create_app(db))
    top = c.get("/api/risks").json()[0]
    item = {"dataset": "domino", "user": top["user"], "permission": top["permission"]}
    r = c.post("/api/reviews", json=item).json()
    assert r["source"] == "rule" and c.get("/api/log").json() == []
    c = TestClient(create_app(db))
    url = f"/api/reviews/{r['id']}/decision"
    body = {"decision": "approve", "reviewer": "lyna"}
    assert c.post(url, json=body).status_code == 200
    assert c.post(url, json=body).status_code == 409
    assert c.get("/api/log").json()[0]["decision"] == body
    assert c.get("/api/risks?dataset=nope").status_code == 404

@pytest.mark.parametrize("content,source", [
    (json.dumps({"recommendation": "review", "explanation": "ok"}), "llm"), ("not json", "rule")])
def test_llm_client_against_stub(monkeypatch, content, source):
    monkeypatch.setenv("LLM_API_KEY", "test")
    monkeypatch.setattr(review.httpx, "post", lambda url, **kw: httpx.Response(
        200, request=httpx.Request("POST", url), json={"choices": [{"message": {"content": content}}]}))
    assert review.advise(risks("domino")[0])[1] == source

def test_mcp_over_stdio():
    async def go():
        params = StdioServerParameters(command=sys.executable, args=["-m", "accesslens.mcp_server"])
        async with Client(stdio_client(params)) as c:
            assert {t.name for t in (await c.list_tools()).tools} == {"top_risks", "user_access"}
            res = await c.call_tool("top_risks", {"limit": 3})
            assert not res.is_error
    asyncio.run(go())
