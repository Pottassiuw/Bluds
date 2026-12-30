import subprocess,sys,time,os
unit="bluds-t28-w.service"; lim=256<<20
p=subprocess.Popen(["systemd-run","--user","--quiet","--pipe","--wait","--collect","--unit",unit,"python3","-c",
"import subprocess,sys,time\nc='b=bytearray(40<<20)\\nimport time\\nfor i in range(10):\\n  b+=bytearray(10<<20); time.sleep(.1)\\ntime.sleep(20)'\nr=[subprocess.Popen([sys.executable,'-c',c]) for _ in range(4)]\n[x.wait() for x in r]"],stderr=subprocess.DEVNULL)
time.sleep(.3); cg=subprocess.check_output(["systemctl","--user","show","-P","ControlGroup",unit],text=True).strip(); peak=0; t0=time.time(); cost=[]
while p.poll() is None and time.time()-t0<20:
    a=time.time(); tot=0
    try: pids=open("/sys/fs/cgroup"+cg+"/cgroup.procs").read().split()
    except OSError: break
    for q in pids:
        try: tot+=sum(int(l.split()[1]) for l in open(f"/proc/{q}/smaps_rollup") if l.startswith("Pss:"))*1024
        except OSError: pass
    cost.append(time.time()-a); peak=max(peak,tot)
    if tot>lim:
        subprocess.run(["systemctl","--user","kill","-s","SIGKILL",unit]); print("killed at %d MB after %.1f s"%(tot>>20,time.time()-t0)); break
    time.sleep(.2)
p.wait(); print("peak %d MB, each check %.1f ms"%(peak>>20,1000*max(cost)))
