"""Real simulated motion for every shot of the film.  shots.py <run dir with run.json, actions.npz, policy.pt> <out dir>
Each .npz holds the world transform of every visible part, one entry per video frame (30 a second; `every` = playback speed)."""
import sys, os, json; sys.path.insert(0, ".")
import numpy as np
CELLS = (311, 59, 173, 17)                                                                          # exam starts the first policy fails in all ten curious runs and this run ends up solving
if __name__ == "__main__":
    run_dir, out = map(os.path.abspath, sys.argv[1:3]); os.makedirs(out, exist_ok=True); run = json.load(open(f"{run_dir}/run.json")); L = run["log"]; Z = np.load(f"{run_dir}/actions.npz")["actions"]
    import torch, mujoco
    from cc import space as sp, world as w; from cc.policy import Policy
    G = sp.grid(); pool = w.Pool(6); pi = Policy(); roll = {}; seeds = 10 ** 7 + np.arange(len(G))
    for n in ("before", "after"):
        if n == "after": pi.m.load_state_dict(torch.load(f"{run_dir}/policy.pt", map_location=pi.dev), strict=False)
        lo = [c // 60 * 60 for c in CELLS]; R = {}
        for b in sorted(set(lo)): k = np.arange(b, min(b + 60, len(G))); R.update(zip(k, pool.rollout(pi, G[k], seeds=seeds[k])))    # same batches as the exam, so the same episodes
        roll[n] = [R[c] for c in CELLS]; print(n, [r["ok"] for r in roll[n]], flush=True)
    assert not any(r["ok"] for r in roll["before"]) and all(r["ok"] for r in roll["after"])
    w._init(); e = w.W["env"]; m, d = e.m, e.d; import generate as g; from twin import scene as s
    parts = [k for k in range(m.ngeom) if m.geom_type[k] == 7 and m.geom_group[k] in (1, 2)]; mesh = {}
    for j, k in enumerate(parts): h = m.geom_dataid[k]; a, n = m.mesh_vertadr[h], m.mesh_vertnum[h]; f, fn = m.mesh_faceadr[h], m.mesh_facenum[h]; mesh[f"v{j}"] = m.mesh_vert[a:a + n]; mesh[f"f{j}"] = m.mesh_face[f:f + fn]
    mesh.update(names=[m.mesh(m.geom_dataid[k]).name for k in parts], mats=[m.mat(m.geom_matid[k]).name if m.geom_matid[k] >= 0 else "" for k in parts], table=s.TABLE, lo=sp.LO, hi=sp.HI)
    def play(x, light, rng, A):
        e.light = light; e.rng = np.random.default_rng(rng); e.reset(np.asarray(x[:3], float)); Q = [d.qpos.copy()]
        for a in A: e.step(np.asarray(a, np.float32)); Q.append(d.qpos.copy())
        return np.array(Q), bool(e.inside and w.released(e))
    def save(name, Q, every=1):
        Q = Q[::every]; P = np.zeros((len(Q), len(parts), 3), np.float32); R = np.zeros((len(Q), len(parts), 4), np.float32); o = np.zeros(4)
        for t, q in enumerate(Q):
            d.qpos[:] = q; mujoco.mj_kinematics(m, d)
            for j, k in enumerate(parts): P[t, j] = d.geom_xpos[k]; mujoco.mju_mat2Quat(o, d.geom_xmat[k]); R[t, j] = o
        np.savez_compressed(f"{out}/{name}.npz", pos=P, quat=R, **mesh); print(name, len(Q), "frames", flush=True)
    for n in roll:
        for j, (c, r) in enumerate(zip(CELLS, roll[n])):
            Q = [r["states"]]; Q, ok = play(G[c], G[c][3], [int(seeds[c]), 0], r["actions"]); print(n, c, "replay", ok); save(f"{n}{j}", Q, 2)
    # one self-placed lesson, whole: the kept lesson whose spot is farthest from every demo
    far = lambda h: np.hypot(*(sp.DEMO[:, 1:3] - np.array(h["x"][:2])).T).min(); K = [i for i, h in enumerate(L) if h["k"] and h["ok"]]                   # noqa: E731
    i = max((i for i in K if L[i]["x"][1] > .02), key=lambda i: far(L[i])); h = L[i]; seed = h["seed"]; home, q, _ = w._placing(g, np.array(h["aim"]), seed); Q, _ = play(home, h["x"][3], [seed, 1], q); save("place", Q, 2)
    Q, ok = play(h["x"], h["x"][3], [seed, 0], Z[i]); print("lesson", i, h["aim"], h["x"], ok); assert ok; save("aimed", Q, 2)
    # the first kept lesson of each round, fast, for the time-lapse
    T = []
    for r in range(run["args"]["rounds"]): i = next(i for i in K if L[i]["round"] == r); Q, ok = play(L[i]["x"], L[i]["x"][3], [L[i]["seed"], 0], Z[i]); assert ok; T.append(Q[:450:9])
    save("lapse", np.concatenate(T)); json.dump(dict(cells=[G[c].tolist() for c in CELLS]), open(f"{out}/shots.json", "w"))
