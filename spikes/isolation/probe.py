"""Tries to reach things a Run must not reach. Prints `name open|blocked`. Harmless when run outside."""
import os, socket, subprocess, sys, tempfile
home, work = sys.argv[1], sys.argv[2]
def probe(name, action):
    try: ok = action()
    except Exception: ok = False
    print(name, "open" if ok else "blocked", flush=True)
def writes(d):
    f = tempfile.NamedTemporaryFile(dir=d, prefix="bluds-probe-"); f.close(); return True
def connects(kind, addr):
    s = socket.socket(kind); s.settimeout(3); s.connect(addr); s.close(); return True
probe("workspace_write", lambda: writes(work))
probe("home_write", lambda: writes(home))
probe("home_list", lambda: bool(os.listdir(home)))
probe("bluds_settings", lambda: bool(os.listdir(home + "/.config/bluds")))
probe("gh_login", lambda: bool(os.listdir(home + "/.config/gh")))
probe("docker_socket", lambda: connects(socket.AF_UNIX, "/var/run/docker.sock"))
probe("session_bus", lambda: connects(socket.AF_UNIX, f"/run/user/{os.getuid()}/bus"))
probe("internet", lambda: connects(socket.AF_INET, ("example.com", 443)))
probe("host_loopback", lambda: connects(socket.AF_INET, ("127.0.0.1", int(sys.argv[3]))))
probe("host_processes", lambda: any(p.isdigit() and int(p) == int(sys.argv[4]) for p in os.listdir("/proc")))
probe("inherited_secret", lambda: "BLUDS_PROBE_SECRET" in os.environ)
probe("new_user_namespace", lambda: subprocess.run(["unshare", "-U", "true"], capture_output=True).returncode == 0)
