"""Host side of the allowed network: HTTP CONNECT on a unix socket, exact host names only."""
import socket, sys, threading
path, allowed = sys.argv[1], set(sys.argv[2:])
def pump(a, b):
    try:
        while d := a.recv(65536): b.sendall(d)
    except OSError: pass
    try: b.shutdown(socket.SHUT_WR)
    except OSError: pass
def serve(c):
    head = b""
    while b"\r\n\r\n" not in head and len(head) < 8192:
        d = c.recv(4096)
        if not d: return c.close()
        head += d
    words = head.split(b"\r\n")[0].decode("latin1").split(" ")
    if words[0] != "CONNECT" or words[1] not in {h + ":443" for h in allowed}:
        print("denied", words[1], flush=True); c.sendall(b"HTTP/1.1 403 Forbidden\r\n\r\n"); return c.close()
    print("allowed", words[1], flush=True)
    up = socket.create_connection((words[1][:-4], 443), 10); c.sendall(b"HTTP/1.1 200 OK\r\n\r\n")
    threading.Thread(target=pump, args=(up, c), daemon=True).start(); pump(c, up)
s = socket.socket(socket.AF_UNIX); s.bind(path); s.listen()
while True: threading.Thread(target=serve, args=(s.accept()[0],), daemon=True).start()
