"""Sandbox side: 127.0.0.1:3128 to the proxy socket, then runs the command."""
import os, socket, subprocess, sys, threading
def pump(a, b):
    try:
        while d := a.recv(65536): b.sendall(d)
    except OSError: pass
    try: b.shutdown(socket.SHUT_WR)
    except OSError: pass
l = socket.socket(); l.bind(("127.0.0.1", 3128)); l.listen()
def loop():
    while True:
        c = l.accept()[0]; u = socket.socket(socket.AF_UNIX); u.connect("/run/proxy.sock")
        threading.Thread(target=pump, args=(c, u), daemon=True).start(); threading.Thread(target=pump, args=(u, c), daemon=True).start()
threading.Thread(target=loop, daemon=True).start()
sys.exit(subprocess.run(sys.argv[1:], env={**os.environ, "https_proxy": "http://127.0.0.1:3128"}).returncode)
