"""List every mesh: size, position, largest radius, closed or not.   parts.py <folder of STLs> [folder ...]
Run this first. It shows wrong units, a part on another origin, a part that sticks out past its neighbours, or one that breaks a pattern."""
import sys
from pathlib import Path

import numpy as np
import trimesh

if len(sys.argv) < 2:
    raise SystemExit(__doc__)
print(f"{'part':26s}{'z from':>9s}{'z to':>9s}{'max r':>8s}{'centre x':>10s}{'y':>7s}{'mm3':>9s}")
for d in sys.argv[1:]:
    if not Path(d).is_dir():
        raise SystemExit(f"not a folder: {d}")
    for p in sorted(Path(d).glob("*.stl")):
        m = trimesh.load(p)
        lo, hi = m.bounds
        n = m.body_count
        note = [] if m.is_watertight else ["not closed"]
        if n > 1:
            note.append(f"{n} pieces")
        x, y = (lo + hi)[:2] / 2
        print(f"{p.stem:26s}{lo[2]:9.2f}{hi[2]:9.2f}{np.hypot(*m.vertices[:, :2].T).max():8.2f}{x:10.2f}{y:7.2f}{m.volume:9.0f}  {', '.join(note)}")
