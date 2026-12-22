"""Run log -> the ink map painted on the table, one PNG per step.  textures.py <run.json> <outdir> [frames per round]
Ink = the map's predicted success (averaged over rotation and light, or one slice); dots = where the robot admits it is still unsure."""
import sys, json, os; sys.path.insert(0, ".")
import cv2, numpy as np
from cc import gp, space as sp
def history(run):
    X, R, Y, K = (np.array([h[k] for h in run["log"]], float) for k in ("x", "round", "ok", "k")); C = [np.c_[sp.DEMO[:, 1:4], np.ones(len(sp.DEMO))]]; req = {q["round"]: q["x"] for q in run["requests"] if q.get("given")}
    for r in range(int(R.max()) + 1): new = X[(R == r) & (Y == 1)]; C.append(np.r_[C[-1], new, np.array([req[r]] if r in req else []).reshape(-1, 4)])
    return X, R, Y, K, C
def lattice(n=56, yaws=(-30, 0, 30), lights=(.3, .65, 1.)):
    x = np.linspace(sp.LO[0], sp.HI[0], n); y = np.linspace(sp.LO[1], sp.HI[1], int(n * 1.2)); g = np.stack(np.meshgrid(x, y, indexing="ij"), -1).reshape(-1, 2); return x, y, [np.c_[g, np.full(len(g), a), np.full(len(g), l)] for a in yaws for l in lights]
def field(run, hist, upto, r, L=None):
    """Predicted success and epistemic uncertainty on the table after the first `upto` practice episodes."""
    X, R, Y, K, C = hist; k = (np.arange(len(X)) < upto) & (K == 0); m = gp.Map(); m.h = np.array(run["maps"][min(r, len(run["maps"]) - 1)]["h"]); m.fit(X[k], R[k], Y[k], C, tune=False); x, y, G = L or lattice(); now = np.arange(len(X)) < upto; c = np.r_[C[0], X[now & (Y == 1)]]
    P = [m.predict(g, c, r) for g in G]; p, u = (np.mean([q[i] for q in P], 0).reshape(len(x), len(y)) for i in (0, 1)); ok = sp.valid(G[0]).reshape(p.shape); return p, u, ok
def paint(p, u, ok, px=900, won=()):
    """BGRA image of the practice area. Rows run along +x (away from the arm), columns along +y."""
    up = lambda a: cv2.resize(a.astype(np.float32), (int(px * 1.2), px), interpolation=cv2.INTER_CUBIC); P, U, O = np.clip(up(p), 0, 1), np.clip(up(u), 0, 1), None   # noqa: E731
    h0, w0 = P.shape; gx, gy = np.meshgrid(np.linspace(sp.LO[0], sp.HI[0], P.shape[0]), np.linspace(sp.LO[1], sp.HI[1], P.shape[1]), indexing='ij'); O = sp.valid(np.c_[gx.ravel(), gy.ravel()]).reshape(P.shape)
    paper, ink = np.array([.93, .93, .92]), np.array([.02, .10, .72]); a = np.clip((P - .06) / .68, 0, 1)[..., None]; col = paper * (1 - a) + ink * a + .10 * np.sin(np.pi * a) * np.array([.1, .7, 1.])
    q = np.abs(P * 5 - np.round(P * 5)) < .035; col[q & (P > .1)] *= .82; g = 30; yy, xx = np.mgrid[:P.shape[0], :P.shape[1]]; rad = 2. + 7. * np.clip(U / .25, 0, 1); dot = np.hypot(xx % g - g / 2, yy % g - g / 2) < rad; col = np.where((dot & (P < .55))[..., None], col * .55 + .10, col)
    for x, y in won: r, c = int((x - sp.LO[0]) / (sp.HI[0] - sp.LO[0]) * h0), int((y - sp.LO[1]) / (sp.HI[1] - sp.LO[1]) * w0); col = cv2.circle(col.astype(np.float32).copy(), (c, r), 7, (.95, .95, .93), -1, cv2.LINE_AA); col = cv2.circle(col, (c, r), 5, (.02, .42, .20), -1, cv2.LINE_AA)
    A = O.astype(np.float32); A = cv2.GaussianBlur(A, (0, 0), 3); h, w = A.shape; edge = np.minimum.reduce([yy, xx, h - 1 - yy, w - 1 - xx]) / 14.; A *= np.clip(edge, 0, 1); return (np.clip(np.dstack([col[..., ::-1], A]), 0, 1) * 255).astype(np.uint8)
def per_round(run): return len(run["log"]) // run["args"]["rounds"]                                    # log entries a round; a self-placed entry costs two episodes (placing, then trying), a blind one costs one
def one(job):
    path, out, n, r, k = job; global RUN
    if "RUN" not in globals(): run = json.load(open(path)); RUN = run, history(run), lattice()
    run, H, L = RUN; p, u, ok = field(run, H, k, r, L); X, _, Y, K, _ = H; cv2.imwrite(f"{out}/ink_{n:04d}.png", paint(p, u, ok, won=X[:k][(Y[:k] == 1) & (K[:k] > 0)][:, :2]))
if __name__ == "__main__":
    from multiprocessing import Pool
    run = json.load(open(sys.argv[1])); out = sys.argv[2]; fpr = int(sys.argv[3]) if len(sys.argv) > 3 else 12; os.makedirs(out, exist_ok=True); m = per_round(run)
    J = [(sys.argv[1], out, r * fpr + j, r, int(m * (r + (j + 1) / fpr)) if (r or j) else 0) for r in range(len(run["maps"])) for j in range(fpr)]
    with Pool(int(os.environ.get("SLURM_CPUS_PER_TASK", 2))) as q: q.map(one, J, chunksize=4)
    print(len(J), "textures")
