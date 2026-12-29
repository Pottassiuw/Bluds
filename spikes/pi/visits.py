import http.client, json, sys, time
host, port, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
for _ in range(50):
    try: c = http.client.HTTPConnection(host, port, timeout=10); c.connect(); break
    except OSError: time.sleep(.1)
else: sys.exit("no answer")
t, last, ms = time.time(), None, []
for _ in range(n):
    a = time.time(); c.request("GET", "/visits"); r = c.getresponse(); b = r.read()
    if r.status != 200: sys.exit(f"status {r.status} {b!r}")
    last = json.loads(b)["total"]; ms.append((time.time()-a)*1000)
    if r.will_close: c.close()
ms.sort(); print(f"total {last}, {n} calls in {time.time()-t:.1f}s, p95 {ms[int(n*.95)-1]:.1f} ms")
