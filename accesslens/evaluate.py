import numpy as np
from .core import DATASETS, load, features, score

def evaluate(name, seeds=5, rate=0.02):
    m, out = load(name), {}
    for seed in range(seeds):
        rng = np.random.default_rng(seed)
        free = np.argwhere(m == 0)
        n = max(20, int(m.sum() * rate))
        added = free[rng.choice(len(free), n, replace=False)]
        noisy = m.copy()
        noisy[added[:, 0], added[:, 1]] = 1
        users, perms, x = features(noisy)
        truth = np.zeros_like(m)
        truth[added[:, 0], added[:, 1]] = 1
        y = truth[users, perms]
        for method in ("peer", "isolation_forest"):
            order = np.argsort(-score(x, method, seed), kind="stable")
            out.setdefault(method, []).append((y[order[:n]].mean(), y[order[:2 * n]].sum() / n))
        out.setdefault("random", []).append((y.mean(), min(1, 2 * n / len(y))))
    return {k: np.mean(v, axis=0).round(3).tolist() for k, v in out.items()}

if __name__ == "__main__":
    for d in DATASETS:
        for method, (p, r) in evaluate(d).items():
            print(f"{d:9} {method:17} precision@n={p:.3f} recall@2n={r:.3f}")
