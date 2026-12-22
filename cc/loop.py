"""One practice run: map -> choose starts -> try varied actions -> keep what worked -> fine-tune -> repeat. `python -m cc.loop --arm curious --seed 0`"""
import argparse, json, os, pickle, time
from pathlib import Path
import numpy as np
from . import ROOT, gp, space as sp, world as w
from .policy import Memory, Policy, finetune

FR = (0, 25, 50, 75, 100, 150, 200, 300); SD = np.array([.025, .025, 15.])
def vary(rng, x, wins):
    """How to try differently: half the time a fresh random shift and turn, half the time a small change to one that recently worked nearby."""
    if wins and rng.random() < .5:
        d = gp.near(np.array([v[0] for v in wins]), x[None], np.array([.04, .04, 20., 1.])); k = int(np.argmin(d + rng.exponential(.3, len(d))))
        if d[k] < 2: return wins[k][1] + rng.normal(0, SD / 4)
    return rng.normal(0, SD)

def practice(pool, pi, queue, budget, tries, rng, wins, seed):
    """Spend exactly `budget` episodes. Each start gets the policy's own plan first, then up to tries-1 varied attempts until one works."""
    q = list(queue); live, log = [], []
    while len(log) < budget:
        assert q or live, "practice queue ran dry"
        while q and len(live) < min(40, budget - len(log)): live.append(dict(x=q.pop(0), k=0))
        B = live[: budget - len(log)]; V = np.array([np.zeros(3) if s["k"] == 0 else vary(rng, s["x"], wins) for s in B]); R = pool.rollout(pi, np.array([s["x"] for s in B]), V, [seed * 100000 + len(log) + i for i in range(len(B))])
        for s, v, o in zip(B, V, R): log.append(dict(x=s["x"], var=v, k=s["k"], ok=o["ok"], lifted=o["lifted"], seed=o["seed"], actions=o["actions"])); s["k"] += 1; s["done"] = o["ok"] or s["k"] >= tries
        wins += [(e["x"], e["var"]) for e in log[-len(B):] if e["ok"] and e["k"]]; live = [s for s in live if not s.get("done")]
    return log

def lessons(pool, pi, probes, queue, seed):
    """Self-placed practice. The arm sets the brick down itself (one episode, successful or not), then either tests its own policy there (probe) or aims from memory of where it let go (lesson); one more episode each."""
    X = np.r_[probes, queue]; n = len(probes); sd = [seed * 100000 + i for i in range(len(X))]; Y = pool.map(w._place, list(zip(X, sd))); log = [dict(x=X[i] if Y[i] is None else Y[i], aim=X[i], var=np.zeros(3), k=int(i >= n), ok=False, lifted=False, placed=Y[i] is not None, seed=sd[i], actions=None) for i in range(len(X))]
    a = [i for i in range(n) if Y[i] is not None]; b = [i for i in range(n, len(X)) if Y[i] is not None]
    for i, o in list(zip(a, pool.rollout(pi, np.array([Y[i] for i in a]), None, [sd[i] for i in a]) if a else [])) + list(zip(b, pool.map(w._aimed, [(Y[i], X[i], sd[i], 0) for i in b]))):
        if o: log[i].update(ok=o["ok"], lifted=o["lifted"], actions=o["actions"], seed=o["seed"])
    return log

def study(pool, pi, mem, eps, anchor=False):
    """Photograph kept episodes by exact replay and store their features."""
    R = pool.map(w._replay, [(x, s, a, set(FR)) for x, s, a in eps]); assert all(r[0] for r in R), "a kept success did not replay"
    for (x, s, a), (_, sn) in zip(eps, R): mem.add(pi, sn, a, anchor)

def handful(pool, n):
    """n of the real demos, spread out, re-run in the twin."""
    X = np.c_[sp.DEMO[:, 1:4], np.ones(len(sp.DEMO))]; k = [0]
    while len(k) < min(len(X), n + 8): k.append(int(np.argmax(gp.near(X, X[k], np.array([.04, .04, 20., 1.])))))
    A = pool.map(w._expert, [(X[i], i) for i in k]); return [(X[i], i, a) for i, a in zip(k, A) if a is not None][:n]

