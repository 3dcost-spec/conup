#!/usr/bin/env python3
import argparse, csv, json, math, os, re, subprocess, tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

VIDEO_EXT={'.mp4','.mov','.mkv','.webm','.avi'}

def natural_key(p): return [int(x) if x.isdigit() else x.lower() for x in re.split(r'(\d+)',str(p))]
def collect(vs):
    out=[]
    for v in vs:
        p=Path(v)
        out += [x for x in p.iterdir() if x.suffix.lower() in VIDEO_EXT] if p.is_dir() else [p]
    return sorted(out,key=natural_key)
def duration(p):
    r=subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','default=nw=1:nk=1',str(p)],capture_output=True,text=True)
    return float(r.stdout.strip())
def timeline(vs):
    acc=0; tl=[]
    for p in vs:
        d=duration(p); tl.append((p,acc,d)); acc+=d
    return tl,acc
def locate(tl,g):
    for i,(p,s,d) in enumerate(tl):
        if g < s+d or i==len(tl)-1: return p,max(0,min(g-s,d-.05))
def tc(sec):
    sec=max(0,int(round(sec))); h,r=divmod(sec,3600); m,s=divmod(r,60); return f'{h}h{m:02d}m{s:02d}s'
def grab(v,t,dst):
    r=subprocess.run(['ffmpeg','-loglevel','error','-ss',f'{t:.3f}','-i',str(v),'-frames:v','1','-q:v','2',str(dst),'-y'])
    return r.returncode==0 and dst.exists()
def metrics(path):
    im=Image.open(path).convert('RGB'); im.thumbnail((640,640)); a=np.asarray(im,dtype=np.float32)
    gray=.299*a[:,:,0]+.587*a[:,:,1]+.114*a[:,:,2]
    from numpy.lib.stride_tricks import sliding_window_view
    k=np.array([[0,1,0],[1,-4,1],[0,1,0]],dtype=np.float32)
    w=sliding_window_view(gray,(3,3)); sharp=float(((w*k).sum((-1,-2))).var())
    mean=float(gray.mean()); dark=float((gray<25).mean()); bright=float((gray>245).mean())
    exposure=max(0.0,1.0-abs(mean-128)/128-dark-bright)
    return sharp,exposure

def dhash(path):
    im=Image.open(path).convert('L').resize((9,8)); a=np.asarray(im); return (a[:,1:]>a[:,:-1]).flatten()
def hd(a,b): return int(np.count_nonzero(a!=b))
def safe(s): return re.sub(r'[\\/:*?"<>|]+','_',str(s)).strip()[:50]
def sheet(images,dest,title):
    thumbs=[]
    for row in images:
        im=Image.open(row['file']).convert('RGB'); im.thumbnail((360,220)); thumbs.append((im.copy(),row))
    cols=3; cellw,cellh=380,270; rows=math.ceil(len(thumbs)/cols)
    canvas=Image.new('RGB',(cols*cellw,max(1,rows)*cellh+45),'white'); dr=ImageDraw.Draw(canvas)
    dr.text((10,10),title,fill='black')
    for i,(im,row) in enumerate(thumbs):
        x=(i%cols)*cellw+10; y=(i//cols)*cellh+45
        canvas.paste(im,(x,y)); dr.text((x,y+225),f"#{i+1} {row['timecode']}  Q={row['quality']:.2f}",fill='black')
    canvas.save(dest,quality=92)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--anchors',required=True); ap.add_argument('--videos',nargs='+',required=True); ap.add_argument('--out',required=True)
    ap.add_argument('--pre',type=float,default=5); ap.add_argument('--post',type=float,default=12); ap.add_argument('--step',type=float,default=1)
    ap.add_argument('--candidates',type=int,default=12); ap.add_argument('--item',type=int); ap.add_argument('--center',type=float); ap.add_argument('--reextract',action='store_true')
    args=ap.parse_args(); out=Path(args.out); (out/'candidates').mkdir(parents=True,exist_ok=True); (out/'contact_sheets').mkdir(exist_ok=True)
    vids=collect(args.videos); tl,total=timeline(vids); data=json.loads(Path(args.anchors).read_text(encoding='utf-8'))
    items=[x for x in data['items'] if args.item is None or int(x['item_no'])==args.item]
    rows=[]
    for it in items:
        no=int(it['item_no']); mentions=it.get('mentions',[])
        if not mentions: continue
        centers=[args.center] if args.center is not None else [m['seconds'] for m in mentions[:3]]
        raw=[]; idir=out/'candidates'/f'{no:03d}'; idir.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory() as td:
            idx=0
            for center in centers:
                t=center-args.pre
                while t<=center+args.post+1e-9:
                    if 0<=t<=total:
                        vp,ls=locate(tl,t); tmp=Path(td)/f'{idx:04d}.jpg'; idx+=1
                        if grab(vp,ls,tmp):
                            sh,ex=metrics(tmp); raw.append({'gsec':t,'timecode':tc(t),'sharp':sh,'exposure':ex,'tmp':tmp,'hash':dhash(tmp)})
                    t+=args.step
            if not raw: continue
            svals=np.array([r['sharp'] for r in raw]); lo,hi=np.percentile(svals,[10,90]) if len(raw)>2 else (svals.min(),svals.max()+1)
            for r in raw:
                sn=max(0,min(1,(r['sharp']-lo)/(hi-lo+1e-6))); r['quality']=.72*sn+.28*r['exposure']
            raw.sort(key=lambda r:r['quality'],reverse=True)
            kept=[]
            for r in raw:
                if all(hd(r['hash'],k['hash'])>=7 or abs(r['gsec']-k['gsec'])>=3 for k in kept): kept.append(r)
                if len(kept)>=args.candidates: break
            kept.sort(key=lambda r:r['gsec'])
            display=[]
            for j,r in enumerate(kept,1):
                fn=idir/f'{no:03d}_{j:02d}_{r["timecode"]}.jpg'; os.replace(r['tmp'],fn); r['file']=str(fn); display.append(r)
                rows.append({'item_no':no,'item_name':it.get('item_name',''),'location':it.get('item_location',''),'candidate_no':j,'timecode':r['timecode'],'gsec':round(r['gsec'],2),'sharp':round(r['sharp'],1),'exposure':round(r['exposure'],3),'quality':round(r['quality'],3),'file':str(fn.relative_to(out))})
            sheet(display,out/'contact_sheets'/f'{no:03d}_contact.jpg',f"{no}. {it.get('item_name','')} / {it.get('item_location','')}")
    with open(out/'00_후보프레임.csv','w',newline='',encoding='utf-8-sig') as f:
        fields=['item_no','item_name','location','candidate_no','timecode','gsec','sharp','exposure','quality','file']; w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(rows)
    review=out/'00_리뷰결과.csv'
    if not review.exists() or not args.reextract:
        grouped={}
        for r in rows: grouped.setdefault(r['item_no'],r)
        with open(review,'w',newline='',encoding='utf-8-sig') as f:
            fields=['item_no','item_name','location','verdict','location_gsec','extent_gsec','detail_gsec','measure_gsec','transcript_time','capture_note','recheck_note']; w=csv.DictWriter(f,fieldnames=fields); w.writeheader()
            for no,r in sorted(grouped.items()): w.writerow({'item_no':no,'item_name':r['item_name'],'location':r['location'],'verdict':'','transcript_time':'','capture_note':'','recheck_note':''})
    print(f'후보 {len(rows)}장, 연락시트 {len(set(r["item_no"] for r in rows))}개 생성: {out}')
if __name__=='__main__': main()
