"""The map of what the robot can and cannot do.

Gaussian-process classification (Bernoulli likelihood, Laplace approximation, hyperparameters by marginal likelihood) of
    logit p(success | start x, round r) = b0 - b1 * d_r(x) + g(x, r)
d_r(x)  distance from x to the nearest start the policy has been trained on at round r (demos + kept successes)
g       a GP over position, rotation (period 90 deg, the brick's symmetry), log-light and training round, so old evidence fades
The distance term is what lets the map predict how practice at one place changes success everywhere else. `plain=True` drops it and the round term.
"""
import numpy as np
from scipy.linalg import solve_triangular
from scipy.optimize import minimize
from scipy.spatial.distance import cdist

sig = lambda f: 1 / (1 + np.exp(-np.clip(f, -30, 30)))                                       # noqa: E731
tri = lambda B, x, t=0: solve_triangular(B, x, lower=True, trans=t, check_finite=False)          # noqa: E731
def emb(X, L):
    """Scaled coordinates; rotation becomes a circle, so -45 and 45 degrees are the same place."""
    a = np.deg2rad(X[:, 2]) * 4; r = 90 / (2 * np.pi)
    return np.c_[X[:, 0] / L[0], X[:, 1] / L[1], r * np.cos(a) / L[2], r * np.sin(a) / L[2], np.log2(X[:, 3]) / L[3]]
def near(X, C, L): return cdist(emb(X, L), emb(C, L)).min(1) if len(C) else np.full(len(X), 9.)

class Map:
    B0 = np.array([1.5, -1.]); SB = np.array([1.5, .7])
    H0 = np.log([.04, .04, 20., .8, 1., 3.])                                                 # length scales (m, m, deg, octaves of light), GP sd, rounds of memory
    def __init__(self, plain=False, b0=None): self.plain, self.h, self.post = plain, self.H0.copy(), None; self.B0 = np.array(b0 if b0 is not None else ([0., 0.] if plain else self.B0))
    def _k(self, Xa, ra, Xb, rb, h):
        L = np.exp(h[:4]); D = cdist(emb(Xa, L), emb(Xb, L)); K = np.exp(2 * h[4]) * (1 + 3 ** .5 * D) * np.exp(-3 ** .5 * D)
        return K if self.plain else K * np.exp(-np.abs(ra[:, None] - rb[None]) / np.exp(h[5]))
    def _phi(self, d): return np.c_[np.ones(len(d)), np.zeros(len(d)) if self.plain else np.minimum(d, 8)]
    def _dist(self, h):
        L = np.exp(h[:4]); d = np.empty(len(self.X))
        for r in np.unique(self.r): k = self.r == r; d[k] = near(self.X[k], self.C[int(r)], L)
        return d
    def _laplace(self, h):
        P = self._phi(self._dist(h)); K = self._k(self.X, self.r, self.X, self.r, h) + (P * self.SB ** 2) @ P.T + 1e-6 * np.eye(len(P)); m = P @ self.B0; f = m.copy(); y = self.y; old = -np.inf
        for _ in range(40):
            p = sig(f); w = p * (1 - p) + 1e-9; s = np.sqrt(w); B = np.linalg.cholesky(np.eye(len(f)) + s[:, None] * K * s[None]); b = w * (f - m) + y - p; a = b - s * tri(B, tri(B, s * (K @ b)), 1); f = m + K @ a
            q = -.5 * a @ (f - m) + (y * f - np.logaddexp(0, f)).sum() - np.log(np.diag(B)).sum()
            if abs(q - old) < 1e-6: break
            old = q
        return q, dict(P=P, a=y - sig(f), s=s, B=B, m=m)
    def fit(self, X, r, y, C, tune=True):
        """C[r] = starts the policy had been trained on before round r."""
        self.X, self.r, self.y, self.C = np.asarray(X, float), np.asarray(r, float), np.asarray(y, float), C
        if tune and len(y) >= 12 and 0 < self.y.mean() < 1:
            sd = np.array([.5, .5, .5, .5, .5, .7]); n = 5 if self.plain else 6; f = lambda u: -self._laplace(np.r_[u, self.H0[n:]])[0] + .5 * (((u - self.H0[:n]) / sd[:n]) ** 2).sum()   # noqa: E731
            self.h = np.r_[minimize(f, self.h[:n], method="L-BFGS-B", options=dict(maxiter=12)).x, self.H0[n:]]
        self.post = self._laplace(self.h)[1] if len(y) else None; return self
    @property
    def L(self): return np.exp(self.h[:4])
    def latent(self, X, C, r, d=None, var=True):
        """Mean and sd of the logit at X for a policy trained on C, at round r."""
        X = np.asarray(X, float); d = near(X, C, self.L) if d is None else d; P = self._phi(d); m = P @ self.B0; v = np.exp(2 * self.h[4]) + (P ** 2 * self.SB ** 2).sum(1)
        if self.post is None: return m, np.sqrt(v)
        o = self.post; Kx = self._k(X, np.full(len(X), float(r)), self.X, self.r, self.h) + (P * self.SB ** 2) @ o["P"].T; mu = m + Kx @ o["a"]
        if not var: return mu, None
        V = tri(o["B"], o["s"][:, None] * Kx.T); return mu, np.sqrt(np.maximum(v - (V ** 2).sum(0), 1e-6))
    def predict(self, X, C, r):
        """Calibrated probability and the epistemic part of the uncertainty (bits the robot could still learn about x)."""
        mu, sd = self.latent(X, C, r); p = sig(mu / np.sqrt(1 + np.pi * sd ** 2 / 8)); z, w = np.polynomial.hermite_e.hermegauss(15); w = w / w.sum(); q = np.clip(sig(mu[:, None] + sd[:, None] * z), 1e-9, 1 - 1e-9); h = lambda t: -(t * np.log2(t) + (1 - t) * np.log2(1 - t)); return p, h(np.clip(p, 1e-9, 1 - 1e-9)) - h(q) @ w   # noqa: E731

