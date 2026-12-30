#!/usr/bin/env python3
"""Throwaway prototype for issue #28: daemon and Caddy on the Pi 4, runners on this PC.

usage: pi_remote.py USER@HOST IP REMOTE_DIR. REMOTE_DIR already holds `daemon` and `caddy`.
State lives in the spike's memory, so a restart forgets the runners: this measures the connection, not recovery.
"""
import json, os, socket, statistics as st, subprocess, sys, tempfile, threading, time
from pathlib import Path
from test_runner_conn import ADMIN_TOKEN, check_cmdline_hides_token, curl_req, read_sse_events, start_sse_curl, wait_for

SSH, IP, DIR = sys.argv[1:4]
N, TLS, PLAIN = 7, 18443, 18990
ADMIN = {"X-Admin-Token": ADMIN_TOKEN}
tmp = Path(tempfile.mkdtemp(prefix="bluds-28-")); CERT = tmp / "cert.pem"

def ssh(cmd, timeout=20):
    return subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=8", SSH, cmd], capture_output=True, text=True, timeout=timeout).stdout.strip()

class Runner:
    def __init__(s, base): s.base, s.evs, s.proc, s.stop = base, [], None, threading.Event(); s.pair()
    def pair(s):
        code = json.loads(post(s.base, "/admin/pair-code", {}, ADMIN)[1])["code"]
        r = json.loads(post(s.base, "/v1/runner/pair", {"code": code})[1]); s.id, s.tok = r["runner_id"], r["token"]
    def open(s, last=None, flag="--http2", base=None):
        s.evs, s.hdr, s.stop = [], [], threading.Event()
        s.proc = start_sse_curl(f"{base or s.base}/v1/runner/events", CERT, s.tok, last_event_id=last, http_flag=flag)
        threading.Thread(target=read_sse_events, args=(s.proc, s.stop, s.evs, s.hdr), daemon=True).start()
        assert wait_for(lambda: s.hdr, 6) and "text/event-stream" in s.hdr[0], s.hdr
    def push(s, op, payload="x"):
        t = time.monotonic(); code, body = post(s.base, "/admin/enqueue", {"runner_id": s.id, "op_id": op, "payload": payload}, ADMIN); assert code == 200, body
        return t
    def got(s, op): return next((e[0] for e in s.evs if e[1]["data"]["op_id"] == op), None)
    def close(s):
        s.stop.set()
        if s.proc and s.proc.poll() is None: s.proc.kill(); s.proc.wait(3)

def post(base, path, body, headers=None, bearer=""):
    code, _, text = curl_req(base + path, CERT, method="POST", headers=headers, bearer=bearer, body=json.dumps(body)); return code, text
def pct(v): v = sorted(v); return {"median_ms": round(st.median(v), 1), "p95_ms": round(v[int(len(v) * .95) - 1], 1), "max_ms": round(v[-1], 1)}
def usage():
    out = ssh("for n in daemon caddy; do p=$(cat " + DIR + "/$n.pid); awk '{print $14+$15}' /proc/$p/stat; awk '/VmRSS/{print $2}' /proc/$p/status; done").split()
    v = [int(x) for x in out]; return {"daemon": (v[0] * 10, round(v[1] / 1024, 1)), "caddy": (v[2] * 10, round(v[3] / 1024, 1))}
def start_daemon(): return ssh(f"cd {DIR}; setsid ./daemon {PLAIN} {ADMIN_TOKEN} >daemon.log 2>&1 </dev/null & echo $! >{DIR}/daemon.pid; for i in $(seq 50); do grep -q READY {DIR}/daemon.log && break; sleep .02; done; cat {DIR}/daemon.log")
def report(name, value): print(f"{name}: {json.dumps(value)}", flush=True)

class Cable:
    """A TCP forwarder that can go silent without closing, like a cable pulled out."""
    def __init__(s):
        s.l = socket.create_server(("127.0.0.1", 0)); s.port = s.l.getsockname()[1]; s.cut = False; threading.Thread(target=s.run, daemon=True).start()
    def run(s):
        while True:
            a = s.l.accept()[0]; b = socket.create_connection((IP, TLS), 5); b.settimeout(None)
            for x, y in ((a, b), (b, a)): threading.Thread(target=s.pump, args=(x, y), daemon=True).start()
    def pump(s, x, y):
        try:
            while d := x.recv(65536):
                while s.cut: time.sleep(.05)
                y.sendall(d)
        except OSError: pass

