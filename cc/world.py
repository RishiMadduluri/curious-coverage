"""Batched rollouts. Worker processes simulate and render; the main process runs the policy on the GPU for everyone at once.

An attempt = a start (x, y, yaw, light) + a variation (dx, dy in m, dyaw in deg) that bends the policy's OWN plan before the grasp.
The variation never sees the true brick position: if the policy already aims 3 cm left of the brick, only a lucky 3 cm shift works.
"""
import os
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
import numpy as np
from . import BASE
from .space import T

W = {}; CH = 100
def _init():
    os.chdir(BASE); import cv2; cv2.setNumThreads(1)
    from twin.env import Twin
    W.update(env=Twin(brick_friction=1.))

def _load(e, s):
    import mujoco
    e.light = s["x"][3]; e.randomize(); mujoco.mj_setState(e.m, e.d, s["mj"], mujoco.mjtState.mjSTATE_INTEGRATION); mujoco.mj_forward(e.m, e.d); mujoco.mj_setState(e.m, e.d, s["mj"], mujoco.mjtState.mjSTATE_INTEGRATION)
    e.hist, e.cmd, e.lift, e.t, e.zb = list(s["hist"]), list(s["cmd"]), s["lift"], s["t"], s["zb"]

def _save(e, s):
    import mujoco
    a = np.zeros(mujoco.mj_stateSize(e.m, mujoco.mjtState.mjSTATE_INTEGRATION)); mujoco.mj_getState(e.m, e.d, a, mujoco.mjtState.mjSTATE_INTEGRATION)
    return dict(s, mj=a, hist=e.hist, cmd=e.cmd, lift=e.lift, t=e.t, zb=e.zb)

def released(e):
    """Nothing on the arm touches the brick (both jaws, whole bodies)."""
    m, d = e.m, e.d; b = m.body("brick").id; arm = {m.body("gripper").id, m.body("moving_jaw_so101_v1").id}
    return not any(b in (q := {m.geom_bodyid[c.geom1], m.geom_bodyid[c.geom2]}) and q & arm for c in d.contact[:d.ncon])