def expected_gain(can, crack, cand, ref, C, r, n, tries=4, kappa=.7, explore=True, aimed=False):
    """Greedy batch of practice starts by value(c) = P(practice succeeds at c) * (coverage the whole task space would gain if it did).
    Already-good places gain nothing, hopeless ones have no chance of success. The success chance is optimistic by kappa sd, so ignorance is worth exploring."""
    L = can.L; d = near(ref, C, L); D = cdist(emb(ref, L), emb(cand, L)); mu, sd = can.latent(ref, C, r); slope = abs(can.B0[1]) if can.post is None else max(.15, -(can.B0[1] + can.SB[1] ** 2 * can.post["P"][:, 1] @ can.post["a"]))
    sc = 1 / np.sqrt(1 + np.pi * sd ** 2 / 8); a, b = can.latent(cand, C, r); q, u = crack.latent(cand, C, r); k = kappa if explore else 0; pf = sig(a + k * b); pq = sig(q + k * u); win = pq if aimed else pf + (1 - pf) * (1 - (1 - pq) ** (tries - 1)); base = sig(mu * sc); pick, val = [], []; d0 = d.copy()
    for _ in range(n):
        now = sig((mu + slope * (np.minimum(d0, 8) - np.minimum(d, 8))) * sc); new = sig((mu[:, None] + slope * (np.minimum(d0, 8)[:, None] - np.minimum(np.minimum(d[:, None], D), 8))) * sc[:, None]); G = win * (new - now[:, None]).mean(0); G[pick] = -1; c = int(np.argmax(G)); pick.append(c); val.append(float(G[c]))
        d = np.minimum(d, win[c] * np.minimum(d, D[:, c]) + (1 - win[c]) * d)
    return np.array(pick), np.array(val), dict(win=win, base=float(base.mean()))
