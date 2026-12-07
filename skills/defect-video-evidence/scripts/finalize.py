#!/usr/bin/env python3
import argparse,csv,re,subprocess
from pathlib import Path
VIDEO_EXT={'.mp4','.mov','.mkv','.webm','.avi'}
def natural(p): return [int(x) if x.isdigit() else x.lower() for x in re.split(r'(\d+)',str(p))]
def collect(vs):
 o=[]
 for v in vs:
  p=Path(v); o += [x for x in p.iterdir() if x.suffix.lower() in VIDEO_EXT] if p.is_dir() else [p]
 return sorted(o,key=natural)
def dur(p): return float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','default=nw=1:nk=1',str(p)],capture_output=True,text=True).stdout.strip())
def tl(vs):
 a=0;o=[]
 for p in vs:d=dur(p);o.append((p,a,d));a+=d
 return o
def loc(t,g):
 for i,(p,s,d) in enumerate(t):
  if g<s+d or i==len(t)-1:return p,max(0,min(g-s,d-.05))
def tc(s):
 s=int(round(s));h,r=divmod(s,3600);m,z=divmod(r,60);return f'{h}h{m:02d}m{z:02d}s'
def safe(s): return re.sub(r'[\\/:*?"<>|]+','_',str(s)).strip()[:50]
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--review',required=True);ap.add_argument('--videos',nargs='+',required=True);ap.add_argument('--out',required=True);a=ap.parse_args()
 out=Path(a.out);out.mkdir(parents=True,exist_ok=True);T=tl(collect(a.videos));count=0
 with open(a.review,encoding='utf-8-sig') as f:
  for r in csv.DictReader(f):
   if r.get('verdict') not in ('CONFIRMED','PARTIAL'): continue
   for role,col in [('LOCATION','location_gsec'),('EXTENT','extent_gsec'),('DETAIL','detail_gsec'),('MEASURE','measure_gsec')]:
    if not r.get(col): continue
    g=float(r[col]);v,l=loc(T,g);fn=out/f"{safe(r.get('location',''))}_{int(r['item_no']):03d}_{safe(r.get('item_name',''))}_{role}_{tc(g)}.jpg"
    subprocess.run(['ffmpeg','-loglevel','error','-ss',f'{l:.3f}','-i',str(v),'-frames:v','1','-q:v','2',str(fn),'-y']);count+=1
 print(f'최종 사진 {count}장: {out}')
if __name__=='__main__':main()
