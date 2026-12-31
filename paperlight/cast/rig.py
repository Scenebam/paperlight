"""Moves the limbs of a drawn person: each limb is cut out along a polygon, turned about its joint and laid back, with what it covered filled in."""
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).parent; sys.path.insert(0, str(HERE.parent))
import move

UP=1.7
def load(path,halo=False,apart=False):   # apart: keep the pieces that do not touch the figure
    b=cv2.imread(str(path)); b=cv2.resize(b,None,fx=UP,fy=UP,interpolation=cv2.INTER_LANCZOS4); f=b.astype('f4')/255; g=f[...,1]-np.maximum(f[...,0],f[...,2]); back=np.median(g[:6])
    a=np.clip((.62*back-g)/(.42*back),0,1)
    if halo:   # the pale rim drawn round the figure goes too: everything pale that the outside can reach
        pale=((a<.5)|((f.min(2)>.60))).astype('u1'); pale=cv2.erode(pale,np.ones((3,3))); n,l=cv2.connectedComponents(pale); out=(l==l[2,2])&(pale>0); out=cv2.dilate(out.astype('u1'),np.ones((5,5))); a=np.minimum(a,1-cv2.GaussianBlur(out.astype('f4'),(0,0),.9))
    n,l,s,_=cv2.connectedComponentsWithStats((a>.5).astype('u1')); k=1+np.argmax(s[1:,4]); a*=cv2.dilate(((l>0) if apart else (l==k)).astype('f4'),np.ones((3,3)))
    f[...,1]=np.where(cv2.erode(a,np.ones((5,5)))<1,np.minimum(f[...,1],np.maximum(f[...,0],f[...,2])+.02),f[...,1])
    m=int(.10*max(a.shape)); return cv2.copyMakeBorder(np.dstack([f,a]),m,m,m,m,cv2.BORDER_CONSTANT),m
def over(t,b):
    a=t[...,3:]; o=a+b[...,3:]*(1-a); return np.dstack([(t[...,:3]*a+b[...,:3]*b[...,3:]*(1-a))/np.maximum(o,1e-4),o]).clip(0,1)
def turned(q,j,deg,dx=0,dy=0,big=1):
    M=cv2.getRotationMatrix2D(j,deg,big); M[:,2]+=(dx,dy); p=q.copy(); p[...,:3]*=p[...,3:]; p=cv2.warpAffine(p,M,(q.shape[1],q.shape[0]),flags=cv2.INTER_CUBIC).clip(0,1); p[...,:3]/=np.maximum(p[...,3:],1e-3); return p.clip(0,1),M
def rig(q,m,limbs,poses,patch=()):
    """limbs: name -> (polygon, joint, parent, fill, under); back to front. poses: name -> degrees or (degrees,dx,dy)."""
    P=lambda p:(p[0]*UP+m,p[1]*UP+m); h,w=q.shape[:2]; masks={}
    for n,(poly,*_) in limbs.items():
        k=np.zeros((h,w),'u1'); cv2.fillPoly(k,[np.array([P(p) for p in poly]).round().astype('i4')],1); masks[n]=k
    for n in limbs:
        for c in limbs:
            if limbs[c][2]==n: masks[n]=masks[n]&(1-masks[c])
    body=q.copy(); cut=np.zeros((h,w),'u1')
    for n,(poly,j,par,fill,under) in limbs.items():
        keep=np.zeros((h,w),'u1'); par or cv2.circle(keep,tuple(int(v) for v in P(j)),int(fill*UP),1,-1); gone=masks[n]&(1-keep); cut|=gone
    pages={n:v for n,v in limbs.items() if v[4]=='page'}
    body[...,3]*=1-cv2.GaussianBlur(cut.astype('f4'),(0,0),.8)
    if pages:   # it lay on something: that is painted on underneath
        k=np.zeros((h,w),'u1')
        for n in pages: k|=masks[n]
        k=cv2.dilate(k,np.ones((7,7))); f=cv2.inpaint((q[...,:3]*255).astype('u1'),k,7,cv2.INPAINT_TELEA).astype('f4')/255; hull=k.astype('f4')[...,None]; body[...,:3]=body[...,:3]*(1-hull)+f*hull; body[...,3]=np.where(k>0,q[...,3],body[...,3])
    for poly,dx,dy in patch:   # what lay under it is copied from beside it
        k=np.zeros((h,w),'u1'); cv2.fillPoly(k,[np.array([P(p) for p in poly]).round().astype('i4')],1); k=k&cut; e=np.maximum(cv2.GaussianBlur(k.astype('f4'),(0,0),1),k)[...,None]; src=cv2.warpAffine(q,np.float32([[1,0,-dx*UP],[0,1,-dy*UP]]),(w,h)); body=body*(1-e)+src*e
    lay={}
    for n in limbs:
        L=q.copy(); keep=np.zeros((h,w),'u1'); cv2.circle(keep,tuple(int(v) for v in P(limbs[n][1])),int(limbs[n][3]*.8*UP),1,-1); k=masks[n]|(keep if limbs[n][4]!='page' else 0)
        L[...,3]*=cv2.GaussianBlur(k.astype('f4'),(0,0),.8); lay[n]=L
        for c in limbs:
            if limbs[c][2]==n: keep=np.zeros((h,w),'u1'); cv2.circle(keep,tuple(int(v) for v in P(limbs[c][1])),int(limbs[c][3]*UP),1,-1); L[...,3]=np.maximum(L[...,3],q[...,3]*(keep&masks[c]))
    out=[]
    for pose in poses:
        made=body.copy()
        def chain(n,img):
            while n:
                v=pose.get(n,0); v=v if isinstance(v,tuple) else (v,0,0); img=turned(img,P(limbs[n][1]),v[0],v[1]*UP,v[2]*UP,*v[3:])[0]; n=limbs[n][2]
            return img
        for n in limbs:
            L=chain(n,lay[n]); made=over(made,L) if limbs[n][4]=='under' else over(L,made)
        for (c,t,wd,deg,*far) in pose.get('bend',[]):   # far: how many lengths from c it still follows; all the way without
            c,t=np.array(P(c)),np.array(P(t)); y,x=np.mgrid[:h,:w].astype('f4'); L=np.hypot(*(t-c)); d=(t-c)/L; s=(x-c[0])*d[0]+(y-c[1])*d[1]; off=np.abs((x-c[0])*-d[1]+(y-c[1])*d[0]); made=move.bent(made,[(tuple(c),np.radians(deg),move.ease(s/(L*.5))*(1-move.ease((off-wd*UP)/(.3*wd*UP)))*(1-move.ease((s/L-far[0])/.3) if far else 1))])
        if pose.get('all'): made=turned(made,(w/2,h/2),pose['all'][0],pose['all'][1]*UP,pose['all'][2]*UP)[0]
        out.append(made)
    return out
def show(name,ims):
    r=[]
    for i in ims: b=np.full(i.shape[:2]+(3,),(.72,.80,.86),'f4'); r.append((b*(1-i[...,3:])+i[...,:3]*i[...,3:]))
    s=np.hstack(r); s=cv2.resize(s,None,fx=.42,fy=.42,interpolation=cv2.INTER_AREA); cv2.imwrite(name,(s*255).astype('u1'))
