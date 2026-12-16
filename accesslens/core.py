from functools import lru_cache
from pathlib import Path
import numpy as np
from sklearn.ensemble import IsolationForest

DATA = Path(__file__).resolve().parent.parent / "data"
DATASETS = ("domino", "firewall")

def load(name):
    if name not in DATASETS:
        raise KeyError(f"unknown dataset: {name}")
    return np.loadtxt(DATA / f"{name}.txt", dtype=int)

def features(m, k=10):
    """One row per granted (user, permission): peer share, popularity, user breadth."""
    inter = m @ m.T
    size = m.sum(1)
    sim = inter / np.maximum(size[:, None] + size[None, :] - inter, 1)
    np.fill_diagonal(sim, -1)
    peers = np.argsort(-sim, axis=1, kind="stable")[:, :k]
    share = m[peers].mean(1)
    users, perms = np.nonzero(m)
    x = np.column_stack([share[users, perms], m.mean(0)[perms], size[users] / m.shape[1]])
    return users, perms, x

def score(x, method="peer", seed=0):
    """Higher means more unusual."""
    if method == "peer":
        return 1 - x[:, 0]
    return -IsolationForest(n_estimators=200, random_state=seed).fit(x).score_samples(x)

@lru_cache
def risks(name):
    users, perms, x = features(load(name))
    s = score(x)
    order = np.lexsort((x[:, 1], -s))
    return [dict(user=int(users[i]), permission=int(perms[i]), score=round(float(s[i]), 3),
                 peer_share=round(float(x[i, 0]), 3), popularity=round(float(x[i, 1]), 3))
            for i in order]

def find(name, user, permission):
    for r in risks(name):
        if r["user"] == user and r["permission"] == permission:
            return r
    raise KeyError("this user does not hold this permission")
