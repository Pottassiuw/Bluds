"""PROTOTYPE. Stands in for the Bluds daemon: an MCP server on stdio that authorizes every call.
usage: daemon.py LOG WORKSPACE. Kills what it runs when Claude Code cancels, exits or disappears."""
import json, os, signal, subprocess, sys, threading, time
log_path, work = sys.argv[1], os.path.realpath(sys.argv[2])
running, lock = {}, threading.Lock()
def log(kind, **more):
    with open(log_path, "a") as f: f.write(json.dumps({"t": round(time.time(), 2), "kind": kind, **more}) + "\n")
def send(m):
    with lock: sys.stdout.write(json.dumps({"jsonrpc": "2.0", **m}) + "\n"); sys.stdout.flush()
def answer(i, text, error=False): send({"id": i, "result": {"content": [{"type": "text", "text": text}], "isError": error}})
def tool(name, about, **props):
    return {"name": name, "description": about, "inputSchema": {"type": "object", "properties": {k: {"type": "string", "description": v} for k, v in props.items()}, "required": list(props)}}
TOOLS = [tool("read_file", "Reads a file in the project.", path="Path inside the project"),
         tool("run_command", "Runs a shell command in the project.", command="The command")]
def kill(i, why):
    p = running.pop(i, None)
    if p and p.poll() is None: os.killpg(p.pid, signal.SIGKILL); log("killed", id=i, why=why)
def call(i, name, a):
    if name == "read_file":
        path = os.path.realpath(os.path.join(work, a.get("path", "")))
        ok = path.startswith(work + os.sep)
        log("decision", id=i, tool=name, args=a, allowed=ok)
        if not ok: return answer(i, "Denied by policy: that path is outside the project.", True)
        try: return answer(i, open(path).read())
        except OSError as e: return answer(i, str(e), True)
    command = a.get("command", "")
    ok = name == "run_command" and "forbidden" not in command
    log("decision", id=i, tool=name, args=a, allowed=ok)
    if not ok: return answer(i, "Denied by policy: the owner does not allow this command.", True)
    p = running[i] = subprocess.Popen(["sh", "-c", command], cwd=work, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, start_new_session=True)
    out = p.communicate()[0]; running.pop(i, None); log("finished", id=i, code=p.returncode); answer(i, out or "(no output)")
def stop(why):
    for i in list(running): kill(i, why)
    log("exit", why=why); os._exit(0)
for s in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP): signal.signal(s, lambda n, f: stop(signal.Signals(n).name))
log("start")
for line in sys.stdin:
    m = json.loads(line); method, i = m.get("method"), m.get("id")
    if method == "initialize": log("client", **m["params"].get("clientInfo", {})); send({"id": i, "result": {"protocolVersion": m["params"]["protocolVersion"], "capabilities": {"tools": {}}, "serverInfo": {"name": "bluds", "version": "0"}}})
    elif method == "tools/list": send({"id": i, "result": {"tools": TOOLS}})
    elif method == "tools/call": threading.Thread(target=call, args=(i, m["params"]["name"], m["params"].get("arguments", {})), daemon=True).start()
    elif method == "notifications/cancelled": kill(m["params"].get("requestId"), "cancelled")
    elif method == "ping": send({"id": i, "result": {}})
    elif i is not None: send({"id": i, "error": {"code": -32601, "message": "not supported"}})
stop("stdin closed")
