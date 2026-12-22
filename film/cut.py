"""Clips + captions + real numbers -> the finished film.  cut.py <clips dir> <showcase run.json> <out.mp4>     (runs on a laptop; reads results/*.json)"""
import sys, json, subprocess
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
clips, run, out = sys.argv[1], json.load(open(sys.argv[2])), sys.argv[3]; S, Q, S1 = (json.load(open(f"results/{f}.json")) for f in ("second", "followups", "first")); W, H, FPS = 1920, 1080, 30
INK, SOFT, BLUE, ORANGE, GREEN, PAPER = (20, 22, 26), (92, 98, 108), (15, 60, 207), (209, 68, 12), (11, 122, 69), (241, 241, 239)
F = lambda s, b=False: ImageFont.truetype("/System/Library/Fonts/HelveticaNeue.ttc", s, index=10 if b else 0)                                   # noqa: E731
ease = lambda t: (lambda x: x * x * (3 - 2 * x))(min(1., max(0., t)))                                 # noqa: E731
def clip(n):
    c = cv2.VideoCapture(f"{clips}/{n}.mp4"); fr = []
    while (r := c.read())[0]: fr.append(r[1][..., ::-1])
    assert fr, n; return fr
def words(img, big, small="", t=1., y=None, x=96):
    """Caption, bottom left, fading in."""
    a = int(255 * ease(t)); L = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(L); f, g = F(58, True), F(34); lines = big.split("\n"); y = y or H - 84 - 70 * len(lines) - (50 if small else 0)
    for s in lines: d.text((x, y), s, font=f, fill=(*INK, a)); y += 70
    if small: d.text((x, y + 8), small, font=g, fill=(*SOFT, a))
    return Image.alpha_composite(img.convert("RGBA"), L).convert("RGB")
enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-threads", "4", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE); last = None; count = 0; pick = sys.argv[4:] and set(map(int, sys.argv[4].split(",")))
def shot(frames, xf=10):
    """Write one shot, dissolving from the previous one."""
    global last, count
    prev = last
    for i, im in enumerate(frames):
        a = np.asarray(im)
        if prev is not None and i < xf: w = ease((i + 1) / xf); a = (prev * (1 - w) + a * w).astype(np.uint8)
        enc.stdin.write(a.tobytes()); last = a
        if pick and count in pick: Image.fromarray(a).save(f"{out[:-4]}_{count:04d}.jpg", quality=90)
        count += 1
