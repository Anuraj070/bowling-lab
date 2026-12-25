"""V5 planar rigid-ball study. Units mm, s, degrees at the input."""
import numpy as np
import argparse
from pathlib import Path
from math import cos,sin,radians
HERE=Path(__file__).resolve().parent
PIVOT=np.array([0.,1320.])
PIN=np.array([56.,71.])
G=np.array([0.,-9810.])
BALL=36.
def rot(a):
    return np.array([[cos(a),sin(a)],[-sin(a),cos(a)]])
def arc(r,a,b,z=0):
    t=np.radians(np.linspace(a,b,int(abs(a-b)/(1 if r==39 else 3))+1))
    return np.c_[r*np.cos(t),z+r*np.sin(t)]
palm=np.array([[-53,66],[26,66],[34,76],[34,94],[-53,94]])
finger=np.vstack(([[-53,97],[-37,97],[-37,119]],arc(39,180,90,130),[[0,182],[-15,182],[-41,169],[-53,149]]))
gate=np.vstack((arc(14,180,360),[[14,39],[24,63],[24,77],[14,87],[-5,87],[-18,72],[-18,45],[-14,27]]))
def shapes(L):
    beam=np.vstack((arc(76,150,390,-L),[41,134-L],[29,-65],arc(29,0,180),[-29,-65],[-41,134-L]))
    return [palm,finger,gate,beam]
import json,base64,itertools
from functools import lru_cache
M=.16
K=.4 # I/(mR²), equivalent uniform sphere
MU=.28
TURF=.32
COR=.56
def J(x):return np.stack((x[...,1],-x[...,0]),axis=-1)
def moment(x,f):return x[...,1]*f[...,0]-x[...,0]*f[...,1]
def rotate(q,r):
    x,z=r
    c,s=np.cos(q),np.sin(q)
    return np.stack([c*x+s*z,c*z-s*x],1)

@lru_cache(maxsize=3)
def bodies(r):
    mesh=json.loads((HERE/'fusion.json').read_text())
    masses=json.loads((HERE/'V7_mass.json').read_text())
    if r!=780:
        mesh[8]=mesh[96 if r==750 else 97]
        masses[8]=json.loads((HERE/f'V4B_{r}_mass.json').read_text())[8]
    result=[]
    for group,origin in [('ARM',[0,1320]),('WRIST',[0,1970]),('GATE',[56,2041])]:
        m=0; mr=np.zeros(2); I=0
        for (name,_,xyz,ids),record in zip(mesh,masses):
            if not (name[4:].startswith(group+'_') or (group=='WRIST' and name[4:].split('_')[0] in ('FINGER','DRIVER','ROD'))):continue
            pts=np.array(xyz).reshape(-1,3)
            pts[:,[0,2]]-=origin
            q=pts[np.array(ids).reshape(-1,3)]*.001
            vol=np.sum(q[:,0]*np.cross(q[:,1],q[:,2]),axis=1)/6
            assert abs(abs(vol.sum())*1e9/record[3]-1)<.05,name
            dm=record[-1]*vol/vol.sum()
            tri=q[:,:,[0,2]]
            mr+=np.sum(dm[:,None]*tri.sum(1),0)/4
            I+=sum(dm*((tri**2).sum((1,2))+(tri.sum(1)**2).sum(1)))/20
            m+=record[-1]
        result.append((m,mr/m,I-np.dot(mr,mr)/m))
    return result

def motions(t,o,w,d):
    def profile(start,dur,sweep):
        u=np.clip((t-start)/dur,0.,1.)
        return radians(sweep)*np.stack([u*u*(3-2*u),6*u*(1-u)/dur,np.where((u>0)&(u<1),6*(1-2*u)/dur**2,0.)],1)
    duration=1.5*radians(125)/o
    centre=.42+duration*.30/.65
    arm=profile(.06,.32,-35)+profile(.42,duration,125)
    arm[:,0]+=radians(-30)
    hand=profile(centre-.09,.24,20 if w==99 else 0)
    hand[:,0]+=radians(-10 if w==99 else w)
    thumb=profile(centre-.06+d*.001,.12,0 if d==999 else 95)
    return [arm,hand,thumb]

