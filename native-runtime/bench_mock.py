"""Cold-process, warm fixture server; actual model/GPU factors intentionally absent."""
import json, os, pathlib, statistics, subprocess as sp, sys, threading,time
from test_pilot import Server, BINARY, PROMPT
s=Server();t=threading.Thread(target=s.serve_forever,daemon=True);t.start()
def run(kind,n):
    cmd=[BINARY,"--model","fixture:1","--port",str(s.server_port),"--agents",str(n)] if kind=="native" else [sys.executable,"python_reference.py",str(s.server_port),str(n)]
    start=time.perf_counter_ns()
    p=sp.run(cmd,input=PROMPT.encode(),capture_output=True,timeout=5,check=True)
    dt=(time.perf_counter_ns()-start)/1e6
    rows=[json.loads(x) for x in p.stdout.splitlines()]
    assert len(rows)==n and all(x["transport_ok"] and json.loads(x["body"])["message"]["content"]=="fixture reply" for x in rows)
    return dt
out={"scope":"cold process launch + identical loopback fixture HTTP + output; not model inference","samples_per_arm":50,"results":{}}
try:
    for n in (1,3):
        for k in ("native","python"):run(k,n)
        d={"native":[],"python":[]}
        for i in range(50):
            for kind in (("native","python") if i%2==0 else ("python","native")):d[kind].append(run(kind,n))
        out["results"][str(n)]={k:{"median_ms":round(statistics.median(v),3),"p90_ms":round(sorted(v)[44],3),"raw_ms":[round(x,3) for x in v]} for k,v in d.items()}
        out["results"][str(n)]["median_ratio_python_over_native"]=round(statistics.median(d["python"])/statistics.median(d["native"]),3)
finally:s.shutdown();s.server_close();t.join()
out["native_file_bytes"]=pathlib.Path(BINARY).stat().st_size
print(json.dumps(out,indent=2))
