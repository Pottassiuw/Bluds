"""Kills the server at random moments while it writes. usage: crash.py BINARY DATABASE PORT ROUNDS WAIT"""
import http.client, json, random, signal, sqlite3, subprocess, sys, threading, time
exe, db, port, rounds, wait = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5])
early = mid = lost = 0; acked = 0; notes = []
for i in range(rounds):
    p = subprocess.Popen([exe, db, str(port)])
    for _ in range(300):
        try: c = http.client.HTTPConnection("127.0.0.1", port, timeout=3); c.connect(); break
        except OSError: time.sleep(.01)
    time.sleep(wait); killed = []
    def kill(): killed.append(1); p.send_signal(signal.SIGKILL)
    t = threading.Timer(random.uniform(.05, .25), kill); t.start(); n = 0
    try:
        while True: c.request("GET", "/visits"); acked = json.loads(c.getresponse().read())["total"]; n += 1
    except Exception as e:
        if killed: mid += 1
        else: early += 1; notes.append((i, n, type(e).__name__, p.poll()))
    t.join(); p.wait()
    rows = sqlite3.connect(db).execute("select count(*) from visits").fetchone()[0]
    lost += max(0, acked - rows)
d = sqlite3.connect(db)
print(f"wait {wait}: killed mid-write {mid}, reset before the kill {early} {notes[:4]}, lost {lost}, rows {d.execute('select count(*) from visits').fetchone()[0]}, last answered {acked}, {d.execute('pragma integrity_check').fetchone()[0]}")
