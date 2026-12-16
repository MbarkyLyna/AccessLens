import json, os, sqlite3, uuid
from typing import Literal, TypedDict
import httpx
from pydantic import BaseModel
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import StateGraph, START, END
from langgraph.types import Command, interrupt
from .core import find

class Advice(BaseModel):
    recommendation: Literal["keep", "review", "revoke"]
    explanation: str

def rule_advice(e):
    rec = "revoke" if e["peer_share"] <= 0.1 else "review" if e["peer_share"] < 0.5 else "keep"
    return Advice(recommendation=rec, explanation=f"{e['peer_share']:.0%} of the 10 most similar users and "
                  f"{e['popularity']:.0%} of all users hold this permission.")

def advise(e):
    key = os.getenv("LLM_API_KEY")
    if key:
        try:
            r = httpx.post(os.getenv("LLM_BASE_URL", "https://api.groq.com/openai/v1") + "/chat/completions",
                headers={"Authorization": f"Bearer {key}"}, timeout=30, json={
                "model": os.getenv("LLM_MODEL", "openai/gpt-oss-120b"),
                "response_format": {"type": "json_object"},
                "messages": [{"role": "system", "content": "You support an access review. Use only the evidence given. "
                    "IDs are anonymous: never guess what a permission does. Reply in JSON with keys recommendation "
                    "(keep, review or revoke) and explanation (two sentences at most)."},
                    {"role": "user", "content": json.dumps(e)}]})
            r.raise_for_status()
            return Advice.model_validate_json(r.json()["choices"][0]["message"]["content"]), "llm"
        except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError):
            pass
    return rule_advice(e), "rule"

class State(TypedDict, total=False):
    dataset: str
    user: int
    permission: int
    evidence: dict
    advice: dict
    source: str
    decision: dict

def propose(s):
    e = find(s["dataset"], s["user"], s["permission"])
    a, source = advise(e)
    return {"evidence": e, "advice": a.model_dump(), "source": source}

def approve(s):
    return {"decision": interrupt("human decision required")}

class Reviews:
    def __init__(self, path=None):
        self.db = sqlite3.connect(path or os.getenv("ACCESSLENS_DB", "accesslens.db"), check_same_thread=False)
        g = StateGraph(State)
        g.add_node("propose", propose)
        g.add_node("approve", approve)
        g.add_edge(START, "propose")
        g.add_edge("propose", "approve")
        g.add_edge("approve", END)
        self.graph = g.compile(checkpointer=SqliteSaver(self.db))

    def _state(self, rid):
        return self.graph.get_state({"configurable": {"thread_id": rid}})

    def start(self, dataset, user, permission):
        find(dataset, user, permission)
        rid = uuid.uuid4().hex
        self.graph.invoke({"dataset": dataset, "user": user, "permission": permission},
                          {"configurable": {"thread_id": rid}})
        return {"id": rid, **self._state(rid).values}

    def decide(self, rid, decision, reviewer):
        s = self._state(rid)
        if not s.values:
            raise KeyError("unknown review")
        if not s.next:
            raise ValueError("review already decided")
        self.graph.invoke(Command(resume={"decision": decision, "reviewer": reviewer}),
                          {"configurable": {"thread_id": rid}})
        return {"id": rid, **self._state(rid).values}

    def log(self):
        ids = [r[0] for r in self.db.execute("select thread_id from checkpoints group by thread_id "
                                             "order by max(checkpoint_id) desc")]
        states = ({"id": i, **self._state(i).values} for i in ids)
        return [s for s in states if s.get("decision")]