def held(fr, n): return fr + [fr[-1]] * max(0, n - len(fr))
def plain(fr, big, small="", t0=6): return (words(Image.fromarray(f), big, small, (i - t0) / 14) for i, f in enumerate(fr))
def quad(name, big, small):
    T = [held(clip(f"{name}{j}"), 236) for j in range(4)]; w, h = 768, 432; x0, y0 = (W - 2 * w - 12) // 2, 40
    for i in range(236):
        c = Image.new("RGB", (W, H), PAPER)
        for j in range(4): c.paste(Image.fromarray(T[j][i]).resize((w, h), Image.LANCZOS), (x0 + (j % 2) * (w + 12), y0 + (j // 2) * (h + 12)))
        yield words(c, big, small, i / 12, y=y0 + 2 * h + 12 + 28, x=x0)
exam = [np.mean(e) for e in run["exam"]]; E = run["args"]["episodes"]
def lapse():
    fr = clip("lapse"); n = len(fr)
    for i, f in enumerate(fr):
        im = words(Image.fromarray(f), "Its map of itself fills in", "", i / 14, y=H - 300); d = ImageDraw.Draw(im); r = i / n * run["args"]["rounds"]; k = int(r); y = H - 214
        d.text((96, y), f"{int(r * E):,} practice episodes", font=F(34), fill=INK); d.text((96, y + 44), f"{100 * exam[k]:.0f}% of unseen starts solved", font=F(34), fill=INK)
        for j, (c, s) in enumerate(((BLUE, "expects to succeed"), ((150, 153, 158), "unsure"), (GREEN, "lesson that worked"))): x = 96 + (0, 330, 480)[j]; d.ellipse((x, y + 116, x + 18, y + 134), fill=c); d.text((x + 30, y + 107), s, font=F(26), fill=SOFT)
        yield im
def chart():
    A = S["arms"]["uniform"]; ctl = Q["control"]["blind"] if Q["control"]["diff"] else S1["arms"]["uniform"]; x0, x1, y0, y1 = 190, 1400, 800, 230; X = lambda e: x0 + e / 3000 * (x1 - x0); Y = lambda v: y0 - v / .8 * (y0 - y1); k = 2      # noqa: E702,E731
    for i in range(300):
        t = ease((i - 15) / 100); c = Image.new("RGB", (W * k, H * k), PAPER); d = ImageDraw.Draw(c); f = lambda s, b=False: F(s * k, b)                                         # noqa: E731
        d.text((x0 * k, 90 * k), "Unseen starts solved", font=f(54, True), fill=INK)
        for v in (0, .2, .4, .6, .8): d.line((x0 * k, Y(v) * k, x1 * k, Y(v) * k), fill=(214, 215, 217), width=k); d.text(((x0 - 20) * k, Y(v) * k), f"{100 * v:.0f}%", font=f(26), fill=SOFT, anchor="rm")
        for e in (0, 1000, 2000, 3000): d.text((X(e) * k, (y0 + 34) * k), f"{e:,}" + (" practice episodes" if e == 3000 else ""), font=f(26), fill=SOFT, anchor="mm" if e < 3000 else "lm") if e < 3000 else d.text((X(e) * k, (y0 + 34) * k), "3,000 episodes", font=f(26), fill=SOFT, anchor="mm")
        for a, col, nm in ((ctl, ORANGE, "blind practice"), (A, BLUE, "sets up its own")):
            e = np.array(a["episodes"], float); m, lo, hi = (np.array([v[q] for v in a["curve"]]) for q in ("mean", "lo", "hi")); g = np.linspace(0, 3000 * max(t, .002), 200); P = lambda v: [(X(q) * k, Y(z) * k) for q, z in zip(g, np.interp(g, e, v))]     # noqa: E731
            band = Image.new("RGBA", c.size, (0, 0, 0, 0)); ImageDraw.Draw(band).polygon(P(hi) + P(lo)[::-1], fill=(*col, 34)); c.paste(Image.alpha_composite(c.convert("RGBA"), band).convert("RGB")); d = ImageDraw.Draw(c); d.line(P(m), fill=col, width=6 * k, joint="curve"); z = np.interp(g[-1], e, m); d.text(((X(g[-1]) + 22) * k, Y(z) * k), f"{100 * z:.0f}%", font=f(50, True), fill=INK, anchor="lm")
            if t > .98: d.text(((X(3000) + 150) * k, Y(z) * k), nm, font=f(32), fill=SOFT, anchor="lm")
        im = c.resize((W, H), Image.LANCZOS); yield words(im, "", "Curiosity about where to practice tied with an even sweep. Setting up the lesson is what mattered." if i > 135 else "", (i - 135) / 15, y=H - 200, x=x0)
def end():
    for i in range(105):
        im = words(Image.new("RGB", (W, H), PAPER), "Curious coverage", "Rishi Madduluri, 2026. Everything here is simulation.", i / 14, y=400, x=190); d = ImageDraw.Draw(im); d.text((190, 960), "Arm model: MuJoCo Menagerie. Policy: ACT in LeRobot. Rendered in Blender. Code written with Claude.", font=F(26), fill=SOFT); yield im
hero = clip("hero"); shot(plain(hero[:190], "A robot arm that\nsets up its own practice", "Simulation", 20))
shot(quad("before", "It learned from 50 demos in one patch of table.", "Four starts outside that patch. It misses all four."))
p = clip("place"); shot(plain(p, "So it makes its own lessons", "It plays a pickup backwards to set the brick somewhere new."))
shot(plain(held(clip("aimed"), 236), "It remembers where it let go", "Now it knows where to aim, and the camera images become the lesson."))
shot(lapse()); shot(quad("after", "3,000 practice episodes later", "The same four starts. No new demos.")); shot(chart()); shot(end()); enc.stdin.close(); enc.wait(); print(out, f"{count / FPS:.0f} s")