def kinematics(t,r,w,o,d):
    joints=motions(t,o,w,d)
    links=np.cumsum(joints,axis=0)
    pt=np.zeros((len(t),2))+PIVOT/1000
    v=np.zeros_like(pt);a=np.zeros_like(pt)
    origins=[];terms=[];vel=[]
    for (mass,cr,I),q,length in zip(bodies(r),links,[[0,(r-130)/1000],PIN/1000,[-.018,.059]]):
        origins.append(pt)
        angle,rate,alpha=q.T
        def state(length):
            e=rotate(angle,length)
            return pt+e,v+J(e)*rate[:,None],a+J(e)*alpha[:,None]-e*rate[:,None]**2
        cm,vc,ac=state(cr)
        terms.append((cm,mass*(ac-G/1000),I*alpha))
        pt,v,a=state(length)
        vel.append(np.linalg.norm(v,axis=1))
    tor=np.zeros((len(t),3))
    for i,origin in enumerate(origins):
        for cm,F,T in terms[i:]:
            tor[:,i]+=T+moment(cm-origin,F)
    return joints,links,origins,tor,vel

def solve(r=780,w=99,o=5.035,d=0,dt=.00025):
    t=np.arange(0,2.8,dt)
    joints,links,origins,tor,vel=kinematics(t,r,w,o,d)
    W,H=origins[1]*1000,origins[2]*1000
    mats=[]
    for q in links:
        c,s=np.cos(q[:,0]),np.sin(q[:,0])
        mats.append(np.stack([c,s,-s,c],1).reshape(-1,2,2))
    A,B,C=mats
    # Approximate the secondary finger pivot by a commanded withdrawal
    # linked to the gate followed by a damped return.
    angle=-links[2][:,0]+links[1][:,0]
    phase=np.maximum(t-(.42+1.5*radians(125)/o*.30/.65+d*.001+.22),0.)
    thetaF=angle*(11/95)*(1+28*phase)*np.exp(-28*phase)
    speedF=np.gradient(thetaF,dt)
    F=W+rotate(links[1][:,0],[-46,104])
    xq=links[1][:,0]+thetaF
    D=np.stack([np.cos(xq),np.sin(xq),-np.sin(xq),np.cos(xq)],1).reshape(-1,2,2)
    polys=shapes(r-130)
    groups=np.repeat(np.arange(4),[len(p) for p in polys])
    rr=np.array([BALL,np.sqrt(BALL**2-10**2),BALL,BALL])[groups]
    start=np.vstack(polys)
    seg=np.vstack([np.roll(p,-1,axis=0)-p for p in polys])
    inv=1/(seg*seg).sum(1)
    x=W[0]+130*B[0,:,1];v=np.zeros(2);spin=theta=0.
    ball=np.zeros((len(t),6))
    last=-1;impacts=[];contact=np.zeros((len(t),2));floor=np.zeros_like(contact)
    for i,now in enumerate(t):
        if i:
            acc=G
            if x[0]>850:
                u=v*.001
                acc=G+1000*.5*1.2*np.pi*.036**2/M*(-.45*np.linalg.norm(u)*u+.6*.036*spin*J(u))
            x=x+dt*(v+.5*dt*acc);v=v+dt*acc;theta+=spin*dt
        if x[1]<BALL:
            # Resolve the impact within this step, then integrate its remainder.
            h=(np.sqrt(v[1]**2+19620*(x[1]-BALL))+v[1])/-9810
            x=x-h*v+.5*h*h*G;v=v-h*G;theta-=spin*h
            if impacts:
                ball[i]=[*x,*v,spin,theta];t[i]-=h;break
            pre=v.copy()
            dz=-(1+COR)*v[1]
            dx=np.clip(-(v[0]-BALL*spin)/(1+1/K),-TURF*dz,TURF*dz)
            spin-=dx/(K*BALL);v=v+[dx,dz]
            floor[i]=M*(v-pre)*.001/dt
            impacts.append((i,now-h,x[0],*pre,*v))
            x=x+h*v+.5*h*h*G;v=v+h*G;theta+=spin*h
        if not impacts and (np.linalg.norm(x-W[i])<340 or np.linalg.norm(x-PIVOT)<r):
            for iteration in range(18):
                local=np.array([(x-W[i])@B[i],(x-H[i])@C[i],(x-F[i])@D[i]+[-46,104],(x-W[i])@A[i]])
                u=local[[0,2,1,3]][groups]-start
                y=u-np.clip((u*seg).sum(1)*inv,0,1)[:,None]*seg
                dist=np.sqrt((y*y).sum(1));pen=rr-dist;k=pen.argmax()
                if pen[k]<=1e-7:break
                g=groups[k];link=(1,1,2,0)[g]
                n=(D[i] if g==1 else mats[link][i])@(y[k]/dist[k]);tang=np.array([n[1],-n[0]])
                x+=pen[k]*n;cp=x-rr[k]*n
                surface=sum(joints[j][i,1]*(cp-origins[j][i]*1000) for j in range(link+1))
                if g==1:surface+=speedF[i]*(cp-F[i])
                rel=v-np.array([surface[1],-surface[0]])-spin*rr[k]*tang
                dvn=max(0.,-np.dot(rel,n))
                dvt=np.clip(-np.dot(rel,tang)/(1+rr[k]**2/(K*BALL**2)),-MU*dvn,MU*dvn)
                dv=dvn*n+dvt*tang;v+=dv;spin-=rr[k]*dvt/(K*BALL**2)
                force=M*dv*.001/dt
                for j in range(link+1):tor[i,j]+=moment(cp*.001-origins[j][i],force)
                contact[i]+=force;last=i
            else:raise ValueError(('contact',r,w,o,d,now))
        ball[i]=[*x,*v,spin,theta]
        if d==999 and now>=1.65:break
    assert (d==999)==(not impacts),(r,w,o,d)
    if not impacts:assert np.linalg.norm(x-W[i])<185
    j=last if impacts else -1
    b=impacts[0][0] if impacts else -1
    ix=np.unique([*range(0,i,round(.008/dt)),i]+([j,b-1,b] if impacts else []))
    def avg(y):
        h=round(.006/dt)
        a=np.maximum(1,ix-h+1);z=np.minimum(i+1,ix+h+1)
        cum=np.vstack([np.zeros(y.shape[1]),np.cumsum(y[:i+1],0)])
        return (cum[z]-cum[a])/(z-a)[:,None]
    grip=avg(contact);ground=avg(floor);net=grip+ground+M*G/1000
    mask=ball[ix,0]>850
    u=ball[ix[mask],2:4]*.001
    net[mask]+=.5*1.2*np.pi*.036**2*(-.45*np.linalg.norm(u,axis=1)[:,None]*u+.6*.036*ball[ix[mask],4,None]*J(u))
    T=avg(tor)
    arm,hand,gate=[q[ix] for q in joints]
    p=ball[ix]
    data=np.c_[t[ix],p[:,:2],p[:,2:4]/1000,np.degrees(arm[:,0]),np.degrees(gate[:,0]),net/M,
        np.degrees(hand[:,0]),p[:,4:],arm[:,1:],hand[:,1:],gate[:,1:],T,grip,ground,
        np.sum(T*np.c_[arm[:,1],hand[:,1],gate[:,1]],axis=1),np.stack(vel,1)[ix],np.degrees(thetaF[ix])]
    assert np.isfinite(data).all() and np.all(np.diff(data[:,0])>0)
    if impacts:
        _,bt,bx,ux,uz,vx,vz=impacts[0]
        assert abs(vz+COR*uz)<.001 and np.isclose(x[1],36)
    return [int(np.searchsorted(ix,j)) if impacts else -1,int(np.searchsorted(ix,b)) if impacts else -1,data]
def job(case):
    j,b,a=solve(*case)
    return ','.join(map(str,case)),[j,b,base64.b64encode(a.astype('<f4').tobytes()).decode()]
if __name__=='__main__':
    from multiprocessing import Pool
    combos=list(itertools.product([750,780,800],[-10,0,10,99],[4,5.035,6,7],[-60,0,60,120,999]))
    with Pool(4) as pool:out=dict(pool.imap_unordered(job,combos))
    (HERE/'runs.json').write_text(json.dumps(out,sort_keys=True))
    print(len(out),'cases')
