#!/usr/bin/env python3
"""hybrid/engine.py — animate AI stills with code (2.5D "motion comic").

  python3 hybrid/engine.py --project hybrid/anor-buvi --stills     # contact sheet of every shot (fast check)
  python3 hybrid/engine.py --project hybrid/anor-buvi              # full render -> build/video_silent.mp4

Project layout:
  assets/B_*.jpg      backgrounds (any size, 9:16)
  cut/C_*.png P_*.png cut-out characters / props (rembg), same canvas size per pose group
  shots.json          the film (see hybrid/README.md)
  voice/<shot>.wav    optional voice per shot; sets shot length and drives the mouth

Pose groups: files C_<WHO>_<NN>_* form one group. The file without a suffix is the base pose,
`_mO` / `_mA` are talking mouths, `_blink` closed eyes. All of a group share one crop so swaps line up.
"""
import argparse, glob, json, math, os, subprocess, sys, wave
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
FONT = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
AMBER = (255, 196, 40)


def smooth(t): t = min(1, max(0, t)); return t * t * (3 - 2 * t)
def back(t, s=1.9): t = min(1, max(0, t)) - 1; return 1 + (s + 1) * t ** 3 + s * t ** 2
def lerp(a, b, t): return a + (b - a) * t


# ---------------------------------------------------------------- assets
class Assets:
    def __init__(self, P):
        self.P = P; self.bgs = {}; self.groups = {}
        files = sorted(glob.glob(os.path.join(P, "cut", "*.png")))
        by = {}
        for f in files:
            n = os.path.basename(f)[:-4]
            if n.startswith("C_"):
                k = "_".join(n.split("_")[:3])          # C_ANOR_01
            else:
                k = n
            by.setdefault(k, []).append(n)
        self.index = {}                                     # any pose name -> group key
        for k, names in by.items():
            for n in names: self.index[n[2:]] = k
        self.by = by

    def bg(self, name, blur=0):
        key = (name, blur)
        if key not in self.bgs:
            im = cv2.imread(os.path.join(self.P, "assets", name + ".jpg"), cv2.IMREAD_COLOR)[:, :, ::-1]
            if blur: im = cv2.GaussianBlur(im, (0, 0), blur)
            self.bgs[key] = np.ascontiguousarray(im)
        return self.bgs[key]

    def group(self, pose):
        """pose like 'ANOR_01_neutral' -> dict(base,mO,mA,blink) of premultiplied RGBA uint8 + anchor."""
        k = self.index[pose]
        if k in self.groups: return self.groups[k]
        names = self.by[k]; ims = {}
        for n in names:
            a = np.array(Image.open(os.path.join(self.P, "cut", n + ".png")).convert("RGBA"))
            ims[n] = a
        al = np.zeros(next(iter(ims.values())).shape[:2], bool)
        for a in ims.values(): al |= a[:, :, 3] > 10
        ys, xs = np.where(al); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        pad = 6; y0 = max(0, y0 - pad); x0 = max(0, x0 - pad); y1 += pad; x1 += pad
        out = {}
        for n, a in ims.items():
            c = a[y0:y1, x0:x1].astype(np.float32)
            rgb = c[:, :, :3] * np.array([1.05, 1.0, 0.90], np.float32)    # warm grade to sit in golden-hour sets
            al_ = c[:, :, 3:4] / 255.0
            pm = np.concatenate([np.clip(rgb, 0, 255) * al_, c[:, :, 3:4]], 2)
            suf = "blink" if n.endswith("_blink") else "mO" if n.endswith("_mO") else "mA" if n.endswith("_mA") else None
            if suf: out[suf] = pm.astype(np.uint8)
            else: out.setdefault("poses", {})[n[2:]] = pm.astype(np.uint8)
        hs, ws = y1 - y0, x1 - x0
        # foot anchor = bottom-centre of the base silhouette
        g = dict(out=out, w=ws, h=hs, ax=ws / 2, ay=hs - pad)
        self.groups[k] = g
        return g


