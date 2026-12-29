import os, signal, socket, subprocess, sys, time
exe, db, port = sys.argv[1], sys.argv[2], int(sys.argv[3])
def up(s=3):
    end = time.time() + s
    while time.time() < end:
        try: socket.create_connection(("127.0.0.1", port), 1).close(); return True
        except OSError: time.sleep(.005)
def spawn(): return subprocess.Popen([exe, db, str(port)], stderr=subprocess.DEVNULL)
p = spawn(); up(); time.sleep(.2)
print("fds:", sorted({os.readlink(f"/proc/{p.pid}/fd/{f}").split(":[")[0] + ":" + os.readlink(f"/proc/{p.pid}/fd/{f}").split("[")[-1][:14].rstrip("]0123456789") for f in os.listdir(f"/proc/{p.pid}/fd")}))
for sig in (signal.SIGKILL, signal.SIGTERM):
    held = []
    for _ in range(15):
        p.send_signal(sig); p.wait(); t = time.time()
        while time.time() - t < 1:
            try: socket.create_connection(("127.0.0.1", port), 1).close(); time.sleep(.001)
            except OSError: break
        held.append((time.time() - t) * 1000); p = spawn(); up(); time.sleep(.05)
    print(sig.name, "port still answered after death for up to %.1f ms" % max(held))
for pause in (0, .1):
    failed = 0
    for _ in range(20):
        p.send_signal(signal.SIGKILL); p.wait(); time.sleep(pause); p = spawn()
        try: p.wait(.25); failed += 1; time.sleep(.2); p = spawn(); time.sleep(.15)
        except subprocess.TimeoutExpired: pass
    print(f"pause {pause*1000:.0f} ms: {failed} of 20 restarts could not open the port")
p.kill(); p.wait()
