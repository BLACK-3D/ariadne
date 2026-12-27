"""Offline Studio metrics comparison. Use 7-day post-publication cohorts only."""
import argparse,csv,json,math
from collections import defaultdict
from pathlib import Path

def compare(rows):
    groups=defaultdict(list); ids=set()
    for r in rows:
        key=r['video_id'].strip()
        if not key or key in ids: raise ValueError('duplicate or missing video ID')
        ids.add(key)
        if int(r['days_since_publish']) != 7: raise ValueError('need comparable seven-day snapshot')
        n=int(r['engaged_views']); avg=float(r['average_view_seconds']); duration=float(r['duration_seconds'])
        if n<0 or not math.isfinite(avg) or not math.isfinite(duration) or duration<=0 or avg<0: raise ValueError('invalid metric')
        if n>0: groups[r['topic']].append((n,avg/duration))
    results=[]
    for topic,values in groups.items():
        # Clip-level average balances topics rather than allowing one viral clip to dominate.
        retention=sum(x[1] for x in values)/len(values)
        results.append({'topic':topic,'video_count':len(values),'engaged_views':sum(x[0] for x in values),'mean_per_video_view_fraction':round(retention,4),'eligible_for_comparison':len(values)>=5 and sum(x[0] for x in values)>=500})
    return sorted(results,key=lambda x:(x['eligible_for_comparison'],x['mean_per_video_view_fraction']),reverse=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('csv');a=p.parse_args()
    with open(a.csv,newline='',encoding='utf-8-sig') as f: print(json.dumps(compare(list(csv.DictReader(f))),indent=2))
