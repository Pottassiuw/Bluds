#!/usr/bin/env python3
"""Throwaway prototype harness for issue #8.

Starts the Blood runner_conn_spike daemon on loopback plaintext and Caddy in Docker
(TLS termination, HTTP/1.1 + HTTP/2), then exercises pairing, argv secrecy,
SSE+POST (HTTP/1.1 and HTTP/2), gzip buffering trap, revocation, reconnect+replay,
backpressure, lost acknowledgements, and curl 8.24 WebSocket (wss://) side-by-side.
"""

from __future__ import annotations

import json
import os
import select
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BIN = ROOT.parent.parent / "build" / "runner_conn_spike"
CADDYFILE = ROOT / "Caddyfile"
ADMIN_TOKEN = "admin-test-secret-0123456789"


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def make_cert(cert_dir: Path) -> tuple[Path, Path]:
    cert = cert_dir / "cert.pem"
    key = cert_dir / "key.pem"
    subprocess.run(
        [
            "openssl", "req", "-x509", "-newkey", "ec",
            "-pkeyopt", "ec_paramgen_curve:prime256v1",
            "-keyout", str(key), "-out", str(cert),
            "-days", "1", "-nodes",
            "-subj", "/CN=127.0.0.1",
            "-addext", "subjectAltName=IP:127.0.0.1,DNS:localhost",
        ],
        check=True,
        capture_output=True,
    )
    os.chmod(key, 0o644)  # readable by container user
    return cert, key


def curl_config(url: str, *, method: str = "GET", bearer: str = "", headers: dict[str, str] | None = None, body: str = "") -> str:
    def esc(v: str) -> str:
        return v.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\r", "\\r")

    lines = [f'url = "{esc(url)}"']
    if method != "GET":
        lines.append(f'request = "{esc(method)}"')
    if bearer:
        lines.append(f'header = "Authorization: Bearer {esc(bearer)}"')
    for k, v in (headers or {}).items():
        lines.append(f'header = "{esc(k)}: {esc(v)}"')
    if body:
        lines.append('header = "Content-Type: application/json"')
        lines.append(f'data-raw = "{esc(body)}"')
    return "\n".join(lines) + "\n"


def curl_req(
    url: str,
    cacert: Path,
    *,
    method: str = "GET",
    bearer: str = "",
    headers: dict[str, str] | None = None,
    body: str | dict | None = None,
    extra_args: list[str] | None = None,
    timeout: float = 10.0,
) -> tuple[int, dict[str, str], str]:
    payload = json.dumps(body) if isinstance(body, dict) else (body or "")
    cfg = curl_config(url, method=method, bearer=bearer, headers=headers, body=payload)
    cmd = [
        "curl", "-q", "--config", "-", "--silent", "--show-error",
        "--include", "--no-buffer", "--proto", "=https",
        "--cacert", str(cacert),
        "--max-time", str(max(1, int(timeout))),
        *(extra_args or []),
    ]
    res = subprocess.run(cmd, input=cfg.encode(), capture_output=True, timeout=timeout + 2)
    if res.returncode != 0:
        raise RuntimeError(f"curl failed ({res.returncode}): {res.stderr.decode(errors='replace')}")
    raw = res.stdout.decode(errors="replace")
    # Strip any 1xx headers.
    while "\r\n\r\n" in raw:
        head, rest = raw.split("\r\n\r\n", 1)
        first = head.split("\r\n", 1)[0]
        parts = first.split(" ", 2)
        code = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 0
        if 100 <= code < 200:
            raw = rest
            continue
        hdrs: dict[str, str] = {}
        for line in head.split("\r\n")[1:]:
            if ":" in line:
                k, v = line.split(":", 1)
                hdrs[k.strip().lower()] = v.strip()
        return code, hdrs, rest
    raise RuntimeError(f"malformed HTTP response: {raw!r}")


def check_cmdline_hides_token(pid: int, token: str) -> bool:
    try:
        cmdline = Path(f"/proc/{pid}/cmdline").read_bytes().decode(errors="replace")
    except FileNotFoundError:
        return False
    return token not in cmdline