def smooth(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def bend(s, A):
    """Shift/turn the gripper path of a planned chunk by the attempt's variation; fades in on the approach, out after the grasp."""
    v = s["var"]
    if not np.any(v): return A
    import generate as g
    from twin import scene as sc
    out = A.copy(); t0 = s["t"]; q = s.get("ikq")
    for i, a in enumerate(A):
        t = t0 + i
        if s["open"] is None and a[5] > 25: s["open"] = t
        if s["open"] is not None and s["shut"] is None and t > s["open"] + 15 and a[5] < s["pk"] - 12: s["shut"] = t
        s["pk"] = max(s["pk"], a[5]); w = smooth((t - 15) / 50.) * (1 - smooth((t - s["shut"] - 12) / 45.) if s["shut"] is not None else 1.)
        if w <= 0: q = None; continue
        Q = sc.to_sim(a); P, R = g.fk(Q); f = np.deg2rad(v[2]) * w; Rz = np.array([[np.cos(f), -np.sin(f), 0], [np.sin(f), np.cos(f), 0], [0, 0, 1]])
        q, _ = g.ik(Q if q is None else np.r_[q[:5] + (Q[:5] - s["last"][:5]), Q[5]], P + w * np.array([v[0], v[1], 0]), Rz @ R, it=6); s["last"] = Q; X = sc.to_real(q); out[i, :5] = X[:5]
    s["ikq"] = q; return out

def _advance(job):
    """Run one chunk for one attempt; return the new state and what the policy sees next. `want`: extra steps whose images are kept for training."""
    s, A, want, render = job; e = W["env"]; snaps = []
    if A is None:
        e.light = s["x"][3]; e.rng = np.random.default_rng([s["seed"], 0]); st = e.reset(s["x"][:3]); s = dict(_save(e, s), st=[st], act=[], open=None, shut=None, pk=0., ikq=None, last=None)
    else:
        _load(e, s); e.rng = np.random.default_rng([s["seed"], s["t"] + 1]); s = dict(s, st=list(s["st"]), act=list(s["act"])); A = bend(s, np.asarray(A, float))
        for a in A[: T - s["t"]]:
            if e.t in want: f, w = e.images(); snaps.append((e.t, s["st"][-1], f, w))
            x = e.step(a.astype(np.float32)); s["act"].append(a.astype(np.float32)); s["st"].append(x)
        s = _save(e, s)
    done = s["t"] >= T; im = None
    if done:
        b = e.d.body("brick").xpos; s["ok"] = bool(e.inside and released(e)); s["lifted"] = bool(e.lift > .025); s["brick"] = b.copy(); s["states"] = np.array(s.pop("st")); s["actions"] = np.array(s.pop("act")); [s.pop(k, None) for k in ("mj", "hist", "cmd", "ikq", "last")]
    elif render: f, w = e.images(); im = (s["st"][-1], f, w)
    return s, im, snaps, done

def _replay(job):
    """Re-run a kept attempt's exact commands to photograph the training frames (physics is deterministic, so it is the same episode)."""
    x, seed, acts, steps = job; e = W["env"]; e.light = x[3]; e.rng = np.random.default_rng([seed, 0]); st = e.reset(x[:3]); out = []
    for t, a in enumerate(acts):
        if t in steps: f, w = e.images(); out.append((t, st, f, w))
        st = e.step(a)
    return bool(e.inside and released(e)), out

def _expert(job):
    """The stand-in for a human demo: one of Rishi's real demos bent to the new start with inverse kinematics. Uses the true brick pose, like a person's eyes would."""
    x, seed = job; import generate as g; from .space import dyaw
    e = W["env"]; cost = [np.hypot(*(g.B[k, 1:3] - x[:2])) + .0006 * abs(dyaw(g.B[k, 3], x[2])) for k in g.SRC]
    for r, k in enumerate(np.argsort(cost)[:10]):
        src = g.SRC[k]; rng = np.random.default_rng([seed, r]); X, err = g.retarget(src, np.asarray(x[:3]), rng)
        if err > .01: continue
        X = np.r_[X, np.repeat(X[-1:], max(0, T - len(X)), 0)][:T].astype(np.float32); e.light = x[3]; e.rng = np.random.default_rng([seed, 0]); e.reset(x[:3])
        for a in X: e.step(a)
        if e.inside and released(e): return X
    return None

class Pool:
    def __init__(self, n=5): self.ex = ProcessPoolExecutor(n, get_context("spawn"), _init); self.n = n
    def map(self, f, jobs, chunk=1): return list(self.ex.map(f, jobs, chunksize=chunk))
    def rollout(self, policy, X, var=None, seeds=None, batch=60):
        """Returns one dict per attempt: ok, lifted, states, actions, plan (the first plan's own grasp point is recoverable from actions)."""
        X = np.atleast_2d(X); n = len(X); var = np.zeros((n, 3)) if var is None else var; seeds = np.arange(n) if seeds is None else seeds; out = []
        for k in range(0, n, batch):
            S = [dict(x=X[i], var=np.asarray(var[i]), seed=int(seeds[i])) for i in range(k, min(n, k + batch))]; acts = [None] * len(S)
            while True:
                R = self.map(_advance, [(s, a, (), True) for s, a in zip(S, acts)], 2); S = [r[0] for r in R]
                if R[0][3]: break
                acts = policy.act([r[1] for r in R])
            out += S
        return out

def _aim(g, x, seed, rank=0):
    """The robot's own pickup motion for a brick it believes is at x: the nearest demo, bent there. Returns commands, grasp step, reach error."""
    from .space import dyaw
    cost = [np.hypot(*(g.B[k, 1:3] - x[:2])) + .0006 * abs(dyaw(g.B[k, 3], x[2])) for k in g.SRC]; ok = 0
    for k in np.argsort(cost)[:14]:
        A, err = g.retarget(g.SRC[k], np.asarray(x[:3], float), np.random.default_rng([seed, int(k)]))
        if err > .01: continue
        if ok == rank: e = g.SRC[k]; return A, g.GR[e] - (len(g.E[e][0]) - len(A)), err
        ok += 1
    return None

def _placing(g, x, seed):
    """The commands that carry the brick from an easy spot to x: a demo's pickup, then this spot's pickup run backwards. Returns the brick's real start, the commands, and the step it should be in the air."""
    rng = np.random.default_rng([seed, 5]); a = _aim(g, x, seed)
    if a is None: return None
    A, gr, _ = a; k = g.SRC[int(rng.integers(len(g.SRC)))]; P = g.E[k][0]; g0 = g.GR[k]; home = np.r_[g.B[k, 1:3] + rng.normal(0, .003, 2), g.B[k, 3] + rng.normal(0, 3)]
    up = 32; back = max(0, gr - 45); line = lambda p, q, n: p + (q - p) * smooth(np.arange(1, n + 1) / n)[:, None]                                        # noqa: E731
    pick = P[: g0 + up]; rev = A[back: gr + up][::-1].copy(); q = np.concatenate([pick, line(pick[-1], np.r_[rev[0][:5], pick[-1][5]], 45), rev]); q[len(pick) + 45:, 5] = np.where(np.arange(len(rev)) < up - 4, pick[-1][5], rev[:, 5]); q = np.concatenate([q, line(q[-1], A[0], 30)])
    return home, q, len(pick) + 20

def _place(job):
    """Put the brick at x by running a pickup backwards, then remember where the gripper let go. Physics decides where the brick really ends up.
    Starts from an easy spot (a demo's), where a person drops the brick with a few mm / degrees of error the robot is not told about. Returns the true resting pose, or None."""
    x, seed = job; import generate as g; from . import space as sp; e = W["env"]; b = _placing(g, x, seed)
    if b is None: return None
    home, q, air = b; e.light = x[3]; e.rng = np.random.default_rng([seed, 1]); e.reset(home); held = False
    for i, c in enumerate(q): e.step(c.astype(np.float32)); held |= i == air and e.d.body("brick").xpos[2] - e.zb > .015
    R = e.d.body("brick").xmat.reshape(3, 3); p = e.d.body("brick").xpos; flat = np.abs(R[2]).max(); yaw = (np.degrees(np.arctan2(R[1, 0], R[0, 0])) + 45) % 90 - 45; y = np.array([p[0], p[1], yaw, x[3]])
    return y if held and flat > .995 and abs(p[2] - e.zb) < .004 and released(e) and sp.valid(y[None])[0] else None

def _aimed(job):
    """Pick up a brick that rests at `real` by aiming at `belief`, the pose the robot remembers letting go at."""
    real, belief, seed, rank = job; import generate as g; e = W["env"]; a = _aim(g, belief, seed, rank)
    if a is None: return None
    A = a[0]; A = np.r_[A, np.repeat(A[-1:], max(0, T - len(A)), 0)][:T].astype(np.float32); e.light = real[3]; e.rng = np.random.default_rng([seed, 0]); e.reset(real[:3])
    for c in A: e.step(c)
    return dict(x=real, seed=seed, actions=A, ok=bool(e.inside and released(e)), lifted=bool(e.lift > .025))
