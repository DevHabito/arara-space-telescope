import numpy as np, json, hashlib
from equal_psf import z_statistic, s_statistic
from pathlib import Path
N=32
C=N//2
Y,X=np.mgrid[:N,:N]
X=X-C; Y=Y-C
CLASSES=['null','flux','shift','mixed']
def psf(x,y,w):
    p=np.exp(-((X-x)**2+(Y-y)**2)/(2*w*w))
    return p/p.sum()
def maps(r,n,p,s):
    return s_statistic(r,n,p,p,s,1.2*s), *z_statistic(r,n,p,p,s,1.2*s)
cache={}
for w in [1.05,1.4,1.8]:
    p=psf(0,0,w)
    d=np.zeros_like(p); d[C,C]=1
    resp=maps(np.zeros_like(d),d,p,1)
    scales=np.array([np.linalg.norm(a)*np.hypot(1,1.2) for a in resp])
    assert np.min(scales)>0
    # Noiseless positive control anchoring both response maps.
    f=maps(30*p,60*p,p,1)
    q=maps(100*p,100*psf(.2,0,w),p,1)
    assert np.unravel_index(np.argmax(f[0]),p.shape)==(C,C)
    assert np.linalg.norm([a[C,C] for a in f[1:]]) < 1e-8
    assert abs(q[1][C,C])>1e-4 and abs(q[2][C,C])<1e-8
    cache[w]=(p,scales)
def generate(seed,n_each):
    rng=np.random.default_rng(seed)
    out={}
    for kind in CLASSES:
        rows=[]
        for j in range(n_each):
            w=rng.choice([1.05,1.4,1.8]); s=rng.choice([.7,1.3,2.])
            p,sd=cache[w]
            x,y=rng.uniform(-.45,.45,2)
            shift=rng.choice([.05,.1,.2,.35,.5]) if kind in ('shift','mixed') else 0.
            theta=rng.uniform(0,2*np.pi)
            unit=s*np.hypot(1,1.2)/np.linalg.norm(p)
            flux=rng.uniform(20,150)*unit
            change=rng.uniform(3,12)*unit*rng.choice([-1,1]) if kind in ('flux','mixed') else 0.
            r=flux*psf(x,y,w)+rng.normal(0,s,p.shape)
            n=(flux+change)*psf(x+shift*np.cos(theta),y+shift*np.sin(theta),w)+rng.normal(0,1.2*s,p.shape)
            m,zx,zy=maps(r,n,p,s)
            peak=np.max(np.abs(m[C-2:C+3,C-2:C+3]))/(sd[0]*s)
            z=np.hypot(zx[C,C]/(sd[1]*s),zy[C,C]/(sd[2]*s))
            rows.append([peak,peak-.75*z,shift])
        out[kind]=np.array(rows)
    return out
cal=generate(34101,2400)
thresholds=np.sort(cal['flux'][:,:2],axis=0)[240]
assert ((cal['flux'][:,:2]>=thresholds).mean(0)==.9).all()
hold=generate(34102,2400)
rng=np.random.default_rng(34103)
def metrics(v):
    called=v[:,:2]>=thresholds
    diff=called[:,1].astype(int)-called[:,0].astype(int)
    boot=rng.multinomial(len(diff),[(diff==-1).mean(),(diff==0).mean(),(diff==1).mean()],size=10000)
    return dict(n=len(v),counts=called.sum(0).tolist(),rates=called.mean(0).tolist(),diff=float(diff.mean()),ci=np.quantile((boot[:,2]-boot[:,0])/len(diff),[.025,.975]).tolist())
report=dict(thresholds=thresholds.tolist(),by_class={k:metrics(v) for k,v in hold.items()},by_shift={str(d):metrics(hold['shift'][hold['shift'][:,2]==d]) for d in (.05,.1,.2,.35,.5)},numpy=np.__version__,equal_psf_sha256=hashlib.sha256(Path('equal_psf.py').read_bytes()).hexdigest())
print(json.dumps(report,indent=2))

