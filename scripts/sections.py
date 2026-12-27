"""Overlaid cross-sections on a mm grid: the quickest way to see whether a contact, clip, wire route or screw is really right.
sections.py <chassis.json> <out.png> <cuts> <window> part[=#colour] ...      (in PowerShell quote every '@group' or it vanishes without an error)
  cuts    "z=-180,-150"  or "y=0"  (one axis per run: a window that suits a z cut leaves a y cut blank)
  window  "h0,h1,v0,v1" in mm, or auto.   z cut: X across, Y up.   y cut: X across, Z up.   x cut: Y across, Z up."""
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True  # keep the skill folder clean
from meshkit import Config

PAL = ["#8a8f99", "#f0c040", "#50c8ff", "#ff7a50", "#7be07b", "#d08cff", "#ff80c0", "#c0c0c0", "#40e0d0", "#ffff80"]
AX = {"x": (0, 1, 2), "y": (1, 0, 2), "z": (2, 0, 1)}


def main():
    cfg, out, cuts, win = Config(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4]
    parts = []
    for a in sys.argv[5:]:
        spec, _, col = a.partition("=")
        for n in cfg.names(spec):
            parts.append((n, cfg.tris(n), col or PAL[len(parts) % len(PAL)]))
    ax, at = cuts.split("=")
    w, h, v = AX[ax]
    at = [float(q) for q in at.split(",")]
    cols = min(len(at), 3)
    cell = {1: 1000, 2: 800, 3: 600}[cols]
    sheet = None
    for k, z in enumerate(at):
        segs = []
        for _, t, col in parts:
            d = t[:, :, w] - z - 1e-5
            hit = (d.min(1) < 0) & (d.max(1) > 0)
            for tr, dd in zip(t[hit], d[hit]):
                p = [tr[i] + dd[i] / (dd[i] - dd[j]) * (tr[j] - tr[i]) for i, j in ((0, 1), (1, 2), (2, 0)) if dd[i] * dd[j] < 0]
                if len(p) == 2:
                    segs.append((p[0][h], p[0][v], p[1][h], p[1][v], col))
        if win == "auto":
            s = np.array([q[:4] for q in segs]) if segs else np.array([[-1, -1, 1, 1]])
            h0, h1, v0, v1 = s[:, [0, 2]].min() - .5, s[:, [0, 2]].max() + .5, s[:, [1, 3]].min() - .5, s[:, [1, 3]].max() + .5
        else:
            h0, h1, v0, v1 = map(float, win.split(","))
        if sheet is None:  # a long narrow window gets a tall cell; the names go in their own strip on the right
            W, T = (cell, cell) if v1 - v0 < 2 * (h1 - h0) else (max(260, int(1700 * (h1 - h0) / (v1 - v0))), 1700)
            sheet = Image.new("RGB", (cols * W + 150, max(-(-len(at) // cols) * T, 12 * len(parts) + 10)), (18, 18, 20))
            for i, (n, _, col) in enumerate(parts):
                ImageDraw.Draw(sheet).text((cols * W + 6, 4 + 12 * i), n, fill=col)
        sc = min((W - 8) / (h1 - h0), (T - 8) / (v1 - v0))
        h1, v1 = h0 + (W - 8) / sc, v0 + (T - 8) / sc  # the cell may show more than the window asked for: grid all of it
        im = Image.new("RGB", (W, T), (18, 18, 20))
        dr = ImageDraw.Draw(im)
        X, Y = lambda q: 4 + (q - h0) * sc, lambda q: T - 4 - (q - v0) * sc
        st = 1 if sc > 14 else 2 if sc > 7 else 5
        lab = 5 if st < 5 else 10
        for g in np.arange(np.ceil(h0 / st) * st, h1, st):
            dr.line([(X(g), Y(v0)), (X(g), Y(v1))], fill=(70, 70, 80) if g % 5 == 0 else (36, 36, 42))
            if g % lab == 0:
                dr.text((X(g) + 2, T - 14), f"{g:g}", fill=(150, 150, 150))
        for g in np.arange(np.ceil(v0 / st) * st, v1, st):
            dr.line([(X(h0), Y(g)), (X(h1), Y(g))], fill=(70, 70, 80) if g % 5 == 0 else (36, 36, 42))
            if g % lab == 0:
                dr.text((3, Y(g) - 11), f"{g:g}", fill=(150, 150, 150))
        for a, b, c, d, col in segs:
            dr.line([(X(a), Y(b)), (X(c), Y(d))], fill=col, width=2)
        dr.text((W // 2 - 20, 3), f"{ax} = {z:g}" + ("" if segs else "  nothing here"), fill=(255, 220, 90))
        sheet.paste(im, ((k % cols) * W, (k // cols) * T))
    sheet.save(out)
    print(out, sheet.size)


if __name__ == "__main__":
    main()
