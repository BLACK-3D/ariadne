"""Isolated local HTTP smoke, same model and greedy no-thinking chat settings.
Sequential servers, only loopback, no user content, no persistent service.
"""
import argparse, http.client, json, os, pathlib, re, socket, subprocess, time
p=argparse.ArgumentParser(description=__doc__)
for n in ("blood","llama","model","out"):p.add_argument("--"+n,required=True)
a=p.parse_args()
blood=pathlib.Path(a.blood).resolve();llama=pathlib.Path(a.llama).resolve();model=pathlib.Path(a.model).resolve();root=pathlib.Path(a.out).resolve()
if root.exists():raise SystemExit("Output path exists")
root.mkdir()
cases=[("What is seventeen multiplied by twenty-three? Reply with only the number.","391"),("What is 8 + 11 + 4? Reply with only the number.","23"),("Which is greater, 0.9 or 0.11? Reply with only the larger decimal.","0.9"),("A box has 3 red and 2 blue balls. What fraction are red? Reply as a reduced fraction.","3/5"),("Reply with exactly this identifier: ALPHA-7","ALPHA-7"),("What is the capital of France? Reply with only the city name.","Paris")]
def request(port,path,body=None,timeout=5):
    c=http.client.HTTPConnection("127.0.0.1",port,timeout=timeout)
    try:
        c.request("GET" if body is None else "POST",path,None if body is None else json.dumps(body).encode(),{"Content-Type":"application/json"})
        r=c.getresponse();data=r.read(1_048_577)
        if len(data)>1_048_576:raise RuntimeError("Response exceeded bound")
        return r.status,data
    finally:c.close()
def addr_check(port,pid):
    lines=subprocess.check_output(["netstat.exe","-ano","-p","tcp"],text=True,errors="replace").splitlines()
    hits=[l.split() for l in lines if len(l.split())>=5 and l.split()[-1]==str(pid) and l.split()[1].endswith(":"+str(port)) and "LISTENING" in l]
    if not hits or any(row[1]!="127.0.0.1:"+str(port) for row in hits):raise RuntimeError("Unexpected or absent listening socket")
def run_engine(kind,port):
    with socket.socket() as s:s.bind(("127.0.0.1",port))
    exe=blood if kind=="blood" else llama
    cmd=[str(exe),str(model),"--port",str(port),"--ctx","4096","--tail","256","--agents","3","--no-think"] if kind=="blood" else [str(exe),"-m",str(model),"--host","127.0.0.1","--port",str(port),"-c","12288","-np","3","-ngl","99","-fa","on","-kvu","--jinja","--chat-template-kwargs",'{"enable_thinking":false}',"--no-ui","--no-ui-mcp-proxy"]
    env={k:v for k,v in os.environ.items() if k.upper() in {"PATH","SYSTEMROOT","WINDIR","TEMP","TMP","USERPROFILE","LOCALAPPDATA","APPDATA","COMSPEC","SYSTEMDRIVE","PROGRAMFILES","PROGRAMFILES(X86)"}}
    env["LLAMA_ARG_OFFLINE"]="1"
    with open(root/(kind+".stdout.txt"),"wb") as so,open(root/(kind+".stderr.txt"),"wb") as se:
        proc=subprocess.Popen(cmd,stdin=subprocess.DEVNULL,stdout=so,stderr=se,env=env,cwd=exe.parent,creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            deadline=time.monotonic()+60
            while time.monotonic()<deadline:
                if proc.poll() is not None:raise RuntimeError(f"{kind} exited {proc.returncode}")
                try:
                    status,raw=request(port,"/v1/models")
                    if status==200:break
                except (OSError,http.client.HTTPException):pass
                time.sleep(.5)
            else:raise RuntimeError(f"{kind} startup timeout")
            addr_check(port,proc.pid)
            model_info=json.loads(raw)
            model_id=model_info.get("data",[{}])[0].get("id","local")
            rows=[]
            for q,expected in cases:
                body={"model":model_id,"messages":[{"role":"user","content":q}],"temperature":0,"max_tokens":32,"stream":False}
                start=time.perf_counter()
                status,data=request(port,"/v1/chat/completions",body,timeout=30)
                if status!=200:raise RuntimeError(f"{kind} HTTP {status}: {data[:200]}")
                d=json.loads(data);actual=d["choices"][0]["message"]["content"]
                row={"engine":kind,"question":q,"expected":expected,"actual":actual,"exact":actual.strip().casefold()==expected.casefold(),"elapsed_ms":(time.perf_counter()-start)*1000,"finish_reason":d["choices"][0].get("finish_reason"),"usage":d.get("usage")}
                rows.append(row);print(json.dumps(row),flush=True)
            return rows
        finally:
            if proc.poll() is None:proc.terminate()
            try:proc.wait(timeout=10)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()
            print(f"{kind} temporary process exited",flush=True)
results=[]
for kind,port in [("blood",11891),("llama",11892)]:results.extend(run_engine(kind,port))
report={"scope":"six small greedy non-thinking prompt checks over same local GGUF; distinct chat templates/backends may still differ; not full model-quality evaluation","results":results,"summary":{k:sum(r["exact"] for r in results if r["engine"]==k) for k in ("blood","llama")}}
(root/"quality.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
print(json.dumps(report["summary"]))