def request(can, crack, C, r, H, ref):
    """Ask for one demo: a place that would open a lot of new ground, but where varied practice keeps failing. Returns the start and the reason."""
    cand = ref; L = can.L; D = gp.cdist(gp.emb(cand, L), gp.emb(np.array([h["x"] for h in H]), L)) < 1.; v = np.array([h["k"] > 0 for h in H]); ok = np.array([h["ok"] for h in H]); tried = (D & v).sum(1); won = (D & ok).sum(1)
    q = gp.sig(crack.latent(cand, C, r)[0]); d = gp.near(cand, C, L); Dr = gp.cdist(gp.emb(ref, L), gp.emb(cand, L)); mu = can.latent(ref, C, r)[0]; dr = gp.near(ref, C, L); s = 1.0; gain = (gp.sig(mu[:, None] + s * (np.minimum(dr, 8)[:, None] - np.minimum(np.minimum(dr[:, None], Dr), 8))) - gp.sig(mu)[:, None]).mean(0)
    k = (tried >= 6) & (won == 0) & (q < .12)
    if not k.any(): return None
    i = int(np.argmax(np.where(k, gain * (1 - q), -1))); x = cand[i]
    return x, dict(x=x.tolist(), round=r, tried=int(tried[i]), succeeded=0, crack_chance=float(q[i]), coverage_gain=float(gain[i]), nearest_known=float(d[i]), why=f"I tried {tried[i]} varied attempts around here and none worked. I give the next one a {100 * q[i]:.0f}% chance. A demo here should raise success across the whole space by about {100 * gain[i]:.1f} points, more than anywhere else I am stuck.")

def exam(pool, pi, G): return np.array([o["ok"] for o in pool.rollout(pi, G, seeds=10 ** 7 + np.arange(len(G)))])

