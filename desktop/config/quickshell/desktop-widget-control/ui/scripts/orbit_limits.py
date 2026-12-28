"""One short-lived read from the user's signed-in Codex CLI. No conversation or turn."""
import json, os, shutil, signal, subprocess, time
from pathlib import Path


def snapshot(result):
    limits=(result.get("rateLimitsByLimitId") or {}).get("codex") or result.get("rateLimits") or {}
    if limits.get("limitId") not in (None, "codex"): return {}
    pairs={}
    for k in ("primary","secondary"):
        w=limits.get(k) or {}
        if isinstance(w.get("usedPercent"),(int,float)) and w.get("windowDurationMins"):
            pairs[k]={"used_percent":w["usedPercent"],"window_minutes":w["windowDurationMins"],
                      "resets_at":w.get("resetsAt") or 0}
    return {"timestamp":int(time.time()),"payload":{"rate_limits":pairs}}


def query():
    binary=shutil.which("codex") or str(Path.home()/".local/bin/codex")
    if not os.access(binary,os.X_OK): return {}
    p=subprocess.Popen([binary,"app-server","--listen","stdio://"],stdin=subprocess.PIPE,
                       stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,start_new_session=True,
                       cwd=Path.home())
    def send(msg):
        p.stdin.write(json.dumps(msg).encode()+b"\n")
        p.stdin.flush()
    def response(i):
        for _ in range(100):
            line=p.stdout.readline(1048576)
            if not line or not line.endswith(b"\n"): raise ValueError()
            reply=json.loads(line)
            if reply.get("id")==i:
                if "error" in reply: raise ValueError()
                return reply["result"]
        raise ValueError()
    def elapsed(*args): raise TimeoutError()
    signal.signal(signal.SIGALRM,elapsed)
    signal.alarm(10)
    try:
        send({"id":1,"method":"initialize","params":{"clientInfo":{"name":"orbit_limits","title":"Orbit Limits","version":"1.0"}}})
        response(1)
        send({"method":"initialized","params":{}})
        send({"id":2,"method":"account/rateLimits/read"})
        return snapshot(response(2))
    finally:
        signal.alarm(0)
        p.stdin.close()
        try: p.wait(timeout=.6)
        except subprocess.TimeoutExpired:
            try: os.killpg(p.pid,signal.SIGTERM)
            except ProcessLookupError: pass
            try: p.wait(timeout=.5)
            except subprocess.TimeoutExpired:
                try: os.killpg(p.pid,signal.SIGKILL)
                except ProcessLookupError: pass
                p.wait()


if __name__=="__main__":
    try: print(json.dumps(query(),allow_nan=False))
    except Exception: print("{}")