def start_sse_curl(url: str, cacert: Path, bearer: str, *, last_event_id: str | None = None, http_flag: str = "--http2") -> subprocess.Popen:
    headers = {"Accept": "text/event-stream"}
    if last_event_id is not None:
        headers["Last-Event-ID"] = last_event_id
    cfg = curl_config(url, bearer=bearer, headers=headers)
    cmd = [
        "curl", "-q", "--config", "-", "--silent", "--show-error",
        "--include", "--no-buffer", "--proto", "=https",
        http_flag,
        "--cacert", str(cacert),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    assert proc.stdin is not None
    proc.stdin.write(cfg.encode())
    proc.stdin.close()
    return proc


def read_sse_events(proc: subprocess.Popen, stop_event: threading.Event, out: list[tuple[float, dict]], header_box: list[str]) -> None:
    assert proc.stdout is not None
    fd = proc.stdout.fileno()
    buf = b""
    got_headers = False
    while not stop_event.is_set():
        r, _, _ = select.select([fd], [], [], 0.05)
        if not r:
            if proc.poll() is not None:
                break
            continue
        chunk = os.read(fd, 65536)
        if not chunk:
            break
        buf += chunk
        if not got_headers:
            if b"\r\n\r\n" in buf:
                head, buf = buf.split(b"\r\n\r\n", 1)
                header_box.append(head.decode(errors="replace"))
                got_headers = True
            else:
                continue
        while b"\n\n" in buf:
            block, buf = buf.split(b"\n\n", 1)
            text = block.decode(errors="replace")
            ev_id = ""
            ev_type = "message"
            data_lines: list[str] = []
            for line in text.split("\n"):
                line = line.rstrip("\r")
                if line.startswith(":"):
                    continue
                if line.startswith("id:"):
                    ev_id = line[3:].strip()
                elif line.startswith("event:"):
                    ev_type = line[6:].strip()
                elif line.startswith("data:"):
                    data_lines.append(line[5:].strip())
            if data_lines:
                payload = json.loads("\n".join(data_lines))
                out.append((time.monotonic(), {"id": ev_id, "event": ev_type, "data": payload}))


def wait_for(predicate, timeout: float = 5.0, step: float = 0.02) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(step)
    return False


def start_caddy(name: str, caddyfile: Path, cert_dir: Path, daemon_port: int, tls_port: int) -> subprocess.Popen:
    proc = subprocess.Popen(
        [
            "docker", "run", "--rm", "--name", name, "--network", "host",
            "-e", f"TLS_PORT={tls_port}",
            "-e", f"DAEMON_PORT={daemon_port}",
            "-v", f"{caddyfile}:/etc/caddy/Caddyfile:ro",
            "-v", f"{cert_dir}:/certs:ro",
            "caddy:2-alpine",
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    return proc


def stop_caddy(name: str, proc: subprocess.Popen) -> None:
    subprocess.run(["docker", "stop", "-t", "1", name], capture_output=True)
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()


def main() -> int:
    results: dict[str, dict] = {}
    daemon_port = free_port()
    tls_port = free_port()
    base = f"https://127.0.0.1:{tls_port}"
    admin_hdr = {"X-Admin-Token": ADMIN_TOKEN}
    caddy_name = f"bluds-caddy-spike-{os.getpid()}"

    tmp = Path(tempfile.mkdtemp(prefix="bluds-conn-spike-"))
    daemon: subprocess.Popen | None = None
    caddy: subprocess.Popen | None = None

    try:
        cert, _key = make_cert(tmp)
        daemon = subprocess.Popen(
            [str(BIN), str(daemon_port), ADMIN_TOKEN],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        assert daemon.stdout is not None
        ready = daemon.stdout.readline().decode().strip()
        assert ready.startswith("READY"), f"daemon failed to start: {ready} / {daemon.stderr.read().decode()}"

        caddy = start_caddy(caddy_name, CADDYFILE, tmp, daemon_port, tls_port)
        ok = wait_for(
            lambda: _health(base, cert),
            timeout=10.0,
            step=0.1,
        )
        assert ok, f"caddy/daemon health check failed: {caddy.stderr.read().decode() if caddy.poll() is not None else 'timeout'}"
        print(f"UP daemon=127.0.0.1:{daemon_port} caddy={base}")

        # 1. Pairing
        st, _, body = curl_req(f"{base}/admin/pair-code", cert, method="POST", headers=admin_hdr, body={})
        assert st == 200, (st, body)
        code = json.loads(body)["code"]

        st_bad, _, _ = curl_req(f"{base}/v1/runner/pair", cert, method="POST", body={"code": "wrong-code"})
        st_ok, _, body_ok = curl_req(f"{base}/v1/runner/pair", cert, method="POST", body={"code": code})
        st_reuse, _, _ = curl_req(f"{base}/v1/runner/pair", cert, method="POST", body={"code": code})
        pair = json.loads(body_ok)
        r1_id, r1_tok = pair["runner_id"], pair["token"]

        st_exp_c, _, body_exp_c = curl_req(f"{base}/admin/pair-code", cert, method="POST", headers=admin_hdr, body={"ttl_ms": 50})
        exp_code = json.loads(body_exp_c)["code"]
        time.sleep(0.15)
        st_exp, _, _ = curl_req(f"{base}/v1/runner/pair", cert, method="POST", body={"code": exp_code})

        results["pairing"] = {
            "wrong_code_status": st_bad,
            "valid_status": st_ok,
            "reuse_status": st_reuse,
            "expired_status": st_exp,
            "pass": (st_bad == 401 and st_ok == 200 and st_reuse == 401 and st_exp == 401),
        }
        print("1. pairing:", json.dumps(results["pairing"]))

        # 2. SSE live stream + latency + argv secrecy (HTTP/2 and HTTP/1.1)
        for proto_label, flag in [("http2", "--http2"), ("http1.1", "--http1.1")]:
            stop = threading.Event()
            evs: list[tuple[float, dict]] = []
            hdrs: list[str] = []
            proc = start_sse_curl(f"{base}/v1/runner/events", cert, r1_tok, http_flag=flag)
            t = threading.Thread(target=read_sse_events, args=(proc, stop, evs, hdrs), daemon=True)
            t.start()
            assert wait_for(lambda: len(hdrs) > 0, timeout=3.0), f"no SSE headers for {proto_label}"
            hides_token = check_cmdline_hides_token(proc.pid, r1_tok)
            if proto_label == "http2":
                last_seq = 0
                latencies_ms: list[float] = []
                for i in range(10):
                    t0 = time.monotonic()
                    op_id = f"op-lat-{i}"
                    st_e, _, be = curl_req(
                        f"{base}/admin/enqueue", cert, method="POST", headers=admin_hdr,
                        body={"runner_id": r1_id, "op_id": op_id, "payload": f"ping-{i}"},
                    )
                    assert st_e == 200, (st_e, be)
                    assert wait_for(lambda: any(e[1]["data"]["op_id"] == op_id for e in evs), timeout=3.0), f"missed {op_id}"
                    t1 = next(e[0] for e in evs if e[1]["data"]["op_id"] == op_id)
                    latencies_ms.append(round((t1 - t0) * 1000, 2))
                    last_seq = json.loads(be)["seq"]
                # Ack last_seq so later tests start clean.
                curl_req(f"{base}/v1/runner/ack", cert, method="POST", bearer=r1_tok, body={"op_id": "op-lat-9", "seq": last_seq})
                results[f"sse_{proto_label}"] = {
                    "response_line": hdrs[0].split("\r\n", 1)[0],
                    "headers": hdrs[0],
                    "argv_hides_token": hides_token,
                    "latencies_ms": latencies_ms,
                    "max_ms": max(latencies_ms),
                    "pass": hides_token and max(latencies_ms) < 200,
                }
            else:
                t0 = time.monotonic()
                op_id = "op-h1-1"
                st_e, _, be = curl_req(
                    f"{base}/admin/enqueue", cert, method="POST", headers=admin_hdr,
                    body={"runner_id": r1_id, "op_id": op_id, "payload": "h1"},
                )
                assert wait_for(lambda: any(e[1]["data"]["op_id"] == op_id for e in evs), timeout=3.0)
                t1 = next(e[0] for e in evs if e[1]["data"]["op_id"] == op_id)
                lat = round((t1 - t0) * 1000, 2)
                last_seq = json.loads(be)["seq"]
                curl_req(f"{base}/v1/runner/ack", cert, method="POST", bearer=r1_tok, body={"op_id": op_id, "seq": last_seq})
                results[f"sse_{proto_label}"] = {
                    "response_line": hdrs[0].split("\r\n", 1)[0],
                    "argv_hides_token": hides_token,
                    "latency_ms": lat,
                    "pass": hides_token and lat < 200,
                }
            stop.set()
            proc.terminate()
            proc.wait(timeout=3)
            print(f"2. sse_{proto_label}:", json.dumps(results[f"sse_{proto_label}"]))

        # 3. Reconnect & replay (server-side drop + offline enqueue)
        st_s, _, bs = curl_req(f"{base}/admin/state", cert, headers=admin_hdr)
        cur_seq = next(r["last_acked_seq"] for r in json.loads(bs)["runners"] if r["runner_id"] == r1_id)
        stop = threading.Event()
        evs = []
        hdrs = []
        proc = start_sse_curl(f"{base}/v1/runner/events", cert, r1_tok, last_event_id=str(cur_seq))
        t = threading.Thread(target=read_sse_events, args=(proc, stop, evs, hdrs), daemon=True)
        t.start()
        assert wait_for(lambda: len(hdrs) > 0, timeout=3.0)
        # Force server-side drop without revoking.
        t_drop = time.monotonic()
        st_d, _, bd = curl_req(f"{base}/admin/close-stream", cert, method="POST", headers=admin_hdr, body={"runner_id": r1_id})
        rc = proc.wait(timeout=5.0)
        drop_ms = round((time.monotonic() - t_drop) * 1000, 2)
        stop.set()
        # Enqueue 5 events while offline.
        offline_ops = []
        for i in range(5):
            op_id = f"op-offline-{i}"
            offline_ops.append(op_id)
            curl_req(f"{base}/admin/enqueue", cert, method="POST", headers=admin_hdr, body={"runner_id": r1_id, "op_id": op_id, "payload": f"off-{i}"})
        # Reconnect with Last-Event-ID.
        stop2 = threading.Event()
        evs2: list[tuple[float, dict]] = []
        hdrs2: list[str] = []
        proc2 = start_sse_curl(f"{base}/v1/runner/events", cert, r1_tok, last_event_id=str(cur_seq))
        t2 = threading.Thread(target=read_sse_events, args=(proc2, stop2, evs2, hdrs2), daemon=True)
        t2.start()
        assert wait_for(lambda: len(evs2) == 5, timeout=3.0), f"expected 5 replayed, got {len(evs2)}"
        replayed_ops = [e[1]["data"]["op_id"] for e in evs2]
        last_seq = max(e[1]["data"]["seq"] for e in evs2)
        curl_req(f"{base}/v1/runner/ack", cert, method="POST", bearer=r1_tok, body={"op_id": replayed_ops[-1], "seq": last_seq})
        results["reconnect_replay"] = {
            "drop_rc": rc,
            "drop_ms": drop_ms,
            "expected": offline_ops,
            "replayed": replayed_ops,
            "pass": replayed_ops == offline_ops,
        }
        print("3. reconnect_replay:", json.dumps(results["reconnect_replay"]))

        # 4. Lost acknowledgements + unknown-to-server op on /hello
        exec_counts: dict[str, int] = {}
        receipts: dict[str, dict] = {}

        def runner_handle(ev: dict) -> None:
            op_id = ev["op_id"]
            if op_id not in receipts:
                exec_counts[op_id] = exec_counts.get(op_id, 0) + 1
                receipts[op_id] = {"op_id": op_id, "state": "succeeded", "exit_code": 0, "result_hash": "abc123"}

        curl_req(f"{base}/admin/enqueue", cert, method="POST", headers=admin_hdr, body={"runner_id": r1_id, "op_id": "op-loss-1", "payload": "run-once"})
        assert wait_for(lambda: any(e[1]["data"]["op_id"] == "op-loss-1" for e in evs2), timeout=3.0)
        loss_ev = next(e[1]["data"] for e in evs2 if e[1]["data"]["op_id"] == "op-loss-1")
        runner_handle(loss_ev)
        # First POST /result succeeds on daemon, pretend reply was lost so runner retries!
        st_r1, _, br1 = curl_req(
            f"{base}/v1/runner/result", cert, method="POST", bearer=r1_tok,
            body={"op_id": "op-loss-1", "seq": loss_ev["seq"], "status": "succeeded", "exit_code": 0, "result_hash": "abc123"},
        )
        # Reconnect from OLD seq (cur_seq, before loss_ev) so daemon replays op-loss-1.
        stop2.set()
        proc2.terminate()
        proc2.wait(timeout=3)
        stop3 = threading.Event()
        evs3: list[tuple[float, dict]] = []
        hdrs3: list[str] = []
        proc3 = start_sse_curl(f"{base}/v1/runner/events", cert, r1_tok, last_event_id=str(cur_seq))
        t3 = threading.Thread(target=read_sse_events, args=(proc3, stop3, evs3, hdrs3), daemon=True)
        t3.start()
        assert wait_for(lambda: any(e[1]["data"]["op_id"] == "op-loss-1" for e in evs3), timeout=3.0)
        runner_handle(next(e[1]["data"] for e in evs3 if e[1]["data"]["op_id"] == "op-loss-1"))
        # Runner retries POST /result (duplicate) and calls /hello with an unknown-to-server op!
        st_r2, _, br2 = curl_req(
            f"{base}/v1/runner/result", cert, method="POST", bearer=r1_tok,
            body={"op_id": "op-loss-1", "seq": loss_ev["seq"], "status": "succeeded", "exit_code": 0, "result_hash": "abc123"},
        )
        st_h, _, bh = curl_req(
            f"{base}/v1/runner/hello", cert, method="POST", bearer=r1_tok,
            body={"last_seq": loss_ev["seq"], "unacked": [{"op_id": "op-ghost-1", "state": "succeeded", "exit_code": 0}]},
        )
        stop3.set()
        proc3.terminate()
        proc3.wait(timeout=3)
        r1_res = json.loads(br1)
        r2_res = json.loads(br2)
        h_res = json.loads(bh)
        results["lost_ack"] = {
            "first_result": r1_res,
            "retry_result": r2_res,
            "exec_count": exec_counts["op-loss-1"],
            "hello_unknown_ops": h_res["unknown_ops"],
            "pass": (
                st_r1 == 200 and not r1_res["duplicate"]
                and st_r2 == 200 and r2_res["duplicate"]
                and exec_counts["op-loss-1"] == 1
                and "op-ghost-1" in h_res["unknown_ops"]
            ),
        }
        print("4. lost_ack:", json.dumps(results["lost_ack"]))

        # 5. Backpressure: pair slow runner r2 (never reads stdout) + healthy runner r1
        st_c2, _, bc2 = curl_req(f"{base}/admin/pair-code", cert, method="POST", headers=admin_hdr, body={})
        st_p2, _, bp2 = curl_req(f"{base}/v1/runner/pair", cert, method="POST", body={"code": json.loads(bc2)["code"]})
        p2 = json.loads(bp2)
        r2_id, r2_tok = p2["runner_id"], p2["token"]

        # Healthy r1 stream
        stop_h = threading.Event()
        evs_h: list[tuple[float, dict]] = []
        hdrs_h: list[str] = []
        proc_h = start_sse_curl(f"{base}/v1/runner/events", cert, r1_tok, last_event_id=str(loss_ev["seq"]))
        th = threading.Thread(target=read_sse_events, args=(proc_h, stop_h, evs_h, hdrs_h), daemon=True)
        th.start()
        assert wait_for(lambda: len(hdrs_h) > 0, timeout=3.0)

        # Slow r2 stream (do NOT read stdout at all!)
        proc_s = start_sse_curl(f"{base}/v1/runner/events", cert, r2_tok, http_flag="--http1.1")
        time.sleep(0.3)
        big_payload = "X" * 10240
        pushed = 0
        overflow_seen = False
        for i in range(400):
            curl_req(
                f"{base}/admin/enqueue", cert, method="POST", headers=admin_hdr,
                body={"runner_id": r2_id, "op_id": f"op-bp-{i}", "payload": big_payload},
            )
            pushed += 1
            if i % 20 == 19:
                _, _, st_body = curl_req(f"{base}/admin/state", cert, headers=admin_hdr)
                r2_snap = next(r for r in json.loads(st_body)["runners"] if r["runner_id"] == r2_id)
                if r2_snap["push_overflow"] > 0 or not r2_snap["stream_alive"]:
                    overflow_seen = True
                    break
        # Check healthy runner still receives immediately.
        t0 = time.monotonic()
        curl_req(f"{base}/admin/enqueue", cert, method="POST", headers=admin_hdr, body={"runner_id": r1_id, "op_id": "op-healthy-check", "payload": "ok"})
        healthy_ok = wait_for(lambda: any(e[1]["data"]["op_id"] == "op-healthy-check" for e in evs_h), timeout=2.0)
        healthy_ms = round((time.monotonic() - t0) * 1000, 2)
        time.sleep(0.2)
        _, _, st_body = curl_req(f"{base}/admin/state", cert, headers=admin_hdr)
        r2_snap = next(r for r in json.loads(st_body)["runners"] if r["runner_id"] == r2_id)
        # Drain/close slow curl, reconnect and verify recovery of all pushed events!
        proc_s.terminate()
        try:
            proc_s.wait(timeout=3)
        except subprocess.TimeoutExpired:
            proc_s.kill()
        stop_r2 = threading.Event()
        evs_r2: list[tuple[float, dict]] = []
        hdrs_r2: list[str] = []
        proc_r2 = start_sse_curl(f"{base}/v1/runner/events", cert, r2_tok, last_event_id="0")
        tr2 = threading.Thread(target=read_sse_events, args=(proc_r2, stop_r2, evs_r2, hdrs_r2), daemon=True)
        tr2.start()
        recovered = wait_for(lambda: len(evs_r2) == pushed, timeout=5.0)
        stop_r2.set()
        proc_r2.terminate()
        proc_r2.wait(timeout=3)
        results["backpressure"] = {
            "pushed_before_stop": pushed,
            "push_sent": r2_snap["push_sent"],
            "push_queued": r2_snap["push_queued"],
            "push_overflow": r2_snap["push_overflow"],
            "stream_alive": r2_snap["stream_alive"],
            "last_close_reason": r2_snap["last_close_reason"],
            "healthy_runner_ok": healthy_ok,
            "healthy_runner_ms": healthy_ms,
            "recovered_count": len(evs_r2),
            "pass": (overflow_seen and healthy_ok and recovered),
        }
        print("5. backpressure:", json.dumps(results["backpressure"]))

        # 6. Immediate revocation on live SSE stream (r1)
        t_rev = time.monotonic()
        st_rv, _, brv = curl_req(f"{base}/admin/revoke", cert, method="POST", headers=admin_hdr, body={"runner_id": r1_id})
        rev_rc = proc_h.wait(timeout=5.0)
        rev_ms = round((time.monotonic() - t_rev) * 1000, 2)
        stop_h.set()
        st_hb_after, _, _ = curl_req(f"{base}/v1/runner/heartbeat", cert, method="POST", bearer=r1_tok, body={})
        st_sse_after, _, _ = curl_req(f"{base}/v1/runner/events", cert, bearer=r1_tok)
        results["revocation"] = {
            "revoke_reply": json.loads(brv),
            "curl_exit_code": rev_rc,
            "disconnect_ms": rev_ms,
            "heartbeat_after_status": st_hb_after,
            "reconnect_after_status": st_sse_after,
            "pass": (st_rv == 200 and rev_ms < 1000 and st_hb_after == 401 and st_sse_after == 401),
        }
        print("6. revocation:", json.dumps(results["revocation"]))

        # 7. WebSocket via curl -T . -N wss://... (using r2, auth header via @file so stdin stays free for WS frames!)
        hdr_file = tmp / "ws_auth_header"
        hdr_file.write_text(f"Authorization: Bearer {r2_tok}\n")
        os.chmod(hdr_file, 0o600)
        ws_cmd = [
            "curl", "-q", "--no-progress-meter", "--no-buffer", "-T", ".", "-N",
            "--proto", "=https,wss",
            "--cacert", str(cert),
            "--header", f"@{hdr_file}",
            f"wss://127.0.0.1:{tls_port}/v1/runner/ws",
        ]
        ws_proc = subprocess.Popen(ws_cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        time.sleep(0.4)
        ws_alive_early = ws_proc.poll() is None
        ws_hides_tok = check_cmdline_hides_token(ws_proc.pid, r2_tok) if ws_alive_early else False
        ws_out = b""
        if ws_alive_early and ws_proc.stdin and ws_proc.stdout:
            try:
                ws_proc.stdin.write(b"hello-ws\n")
                ws_proc.stdin.flush()
                fd = ws_proc.stdout.fileno()
                deadline = time.monotonic() + 2.0
                while time.monotonic() < deadline and b"echo:hello-ws" not in ws_out:
                    r, _, _ = select.select([fd], [], [], 0.1)
                    if r:
                        chunk = os.read(fd, 4096)
                        if not chunk:
                            break
                        ws_out += chunk
            except BrokenPipeError:
                pass
        # Test server-side revocation closing WS!
        t_wrev = time.monotonic()
        st_wrv, _, bwrv = curl_req(f"{base}/admin/revoke", cert, method="POST", headers=admin_hdr, body={"runner_id": r2_id})
        try:
            ws_rc = ws_proc.wait(timeout=3.0)
            ws_rev_ms = round((time.monotonic() - t_wrev) * 1000, 2)
        except subprocess.TimeoutExpired:
            ws_proc.kill()
            ws_rc = None
            ws_rev_ms = None
        ws_err = ws_proc.stderr.read().decode(errors="replace").strip() if ws_proc.stderr else ""
        results["websocket_curl_cli"] = {
            "alive_after_connect": ws_alive_early,
            "argv_hides_token": ws_hides_tok,
            "stdout": ws_out.decode(errors="replace"),
            "stderr": ws_err[:300],
            "revoke_reply": json.loads(bwrv),
            "close_exit_code": ws_rc,
            "close_ms": ws_rev_ms,
        }
        print("7. websocket_curl_cli:", json.dumps(results["websocket_curl_cli"]))

        # 8. Test Caddy gzip buffering trap on SSE
        gzip_caddyfile = tmp / "Caddyfile.gzip"
        gzip_caddyfile.write_text(
            "{\n\tadmin off\n\tauto_https off\n}\n"
            f"https://127.0.0.1:{tls_port + 1} {{\n"
            "\ttls /certs/cert.pem /certs/key.pem\n"
            "\tencode gzip\n"
            f"\treverse_proxy 127.0.0.1:{daemon_port}\n"
            "}\n"
        )
        gzip_name = f"bluds-caddy-gzip-{os.getpid()}"
        gz_base = f"https://127.0.0.1:{tls_port + 1}"
        gz_proc = start_caddy(gzip_name, gzip_caddyfile, tmp, daemon_port, tls_port + 1)
        try:
            if wait_for(lambda: _health(gz_base, cert), timeout=8.0, step=0.1):
                _, _, bc3 = curl_req(f"{gz_base}/admin/pair-code", cert, method="POST", headers=admin_hdr, body={})
                _, _, bp3 = curl_req(f"{gz_base}/v1/runner/pair", cert, method="POST", body={"code": json.loads(bc3)["code"]})
                p3 = json.loads(bp3)
                r3_id, r3_tok = p3["runner_id"], p3["token"]
                cfg = curl_config(f"{gz_base}/v1/runner/events", bearer=r3_tok, headers={"Accept": "text/event-stream", "Accept-Encoding": "gzip"})
                cp = subprocess.Popen(
                    ["curl", "-q", "--config", "-", "--silent", "--show-error", "--include", "--no-buffer", "--compressed", "--proto", "=https", "--cacert", str(cert)],
                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                )
                assert cp.stdin and cp.stdout
                cp.stdin.write(cfg.encode())
                cp.stdin.close()
                time.sleep(0.3)
                t0 = time.monotonic()
                curl_req(f"{gz_base}/admin/enqueue", cert, method="POST", headers=admin_hdr, body={"runner_id": r3_id, "op_id": "op-gz-1", "payload": "tiny"})
                fd = cp.stdout.fileno()
                got = b""
                deadline = time.monotonic() + 1.5
                while time.monotonic() < deadline:
                    r, _, _ = select.select([fd], [], [], 0.05)
                    if r:
                        c = os.read(fd, 4096)
                        if not c:
                            break
                        got += c
                        if b"op-gz-1" in got:
                            break
                elapsed = round((time.monotonic() - t0) * 1000, 2)
                cp.terminate()
                cp.wait(timeout=3)
                results["caddy_gzip_trap"] = {
                    "got_event_within_1_5s": b"op-gz-1" in got,
                    "elapsed_ms": elapsed,
                    "raw_preview": got[:200].decode(errors="replace"),
                }
                print("8. caddy_gzip_trap:", json.dumps(results["caddy_gzip_trap"]))
        finally:
            stop_caddy(gzip_name, gz_proc)

        # 9. Quick probe: HTTP/2 single-request bidi POST via curl --http2 -T . -N
        cfg_bidi = curl_config(f"{base}/v1/runner/heartbeat", method="POST", bearer="invalid", headers={"Content-Type": "application/octet-stream"})
        # Use --header @file to keep stdin free for -T .
        h2_hdr = tmp / "h2_hdr"
        h2_hdr.write_text("Authorization: Bearer nope\n")
        os.chmod(h2_hdr, 0o600)
        h2_p = subprocess.Popen(
            ["curl", "-q", "--http2", "--no-progress-meter", "--no-buffer", "-T", ".", "-N", "-X", "POST", "--cacert", str(cert), "--header", f"@{h2_hdr}", "--max-time", "2", f"{base}/healthz"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        time.sleep(0.2)
        if h2_p.stdin:
            try:
                h2_p.stdin.write(b"ping\n")
                h2_p.stdin.flush()
            except BrokenPipeError:
                pass
        h2_out, h2_err = h2_p.communicate(timeout=4)
        results["h2_post_probe"] = {
            "rc": h2_p.returncode,
            "stdout": h2_out.decode(errors="replace")[:200],
            "stderr": h2_err.decode(errors="replace")[:200],
        }
        print("9. h2_post_probe:", json.dumps(results["h2_post_probe"]))

        print("\n=== SUMMARY ===")
        print(json.dumps(results, indent=2))
        return 0
    finally:
        if caddy is not None:
            stop_caddy(caddy_name, caddy)
        if daemon is not None:
            daemon.terminate()
            try:
                daemon.wait(timeout=3)
            except subprocess.TimeoutExpired:
                daemon.kill()
        shutil.rmtree(tmp, ignore_errors=True)


def _health(base: str, cert: Path) -> bool:
    try:
        st, _, body = curl_req(f"{base}/healthz", cert, timeout=2.0)
        return st == 200 and body == "ok"
    except Exception:
        return False


if __name__ == "__main__":
    raise SystemExit(main())
