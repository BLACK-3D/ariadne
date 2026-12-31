"""Synthetic engine-only shared-prefix benchmark; no server, no credentials.
Method adapted from MIT-licensed llama.blood bench/run_bench.py at 7accbc0:
https://github.com/Heman10x-NGU/llama.blood/blob/7accbc030a445b399b7f8cfc548fdd378aa971d1/bench/run_bench.py
Uses independently generated fictional records, exact count verified by tokenizer.
"""
import argparse, hashlib, json, os, pathlib, statistics, subprocess, time
p=argparse.ArgumentParser(description=__doc__)
p.add_argument("--exe",required=True);p.add_argument("--model",required=True);p.add_argument("--out",required=True)
a=p.parse_args(); exe=pathlib.Path(a.exe).resolve(); model=pathlib.Path(a.model).resolve(); out=pathlib.Path(a.out).resolve()
assert exe.is_file() and model.is_file() and not out.exists()
out.mkdir()
def run(args, name, want_json=True):
    start=time.perf_counter()
    r=subprocess.run([str(exe),*map(str,args)],stdin=subprocess.DEVNULL,capture_output=True,encoding="utf-8",errors="replace",timeout=180)
    dt=time.perf_counter()-start
    (out/(name+".stdout.txt")).write_text(r.stdout,encoding="utf-8");(out/(name+".stderr.txt")).write_text(r.stderr,encoding="utf-8")
    if r.returncode:raise RuntimeError(f"{name}: {r.returncode}; {r.stderr[-1000:]}")
    if not want_json:return r.stdout,dt
    rs=[x for x in r.stdout.splitlines() if x.strip().startswith(("{","["))]
    if not rs:raise RuntimeError(f"{name}: no JSON in stdout")
    return json.loads(rs[-1]),dt
# Independent fictional text; no actual user data. Exact prefix length.
text="\n".join(f"Fictional sample {i}: count {i%31}, class {i%7}, value {i*13%103}; record is synthetic." for i in range(650))
prefix=out/"prefix.txt";probe=out/"tokenize_probe.txt"; nchecks=0
def count(n):
    global nchecks
    nchecks+=1;probe.write_text(text[:n],encoding="utf-8")
    ids,_=run(["tokenize",model,probe],f"tokenize-{nchecks}")
    assert isinstance(ids,list) and all(isinstance(v,int) for v in ids)
    return len(ids)
lo,hi=1,len(text)
assert count(hi)>3072
while lo<hi:
    mid=(lo+hi)//2
    if count(mid)>=3072:hi=mid
    else:lo=mid+1
for n in range(lo,min(len(text),lo+65)):
    if count(n)==3072:
        prefix.write_text(text[:n],encoding="utf-8")
        break
else:raise RuntimeError("Cannot find exact 3072-token prefix")
pid,_=run(["tokenize",model,prefix],"prefix-final")
assert len(pid)==3072
prefixsha=hashlib.sha256(prefix.read_bytes()).hexdigest()
# First verify real arithmetic output independently; no chat session or tool calls.
smoke,smoke_wall=run(["generate",model,"--chat","--no-think","--prompt","What is seventeen multiplied by twenty-three? Reply with only the number.","-n","32","--json"],"arithmetic-smoke")
print("Arithmetic smoke raw response",json.dumps(smoke,ensure_ascii=True),flush=True)
records=[]
def invoke(n,round_no,warm=False):
    suffix=out/f"suffix-{n}.json";suffix.write_text(json.dumps([" "+chr(65+i) for i in range(n)]),encoding="utf-8")
    args=["agents",model,"--prefix",prefix,"--suffixes",suffix,"-n","128","--ignore-eos","--json"]
    g=subprocess.check_output(["nvidia-smi","--query-gpu=memory.free,temperature.gpu,utilization.gpu","--format=csv,noheader,nounits"],text=True).strip()
    assert int(g.split(",")[0])>=8000,"Insufficient free VRAM"
    name=f"blood-{n}-{round_no}"
    j,wall=run(args,name)
    if j.get("prefix_len")!=3072 or j.get("suffix_lens")!=[1]*n or len(j.get("tokens",[]))!=n or any(len(t)!=128 for t in j["tokens"]):raise RuntimeError(f"Invalid shape for {name}")
    step=float(j["step_ms"]);prefill=float(j["prefill_ms"])
    assert step>0 and prefill>0
    row={"agents":n,"round":round_no,"warmup":warm,"prefix_token_count":3072,"suffix_tokens_each":1,"generated_each":128,"step_ms":step,"step_gpu_ms":j.get("step_gpu_ms"),"steps":j.get("steps"),"prefill_ms":prefill,"aggregate_decode_tok_s":n*1000/step,"prefill_tok_s":3072*1000/prefill,"cold_process_wall_s":wall,"gpu_before":g,"prefix_sha256":prefixsha}
    print(json.dumps(row),flush=True)
    if not warm:records.append(row)
for n in (1,3,8,16):
    invoke(n,0,True)
for i in range(1,4):
    for n in ((1,3,8,16) if i%2 else (16,8,3,1)):invoke(n,i)
summary=[{"agents":n,"median_aggregate_decode_tok_s":statistics.median(r["aggregate_decode_tok_s"] for r in records if r["agents"]==n),"median_prefill_ms":statistics.median(r["prefill_ms"] for r in records if r["agents"]==n)} for n in (1,3,8,16)]
receipt={"scope":"engine-only synthetic shared-prefix 3072 tokens, + one distinct suffix per agent; llama.cpp baseline uses random token IDs, no identical logits/workload content claim; not HTTP/TTFT/quality benchmark","prefix_sha256":prefixsha,"arith_smoke":smoke,"records":records,"summary":summary}
(out/"blood-benchmark.json").write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf-8")
print(json.dumps({"summary":summary}),flush=True)
