"""Ariadne Productions v0.1: offline rendering, provenance, validation and controlled publishing."""
from __future__ import annotations
import argparse, hashlib, json, math, os, re, shutil, subprocess, sys, tempfile, textwrap, time, wave
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

W,H=720,1280
BRAND="ARIADNE / GAME DESIGN LAB"
ROOT=Path(__file__).resolve().parent
FONT_CANDIDATES=[Path('/usr/share/fonts/truetype/artifacts/inter/Inter_700Bold.ttf'),Path('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'),Path('C:/Windows/Fonts/arialbd.ttf')]
REG_CANDIDATES=[Path('/usr/share/fonts/truetype/artifacts/inter/Inter_400Regular.ttf'),Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'),Path('C:/Windows/Fonts/arial.ttf')]
def font(size,bold=True):
    return ImageFont.truetype(str(next(p for p in (FONT_CANDIDATES if bold else REG_CANDIDATES) if p.is_file())),size)
def read(p): return json.loads(Path(p).read_text(encoding='utf-8'))
def write(p,obj): Path(p).write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(args, cwd=None):
    return subprocess.run([str(x) for x in args],cwd=cwd,check=True,capture_output=True,text=True).stdout
def verify_brief(b):
    if not re.fullmatch(r'[a-z0-9-]{3,64}', b.get('id','')): raise ValueError('invalid ID')
    if b.get('rights') != 'original-illustration': raise ValueError('Only original illustration supported')
    if not isinstance(b.get('title'),str) or not 1 <= len(b['title']) <= 100: raise ValueError('bad title')
    if not isinstance(b.get('description'),str) or len(b['description'])>3000: raise ValueError('bad description')
    if not b.get('provenance'): raise ValueError('missing source/provenance')
    if not 3 <= len(b.get('scenes',[])) <= 8: raise ValueError('need 3–8 scenes')
    for s in b['scenes']:
        for k,lim in [('headline',65),('narration',220),('caption',150)]:
            if not isinstance(s.get(k),str) or not 1<=len(s[k])<=lim: raise ValueError('bad '+k)
        if 'bars' in s:
            if not 1<=len(s['bars'])<=4: raise ValueError('bad bar count')
            for label,val in s['bars']:
                if not isinstance(label,str) or len(label)>24 or not isinstance(val,(int,float)) or not math.isfinite(val) or not 0<=val<=1e6: raise ValueError('bad bar')
    return b
def multiline(d,text,xy,f,color,maxw,spacing=13):
    x,y=xy; words=text.split(); lines=[]; line=''
    for word in words:
        trial=(line+' '+word).strip()
        if d.textlength(trial,font=f)>maxw and line: lines.append(line); line=word
        else: line=trial
        if d.textlength(line,font=f)>maxw: raise ValueError('unwrappable word')
    if line: lines.append(line)
    for line in lines:
        d.text((x,y),line,font=f,fill=color); y+=f.size+spacing
    return y
def card(s,i,n,path):
    im=Image.new('RGB',(W,H),'#091221'); d=ImageDraw.Draw(im)
    for y in range(H):
        d.line((0,y,W,y),fill=(9+int(y/H*9),18+int(y/H*7),33+int(y/H*10)))
    for x in range(35,W,65): d.line((x,150,x,1000),fill='#142638',width=1)
    d.rounded_rectangle((40,68,680,142),17,fill='#152a3c',outline='#2c5367',width=2)
    d.text((62,91),BRAND,font=font(22),fill='#82e4d4')
    d.text((60,185),f'0{i+1} / 0{n}',font=font(27),fill='#83e5d5')
    yy=multiline(d,s['headline'],(60,245),font(65),'#f4f8ff',600,5)
    if yy>550: raise ValueError('headline overflows')
    if s.get('bars'):
        bars=s['bars']; top=max(1,max(v for _,v in bars)); y=yy+50
        for j,(label,v) in enumerate(bars):
            d.text((60,y),label,font=font(30),fill='#e9f4ff')
            d.text((650,y),f'{v:g}',font=font(31),fill='#e9f4ff',anchor='ra')
            d.rounded_rectangle((60,y+47,655,y+75),12,fill='#203b50')
            right=60+round(595*v/top)
            if right>60: d.rounded_rectangle((60,y+47,right,y+75),12,fill=('#45d7c1' if j%2==0 else '#f6b45e'))
            y+=106
        if y>1040: raise ValueError('chart overflows')
    else:
        d.ellipse((216,yy+55,504,yy+343),outline='#42d8c2',width=11)
        d.text((360,yy+175),s.get('symbol','?'),font=font(100),fill='#42d8c2',anchor='mm')
    d.rounded_rectangle((38,990,682,1180),22,fill='#05101d',outline='#284f61',width=2)
    end=multiline(d,s['caption'],(64,1015),font(39),'#f3f7ff',590,7)
    if end>1175: raise ValueError('caption overflows')
    for j in range(n):
        d.rounded_rectangle((60+j*(600//n),1220,60+(j+1)*(600//n)-8,1230),4,fill='#45d7c1' if j<=i else '#274354')
    im.save(path)
def probe(path):
    return json.loads(run(['ffprobe','-v','error','-show_streams','-show_format','-of','json',path]))
def dur(path): return float(probe(path)['format']['duration'])
def render(brief,dest,narrator=None):
    b=verify_brief(read(brief)); target=Path(dest).resolve()/b['id']
    if target.exists(): raise FileExistsError(str(target))
    target.mkdir(parents=True); write(target/'brief.json',b)
    chunks=[]; secs=[]; srt=[]; elapsed=0
    def stamp(secs):
        ms=round(secs*1000); return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
    for i,s in enumerate(b['scenes']):
        tag=f'{i:02}'; card(s,i,len(b['scenes']),target/f'{tag}.png')
        (target/f'{tag}.txt').write_text(s['narration'],encoding='utf-8')
        if narrator is None:
            run(['ffmpeg','-v','error','-f','lavfi','-i',f'flite=textfile={tag}.txt:voice=slt','-ar','48000',f'{tag}.wav'],cwd=target)
        else:
            narrator.synthesize(s['narration'],target/f'{tag}.wav')
        d=math.ceil((dur(target/f'{tag}.wav')+.6)*30)/30
        # original static graphics with timed scenes; no music or outside footage
        run(['ffmpeg','-v','error','-loop','1','-framerate','30','-i',f'{tag}.png','-i',f'{tag}.wav','-af','apad','-t',str(d),'-c:v','libx264','-preset','fast','-crf','21','-pix_fmt','yuv420p','-c:a','aac','-b:a','96k','-ar','48000','-threads','2',f'{tag}.mp4'],cwd=target)
        chunks.append(f"file '{tag}.mp4'"); secs.append(d)
        srt.extend([str(i+1),f'{stamp(elapsed)} --> {stamp(elapsed+d)}',s['narration'],'']); elapsed+=d
    (target/'concat.txt').write_text('\n'.join(chunks)+'\n')
    (target/'captions.srt').write_text('\n'.join(srt),encoding='utf-8')
    run(['ffmpeg','-v','error','-f','concat','-safe','0','-i','concat.txt','-c','copy','-movflags','+faststart','short.mp4'],cwd=target)
    p=probe(target/'short.mp4'); v=next(x for x in p['streams'] if x['codec_type']=='video'); a=next(x for x in p['streams'] if x['codec_type']=='audio')
    if (v['width'],v['height'])!=(W,H) or a['codec_name']!='aac' or not 10<=float(p['format']['duration'])<=60: raise ValueError('output format/duration failure')
    run(['ffmpeg','-v','error','-i',target/'short.mp4','-f','null','-'])
    manifest={'status':'REVIEW_READY','source':b['provenance'],'rights':b['rights'],'duration':float(p['format']['duration']),'dimensions':[W,H],'audio':'ffmpeg flite slt; no music' if narrator is None else 'local neural narration; no music','files':{k:sha(target/k) for k in ['brief.json','short.mp4','captions.srt']},'rendered_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())}
    if narrator is not None: manifest['voice']=narrator.provenance()
    write(target/'manifest.json',manifest); return target
def prepare_upload(folder,config):
    p=Path(folder); b=verify_brief(read(p/'brief.json')); m=read(p/'manifest.json'); c=read(config)
    if m.get('status')!='REVIEW_READY' or not c.get('enabled'): raise ValueError('publishing disabled')
    if c.get('channel_id','')=='' or not re.fullmatch(r'UC[A-Za-z0-9_-]{22}',c['channel_id']): raise ValueError('verified channel ID required')
    if c.get('visibility') not in ('private','unlisted','public'): raise ValueError('explicit visibility required')
    if m.get('files')!={k:sha(p/k) for k in ['brief.json','short.mp4','captions.srt']}: raise ValueError('artifact changed')
    if (p/'upload_receipt.json').exists() or (p/'upload_pending.json').exists(): raise ValueError('existing upload or unresolved attempt; reconcile in YouTube Studio')
    return b,m,c
def atomic_write(path,obj):
    p=Path(path)
    with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=p.parent,delete=False) as f:
        tmp=Path(f.name)
        json.dump(obj,f,ensure_ascii=False,indent=2)
        f.flush(); os.fsync(f.fileno())
    try: os.replace(tmp,p)
    finally: tmp.unlink(missing_ok=True)

def authorized_client(c):
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    token=Path(c['token_file']).expanduser()
    yt=build('youtube','v3',credentials=Credentials.from_authorized_user_file(str(token)),cache_discovery=False)
    obj=yt.channels().list(part='id',mine=True).execute()
    if obj.get('nextPageToken') or [x.get('id') for x in obj.get('items',[])]!=[c['channel_id']]:
        raise ValueError('authorized channel does not uniquely match')
    return yt

def verify_remote(yt,folder):
    """Read only. Keep the pending marker unless the exact upload is verified."""
    p=Path(folder); pending_path=p/'upload_pending.json'; receipt_path=p/'upload_receipt.json'
    if receipt_path.exists(): raise ValueError('receipt already exists; reconcile in Studio')
    pending=read(pending_path); vid=pending.get('video_id')
    if not isinstance(vid,str) or not vid: raise ValueError('unknown video ID; reconcile manually in Studio, do not re-upload')
    if pending.get('files')!={k:sha(p/k) for k in ['brief.json','short.mp4','captions.srt']}:
        raise ValueError('local artifacts changed')
    obj=yt.videos().list(part='snippet,status,processingDetails',id=vid).execute(num_retries=0)
    items=obj.get('items',[])
    if len(items)!=1 or items[0].get('id')!=vid: raise ValueError('remote video not uniquely found; pending retained')
    remote=items[0]; actual_channel=remote.get('snippet',{}).get('channelId')
    status=remote.get('status',{}); privacy=status.get('privacyStatus')
    if actual_channel!=pending['channel'] or privacy!=pending['visibility']:
        raise ValueError('remote channel or visibility mismatch; inspect Studio')
    processing=remote.get('processingDetails',{}).get('processingStatus')
    if processing=='processing':
        return {'status':'PROCESSING','video_id':vid}
    if processing!='succeeded' or status.get('uploadStatus')!='processed':
        raise ValueError('remote processing not verified; pending retained')
    receipt={'status':'REMOTE_VERIFIED','video_id':vid,'channel_id':actual_channel,'visibility':privacy,
             'processing_status':processing,'upload_status':status['uploadStatus'],'files':pending['files'],
             'srt_uploaded':False,'verified_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())}
    atomic_write(receipt_path,receipt)
    pending_path.unlink()
    return receipt

def upload(folder,config):
    p=Path(folder); b,m,c=prepare_upload(p,config)
    from googleapiclient.http import MediaFileUpload
    yt=authorized_client(c)
    pending={'channel':c['channel_id'],'files':m['files'],'visibility':c['visibility']}
    with (p/'upload_pending.json').open('x',encoding='utf-8') as f:
        json.dump(pending,f);f.flush();os.fsync(f.fileno())
    # Pending marker stays if the insert fails or its response is ambiguous.
    response=yt.videos().insert(part='snippet,status',body={'snippet':{'title':b['title'],'description':b['description']+'\n\n#Shorts','categoryId':'20'},'status':{'privacyStatus':c['visibility'],'selfDeclaredMadeForKids':False,'containsSyntheticMedia':False}},media_body=MediaFileUpload(str(p/'short.mp4'),mimetype='video/mp4',resumable=True)).execute(num_retries=0)
    vid=response.get('id')
    if not isinstance(vid,str) or not vid: raise RuntimeError('no video ID; reconcile in Studio')
    pending['video_id']=vid; atomic_write(p/'upload_pending.json',pending)
    return verify_remote(yt,p)

def reconcile(folder,config):
    p=Path(folder); pending=read(p/'upload_pending.json'); c=read(config)
    if pending.get('channel')!=c.get('channel_id') or pending.get('visibility')!=c.get('visibility'):
        raise ValueError('config changed; use original channel and visibility')
    return verify_remote(authorized_client(c),p)
def main():
    ap=argparse.ArgumentParser(); sp=ap.add_subparsers(dest='cmd',required=True)
    a=sp.add_parser('render'); a.add_argument('brief'); a.add_argument('--out',default='out')
    a.add_argument('--voice-model-dir',default=os.environ.get('ARIADNE_VOICE_MODEL_DIR'))
    a.add_argument('--voice',default='heart',choices=['heart','bella','michael','fenrir','puck'])
    a.add_argument('--voice-speed',type=float,default=.97)
    a.add_argument('--legacy-voice',action='store_true',help='Explicitly select old robotic fallback')
    for command in ('upload','reconcile'):
        a=sp.add_parser(command); a.add_argument('folder'); a.add_argument('--config',required=True)
    args=ap.parse_args()
    if args.cmd=='render':
        if args.legacy_voice:
            if args.voice_model_dir: ap.error('choose either neural or legacy voice, not both')
            print(render(args.brief,args.out))
        else:
            if not args.voice_model_dir: ap.error('neural voice requires --voice-model-dir or ARIADNE_VOICE_MODEL_DIR; legacy voice requires --legacy-voice')
            from neural_voice import NeuralNarrator
            narrator=NeuralNarrator(args.voice_model_dir,args.voice,args.voice_speed)
            print(render(args.brief,args.out,narrator))
    elif args.cmd=='upload': print(json.dumps(upload(args.folder,args.config)))
    elif args.cmd=='reconcile': print(json.dumps(reconcile(args.folder,args.config)))
if __name__=='__main__': main()