def main(a=None):
    p = argparse.ArgumentParser(); p.add_argument("--arm", default="curious", choices=["curious", "uniform", "random", "uncertain", "failure", "gap"]); p.add_argument("--demos", default="none", choices=["none", "ask", "random"]); p.add_argument("--seed", type=int, default=0); p.add_argument("--rounds", type=int, default=10); p.add_argument("--episodes", type=int, default=300); p.add_argument("--tries", type=int, default=6); p.add_argument("--steps", type=int, default=400); p.add_argument("--lr", type=float, default=3e-5); p.add_argument("--workers", type=int, default=10); p.add_argument("--out", default="runs"); p.add_argument("--exam", type=int, default=0, help="0 = full grid, else every n-th cell"); p.add_argument("--name", default=""); p.add_argument("--resume", action="store_true"); p.add_argument("--practice", default="blind", choices=["blind", "placed"]); p.add_argument("--probes", type=int, default=30); p.add_argument("--kappa", type=float, default=.7); a = p.parse_args(a)
    name = a.name or f"{a.arm}{'' if a.demos == 'none' else '_' + a.demos}_s{a.seed}"; out = Path(a.out) / name; out.mkdir(parents=True, exist_ok=True); t0 = time.time(); rng = np.random.default_rng([a.seed, 77]); os.environ["OMP_NUM_THREADS"] = "1"; pool = w.Pool(a.workers); pi = Policy(); mem = Memory(); G = sp.grid()[:: a.exam or 1]
    say = lambda *x: print(f"[{name} {time.time() - t0:5.0f}s]", *x, flush=True)                                                                  # noqa: E731
    anchors = handful(pool, 10); study(pool, pi, mem, anchors, True); say(f"{len(anchors)} seed demos")
    C = [np.c_[sp.DEMO[:, 1:4], np.ones(len(sp.DEMO))]]; H, wins, reqs, ex, loss, maps = [], [], [], [exam(pool, pi, G)], [], []; say(f"exam 0: {ex[0].mean():.3f} of {len(G)}"); sweep = sp.sobol(a.seed, 3000); ref = sp.sample(np.random.default_rng(5), 700); r0 = 0; ck = out / "state.pkl"
    if a.resume and ck.exists():                                                                       # a preempted run carries on from its last finished round
        s = pickle.load(open(ck, "rb")); C, H, wins, reqs, ex, loss, maps, sweep, r0, extra = (s[k] for k in ("C", "H", "wins", "reqs", "ex", "loss", "maps", "sweep", "round", "extra")); rng.bit_generator.state = s["rng"]; pi.m.load_state_dict(s["policy"], strict=False)
        for k in range(r0):
            study(pool, pi, mem, [(e["x"], e["seed"], e["actions"]) for e in H if e["round"] == k and e["ok"]]); study(pool, pi, mem, [q[1:] for q in extra if q[0] == k])
        say(f"resumed after round {r0}, {mem.n} episodes in memory")
    else: extra = []
    for r in range(r0, a.rounds):
        X, R, Y, K = (np.array([h[k] for h in H]) for k in ("x", "round", "ok", "k")) if H else (np.empty((0, 4)), np.empty(0), np.empty(0), np.empty(0))
        can = gp.Map().fit(X[K == 0], R[K == 0], Y[K == 0], C); placed = a.practice == "placed"; crack = gp.Map(b0=[1., 0.] if placed else [-1., -.6]).fit(X[K > 0], R[K > 0], Y[K > 0], C); cand = sp.sample(rng, 1200); nq = a.episodes // 2 - a.probes if placed else a.episodes
        if a.arm == "curious": i, val, info = gp.expected_gain(can, crack, cand, ref, C[r], r, nq, a.tries, kappa=a.kappa, aimed=placed); queue = cand[i]
        elif a.arm == "uniform": queue = sweep[: a.episodes]; val = []
        elif a.arm == "random": queue = cand[: a.episodes]; val = []
        elif a.arm == "gap": f = (1 - can.predict(cand, C[r], r)[0]) * crack.predict(cand, C[r], r)[0]; queue = cand[rng.choice(len(cand), nq, replace=False, p=f / f.sum())]; val = []      # where it fails now AND a lesson would work, drawn in proportion
        else: P, U = can.predict(cand, C[r], r); s = U if a.arm == "uncertain" else -P; queue = cand[np.argsort(-(s + 1e-3 * rng.random(len(s))))[: 3 * a.episodes]]; queue = queue[rng.permutation(len(queue))][: a.episodes]; val = []
        log = lessons(pool, pi, sp.sobol(1000 + a.seed * 100 + r, a.probes), queue[:nq], a.seed * 100 + r + 1) if placed else practice(pool, pi, queue, a.episodes, a.tries, rng, wins, a.seed * 100 + r + 1); [e.update(round=r) for e in log]; H += log
        if a.arm == "uniform": sweep = sweep[nq if placed else sum(e["k"] == 0 for e in log):]
        maps.append(dict(h=can.h.tolist(), p=can.predict(ref, C[r], r)[0].round(4).tolist(), exam_p=can.predict(G, C[r], r)[0].round(4).tolist(), value=[float(v) for v in val]))
        good = [(e["x"], e["seed"], e["actions"]) for e in log if e["ok"]]; study(pool, pi, mem, good); new = [e["x"] for e in log if e["ok"]]
        if a.demos != "none":
            X, R, Y, K = (np.array([h[k] for h in H]) for k in ("x", "round", "ok", "k")); can.fit(X[K == 0], R[K == 0], Y[K == 0], C); crack.fit(X[K > 0], R[K > 0], Y[K > 0], C); q = request(can, crack, C[r], r, H, ref) if a.demos == "ask" else ((x := sp.sample(rng, 1)[0]), dict(x=x.tolist(), round=r, why="random"))
            if q:
                A = pool.map(w._expert, [(q[0], 9000 + r)])[0]; q[1]["given"] = A is not None; reqs.append(q[1]); say("demo request:", q[1]["why"], q[0].round(3).tolist(), "given" if A is not None else "the stand-in could not do it")
                if A is not None: study(pool, pi, mem, [(q[0], 9000 + r, A)]); new.append(q[0]); extra.append((r, q[0], 9000 + r, A))
        C.append(np.r_[C[-1], np.array(new).reshape(-1, 4)]); loss.append(finetune(pi, mem, a.steps, a.lr, rng) if mem.n > len(anchors) else []); ex.append(exam(pool, pi, G)); f = [e["ok"] for e in log if e["k"] == 0]; v = [e["ok"] for e in log if e["k"]]
        say(f"round {r + 1}: own plan {np.mean(f):.2f} ({len(f)}), varied {np.mean(v) if v else 0:.2f} ({len(v)}), kept {len(new)}, loss {loss[-1][0] if loss[-1] else 0:.3f}->{loss[-1][-1] if loss[-1] else 0:.3f}, exam {ex[-1].mean():.3f}")
        json.dump(dict(where="SIMULATION", arm=a.arm, demos=a.demos, seed=a.seed, args=vars(a), episodes=[k * a.episodes for k in range(r + 2)], exam=[e.astype(int).tolist() for e in ex], grid=G.tolist(), requests=reqs, maps=maps, loss=loss, log=[dict(x=np.round(h["x"], 4).tolist(), var=np.round(h["var"], 4).tolist(), k=h["k"], ok=int(h["ok"]), lifted=int(h["lifted"]), round=h["round"], seed=int(h["seed"]), **(dict(aim=np.round(h["aim"], 4).tolist(), placed=int(h["placed"])) if "aim" in h else {})) for h in H]), open(out / "run.json", "w"))
        if a.resume: pickle.dump(dict(C=C, H=H, wins=wins, reqs=reqs, ex=ex, loss=loss, maps=maps, sweep=sweep, round=r + 1, extra=extra, rng=rng.bit_generator.state, policy=pi.trainable()), open(out / "state.tmp", "wb")); os.replace(out / "state.tmp", ck)
    np.savez_compressed(out / "actions.npz", actions=np.array([h["actions"] if h["actions"] is not None else np.zeros((sp.T, 6)) for h in H], np.float32)); import torch; torch.save(pi.trainable(), out / "policy.pt"); say("done")

if __name__ == "__main__": main()
