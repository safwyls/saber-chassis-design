"""Where does a long part hang on thin links? Finds the slender bits between heavy areas, which are what bend or snap in casting and cleaning.
links.py <chassis.json> part [part ...] [--min 1.4] [--step 0.5]
links.py --files a.stl [b.stl ...] [--min 1.4]

Slices the part along Z and measures every separate region of each slice: its area, and its thickness as the largest circle that fits inside.
THIN LINK means that a slice holds nothing but rods (each under --area mm2) and not one of them reaches --min: everything beyond that height
hangs on thin rods. A thin but wide plate isn't a link; walls.py judges those. Printers' own analysis may report the same places as "bridges" or "connected models".
Readings come about 0.05 mm under the drawn size. Rods that run sideways aren't measured; look at those with sections.py.
Exit code 1 if a thin link is found."""
import argparse
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import trimesh
from scipy import ndimage

sys.dont_write_bytecode = True  # keep the skill folder clean
from meshkit import Config, H, grid, occupied, workers  # noqa: E402


def slices(job):
    path, zs = job
    t = np.asarray(trimesh.load(path, process=False).triangles)
    xs = grid(float(np.abs(t[:, :, :2]).max()) + .5)
    out = []
    for z in zs:
        o = np.pad(occupied([t], z, xs), 1)
        lab, n = ndimage.label(o)
        d = ndimage.distance_transform_edt(o) * H
        size = np.bincount(lab.ravel(), minlength=n + 1) * H * H
        out.append((z, sorted((round(2 * float(v), 2), round(float(a), 1)) for v, a in zip(ndimage.maximum(d, lab, range(1, n + 1)) if n else [], size[1:]) if a > .1)))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", nargs="+")
    ap.add_argument("--files", action="store_true")
    ap.add_argument("--min", type=float, default=1.4)
    ap.add_argument("--area", type=float, default=4)
    ap.add_argument("--step", type=float, default=.5)
    a = ap.parse_args()
    if a.files:
        files = {f: f for f in a.what}
    else:
        cfg = Config(a.what[0])
        files = {n: str(cfg.files[n]) for n in cfg.names(a.what[1:])}
    bad = False
    with ProcessPoolExecutor(workers(8)) as ex:
        for name, path in files.items():
            lo, hi = trimesh.load(path, process=False).bounds[:, 2]
            zs = np.arange(lo + .4, hi - .3, a.step)
            res = sorted(r for c in ex.map(slices, [(path, zs[i::8].tolist()) for i in range(8)]) for r in c)
            runs = []
            for z, v in res:
                thin = not v or (max(q[1] for q in v) < a.area and max(q[0] for q in v) < a.min)
                if runs and runs[-1][2] == thin:
                    runs[-1][1] = z
                    runs[-1][3].append(v)
                else:
                    runs.append([z, z, thin, [v]])
            print(f"## {name}: {len(res)} slices")
            for z0, z1, thin, v in runs:
                if thin:
                    w = min(v, key=lambda q: sum(x[1] for x in q))
                    print(f"  THIN LINK z {z0:.1f} to {z1:.1f}, weakest slice: " + ", ".join(f"{x[0]:.2f} thick {x[1]} mm2" for x in w))
            weak = min(res, key=lambda q: sum(x[1] for x in q[1]))
            print(f"  least metal at z {weak[0]:.1f}: {sum(x[1] for x in weak[1]):.1f} mm2 in {len(weak[1])} region(s)")
            bad |= any(r[2] for r in runs)
    print("RESULT:", f"thin links under {a.min}" if bad else "no stretch hangs on thin rods alone")
    sys.exit(bad)


if __name__ == "__main__":
    main()
