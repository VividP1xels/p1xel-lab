"""Wretched Jerald: the artist's own poses, only cleaned of stray specks, lined up
by the shoes and given a squash-and-settle. The drawings themselves are not redrawn."""
import os
import numpy as np
from PIL import Image
from scipy import ndimage
ART=os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),"aethos-private","art"); K=.62; W,H,FX,FY=760,760,330,730
def load(n):
    im=Image.open(f"{ART}/{n}.webp").convert("RGBA"); a=np.array(im)
    lab,c=ndimage.label(a[...,3]>40)
    sz=np.bincount(lab.ravel()); keep=sz>=25; keep[0]=False
    a[~keep[lab]]=0
    im=Image.fromarray(a); im=im.crop(im.getbbox())
    pm=np.array(im).astype(np.float32); pm[...,:3]*=pm[...,3:]/255           # no dark fringe when shrinking
    r=Image.fromarray(pm.astype(np.uint8)).resize((round(im.width*K),round(im.height*K)),Image.LANCZOS)
    b=np.array(r).astype(np.float32); al=np.maximum(b[...,3:],1); b[...,:3]=np.minimum(255,b[...,:3]*255/al)
    im=Image.fromarray(b.astype(np.uint8)); a=np.array(im)[int(im.height*.93):,:,3]
    xs=np.where(a.max(0)>40)[0]
    return im,(xs[0]+xs[-1])/2
def place(p,sx=1,sy=1):
    im,mid=p; w,h=round(im.width*sx),round(im.height*sy)
    c=Image.new("RGBA",(W,H)); c.alpha_composite(im.resize((w,h),Image.BICUBIC),(round(FX-mid*sx),FY-h)); return c
def frames():
    P={k:load(n) for k,n in dict(idle=9,left=15,down=20,up=19,right=18,bruised=12,grin=17).items()}
    A={}
    for k in ("idle","bruised","grin"): A[k]=[place(P[k],1+s,1-s) for s in (.035,.02,.005,-.008,-.012,-.008,0)]
    for k in ("left","down","up","right"):
        s0=-1 if k=="up" else 1
        A[k]=[place(P[k],1+s0*s,1-s0*s) for s in (.05,-.03,.012,-.005,0)]
    return A,P
def build(png,xml,icon):
    A,P=frames(); fr=[(f"{k}{i:04d}",im) for k,v in A.items() for i,im in enumerate(v)]
    x=y=rh=0; pos=[]
    for n,im in fr:
        bb=im.getbbox(); w,h=bb[2]-bb[0],bb[3]-bb[1]
        if x+w>4096: x,y,rh=0,y+rh+2,0
        pos.append((n,im.crop(bb),bb,x,y)); x+=w+2; rh=max(rh,h)
    S=Image.new("RGBA",(4096,y+rh)); X=['<?xml version="1.0" encoding="utf-8"?>',f'<TextureAtlas imagePath="{os.path.basename(png)}">']
    for n,im,bb,x,y in pos:
        S.paste(im,(x,y)); X.append(f'\t<SubTexture name="{n}" x="{x}" y="{y}" width="{im.width}" height="{im.height}" frameX="{-bb[0]}" frameY="{-bb[1]}" frameWidth="{W}" frameHeight="{H}"/>')
    S.save(png,optimize=True); open(xml,"w").write("\n".join(X+["</TextureAtlas>"]))
    ic=Image.new("RGBA",(300,150))                     # his own head: normal, then bruised when losing
    for i,k in enumerate(("idle","bruised")):
        h=P[k][0]; h=h.crop((int(h.width*.2),0,int(h.width*.83),int(h.height*.41))); h.thumbnail((146,146),Image.LANCZOS)
        ic.alpha_composite(h,(i*150+(150-h.width)//2,(150-h.height)//2))
    ic.save(icon)
