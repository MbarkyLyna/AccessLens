import threading
from pathlib import Path
from typing import Literal
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from .core import risks
from .review import Reviews

class Item(BaseModel):
    dataset: str
    user: int
    permission: int

class Decision(BaseModel):
    decision: Literal["approve", "reject"]
    reviewer: str = Field(min_length=1, max_length=80)

def create_app(db=None):
    app, reviews, lock = FastAPI(title="AccessLens"), Reviews(db), threading.Lock()

    def run(fn, *args):
        try:
            with lock:
                return fn(*args)
        except KeyError as e:
            raise HTTPException(404, e.args[0])
        except ValueError as e:
            raise HTTPException(409, str(e))

    @app.get("/api/risks")
    def get_risks(dataset: str = "domino", limit: int = 25):
        return run(risks, dataset)[: max(1, min(limit, 200))]

    @app.post("/api/reviews")
    def start(item: Item):
        return run(reviews.start, item.dataset, item.user, item.permission)

    @app.post("/api/reviews/{rid}/decision")
    def decide(rid: str, d: Decision):
        return run(reviews.decide, rid, d.decision, d.reviewer)

    @app.get("/api/log")
    def log():
        return run(reviews.log)

    dist = Path(__file__).resolve().parent.parent / "web" / "dist"
    if dist.is_dir():
        app.mount("/", StaticFiles(directory=dist, html=True))
    return app
