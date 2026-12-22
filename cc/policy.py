"""Rishi's ACT policy with the image backbone frozen, so practice fine-tunes only the transformer and can train from cached image features."""
import numpy as np, torch
from . import ROOT

CKPT = "rishimadduluri/act_so101_block_in_bowl"
def ckpt():
    import os; from huggingface_hub import snapshot_download
    return os.environ.get("CC_CKPT") or snapshot_download(CKPT, local_files_only=True)

class Policy:
    def __init__(self, device=None):
        from lerobot.configs.policies import PreTrainedConfig
        from lerobot.policies.act.modeling_act import ACTPolicy
        from safetensors.torch import load_file
        self.dev = device or ("cuda" if torch.cuda.is_available() else "cpu"); p = ckpt(); c = PreTrainedConfig.from_pretrained(p); c.device = self.dev; c.pretrained_backbone_weights = None
        self.net = ACTPolicy.from_pretrained(p, config=c).to(self.dev).eval(); self.m = self.net.model; self.m.backbone.requires_grad_(False); self.cams = list(c.image_features)
        s = load_file(f"{p}/policy_preprocessor_step_3_normalizer_processor.safetensors"); self.s = {k: v.to(self.dev).float() for k, v in s.items()}
        # Batched inference on Apple's MPS backend was silently wrong here (up to 29 degrees), so every device has to prove itself first.
        r = np.random.default_rng(0); o = [(r.uniform(-50, 50, 6).astype(np.float32), *r.integers(0, 255, (2, 480, 640, 3), np.uint8)) for _ in range(3)]
        gap = np.abs(self.act(o) - np.stack([self.act([x])[0] for x in o])).max(); assert gap < .02, f"batched inference on {self.dev} is wrong by {gap:.2f} degrees"
    def norm(self, k, x): return (x - self.s[f"{k}.mean"]) / (self.s[f"{k}.std"] + 1e-8)
    def feats(self, front, wrist):
        """uint8 (B,H,W,3) x 2 -> frozen backbone features (B, 2, 512, 15, 20)."""
        ims = {"observation.images.front": front, "observation.images.wrist": wrist}; out = []
        with torch.no_grad():
            for k in self.cams: x = torch.from_numpy(np.stack(ims[k])).to(self.dev).permute(0, 3, 1, 2).float() / 255; out.append(self.m.backbone(self.norm(k, x))["feature_map"])
        return torch.stack(out, 1)
    def fwd(self, state, F, act=None, pad=None):
        """ACT's own forward pass, fed with cached features instead of images. Latent = 0, as when the robot runs."""
        m = self.m; B = len(state); lat = torch.zeros(B, m.config.latent_dim, device=self.dev); one = m.encoder_1d_feature_pos_embed.weight.unsqueeze(1)
        tok = [m.encoder_latent_input_proj(lat)[None], m.encoder_robot_state_input_proj(state)[None]]; pos = [one.expand(-1, 1, -1)]
        for i in range(F.shape[1]):
            f = F[:, i]; p = m.encoder_cam_feat_pos_embed(f); f = m.encoder_img_feat_input_proj(f); tok.append(f.flatten(2).permute(2, 0, 1)); pos.append(p.flatten(2).permute(2, 0, 1))
        e = m.encoder(torch.cat(tok), pos_embed=torch.cat(pos)); q = torch.zeros(m.config.chunk_size, B, m.config.dim_model, device=self.dev)
        return m.action_head(m.decoder(q, e, encoder_pos_embed=torch.cat(pos), decoder_pos_embed=m.decoder_pos_embed.weight.unsqueeze(1)).transpose(0, 1))
    def act(self, obs, bs=20):
        self.net.eval(); out = []
        with torch.no_grad():
            for k in range(0, len(obs), bs): o = obs[k:k + bs]; st = torch.from_numpy(np.stack([x[0] for x in o])).to(self.dev); a = self.fwd(self.norm("observation.state", st), self.feats([x[1] for x in o], [x[2] for x in o])); out.append((a * self.s["action.std"] + self.s["action.mean"]).cpu().numpy())
        return np.concatenate(out)
    def trainable(self): return {k: v for k, v in self.m.state_dict().items() if not k.startswith(("backbone", "vae_encoder"))}

class Memory:
    """Training frames kept as frozen image features: (state, features, next 100 commands, padding)."""
    def __init__(self): self.S, self.F, self.A, self.P, self.ep, self.t0, self.anchor = [], [], [], [], [], [], []; self.n = 0
    def add(self, pi, snaps, actions, anchor):
        F = pi.feats([s[2] for s in snaps], [s[3] for s in snaps]).half().cpu(); A = np.asarray(actions, np.float32)
        for j, (t, st, _, _) in enumerate(snaps): c = A[t:t + 100]; k = len(c); self.S.append(st); self.F.append(F[j]); self.A.append(np.r_[c, np.repeat(c[-1:], 100 - k, 0)]); self.P.append(np.arange(100) >= k); self.ep.append(self.n); self.t0.append(t == 0); self.anchor.append(anchor)
        self.n += 1

def finetune(pi, mem, steps, lr, rng, bs=32, anchor=.25, first=.45):
    """Fine-tune on kept successes. A quarter of each batch is the handful of demos; the opening frame, where the approach is decided, is drawn more often."""
    t0, an = np.array(mem.t0), np.array(mem.anchor); p = np.zeros(len(an)); new = (~an).any()
    for g, m in ((anchor if new else 1., an), (1 - anchor, ~an)):
        for h, q in ((first, t0), (1 - first, ~t0)): k = m & q; p[k] = g * h / max(1, k.sum())
    p /= p.sum(); par = [v for n, v in pi.m.named_parameters() if v.requires_grad and not n.startswith(("backbone", "vae_encoder"))]; opt = torch.optim.AdamW(par, lr=lr, weight_decay=1e-4); pi.net.train(); tot = []
    for i in range(steps):
        for g in opt.param_groups: g["lr"] = lr * min(1, (i + 1) / 30) * (.5 + .5 * np.cos(np.pi * i / steps))
        k = rng.choice(len(p), bs, p=p); st = torch.from_numpy(np.stack([mem.S[j] for j in k])).to(pi.dev); F = torch.stack([mem.F[j] for j in k]).to(pi.dev).float(); A = torch.from_numpy(np.stack([mem.A[j] for j in k])).to(pi.dev); P = torch.from_numpy(np.stack([mem.P[j] for j in k])).to(pi.dev)
        with torch.autocast("cuda", torch.bfloat16, enabled=pi.dev == "cuda"): a = pi.fwd(pi.norm("observation.state", st), F)
        L = (a.float() - pi.norm("action", A)).abs() * ~P[..., None]; L = L.sum() / (~P).sum() / 6; opt.zero_grad(); L.backward(); torch.nn.utils.clip_grad_norm_(par, 10.); opt.step(); tot.append(L.item() if i % 20 == 0 or i == steps - 1 else None)
    pi.net.eval(); return [x for x in tot if x is not None]