# ---------------------------------------------------------------- compositing
def blit(canvas, src, M, alpha_mul=1.0, tint=None):
    """warp premultiplied RGBA uint8 `src` with 2x3 affine M onto float canvas (H,W,3) 0..255."""
    h, w = src.shape[:2]
    pts = np.array([[0, 0, 1], [w, 0, 1], [0, h, 1], [w, h, 1]], np.float32) @ M.T
    x0, y0 = np.floor(pts.min(0)).astype(int); x1, y1 = np.ceil(pts.max(0)).astype(int)
    x0, y0 = max(0, x0), max(0, y0); x1, y1 = min(W, x1), min(H, y1)
    if x1 <= x0 or y1 <= y0: return
    M2 = M.copy(); M2[0, 2] -= x0; M2[1, 2] -= y0
    r = cv2.warpAffine(src, M2, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0).astype(np.float32)
    a = r[:, :, 3:4] / 255.0 * alpha_mul
    rgb = r[:, :, :3] * alpha_mul
    if tint is not None: rgb = a * np.array(tint, np.float32)
    region = canvas[y0:y1, x0:x1]
    region *= (1 - a); region += rgb


def make_blob():
    y, x = np.mgrid[-64:64, -256:256].astype(np.float32)
    a = np.exp(-((x / 150) ** 2 + (y / 34) ** 2) * 2.2)
    b = np.zeros((128, 512, 4), np.uint8); b[:, :, 3] = (a * 255).astype(np.uint8)
    return b
BLOB = make_blob()


def star(size=64):
    c = np.zeros((size, size, 4), np.uint8); m = size // 2
    pts = []
    for i in range(8):
        r = m - 2 if i % 2 == 0 else m * 0.22
        ang = i * math.pi / 4
        pts.append((m + r * math.cos(ang), m + r * math.sin(ang)))
    cv2.fillPoly(c, [np.array(pts, np.int32)], (255, 255, 230, 255), lineType=cv2.LINE_AA)
    c = cv2.GaussianBlur(c, (0, 0), 0.8)
    c[:, :, :3] = (c[:, :, :3].astype(np.float32) * c[:, :, 3:4] / 255).astype(np.uint8)
    return c
STAR = star()


def vignette():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((x - W / 2) / (W * 0.72)) ** 2 + ((y - H / 2) / (H * 0.72)) ** 2)
    return np.clip(1 - 0.55 * np.clip(d - 0.45, 0, 1) ** 1.6, 0, 1)[:, :, None].astype(np.float32)
VIG = vignette()


# ---------------------------------------------------------------- text
_fonts = {}
def font(sz):
    if sz not in _fonts: _fonts[sz] = ImageFont.truetype(FONT, sz)
    return _fonts[sz]

