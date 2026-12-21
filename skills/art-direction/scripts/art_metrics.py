# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow", "numpy"]
# ///
"""Measure how a painting or a screenshot spends its color, ink and line.

Commands:
  measure IMG...                      color-area shares, hue count, ink, edge density
  palette IMG [--k 8]                 the main colors with their area shares (hex)
  compare --ref R... --target T...    the targets beside the mean of the refs, with flags
  budget IMG... --max-chroma 6 [--max-hues 3] [--max-ink 10] [--max-tint 5] [--min-light 60]
                                      (percent; 0.06 also means 6%)
                                      exit 1 when an image breaks the color budget
  squint IMG... --out DIR             blurred thumbnails for the squint test
  cvd IMG [--colors HEX,HEX,...]      simulate protan and deutan; check the colors stay apart
  sheet IMG... --out FILE [--cols 3] [--labels A,B,...]   a labelled contact sheet

Run with uv: `uv run art_metrics.py measure shot.png`. Add --json for machine output.

Families (by HSV): chromatic = saturation >= 0.30 and value >= 0.25; ink = value < 0.25;
tint = pale color (saturation 0.10-0.30, value >= 0.80), such as a pastel heat ramp;
light neutral = the other pale pixels (a warm white ground); mid neutral = the rest.
mark_hues lists every hue in small marks (>= 0.01% at 1600px), such as chips and badges.
An old work's yellowed paper counts as chroma or tint: take its ground from `palette`.
Edge density counts sharp luminance steps: lines, borders and text. An app always has
more than a painting, so compare it mostly before against after.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HUES = [("red", 345, 15), ("orange", 15, 40), ("yellow", 40, 70), ("green", 70, 170),
        ("cyan", 170, 200), ("blue", 200, 255), ("purple", 255, 290), ("magenta", 290, 345)]
SIDE = 400  # images are measured at this long side, so a 4K screenshot and a museum JPEG compare


def load(path, side=SIDE):
    im = Image.open(path).convert("RGB")
    im.thumbnail((side, side), Image.LANCZOS)
    return np.asarray(im, dtype=np.float32) / 255.0


def hsv(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mx, mn = a.max(-1), a.min(-1)
    d = mx - mn
    s = np.where(mx > 0, d / np.maximum(mx, 1e-6), 0)
    h = np.zeros_like(mx)
    m = d > 1e-6
    rr = m & (mx == r)
    gg = m & (mx == g) & ~rr
    bb = m & ~rr & ~gg
    h[rr] = ((g - b)[rr] / d[rr]) % 6
    h[gg] = (b - r)[gg] / d[gg] + 2
    h[bb] = (r - g)[bb] / d[bb] + 4
    return h * 60, s, mx


def mark_hues(path):
    # Hues in small marks (chips, badges, thin colored lines). At the 400px measuring size they
    # blur into the ground, so look again at 1600px and keep any hue on >= 0.01% of the pixels.
    a = load(path, 1600)
    h, s, v = hsv(a)
    chroma = (s >= 0.30) & (v >= 0.25)
    out = []
    for name, lo, hi in HUES:
        inb = (h >= lo) & (h < hi) if lo < hi else (h >= lo) | (h < hi)
        if (chroma & inb).mean() >= 0.0001:
            out.append(name)
    return out


def measure(path):
    a = load(path)
    h, s, v = hsv(a)
    n = h.size
    chroma = (s >= 0.30) & (v >= 0.25)
    ink = v < 0.25
    tint = ~chroma & ~ink & (s >= 0.10) & (v >= 0.80)
    light = ~chroma & ~ink & ~tint & (v >= 0.80)
    hues = {}
    for name, lo, hi in HUES:
        inb = (h >= lo) & (h < hi) if lo < hi else (h >= lo) | (h < hi)
        hues[name] = round(float((chroma & inb).sum()) / n, 4)
    lum = a @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
    gy, gx = np.gradient(lum)
    edges = float((np.hypot(gx, gy) > 0.08).mean())
    return {
        "file": str(path),
        "chroma": round(float(chroma.mean()), 4),
        "tint": round(float(tint.mean()), 4),
        "light_neutral": round(float(light.mean()), 4),
        "mid_neutral": round(float((~chroma & ~ink & ~light & ~tint).mean()), 4),
        "ink": round(float(ink.mean()), 4),
        "hues_used": sum(1 for x in hues.values() if x >= 0.005),
        "hues": {k: x for k, x in hues.items() if x >= 0.001},
        "edge_density": round(edges, 4),
        "mark_hues": mark_hues(path),
        "mean_saturation_of_chroma": round(float(s[chroma].mean()) if chroma.any() else 0.0, 3),
    }


def kmeans_palette(path, k=8, iters=25):
    a = load(path, 200).reshape(-1, 3)
    rng = np.random.default_rng(0)
    # Start from spread-out pixels: sort by brightness, take quantiles.
    order = np.argsort(a.sum(1))
    cent = a[order[np.linspace(0, len(a) - 1, k).astype(int)]].copy()
    cent += rng.normal(0, 0.01, cent.shape)
    for _ in range(iters):
        lab = np.argmin(((a[:, None, :] - cent[None]) ** 2).sum(-1), 1)
        for j in range(k):
            if (lab == j).any():
                cent[j] = a[lab == j].mean(0)
    share = np.bincount(lab, minlength=k) / len(a)
    rows = sorted(zip(share, cent), key=lambda t: -t[0])
    return [{"hex": "#%02X%02X%02X" % tuple(int(round(c * 255)) for c in np.clip(col, 0, 1)),
             "share": round(float(sh), 4)} for sh, col in rows if sh >= 0.002]


# --- color vision deficiency (Machado et al. 2009, severity 1.0), in linear RGB ---
CVD = {
    "protan": np.array([[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]]),
    "deutan": np.array([[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]]),
}


def to_lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def to_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def lab(rgb):
    x = to_lin(np.asarray(rgb, dtype=np.float64)) @ np.array(
        [[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]]).T
    x = x / np.array([0.95047, 1.0, 1.08883])
    f = np.where(x > 0.008856, np.cbrt(x), 7.787 * x + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def hex_rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float64) / 255


def pair_delta_e(cols):
    L = lab(np.array(cols))
    return sorted((float(np.linalg.norm(L[i] - L[j])), (i, j))
                  for i in range(len(L)) for j in range(i + 1, len(L)))


def fmt_table(rows, keys):
    w = {k: max(len(k), *(len(str(r.get(k, ""))) for r in rows)) for k in keys}
    line = lambda r: "  ".join(str(r.get(k, "")).rjust(w[k]) for k in keys)
    return "\n".join([line({k: k for k in keys})] + [line(r) for r in rows])


def pct(x):
    return f"{x * 100:.1f}%"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("measure"); p.add_argument("imgs", nargs="+"); p.add_argument("--json", action="store_true")
    p = sub.add_parser("palette"); p.add_argument("img"); p.add_argument("--k", type=int, default=8); p.add_argument("--json", action="store_true")
    p = sub.add_parser("compare"); p.add_argument("--ref", nargs="+", required=True); p.add_argument("--target", nargs="+", required=True)
    p = sub.add_parser("budget"); p.add_argument("imgs", nargs="+")
    p.add_argument("--max-chroma", type=float, required=True); p.add_argument("--max-hues", type=int)
    p.add_argument("--max-ink", type=float); p.add_argument("--min-light", type=float); p.add_argument("--max-tint", type=float)
    p = sub.add_parser("squint"); p.add_argument("imgs", nargs="+"); p.add_argument("--out", required=True)
    p = sub.add_parser("cvd"); p.add_argument("img"); p.add_argument("--colors"); p.add_argument("--out")
    p = sub.add_parser("sheet"); p.add_argument("imgs", nargs="+"); p.add_argument("--out", required=True)
    p.add_argument("--cols", type=int, default=3); p.add_argument("--labels"); p.add_argument("--width", type=int, default=800)
    a = ap.parse_args()

    if a.cmd == "measure":
        rows = [measure(f) for f in a.imgs]
        if a.json:
            print(json.dumps(rows, indent=2)); return
        print(fmt_table([{**r, "file": Path(r["file"]).name, **{k: pct(r[k]) for k in ("chroma", "tint", "light_neutral", "mid_neutral", "ink", "edge_density")},
                          "hues": " ".join(f"{k}:{pct(v)}" for k, v in r["hues"].items()), "mark_hues": ",".join(r["mark_hues"])} for r in rows],
                        ["file", "chroma", "tint", "light_neutral", "mid_neutral", "ink", "hues_used", "edge_density", "hues", "mark_hues"]))

    elif a.cmd == "palette":
        pal = kmeans_palette(a.img, a.k)
        if a.json:
            print(json.dumps(pal, indent=2)); return
        for c in pal:
            h, s, v = hsv(hex_rgb(c["hex"])[None, None, :])
            fam = "chroma" if s[0, 0] >= 0.3 and v[0, 0] >= 0.25 else "ink" if v[0, 0] < 0.25 else "neutral"
            print(f"{c['hex']}  {pct(c['share']):>6}  {fam}")

    elif a.cmd == "compare":
        refs = [measure(f) for f in a.ref]
        keys = ["chroma", "tint", "light_neutral", "mid_neutral", "ink", "edge_density"]
        mean = {k: float(np.mean([r[k] for r in refs])) for k in keys}
        lo = {k: float(np.min([r[k] for r in refs])) for k in keys}
        hi = {k: float(np.max([r[k] for r in refs])) for k in keys}
        hues_ref = sorted({h for r in refs for h, x in r["hues"].items() if x >= 0.005})
        print(f"refs: {len(refs)}  hues in refs: {', '.join(hues_ref) or 'none'}")
        rows = [{"file": "REF mean (min-max)", **{k: f"{pct(mean[k])} ({pct(lo[k])}-{pct(hi[k])})" for k in keys}, "hues_used": round(float(np.mean([r['hues_used'] for r in refs])), 1), "flags": ""}]
        for t in (measure(f) for f in a.target):
            flags = []
            for k in keys:
                span = max(hi[k] - lo[k], 0.02)
                if t[k] > hi[k] + span: flags.append(f"{k} high")
                if t[k] < lo[k] - span: flags.append(f"{k} low")
            extra = [h for h, x in t["hues"].items() if x >= 0.005 and h not in hues_ref]
            if extra: flags.append("hues not in refs: " + ",".join(extra))
            rows.append({"file": Path(t["file"]).name, **{k: pct(t[k]) for k in keys}, "hues_used": t["hues_used"], "flags": "; ".join(flags) or "ok"})
        print(fmt_table(rows, ["file", *keys, "hues_used", "flags"]))
        print("\nA flag is a question, not a verdict: an app needs more mid neutral (text, chrome) than a painting.")

    elif a.cmd == "budget":
        # Accept "6" or "0.06" for 6%.
        for k in ("max_chroma", "max_ink", "max_tint", "min_light"):
            v = getattr(a, k)
            if v is not None and v > 1:
                setattr(a, k, v / 100)
        bad = 0
        for f in a.imgs:
            m = measure(f)
            fails = []
            if m["chroma"] > a.max_chroma: fails.append(f"chroma {pct(m['chroma'])} > {pct(a.max_chroma)}")
            if a.max_hues is not None and m["hues_used"] > a.max_hues: fails.append(f"hues {m['hues_used']} > {a.max_hues}")
            if a.max_ink is not None and m["ink"] > a.max_ink: fails.append(f"ink {pct(m['ink'])} > {pct(a.max_ink)}")
            if a.max_tint is not None and m["tint"] > a.max_tint: fails.append(f"tint {pct(m['tint'])} > {pct(a.max_tint)}")
            if a.min_light is not None and m["light_neutral"] < a.min_light: fails.append(f"light {pct(m['light_neutral'])} < {pct(a.min_light)}")
            print(f"{'FAIL' if fails else 'ok  '}  {Path(f).name}  chroma {pct(m['chroma'])}  hues {m['hues_used']}  ink {pct(m['ink'])}  light {pct(m['light_neutral'])}  {'; '.join(fails)}")
            bad += bool(fails)
        sys.exit(1 if bad else 0)

    elif a.cmd == "squint":
        out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
        for f in a.imgs:
            im = Image.open(f).convert("RGB"); im.thumbnail((240, 240))
            im = im.filter(ImageFilter.GaussianBlur(4))
            dst = out / f"squint-{Path(f).stem}.png"; im.save(dst); print(dst)

    elif a.cmd == "cvd":
        src = np.asarray(Image.open(a.img).convert("RGB"), dtype=np.float64) / 255
        cols = [c.strip() for c in a.colors.split(",")] if a.colors else [p["hex"] for p in kmeans_palette(a.img, 8)[:6]]
        base = np.array([hex_rgb(c) for c in cols])
        print(f"colors: {' '.join(cols)}")
        worst = 1e9
        for name, M in [("normal", np.eye(3)), *CVD.items()]:
            pairs = pair_delta_e(to_srgb(to_lin(base) @ M.T))
            worst = min(worst, pairs[0][0])
            weak = [f"{cols[i]}/{cols[j]} {d:.1f}" for d, (i, j) in pairs if d < 20]
            print(f"{name:8} min dE {pairs[0][0]:5.1f}   pairs under 20: {', '.join(weak) or 'none'}")
            if name == "normal":
                continue
            if a.out:
                img = to_srgb(to_lin(src) @ M.T)
                dst = Path(a.out) / f"{Path(a.img).stem}-{name}.png"
                Path(a.out).mkdir(parents=True, exist_ok=True)
                Image.fromarray((img * 255).astype(np.uint8)).save(dst); print(f"         {dst}")
        print("dE under 10 is hard to tell apart at a glance; under 20 is weak for small marks.")
        print("A weak pair passes only when a second cue (a hatch, a label, a mark) also tells them apart.")
        sys.exit(1 if worst < 10 else 0)

    elif a.cmd == "sheet":
        labels = a.labels.split(",") if a.labels else [Path(f).stem for f in a.imgs]
        ims = []
        for f in a.imgs:
            im = Image.open(f).convert("RGB"); im.thumbnail((a.width, a.width)); ims.append(im)
        cw = max(i.width for i in ims); ch = max(i.height for i in ims)
        cols = min(a.cols, len(ims)); rows = (len(ims) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * (cw + 16) + 16, rows * (ch + 40) + 16), "#ffffff")
        d = ImageDraw.Draw(sheet)
        for i, (im, lab_) in enumerate(zip(ims, labels)):
            x, y = 16 + (i % cols) * (cw + 16), 16 + (i // cols) * (ch + 40)
            d.text((x, y), lab_, fill="#111")
            sheet.paste(im, (x, y + 20))
        sheet.save(a.out); print(a.out)


if __name__ == "__main__":
    main()
