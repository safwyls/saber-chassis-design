"""A headless SolidCraft session, separate from the one the user has open. Used by the sc_*.py scripts.
It can read and write only inside the folder it is given. Set SOLIDCRAFT_CLI if the program lives somewhere else."""
import json
import os
import subprocess
from pathlib import Path

CLI = os.environ.get("SOLIDCRAFT_CLI", r"C:\Program Files\SolidCraft\solidcraft-cli.exe")


class Session:
    def __init__(self, folder):
        if not Path(CLI).exists():
            raise SystemExit(f"SolidCraft command line not found at {CLI}; set SOLIDCRAFT_CLI")
        self.p = subprocess.Popen([CLI, "mcp", "--headless", "--allow-path", str(Path(folder).resolve())], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.DEVNULL, text=True, encoding="utf-8")
        self.n = 0
        self.rpc("initialize", {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "chassis", "version": "1"}})
        self.send({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.p.stdin.close()
        try:
            self.p.wait(10)
        except subprocess.TimeoutExpired:
            self.p.kill()

    def send(self, m):
        self.p.stdin.write(json.dumps(m) + "\n")
        self.p.stdin.flush()

    def rpc(self, method, params):
        self.n += 1
        self.send({"jsonrpc": "2.0", "id": self.n, "method": method, "params": params})
        while True:
            line = self.p.stdout.readline()
            if not line:
                raise RuntimeError("the SolidCraft session ended")
            m = json.loads(line)
            if m.get("id") == self.n:
                if "error" in m:
                    raise RuntimeError(json.dumps(m["error"])[:1500])
                return m["result"]

    def tool(self, name, args):
        r = self.rpc("tools/call", {"name": name, "arguments": args})
        return "\n".join(c.get("text", "") for c in r["content"] if c["type"] == "text")

    def command(self, cmd, params):
        return self.tool("call_command", {"id": cmd, "params": params})

    def script(self, src):
        """Run TypeScript; returns {"ok": ..., "value": last expression}"""
        t = self.tool("run_script", {"source": src, "deltas": False})
        try:
            r = json.loads(t)
        except ValueError:
            return {"ok": False, "error": t[:1500]}
        r.pop("steps", None)
        return r

    def value(self, src):
        r = self.script(src)
        if not r.get("ok"):
            raise RuntimeError(json.dumps(r)[:1500])
        return r.get("value")

    def bodies(self):
        return self.value("(inspect.measure({}) as any).bodies.map((b: any) => ({ name: b.name, closed: b.closed, vol: b.volume_mm3, lo: b.bbox.min, hi: b.bbox.max }))")

    def load(self, path):
        """Add a .sc or .step to this session and return its new bodies' names"""
        had = {b["name"] for b in self.bodies()}
        p = Path(path).resolve().as_posix()
        if p.lower().endswith(".sc"):
            self.value(f'cmd("component.insert_design", {{ path: "{p}" }}); 1')
        else:
            self.value(f'cmd("file.insert_step", {{ path: "{p}", flatten: true, link: false }}); 1')
        return [b["name"] for b in self.bodies() if b["name"] not in had]
