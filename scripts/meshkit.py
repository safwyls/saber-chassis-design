"""Shared by the mesh checks: reads the project's chassis.json, finds meshes, and turns them into filled cross-sections.

chassis.json (paths are relative to the file; every length in mm, chassis axis along Z):
  "meshes":  folders searched in order for <name>.stl
  "groups":  {"name": ["part", "prefix*", "@other_group"]}
Names in every other setting may be a part, a prefix ending in *, or @group.
"""
import json
from fnmatch import fnmatchcase
from pathlib import Path

import numpy as np
import trimesh

H = 0.05  # raster pixel


class Config:
    def __init__(self, path):
        self.path = Path(path).resolve()
        self.d = json.loads(self.path.read_text(encoding="utf-8"))
        self.folders = [(self.path.parent / f).resolve() for f in self.d["meshes"]]
        self.files = {}
        for f in self.folders:
            if not f.is_dir():
                raise SystemExit(f"mesh folder not found: {f}")
            for p in sorted(f.glob("*.stl")):
                self.files.setdefault(p.stem, p)

    def __getitem__(self, k):
        if k not in self.d:
            raise SystemExit(f"{self.path.name} has no \"{k}\" section (see references/checks.md)")
        return self.d[k]

    def get(self, k, default=None):
        return self.d.get(k, default)

    def names(self, spec):
        """Expand parts, prefixes and groups. A name that matches nothing stops the run: a check that quietly skips a part is worse than none."""
        out = []
        for s in [spec] if isinstance(spec, str) else spec:
            if s.startswith("@"):
                if s[1:] not in self.d.get("groups", {}):
                    raise SystemExit(f"no group {s}")
                got = self.names(self.d["groups"][s[1:]])
            else:
                got = [n for n in self.files if fnmatchcase(n, s)] if "*" in s else [s] if s in self.files else []
                if not got:
                    raise SystemExit(f"no mesh matches \"{s}\" in {', '.join(map(str, self.folders))}")
            out += [n for n in got if n not in out]
        return out

    def mesh(self, name):
        m = trimesh.load(self.files[name], process=False)
        return m.to_geometry() if isinstance(m, trimesh.Scene) else m

    def tris(self, name):
        return np.asarray(self.mesh(name).triangles)


def grid(half):
    return np.arange(-half, half, H) + H / 2


def occupied(tris, z, xs):
    """Filled section at height z as a boolean [x, y] image. Nonzero winding, so overlapping shells in one file are fine."""
    n = len(xs)
    occ = np.zeros((n, n), bool)
    z = z + 1.3e-4
    for t in tris:
        d = t[:, :, 2] - z
        hit = (d.min(1) < 0) & (d.max(1) > 0)
        if not hit.any():
            continue
        t, d = t[hit], d[hit]
        nrm = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        w = np.zeros((n, n + 1), np.int32)
        for tr, dd, nn in zip(t, d, nrm):
            p = [tr[i, :2] + dd[i] / (dd[i] - dd[j]) * (tr[j, :2] - tr[i, :2]) for i, j in ((0, 1), (1, 2), (2, 0)) if dd[i] * dd[j] < 0]
            if len(p) != 2:
                continue
            a, b = p
            if (b[0] - a[0]) * nn[1] - (b[1] - a[1]) * nn[0] > 0:
                a, b = b, a
            if a[0] == b[0]:
                continue
            lo, hi = min(a[0], b[0]), max(a[0], b[0])
            i = np.arange(np.searchsorted(xs, lo, "right"), np.searchsorted(xs, hi, "right"))
            if len(i):
                y = a[1] + (xs[i] - a[0]) / (b[0] - a[0]) * (b[1] - a[1])
                np.add.at(w, (i, np.searchsorted(xs, y)), 1 if a[0] < b[0] else -1)
        occ |= np.cumsum(w, 1)[:, :-1] != 0
    return occ


def workers(want=10):
    import os
    return max(1, min(want, (os.cpu_count() or 4) // 2))
