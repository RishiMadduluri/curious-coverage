"""Pilot: how good is the starting policy, how solvable is the space, and how often does a varied attempt rescue a failure?"""
import os, sys, time, json; sys.path.insert(0, "."); 
import numpy as np
from cc import space as sp, world as w, policy as p
if __name__ == "__main__":
    t0 = time.time(); pool = w.Pool(int(os.environ.get("SLURM_CPUS_PER_TASK", 3)) - 1); pi = p.Policy(); rng = np.random.default_rng(0); print("up", time.time() - t0, flush=True)
    os.makedirs("runs", exist_ok=True)
    D = np.c_[sp.DEMO[:20, 1:4], np.ones(20)]; t = time.time(); R = pool.rollout(pi, D); print("demo starts", sum(r["ok"] for r in R), "/20", f"{time.time() - t:.0f}s", flush=True)
    X = sp.sample(rng, 60); t = time.time(); A = pool.map(w._expert, [(x, i) for i, x in enumerate(X)]); print("expert solves", sum(a is not None for a in A), "/60", f"{time.time() - t:.0f}s", flush=True)
    t = time.time(); R = pool.rollout(pi, X); ok = np.array([r["ok"] for r in R]); print("random starts", ok.sum(), "/60", f"{time.time() - t:.0f}s", flush=True)
    F = np.repeat(X, 3, 0); V = rng.normal(0, [.03, .03, 18], (len(F), 3)); t = time.time(); R2 = pool.rollout(pi, F, V, np.arange(len(F))); ok2 = np.array([r["ok"] for r in R2]).reshape(-1, 3); print("varied", ok2.mean(), "rescued", (ok2.any(1) & ~ok).sum(), "of", (~ok).sum(), f"{time.time() - t:.0f}s", flush=True)
    np.savez("runs/pilot.npz", X=X, ok=ok, ok2=ok2, V=V, ex=[a is not None for a in A])
    from cc.space import dyaw
    for i in np.argsort(-ok): d = np.hypot(*(sp.DEMO[:, 1:3] - X[i, :2]).T).min() * 1000; print(X[i].round(3), "base", int(ok[i]), "expert", int(A[i] is not None), "varied", ok2[i].astype(int), f"{d:.0f} mm")
