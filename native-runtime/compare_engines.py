"""Operator-run matched model comparison, only to explicit loopback ports.
No server starts, model downloads, writes or cloud calls. Uses synthetic questions.
Prints each run+summary to stdout; redirect only if you want a receipt.
"""
import argparse, hashlib, json, pathlib, statistics, subprocess, time
p=argparse.ArgumentParser(description=__doc__)
p.add_argument("--binary",required=True);p.add_argument("--a-port",type=int,required=True);p.add_argument("--b-port",type=int,required=True)
p.add_argument("--a-backend",choices=["ollama","openai"],default="ollama");p.add_argument("--b-backend",choices=["ollama","openai"],default="openai")
p.add_argument("--a-model",required=True);p.add_argument("--b-model",required=True)
p.add_argument("--rounds",type=int,default=3);p.add_argument("--tokens",type=int,default=64)
p.add_argument("--same-weights-confirmed",action="store_true",help="Operator confirms matched GGUF SHA, quantization, context and decoding settings.")
args=p.parse_args()
if not args.same_weights_confirmed or not 1<=args.rounds<=20 or not 1<=args.tokens<=512 or any(not 1<=v<=65535 for v in (args.a_port,args.b_port)) or args.a_port==args.b_port:p.error("Confirm matched models and choose separate loopback ports, 1–20 rounds, 1–512 tokens")
binary=str(pathlib.Path(args.binary).resolve())
arms={"a":(args.a_port,args.a_backend,args.a_model),"b":(args.b_port,args.b_backend,args.b_model)}
records=[]
def invoke(arm,n,round_no,warm=False):
    port,backend,model=arms[arm]
    # Long identical prefix across the three roles; unique between measured rounds.
    context="\n".join(f"Fictional record {i:03d}: item {i%17}; value {i*11%101}; status {'verified' if i%2 else 'unverified'}." for i in range(90))
    prompt=f"Fixture {round_no}. This is synthetic.\n"+context+"\nGive a single short observation about the supplied records. Do not use tools."
    cmd=[binary,"--backend",backend,"--port",str(port),"--model",model,"--agents",str(n),"--tokens",str(args.tokens),"--timeout-ms","120000"]
    start=time.perf_counter()
    x=subprocess.run(cmd,input=prompt.encode(),capture_output=True,timeout=125)
    elapsed=time.perf_counter()-start
    rows=[json.loads(l) for l in x.stdout.splitlines()]
    if x.returncode or len(rows)!=n or not all(r["transport_ok"] for r in rows):raise RuntimeError(f"{arm} {n}: unsuccessful transport")
    answers=[];counts=[]
    for r in rows:
        b=json.loads(r["body"])
        if "error" in b:raise RuntimeError(f"{arm}: model returned error")
        if backend=="ollama":
            if not b.get("done"):raise RuntimeError("incomplete Ollama response")
            text=b["message"]["content"];count=b.get("eval_count")
        else:
            text=b["choices"][0]["message"]["content"];count=b.get("usage",{}).get("completion_tokens")
        if not isinstance(text,str) or not text.strip():raise RuntimeError("empty model content")
        answers.append({"role":r["role"],"text":text});counts.append(count)
    total=sum(counts) if all(type(c)==int and c>0 for c in counts) else None
    row={"arm":arm,"agents":n,"round":round_no,"warmup":warm,"wall_s":elapsed,"completed_tokens":total,"aggregate_tokens_per_s":total/elapsed if total else None,"prompt_sha256":hashlib.sha256(prompt.encode()).hexdigest(),"answers":answers}
    print(json.dumps(row),flush=True)
    if not warm:records.append(row)
for n in (1,3):
    for arm in arms:invoke(arm,n,-1,True)
    for i in range(args.rounds):
        for arm in ("a","b") if i%2==0 else ("b","a"):invoke(arm,n,i)
summary={}
for n in (1,3):
    for arm in arms:
        subset=[r for r in records if r["agents"]==n and r["arm"]==arm]
        speeds=[r["aggregate_tokens_per_s"] for r in subset if r["aggregate_tokens_per_s"] is not None]
        summary[f"{arm}-{n}"]={"median_wall_s":statistics.median(r["wall_s"] for r in subset),"median_aggregate_tokens_per_s":statistics.median(speeds) if len(speeds)==len(subset) else None}
print(json.dumps({"summary":summary,"caveats":"Nonstreaming end-to-end; TTFT unavailable. Quality/parity requires separate review; separate server memory must fit; local timing not a verified speedup by itself."}))
