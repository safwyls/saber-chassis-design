"""Models of bought parts (boards, cells, speakers, connectors, switches, LEDs), from the public component library named in assets/components.json.
components.py list [word ...]                    parts whose name or note has every word: size in mm, download size, what to watch for
components.py get <part> [<part> ...] --to <folder>   copy those STEP files into a folder
components.py refresh <clone of the library>     measure a newer version of the library again and rewrite the index (needs SolidCraft)

get downloads the exact version that was measured. To use a copy on this computer instead, pass --local <clone> or set CHASSIS_COMPONENTS to it.
Import the STEP files, not the library's STL files: some of those are saved in inches or metres, and an STL doesn't say which.
Exit code 1 if a part isn't found, matches several, or a file isn't the version that was measured."""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True  # keep the skill folder clean
INDEX = Path(__file__).resolve().parent.parent / "assets" / "components.json"


def blob(data):
    """git's own checksum of a file"""
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def words(s):
    return re.findall(r"[a-z0-9.]+", re.sub(r"(?<=[a-z])(?=[A-Z])", " ", s).lower())


def stem(p):
    return Path(p["file"]).stem


def flat(s):
    return re.sub(r"[^a-z0-9.]", "", s.lower())


def find(parts, q, notes=False):
    """The part of that name, else parts whose name holds the words together, else in any order (and in the notes, for list)"""
    for test in (lambda p: q.lower() in (stem(p).lower(), p["file"].lower()),
                 lambda p: not notes and flat(q) in flat(stem(p)),
                 lambda p: all(w in flat(p["file"] + (p.get("note", "") if notes else "")) for w in words(q))):
        hit = [p for p in parts if test(p)]
        if hit:
            return hit
    return []


def show(p):
    x, y, z = p["size"]
    line = f"{p['file'].split('/')[1]:13} {stem(p):58} {x:6.2f} x {y:6.2f} x {z:6.2f}  {p['kb']:5} KB"
    return line + (f"\n{'':14}^ {p['note']}" if p.get("note") else "")


def fetch(ix, p, to, local):
    if local:
        f = Path(local) / p["file"]
        if not f.is_file():
            return False, f"NOT FOUND in the local copy: {f}"
        data, src = f.read_bytes(), "local copy"
        if blob(data) != p["sha"]:  # a Windows clone may have changed the line endings of these text files
            data = data.replace(b"\r\n", b"\n")
        same = blob(data) == p["sha"]
    else:
        url = f"https://raw.githubusercontent.com/{ix['repo']}/{ix['commit']}/{urllib.parse.quote(p['file'])}"
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                data = r.read()
        except OSError as e:
            return False, f"FAILED {stem(p)}: {e}"
        src, same = "downloaded", blob(data) == p["sha"]
    if not same:
        return False, f"NOT COPIED {stem(p)}: the {src} isn't the version that was measured; run refresh on the newer library"
    out = Path(to) / Path(p["file"]).name
    if out.exists() and out.read_bytes() != data:
        return False, f"NOT COPIED {stem(p)}: a different file is already at {out}"
    out.write_bytes(data)
    return True, f"{src}: {out}  ({' x '.join(f'{v:g}' for v in p['size'])} mm)" + (f"\n    {p['note']}" if p.get("note") else "")


def measure(job):
    from sc_session import Session
    root, files = job
    out = {}
    with Session(root) as s:
        for f in files:
            try:
                new = set(s.load(root / f))
                b = [v for v in s.bodies() if v["name"] in new]
                lo, hi = [min(v["lo"][i] for v in b) for i in range(3)], [max(v["hi"][i] for v in b) for i in range(3)]
                out[f] = [round(h - l, 2) for l, h in zip(lo, hi)]
            except (RuntimeError, ValueError) as e:
                out[f] = str(e)[:200]
    return out


def refresh(ix, clone):
    root = Path(clone).resolve()
    git = lambda *a: subprocess.run(["git", "-C", str(root), "-c", "core.quotepath=off", *a], capture_output=True, text=True, encoding="utf-8", check=True).stdout
    if git("status", "--porcelain").strip():
        raise SystemExit("the clone has changes that aren't committed; commit or discard them first")
    tree = {}
    for line in git("ls-tree", "-r", "-l", "HEAD").splitlines():
        meta, f = line.split("\t", 1)
        if f.lower().endswith((".step", ".stp")):
            tree[f] = (meta.split()[2], int(meta.split()[3]))
    old = {p["file"]: p for p in ix.get("parts", [])}
    todo = sorted((f for f in tree if old.get(f, {}).get("sha") != tree[f][0]), key=lambda f: -tree[f][1])
    n = min(4, len(todo)) or 1
    size = {f: p["size"] for f, p in old.items()}
    with ThreadPoolExecutor(n) as ex:
        for r in ex.map(measure, [(root, todo[i::n]) for i in range(n) if todo[i::n]]):
            size.update(r)
    bad = [f"{f}: {size[f]}" for f in tree if isinstance(size[f], str)]
    if bad:
        raise SystemExit("index left as it was; couldn't measure:\n" + "\n".join(bad))
    ix["commit"] = git("rev-parse", "HEAD").strip()
    ix["parts"] = [{"file": f, "size": size[f], "kb": round(tree[f][1] / 1024), "sha": tree[f][0], **({"note": old[f]["note"]} if old.get(f, {}).get("note") else {})} for f in sorted(tree)]
    gone = sorted(set(old) - set(tree))
    text = ",\n".join("    " + json.dumps(p, ensure_ascii=False) for p in ix["parts"])
    head = json.dumps({k: v for k, v in ix.items() if k != "parts"}, indent=2, ensure_ascii=False)[:-2]
    INDEX.write_text(head + ',\n  "parts": [\n' + text + "\n  ]\n}\n", encoding="utf-8", newline="\n")
    print(f"{len(tree)} parts, {len(todo)} measured, {len(gone)} no longer there" + "".join(f"\n  gone: {f}" for f in gone))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("do", choices=["list", "get", "refresh"])
    ap.add_argument("what", nargs="*")
    ap.add_argument("--to")
    ap.add_argument("--local", default=os.environ.get("CHASSIS_COMPONENTS"))
    a = ap.parse_args()
    ix = json.loads(INDEX.read_text(encoding="utf-8"))
    if a.do == "refresh":
        if len(a.what) != 1:
            ap.error("refresh needs the folder of a clone")
        return refresh(ix, a.what[0])
    if a.do == "list":
        hit = find(ix["parts"], " ".join(a.what), notes=True) if a.what else ix["parts"]
        print("\n".join(map(show, hit)) or "nothing matches")
        print(f"{len(hit)} of {len(ix['parts'])} parts, https://github.com/{ix['repo']}")
        return sys.exit(0 if hit else 1)
    if not a.what or not a.to:
        ap.error("get needs part names and --to <folder>")
    ok, todo = True, []
    for q in a.what:
        hit = find(ix["parts"], q)
        if len(hit) == 1:
            todo.append(hit[0])
        else:
            ok = False
            print(f"'{q}' " + ("isn't in the library" if not hit else "matches several, name one:\n" + "\n".join("   " + stem(p) for p in hit)))
    Path(a.to).mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(6) as ex:
        for good, msg in ex.map(lambda p: fetch(ix, p, a.to, a.local), todo):
            ok &= good
            print(msg)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