def silent_cut(base, b):
    """Nobody closes anything. A plain runner, and one whose curl gives up after 12 s without a byte. Heartbeats come every 5 s."""
    cable = Cable(); b.close(); c = Runner(base); url = f"https://127.0.0.1:{cable.port}"
    seq = str(b.evs[-1][1]["data"]["seq"]) if b.evs else "0"; b.open(last=seq, base=url)
    cfg = f'url = "{url}/v1/runner/events"\nheader = "Authorization: Bearer {c.tok}"\n'
    c.proc = subprocess.Popen(["curl", "-q", "--config", "-", "-sS", "-N", "--http2", "--cacert", str(CERT), "--speed-limit", "1", "--speed-time", "12"], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    c.stop = threading.Event(); c.proc.stdin.write(cfg.encode()); c.proc.stdin.close(); time.sleep(16)
    report("quiet_16s_before_cut", {"plain_alive": b.proc.poll() is None, "with_limit_alive": c.proc.poll() is None})
    cable.cut = True; t = time.monotonic(); [b.push(f"cut-{i}") for i in range(3)]
    wait_for(lambda: c.proc.poll() is not None, 25, .1); gave_up = round(time.monotonic() - t, 1); time.sleep(max(0, 30 - gave_up))
    alive = {r["runner_id"]: r["stream_alive"] for r in json.loads(curl_req(base + "/admin/state", CERT, headers=ADMIN)[2])["runners"]}
    report("silent_cut_30s", {"limit_noticed_s": gave_up, "limit_exit": c.proc.poll(), "plain_curl_still_waiting": b.proc.poll() is None, "server_thinks_plain_alive": alive[b.id], "server_thinks_limited_alive": alive[c.id]})
    b.close(); b.open(last=seq); wait_for(lambda: len(b.evs) >= 3, 4)
    report("after_cut_replay", [e[1]["data"]["op_id"] for e in b.evs]); c.close()

def idle(base):
    """Four quiet runners for 40 s: with and without the test cable, HTTP/2 and HTTP/1.1."""
    cable = Cable(); via = f"https://127.0.0.1:{cable.port}"; rs = {}
    for name, url, flag in (("direct_h2", base, "--http2"), ("direct_h1", base, "--http1.1"), ("cable_h2", via, "--http2"), ("cable_h1", via, "--http1.1")):
        rs[name] = r = Runner(base); r.t = time.monotonic(); r.open(flag=flag, base=url); r.end = None
    while time.monotonic() - r.t < 40 and any(x.end is None for x in rs.values()):
        for x in rs.values():
            if x.end is None and x.proc.poll() is not None: x.end = (round(time.monotonic() - x.t, 1), x.proc.returncode, x.proc.stderr.read().decode()[-120:])
        time.sleep(.05)
    why = {r["runner_id"]: r["last_close_reason"] for r in json.loads(curl_req(base + "/admin/state", CERT, headers=ADMIN)[2])["runners"]}
    for n, x in rs.items(): report(n, {"closed": x.end, "daemon_reason": why[x.id]}); x.close()
    print(ssh(f"grep -v '\"level\":\"info\"' {DIR}/caddy.log | tail -4"))

def main():
    subprocess.run(["openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1", "-keyout", tmp / "key.pem", "-out", CERT, "-days", "1", "-nodes", "-subj", "/CN=bluds-test", "-addext", f"subjectAltName=IP:{IP},IP:127.0.0.1"], check=True, capture_output=True)
    (tmp / "Caddyfile").write_text("{\n admin off\n auto_https off\n}\nhttps://:%d {\n tls %s/cert.pem %s/key.pem\n reverse_proxy 127.0.0.1:%d {\n  flush_interval -1\n }\n}\n" % (TLS, DIR, DIR, PLAIN))
    subprocess.run(["scp", "-q", "-o", "BatchMode=yes", CERT, tmp / "key.pem", tmp / "Caddyfile", f"{SSH}:{DIR}/"], check=True, timeout=20)
    base = f"https://{IP}:{TLS}"; runners = []
    try:
        report("daemon", start_daemon())
        ssh(f"cd {DIR}; HOME={DIR} setsid ./caddy run --config Caddyfile --adapter caddyfile >caddy.log 2>&1 </dev/null & echo $! >{DIR}/caddy.pid")
        def up():
            try: return curl_req(base + "/healthz", CERT, timeout=2)[0] == 200
            except Exception: return False
        assert wait_for(up, 10, .2), ssh(f"tail -5 {DIR}/caddy.log")
        runners = [Runner(base) for _ in range(N)]
        report("pairing_reuse_or_wrong", post(base, "/v1/runner/pair", {"code": "wrong"})[0])
        if "idle" in sys.argv: return idle(base)
        if "cut" in sys.argv: return silent_cut(base, runners[1])
        for r in runners: r.open()
        report("token_hidden", all(check_cmdline_hides_token(r.proc.pid, r.tok) for r in runners))
        idle0 = usage(); time.sleep(5); idle1 = usage()
        report("idle_7_connections", {k: {"cpu_pct": round((idle1[k][0] - idle0[k][0]) / 50, 2), "rss_mb": idle1[k][1]} for k in idle1})
        lat = []
        for i in range(30):
            r = runners[i % N]; t = r.push(f"lat-{i}"); assert wait_for(lambda: r.got(f"lat-{i}"), 4, .001); lat.append((r.got(f"lat-{i}") - t) * 1000)
        report("latency_enqueue_to_runner", pct(lat))
        u0, t0, sent = usage(), time.monotonic(), [0] * N
        def load(k):
            while time.monotonic() - t0 < 8: runners[k].push(f"load-{sent[k]}", "y" * 1000); sent[k] += 1
        ts = [threading.Thread(target=load, args=(k,)) for k in range(N)]; [t.start() for t in ts]; [t.join() for t in ts]
        dt = time.monotonic() - t0; u1 = usage(); time.sleep(.5)
        report("load_7_runners", {"events_per_s": round(sum(sent) / dt), "delivered": sum(sum(e[1]["data"]["op_id"].startswith("load-") for e in r.evs) for r in runners), "sent": sum(sent), **{k: {"cpu_pct": round((u1[k][0] - u0[k][0]) / dt / 10, 1), "rss_mb": u1[k][1]} for k in u1}})
        a, b = runners[0], runners[1]
        seq = str(a.evs[-1][1]["data"]["seq"]); t = time.monotonic(); post(base, "/admin/close-stream", {"runner_id": a.id}, ADMIN); rc = a.proc.wait(5); ms = round((time.monotonic() - t) * 1000, 1)
        ops = [f"off-{i}" for i in range(5)]; [a.push(o) for o in ops]; a.open(last=seq); wait_for(lambda: len(a.evs) >= 5, 4)
        report("server_drop_and_replay", {"curl_exit": rc, "noticed_ms": ms, "in_order_once": [e[1]["data"]["op_id"] for e in a.evs] == ops})
        silent_cut(base, b)
        t = time.monotonic(); post(base, "/admin/revoke", {"runner_id": a.id}, ADMIN); a.proc.wait(5)
        report("revocation", {"closed_ms": round((time.monotonic() - t) * 1000, 1), "after": post(base, "/v1/runner/heartbeat", {}, bearer=a.tok)[0]})
        t = time.monotonic(); ssh(f"kill -9 $(cat {DIR}/daemon.pid)"); gone = all(wait_for(lambda: r.proc.poll() is not None, 6) for r in runners[1:])
        down = curl_req(base + "/healthz", CERT, timeout=3)[0]; time.sleep(.1); start_daemon(); assert wait_for(up, 8, .05)
        old = post(base, "/v1/runner/heartbeat", {}, bearer=runners[2].tok)[0]; t = time.monotonic(); [(r.close(), r.pair(), r.open()) for r in runners]
        report("daemon_killed", {"all_runners_noticed": gone, "caddy_status_while_down": down, "old_key_after_restart(memory only)": old, "7_paired_and_connected_s": round(time.monotonic() - t, 2)})
    finally:
        for r in runners: r.close()
        ssh(f"for n in caddy daemon; do kill $(cat {DIR}/$n.pid); done; rm -f {DIR}/key.pem")
main()
