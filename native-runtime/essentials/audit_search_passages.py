import subprocess,socket,time,urllib.request,urllib.parse,re,json,pathlib,sys,os,hashlib,html,random
sys.stdout.reconfigure(encoding='utf-8')
cases=json.loads("[{\"q\":\"solid changes directly into gas\",\"expected\":[\"Sublimation\",\"Sublimation (physics)\"],\"criterion\":\"Explicitly identifies direct solid-to-gas transition as sublimation, without passing through liquid.\",\"direction\":\"Reverse gas-to-solid treated as wrong direction unless article directly explains both.\",\"set\":\"fresh\"},{\"q\":\"gas changes directly into solid\",\"expected\":[\"Desublimation\",\"Deposition (phase transition)\",\"Deposition (physics)\"],\"criterion\":\"Explicitly identifies direct gas-to-solid transition as deposition/desublimation.\",\"direction\":\"Reverse solid-to-gas treated as wrong direction unless article directly explains both.\",\"set\":\"fresh\"},{\"q\":\"liquid changes into solid\",\"expected\":[\"Freezing\",\"Solidification\"],\"criterion\":\"Explains liquid-to-solid conversion as freezing/solidification.\",\"direction\":\"Melting alone is reverse.\",\"set\":\"fresh\"},{\"q\":\"solid changes into liquid\",\"expected\":[\"Melting\"],\"criterion\":\"Explains solid-to-liquid conversion as melting.\",\"direction\":\"Freezing alone is reverse.\",\"set\":\"fresh\"},{\"q\":\"gas changes into liquid\",\"expected\":[\"Condensation\"],\"criterion\":\"Explains gas/vapour-to-liquid transition as condensation.\",\"direction\":\"Evaporation alone is reverse.\",\"set\":\"fresh\"},{\"q\":\"distance around a circle\",\"expected\":[\"Circumference\"],\"criterion\":\"States circumference is the distance around the circle.\",\"set\":\"fresh\"},{\"q\":\"distance from center of circle to edge\",\"expected\":[\"Radius\"],\"criterion\":\"Defines radius as distance from centre to circumference.\",\"set\":\"fresh\"},{\"q\":\"gas most of the atmosphere\",\"expected\":[\"Nitrogen\",\"Atmosphere of Earth\",\"Earth's atmosphere\"],\"criterion\":\"Specifies nitrogen as largest constituent of Earth's atmosphere, ideally about 78%.\",\"set\":\"fresh\"},{\"q\":\"heat travels through direct contact\",\"expected\":[\"Heat conduction\",\"Thermal conduction\",\"Conduction (heat)\"],\"criterion\":\"Explains heat transfer through contact/conduction rather than radiation or convection.\",\"set\":\"fresh\"},{\"q\":\"how plants lose water through leaves\",\"expected\":[\"Transpiration\"],\"criterion\":\"Explains loss of water vapour from plant leaves/stomata as transpiration.\",\"set\":\"fresh\"},{\"q\":\"rocks formed when lava cools\",\"expected\":[\"Igneous rock\",\"Extrusive rock\",\"Volcanic rock\"],\"criterion\":\"Explicitly explains lava cooling yields igneous/extrusive rocks, or gives an accurate example.\",\"set\":\"fresh\"},{\"q\":\"break down rocks over time\",\"expected\":[\"Weathering\"],\"criterion\":\"Explains decomposition or breakdown of rocks by weathering.\",\"set\":\"fresh\"},{\"q\":\"unit of electrical resistance\",\"expected\":[\"Ohm\"],\"criterion\":\"Explicitly says the ohm is the unit of electrical resistance.\",\"set\":\"fresh\"},{\"q\":\"substance speeds chemical reaction without being consumed\",\"expected\":[\"Catalyst\",\"Catalysis\"],\"criterion\":\"Explains catalysts increase reaction rate without being consumed.\",\"set\":\"fresh\"},{\"q\":\"energy due to motion\",\"expected\":[\"Kinetic energy\"],\"criterion\":\"Defines kinetic energy as energy an object has due to movement.\",\"set\":\"fresh\"},{\"q\":\"zzabsentphraseggxq20261231\",\"expected\":[],\"criterion\":\"No returned results\",\"set\":\"fresh\"},{\"q\":\"amount of matter in an object\",\"expected\":[\"Mass\"],\"criterion\":\"Explicitly distinguishes amount of matter (mass) from weight or density.\",\"set\":\"development\"},{\"q\":\"a machine that converts mechanical energy to electricity\",\"expected\":[\"Electric generator\",\"Generator\"],\"criterion\":\"Directly explains mechanical-to-electrical energy conversion. Scope-limited AC alternator is relevant, not general definition.\",\"set\":\"development\"},{\"q\":\"device measures temperature\",\"expected\":[\"Thermometer\"],\"criterion\":\"Explicitly identifies thermometer as a measuring device.\",\"set\":\"development\"}]")
root=pathlib.Path(sys.argv[1]).resolve()
exe=root/'kiwix'/'kiwix-serve.exe'; book='wikipedia_en-simple_all_mini_2026-09'; zim=root/'knowledge'/(book+'.zim')
with zim.open('rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
assert digest=='a6a56861f8dedca2e2434d921c61c74e552c80310623173b1ec31e80ce1a692e'
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None
op=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
with socket.socket() as s:
    s.bind(('127.0.0.1',0)); port=s.getsockname()[1]
p=subprocess.Popen([str(exe),'--address=127.0.0.1',f'--port={port}',f'--attachToProcess={os.getpid()}','--nodatealiases',str(zim)],cwd=str(exe.parent),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
try:
    for i in range(30):
        if p.poll() is not None: raise Exception('kiwix exited')
        out=subprocess.check_output(['netstat','-ano','-p','tcp'],creationflags=subprocess.CREATE_NO_WINDOW).decode(errors='replace')
        if any(f'127.0.0.1:{port}' in line and 'LISTENING' in line and line.strip().endswith(' '+str(p.pid)) for line in out.splitlines()): break
        time.sleep(.15)
    else: raise Exception('ownership not verified')
    def get(route,limit):
        if p.poll() is not None:raise RuntimeError('owned server exited')
        with op.open(f'http://127.0.0.1:{port}'+route,timeout=8) as resp:
            raw=resp.read(limit+1); assert len(raw)<=limit
            return raw.decode('utf-8')
    def safe(path):
        return bool(path) and len(path)<=1024 and not any(ord(x)<32 or x=='\\' for x in path) and all(x not in ('','.','..') for x in path.split('/'))
    def cleaner(s):
        s=re.sub(r'<(script|style|noscript|svg|iframe)\b[^>]*>[\s\S]*?</\1\s*>','',s,flags=re.I)
        s=re.sub(r'</?(?:p|div|li|tr|h[1-6]|br|section|article|blockquote)\b[^>]*>','\n',s,flags=re.I)
        return re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]*>','',s))).strip()
    rows=[]; passages=[]
    for index,c in enumerate(cases):
        q=c['q']; title=json.loads(get('/suggest?'+urllib.parse.urlencode({'content':book,'term':q,'count':20}),65536))
        th=[(r['value'],r['path']) for r in title if r.get('kind')=='path' and safe(r.get('path','')) and r.get('value')]
        results=th[:5]
        if not results:
            raw=get('/search?'+urllib.parse.urlencode({'content':book,'pattern':q,'pageLength':5}),262144)
            m=re.search(r'<div class="results">\s*<ul>([\s\S]*?)</ul>',raw)
            prefix='/content/'+book+'/'
            if m:
                for href,tt in re.findall(r'<li>\s*<a href="([^"]{1,4096})">\s*([^<]{1,1024})</a>',m.group(1)):
                    href=html.unescape(href);tt=html.unescape(tt).strip()
                    if not href.startswith(prefix):continue
                    encoded=href[len(prefix):]
                    if '?' in encoded or '#' in encoded or '\\' in encoded or re.search(r'%(?![0-9A-Fa-f]{2})',encoded):continue
                    path=urllib.parse.unquote(encoded)
                    if not safe(path) or any(path==x[1] for x in results):continue
                    results.append((tt,path))
                    if len(results)==5:break
        for rank,(title,path) in enumerate(results,1):
            raw=get('/content/'+book+'/'+'/'.join(urllib.parse.quote(x,safe='') for x in path.split('/')),2000000)
            cleaned=cleaner(raw)
            # Lead plus best one or two local sentences by criterion-word coverage. Grader never sees rank.
            words={w.lower() for w in re.findall(r'\b[a-zA-Z]{4,}\b',q+' '+c['criterion'])}
            sentences=re.split(r'(?<=[.!?])\s+',cleaned)
            candidates=sorted([(len(words & set(re.findall(r'\b[a-zA-Z]{4,}\b',s.lower()))),s[:600]) for s in sentences if len(s)>15],reverse=True)
            snippet=cleaned[:550]+' || '+' || '.join(s for score,s in candidates[:2] if score>0)
            uid=hashlib.sha256(f'{index}-{rank}-passage-audit'.encode()).hexdigest()[:10]
            rows.append(dict(id=uid,case=index,rank=rank,title=title,path=path,article_sha256=hashlib.sha256(raw.encode()).hexdigest(),title_exact=title.casefold() in [t.casefold() for t in c['expected']],mode='title' if th else 'body'))
            passages.append(dict(id=uid,case=index,criterion=c['criterion'],direction=c.get('direction',''),passage=snippet[:1250]))
    random.Random(7312).shuffle(passages)
    print(json.dumps(dict(archive_sha256=digest,cases=cases,rows=rows,passages=passages),ensure_ascii=True))
finally:
    if p.poll() is None:p.terminate();p.wait(timeout=5)