_cap_cache = {}
def caption_layer(words, cur, sz=84):
    key = (tuple(words), cur, sz)
    if key in _cap_cache: return _cap_cache[key]
    f = font(sz); sp = sz * 0.28
    widths = [f.getbbox(w)[2] for w in words]; tw = sum(widths) + sp * (len(words) - 1)
    img = Image.new("RGBA", (int(tw) + 60, sz + 70), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    x = 30
    for i, w in enumerate(words):
        col = AMBER if i == cur else (255, 255, 255)
        d.text((x, 20), w, font=f, fill=col + (255,), stroke_width=9, stroke_fill=(15, 10, 20, 255))
        x += widths[i] + sp
    a = np.array(img).astype(np.float32)
    a[:, :, :3] *= a[:, :, 3:4] / 255
    _cap_cache[key] = a.astype(np.uint8)
    return _cap_cache[key]


def text_layer(lines, sz, col=(255, 255, 255)):
    f = font(sz); bw = max(f.getbbox(l)[2] for l in lines)
    img = Image.new("RGBA", (bw + 80, int(len(lines) * sz * 1.12) + 60), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    for i, l in enumerate(lines):
        lw = f.getbbox(l)[2]
        d.text(((bw - lw) / 2 + 40, 20 + i * sz * 1.12), l, font=f, fill=(col if i == 0 else AMBER) + (255,), stroke_width=12, stroke_fill=(15, 10, 20, 255))
    a = np.array(img).astype(np.float32); a[:, :, :3] *= a[:, :, 3:4] / 255
    return a.astype(np.uint8)


# ---------------------------------------------------------------- audio helpers
def wav_info(path):
    with wave.open(path) as w:
        n, sr, ch, sw = w.getnframes(), w.getframerate(), w.getnchannels(), w.getsampwidth()
        x = np.frombuffer(w.readframes(n), {2: np.int16, 4: np.int32}[sw]).astype(np.float32)
    x = x.reshape(-1, ch).mean(1) / (32768 if sw == 2 else 2 ** 31)
    return x, sr


def mouth_env(x, sr):
    """per-video-frame speech level 0..1"""
    hop = sr // FPS; n = len(x) // hop
    if n == 0: return np.zeros(0)
    r = np.sqrt((x[: n * hop].reshape(n, hop) ** 2).mean(1))
    dbv = 20 * np.log10(r + 1e-7); peak = np.percentile(dbv, 95)
    return np.clip((dbv - (peak - 28)) / 22, 0, 1)


def fake_env(n, seed):
    rng = np.random.default_rng(seed); e = np.zeros(n)
    i = 0
    while i < n:                                   # syllable-like pulses
        L = int(min(rng.integers(3, 7), n - i)); amp = rng.uniform(0.35, 1.0)
        e[i:i + L] = amp * np.sin(np.linspace(0, np.pi, L)); i += L + (rng.integers(0, 2) if rng.random() < .8 else 6)
    return e


# ---------------------------------------------------------------- film
def words_of(t): return t.replace("—", " ").split()


def plan(P, shots):
    """resolve each shot's duration from its voice clip (or an estimate)."""
    t = 0.0; out = []
    for s in shots:
        say = s.get("say"); vd = 0; env = None; vpath = os.path.join(P, "voice", s["id"] + ".wav")
        if say:
            if os.path.exists(vpath):
                x, sr = wav_info(vpath); vd = len(x) / sr; env = mouth_env(x, sr)
            else:
                vd = 0.35 + 0.34 * len(words_of(say["text"]))
                env = fake_env(int(vd * FPS), sum(map(ord, s["id"])))
        at = say.get("at", 0.12) if say else 0
        dur = max(s.get("dur", 1.5), (at + vd + s.get("tail", 0.2)) if say else 0)
        out.append(dict(s, start=t, dur=dur, vdur=vd, vat=at, env=env, voice=vpath if (say and os.path.exists(vpath)) else None))
        t += dur
    return out, t


class Renderer:
    def __init__(self, P, film):
        self.P = P; self.A = Assets(P); self.film = film

    def cam(self, s, u):
        c = s.get("cam", {}); a = c.get("from", [1, .5, .5]); b = c.get("to", a)
        e = smooth(u) if c.get("ease", "inout") == "inout" else (1 - (1 - u) ** 2 if c.get("ease") == "out" else u)
        return [lerp(a[i], b[i], e) for i in range(3)]

    def frame(self, s, t):
        """render shot s at shot-time t (seconds) -> uint8 HxWx3"""
        dur = s["dur"]
        if s.get("freeze_at") is not None and t > s["freeze_at"]: tl = s["freeze_at"]
        else: tl = t
        u = t / max(dur, 1e-6)
        z, cx, cy = self.cam(s, u)
        bgname = s["bg"]; blur = s.get("dof", 0)
        bg = self.A.bg(bgname, blur); hb, wb = bg.shape[:2]
        k0 = W / wb
        # shake
        sh = 0
        for fx in s.get("fx", []):
            if fx.get("type") == "shake" and fx.get("at", 0) <= t < fx.get("at", 0) + fx.get("dur", .4):
                q = 1 - (t - fx.get("at", 0)) / fx.get("dur", .4); sh = fx.get("amp", 22) * q
        rs = np.random.default_rng(int(t * 1000) + 7)
        ox, oy = (rs.uniform(-sh, sh), rs.uniform(-sh, sh)) if sh else (0, 0)
        # punch: quick zoom kick at start
        if s.get("punch"): z *= 1 + 0.06 * max(0, 1 - t / 0.25)
        # background (slightly less zoom = parallax)
        zb = 1 + (z - 1) * 0.82
        def camM(zz, depth=1.0):
            k = k0 * zz
            hx, hy = wb / (2 * zz), hb / (2 * zz) * (H / W) / (hb / wb)
            ccx = min(max(cx * wb, W / (2 * k)), wb - W / (2 * k)); ccy = min(max(cy * hb, H / (2 * k)), hb - H / (2 * k))
            return k, ccx, ccy
        kb, bcx, bcy = camM(zb)
        Mb = np.array([[kb, 0, W / 2 - bcx * kb + ox], [0, kb, H / 2 - bcy * kb + oy]], np.float32)
        canvas = cv2.warpAffine(bg, Mb, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT).astype(np.float32)
        k, ccx, ccy = camM(z)
        def w2o(px, py): return ((px - ccx) * k + W / 2 + ox, (py - ccy) * k + H / 2 + oy)
        # layers
        for li, L in enumerate(sorted(s.get("layers", []), key=lambda L: L.get("z", 0))):
            at, until = L.get("at", 0), L.get("until", 1e9)
            if not (at <= tl < until): continue
            lt = tl - at
            g = self.A.group(L["s"])
            img = g["out"]["poses"][L["s"]]
            # move
            mv = L.get("to"); x, y = L["x"], L["y"]
            if mv:
                m0, m1 = mv.get("t0", 0), mv.get("t1", dur)
                q = (tl - m0) / max(m1 - m0, 1e-6); q = min(1, max(0, q)); q = q if mv.get("linear") else smooth(q)
                x, y = lerp(L["x"], mv["x"], q), lerp(L["y"], mv.get("y", L["y"]), q)
            hpx = L["h"] * hb; sc = hpx / g["h"]
            sx = sy = sc
            # breathe / walk / talk bob
            if L.get("breathe", True):
                b = math.sin((tl + li) * 2 * math.pi / 2.6); sy *= 1 + 0.010 * b; sx *= 1 - 0.004 * b
            lift = 0
            if L.get("walk"):
                ph = tl * L.get("walk_hz", 3.2) * 2 * math.pi
                lift = abs(math.sin(ph)) * hpx * 0.025; sy *= 1 + 0.012 * math.cos(2 * ph)
            if L.get("hop"):
                lift += abs(math.sin(tl * 2 * math.pi * L.get("hop_hz", 2.0))) * hpx * L.get("hop", .05)
            # entrance
            alpha = 1.0; ent = L.get("enter")
            if ent == "pop":
                e = back(lt / 0.32); sx *= max(e, 0.01); sy *= max(e, 0.01)
            elif ent == "fade":
                alpha = smooth(lt / 0.3)
            # talking
            talk = L.get("talk") and s.get("env") is not None
            lvl = 0.0
            if talk:
                fi = int((t - s["vat"]) * FPS)
                if 0 <= fi < len(s["env"]): lvl = s["env"][fi]
                if "mO" in g["out"] or "mA" in g["out"]:
                    if lvl > 0.62 and "mA" in g["out"]: img = g["out"]["mA"]
                    elif lvl > 0.22: img = g["out"].get("mO", img)
                else:
                    sy *= 1 + 0.018 * lvl                        # no mouth art: small talk bob
            # blink (not while mouth open)
            if "blink" in g["out"] and img is g["out"]["poses"][L["s"]] and L.get("blink", True):
                period = 2.9 + (li % 3) * 0.7; ph = (tl + li * 1.3) % period
                if ph < 0.12: img = g["out"]["blink"]
            flip = -1 if L.get("flip") else 1
            px, py = x * wb, y * hb - lift / 1.0
            # shadow
            if L.get("shadow", True) and not L.get("prop"):
                sw = g["w"] * sc * 0.62 / 512; shh = sw * 0.9
                cxo, cyo = w2o(x * wb, y * hb)
                Ms = np.array([[sw * k, 0, cxo - 256 * sw * k], [0, shh * k, cyo - 64 * shh * k]], np.float32)
                blit(canvas, BLOB, Ms, alpha_mul=0.42 * alpha * (1 - min(lift / (hpx * .1 + 1e-6), 1) * .5), tint=(20, 12, 8))
            # sprite
            ax, ay = g["ax"], g["ay"]
            fx_ = sx * flip
            M = np.array([[fx_ * k, 0, (px - fx_ * ax - ccx) * k + W / 2 + ox], [0, sy * k, (py - sy * ay - ccy) * k + H / 2 + oy]], np.float32)
            blit(canvas, img, M, alpha_mul=alpha)
        # particles
        for fx in s.get("fx", []):
            if fx.get("type") == "sparkle":
                t0 = fx.get("at", 0)
                if t0 <= t < t0 + fx.get("dur", 1.2):
                    rr = np.random.default_rng(fx.get("seed", 3)); q = (t - t0) / fx.get("dur", 1.2)
                    for i in range(fx.get("n", 14)):
                        ang = rr.uniform(0, 2 * math.pi); dist = rr.uniform(0.3, 1) * fx.get("r", 0.12) * wb
                        ph = rr.uniform(0, .5); qq = min(1, max(0, (q - ph * .5) / .6))
                        if qq <= 0: continue
                        X, Y = w2o(fx["x"] * wb + math.cos(ang) * dist * qq, fx["y"] * hb + math.sin(ang) * dist * qq)
                        sz = rr.uniform(.5, 1.3) * k * 60 / 64 * math.sin(math.pi * qq)
                        Mx = np.array([[sz, 0, X - 32 * sz], [0, sz, Y - 32 * sz]], np.float32)
                        blit(canvas, STAR, Mx)
            if fx.get("type") == "speed":
                t0 = fx.get("at", 0)
                if t0 <= t < t0 + fx.get("dur", .8):
                    rr = np.random.default_rng(int(t * FPS))
                    for i in range(18):
                        yy = int(rr.uniform(0.15, 0.85) * H); xx = int(rr.uniform(0, W)); ln = int(rr.uniform(120, 420))
                        cv2.line(canvas, (xx, yy), (xx + ln, yy), (255, 255, 255), int(rr.uniform(2, 6)), lineType=cv2.LINE_AA)
        # freeze look
        if s.get("freeze_at") is not None and t > s["freeze_at"]:
            g_ = canvas.mean(2, keepdims=True); canvas = canvas * 0.55 + g_ * 0.45
            canvas *= np.array([0.92, 0.98, 1.08], np.float32)
            q = t - s["freeze_at"]
            if q < 0.12: canvas += (1 - q / 0.12) * 200
        canvas *= VIG
        # flash in / whip in
        for fx in s.get("fx", []):
            if fx.get("type") == "flash" and fx.get("at", 0) <= t < fx.get("at", 0) + 0.2:
                q = 1 - (t - fx.get("at", 0)) / 0.2; canvas = canvas * (1 - q * .85) + 255 * q * .85
        if s.get("enter") == "whip" and t < 0.16:
            q = 1 - t / 0.16; d = int(160 * q)
            canvas = np.roll(canvas, d * (1 if s.get("whip_dir", 1) > 0 else -1), axis=1)
            kk = max(3, int(90 * q)) | 1; canvas = cv2.blur(canvas, (kk, 1))
        if s.get("fade_out") and t > dur - s["fade_out"]:
            canvas *= max(0, (dur - t) / s["fade_out"])
        # title
        if s.get("title"):
            T = s["title"]
            if not hasattr(self, "_title"): self._title = text_layer(T["lines"], T.get("size", 120))
            q = (t - T.get("at", 0.2)) / 0.35
            if q > 0:
                tl_ = self._title; th, tw = tl_.shape[:2]; e = back(q) * min(1, (W - 70) / tw)
                Mt = np.array([[e, 0, W / 2 - tw * e / 2], [0, e, H * T.get("y", 0.3) - th * e / 2]], np.float32)
                blit(canvas, tl_, Mt)
        # captions
        if s.get("say") and self.film.get("captions", True) and s.get("captions", True):
            ws = words_of(s["say"]["text"]); vt = t - s["vat"]
            if 0 <= vt < s["vdur"] + 0.15:
                lens = np.array([len(w) + 2 for w in ws], float); edges = np.concatenate([[0], np.cumsum(lens) / lens.sum() * s["vdur"]])
                cur = int(np.clip(np.searchsorted(edges, vt, side="right") - 1, 0, len(ws) - 1))
                c0 = (cur // 3) * 3; chunk = [w.upper() for w in ws[c0:c0 + 3]]
                lay = caption_layer(chunk, cur - c0); ch, cw = lay.shape[:2]
                sc_ = min(1, (W - 60) / cw)
                Mc = np.array([[sc_, 0, W / 2 - cw * sc_ / 2], [0, sc_, H * 0.70]], np.float32)
                blit(canvas, lay, Mc)
        return np.clip(canvas, 0, 255).astype(np.uint8)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--project", required=True); ap.add_argument("--stills", action="store_true")
    ap.add_argument("--only"); ap.add_argument("--fps", type=int, default=FPS)
    a = ap.parse_args(); P = a.project
    film = json.load(open(os.path.join(P, "shots.json"), encoding="utf-8"))
    shots, total = plan(P, film["shots"])
    R = Renderer(P, film)
    os.makedirs(os.path.join(P, "build"), exist_ok=True)
    json.dump([{k: v for k, v in s.items() if k != "env"} for s in shots], open(os.path.join(P, "build", "timeline.json"), "w"), indent=1, ensure_ascii=False)
    print(f"{len(shots)} shots, {total:.1f}s")
    if a.stills:
        tiles = []
        for s in shots:
            if a.only and s["id"] not in a.only.split(","): continue
            for u in (0.15, 0.6):
                im = R.frame(s, s["dur"] * u)
                im = cv2.resize(im, (270, 480), interpolation=cv2.INTER_AREA)
                cv2.putText(im, f"{s['id']} {u:.2f}", (6, 20), cv2.FONT_HERSHEY_SIMPLEX, .5, (255, 255, 0), 1)
                tiles.append(im)
        cols = 8; rows = (len(tiles) + cols - 1) // cols
        sheet = np.zeros((rows * 480, cols * 270, 3), np.uint8)
        for i, im in enumerate(tiles): sheet[(i // cols) * 480:(i // cols + 1) * 480, (i % cols) * 270:(i % cols + 1) * 270] = im
        out = os.path.join(P, "build", "sheet.jpg"); cv2.imwrite(out, sheet[:, :, ::-1]); print(out); return
    out = os.path.join(P, "build", "video_silent.mp4")
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    n = 0
    for s in shots:
        nf = int(round((s["start"] + s["dur"]) * FPS)) - int(round(s["start"] * FPS))
        for i in range(nf):
            ff.stdin.write(R.frame(s, i / FPS).tobytes()); n += 1
        print(f"  {s['id']}: {nf} frames", flush=True)
    ff.stdin.close(); ff.wait(); print(out, n, "frames")


if __name__ == "__main__":
    main()
