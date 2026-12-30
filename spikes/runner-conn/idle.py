"""usage: idle28.py DAEMON PORT. Straight to the daemon, no TLS and no Caddy: how long does a quiet stream live?"""
import json,subprocess,sys,time,urllib.request
T="admin-test-secret-0123456789"; port=sys.argv[2]; d=subprocess.Popen([sys.argv[1],port,T],stdout=subprocess.PIPE); d.stdout.readline()
def call(m,p,b=None,h={}):
    r=urllib.request.Request(f"http://127.0.0.1:{port}{p}",method=m,data=None if b is None else json.dumps(b).encode(),headers={"X-Admin-Token":T,**h}); return json.loads(urllib.request.urlopen(r,timeout=5).read())
try:
    def pair(): return call("POST","/v1/runner/pair",{"code":call("POST","/admin/pair-code",{})["code"]})
    q,b=pair(),pair(); t=time.time(); lines=[]
    ps=[subprocess.Popen(["curl","-sSN","-H",f"Authorization: Bearer {x['token']}",f"http://127.0.0.1:{port}/v1/runner/events"],stdout=subprocess.PIPE) for x in (q,b)]
    ends=[None,None]; n=0
    while time.time()-t<30 and None in ends:
        for i,p in enumerate(ps):
            if ends[i] is None and p.poll() is not None: ends[i]=round(time.time()-t,1)
        if int((time.time()-t)/2)>n and ends[1] is None: n+=1; call("POST","/admin/enqueue",{"runner_id":b["runner_id"],"op_id":f"k{n}","payload":"x"})
        time.sleep(.05)
    st={r["runner_id"]:r["last_close_reason"] for r in call("GET","/admin/state")["runners"]}
    for p in ps: p.kill()
    print(json.dumps({"quiet_closed_after_s":ends[0],"quiet_reason":st[q["runner_id"]],"busy_closed_after_s":ends[1],"busy_reason":st[b["runner_id"]],"quiet_bytes":ps[0].stdout.read().decode()[-120:]}))
finally: d.kill()
