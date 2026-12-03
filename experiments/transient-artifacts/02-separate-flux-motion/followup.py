"""Arara follow-up: compare separate flux and motion decisions in synthetic stamps."""
import numpy as np, json
N=32
C=N//2
Y,X=np.mgrid[:N,:N].reshape(2,-1)-C
CLASSES=('null','flux','shift','mixed')
N_PER=2400
ALPHA=.01

def profile(x,y,w):
    dx=X-x[:,None]; dy=Y-y[:,None]
    p=np.exp(-(dx*dx+dy*dy)/(2*w*w))
    p/=p.sum(1,keepdims=True)
    return p,dx,dy

def fit(img,w,noise):
    x=np.zeros(len(img)); y=x.copy()
    for _ in range(6):
        p,dx,dy=profile(x,y,w)
        a=np.sum(img*p,axis=1)/np.sum(p*p,axis=1)
        resid=img-a[:,None]*p
        sx=dx*p*a[:,None]/w**2; sy=dy*p*a[:,None]/w**2
        x+=np.clip(np.sum(resid*sx,1)/np.maximum(np.sum(sx*sx,1),1e-12),-.5,.5)
        y+=np.clip(np.sum(resid*sy,1)/np.maximum(np.sum(sy*sy,1),1e-12),-.5,.5)
    p,dx,dy=profile(x,y,w)
    amp=np.sum(img*p,1)/np.sum(p*p,1)
    sd=noise/np.linalg.norm(p,axis=1)
    sx=noise/np.maximum(np.linalg.norm(dx*p,axis=1)*abs(amp)/w**2,1e-12)
    sy=noise/np.maximum(np.linalg.norm(dy*p,axis=1)*abs(amp)/w**2,1e-12)
    return amp,x,y,sd,sx,sy

def scores(r,n,w,s):
    p=profile(np.zeros(1),np.zeros(1),w)[0].reshape(N,N)
    h=np.fft.fft2((n-r).reshape(-1,N,N))*np.conj(np.fft.fft2(np.fft.ifftshift(p)))
    fy,fx=np.meshgrid(np.fft.fftfreq(N),np.fft.fftfreq(N),indexing='ij')
    m=np.fft.ifft2(h).real
    peak=np.max(abs(m[:,C-2:C+3,C-2:C+3]),axis=(1,2))/(np.linalg.norm(p)*s*np.hypot(1,1.2))
    z=[]
    for f in [fx,fy]:
        k=2j*np.pi*f
        norm=np.linalg.norm(np.fft.ifft2(k*np.fft.fft2(np.fft.ifftshift(p))).real)*s*np.hypot(1,1.2)
        z.append(np.fft.ifft2(h*k).real[:,C,C]/norm)
    A,x,y,sa,sx,sy=fit(r,w,s); B,u,v,sb,su,sv=fit(n,w,1.2*s)
    flux=np.abs(A-B)/np.hypot(sa,sb)
    motion=np.hypot((x-u)/np.hypot(sx,su),(y-v)/np.hypot(sy,sv))
    return np.column_stack([peak,peak-.75*np.hypot(*z),flux,motion])

def make(seed,stress=False):
    rng=np.random.default_rng(seed)
    out={}
    for kind in CLASSES:
        rows=[]
        for w in (1.05,1.4,1.8):
            for s in (.7,1.3,2.):
                g=len(rows)
                m=N_PER//9+int(g<N_PER%9)
                xy=rng.uniform(-.45,.45,(2,m))
                shift=rng.choice([.05,.1,.2,.35,.5],m) if kind in ('shift','mixed') else np.zeros(m)
                angle=rng.uniform(0,2*np.pi,m)
                unit=s*np.hypot(1,1.2)/np.linalg.norm(profile(np.zeros(1),np.zeros(1),w)[0])
                a=unit*rng.uniform(20,150,m)
                d=unit*rng.uniform(3,12,m)*rng.choice([-1,1],m) if kind in ('flux','mixed') else np.zeros(m)
                x,y=xy
                def noise(scale):
                    v=rng.normal(0,scale,(m,N,N))
                    if stress:
                        v=(v+.35*np.roll(v,1,axis=2))/np.hypot(1,.35)
                    return v.reshape(m,-1)
                r=a[:,None]*profile(x,y,w)[0]+noise(s)
                n=(a+d)[:,None]*profile(x+shift*np.cos(angle),y+shift*np.sin(angle),w)[0]+noise(1.2*s)
                rows.append(scores(r,n,w,s))
        out[kind]=np.vstack(rows)
        assert out[kind].shape[0]==N_PER
    return out

def cutoff(d, neg, cols):
    # At most 1% false positives in EACH of the two calibration controls.
    k=int(ALPHA*N_PER)
    return np.maximum(*[np.sort(d[c][:,cols],axis=0)[-k-1] for c in neg])

def report(d,thresholds):
    rng=np.random.default_rng(45408)
    out={}
    for c,s in d.items():
        hit=s>thresholds
        def diff(a,b):
            delta=hit[:,a].astype(int)-hit[:,b].astype(int)
            boot=rng.multinomial(len(delta),[(delta==-1).mean(),(delta==0).mean(),(delta==1).mean()],size=10000)
            return dict(diff=float(delta.mean()),ci=np.quantile((boot[:,2]-boot[:,0])/len(delta),[.025,.975]).tolist())
        out[c]=dict(n=len(s),counts=hit.sum(0).tolist(),both=int((hit[:,2]&hit[:,3]).sum()),flux_only=int((hit[:,2]&~hit[:,3]).sum()),motion_only=int((~hit[:,2]&hit[:,3]).sum()),vs_penalty=diff(2,1),vs_zogy=diff(2,0))
    return out

if __name__=='__main__':
    p=profile(np.zeros(1),np.zeros(1),1.4)[0]
    q=profile(np.array([.3]),np.array([-.2]),1.4)[0]
    a,x,y,*_=fit(100*q,1.4,1.0)
    assert np.allclose([a[0],x[0],y[0]],[100,.3,-.2],atol=1e-6)
    control=[scores(100*p,155*p,1.4,1)[0],scores(100*p,100*q,1.4,1)[0]]
    assert control[0][2]>2 and control[0][3]<1e-6
    assert control[1][2]<1e-6 and control[1][3]>.5
    cal=make(45405)
    th=np.r_[cutoff(cal,('null','shift'),slice(0,3)),cutoff(cal,('null','flux'),slice(3,4))]
    assert all(np.all((cal[k][:,:3]>th[:3]).sum(0)<=24) for k in ('null','shift'))
    assert all((cal[k][:,3]>th[3]).sum()<=24 for k in ('null','flux'))
    print(json.dumps(dict(numpy=np.__version__,thresholds=th.tolist(),columns=['ZOGY','penalty','fit_flux','fit_motion'],calibration=report(cal,th),holdout=report(make(45406),th),correlated_noise=report(make(45407,True),th)),indent=2))

