"""Arara covariance pilot: estimate correlations on blank images only."""
import numpy as np, json

N=32; C=N//2; M=3600; TARGET=.01
Y,X=np.mgrid[:N,:N].reshape(2,-1)-C

CLASSES=('null','flux','shift','mixed')

def psf(x,y,w):
    dx=X-x[:,None]; dy=Y-y[:,None]
    p=np.exp(-(dx**2+dy**2)/(2*w*w))
    return p/p.sum(1,keepdims=True),dx,dy

def noise(rng,m,a,orientation):
    u=rng.normal(size=(m,N,N))
    if not a: return u
    axes=(2,) if orientation=='horizontal' else (1,2)
    return (u+a*np.roll(u,(1,)*len(axes),axis=axes))/np.hypot(1,a)

def whitening(blank):
    # Average the periodogram over independent source-free samples.
    spectrum=(abs(np.fft.fft2(blank,axes=(1,2)))**2).mean(0)
    spectrum/=spectrum.mean()
    return 1/np.sqrt(np.maximum(spectrum,.05))

def transform(v,g):
    if g is None: return v
    q=v.reshape(-1,N,N)
    return np.fft.ifft2(np.fft.fft2(q,axes=(1,2))*g,axes=(1,2)).real.reshape(v.shape)

def fit(images,w,s,g):
    imgs=transform(images,g)
    x=np.zeros(len(imgs)); y=x.copy()
    for i in range(5):
        p,dx,dy=psf(x,y,w)
        t=transform(p,g); u=transform(p*dx/w**2,g); v=transform(p*dy/w**2,g)
        norm=(t*t).sum(1)
        a=(t*imgs).sum(1)/norm
        r=imgs-a[:,None]*t
        # Project positional derivatives off the amplitude template.
        u-=t*((t*u).sum(1)/norm)[:,None]
        v-=t*((t*v).sum(1)/norm)[:,None]
        if i==4: break
        xu=(u*u).sum(1); yv=(v*v).sum(1); xy=(u*v).sum(1)
        det=np.maximum(xu*yv-xy**2,1e-15)
        ru=(r*u).sum(1); rv=(r*v).sum(1)
        divisor=np.where(abs(a)>1e-10,a,1e-10)*det
        x+=np.clip((ru*yv-rv*xy)/divisor,-.5,.5)
        y+=np.clip((rv*xu-ru*xy)/divisor,-.5,.5)
    # Invert the full local Fisher matrix; analytic model still needs calibration.
    J=np.stack((t,transform(p*dx/w**2,g)*a[:,None],transform(p*dy/w**2,g)*a[:,None]),axis=2)
    cov=np.linalg.inv(np.einsum('npi,npj->nij',J,J)/s**2+1e-14*np.eye(3))
    return np.column_stack((a,x,y)),cov

def score(r,n,w,s,g):
    a,A=fit(r,w,s,g); b,B=fit(n,w,1.2*s,g); d=b-a; cov=A+B
    flux=abs(d[:,0])/np.sqrt(cov[:,0,0])
    v=d[:,1:]; z=np.linalg.solve(cov[:,1:,1:],v[:,:,None])[:,:,0]
    return np.column_stack((flux,np.sqrt(np.maximum((z*v).sum(1),0))))

def make(seed,a=0.,orientation='horizontal',g=None,kinds=CLASSES):
    rng=np.random.default_rng(seed)
    out={}
    for kind in kinds:
        batch=[]
        for w in (1.05,1.4,1.8):
            for s in (.7,1.3,2.):
                m=M//9; x,y=rng.uniform(-.45,.45,(2,m))
                d=rng.choice([.05,.1,.2,.35,.5],m) if kind in ('shift','mixed') else np.zeros(m)
                angle=rng.uniform(0,2*np.pi,m)
                unit=s*np.hypot(1,1.2)/np.linalg.norm(psf(np.zeros(1),np.zeros(1),w)[0])
                amp=unit*rng.uniform(20,150,m)
                df=unit*rng.uniform(3,12,m)*rng.choice([-1,1],m) if kind in ('flux','mixed') else 0.
                r=amp[:,None]*psf(x,y,w)[0]+s*noise(rng,m,a,orientation).reshape(m,-1)
                n=(amp+df)[:,None]*psf(x+d*np.cos(angle),y+d*np.sin(angle),w)[0]+1.2*s*noise(rng,m,a,orientation).reshape(m,-1)
                un=score(r,n,w,s,None)
                wh=score(r,n,w,s,g) if a else un
                batch.append(np.column_stack((un,wh)))
        out[kind]=np.vstack(batch)
    return out

def wilson(k,n):
    p=k/n; z=1.96; z2=z*z
    a=(p+z2/(2*n))/(1+z2/n)
    b=z*np.sqrt((p*(1-p)+z2/(4*n))/n)/(1+z2/n)
    return [a-b,a+b]

def evaluate(d,t,t2):
    rng=np.random.default_rng(381001)
    result={}
    for k,v in d.items():
        h=v>np.r_[t,t2]
        delta=h[:,2].astype(int)-h[:,0]
        boot=rng.multinomial(len(h),[(delta==-1).mean(),(delta==0).mean(),(delta==1).mean()],size=10000)
        counts=h.sum(0).tolist()
        result[k]=dict(n=len(h),counts=counts,wilson=[wilson(c,len(h)) for c in counts],both=[int((h[:,0]&h[:,1]).sum()),int((h[:,2]&h[:,3]).sum())],flux_diff_ci=np.quantile((boot[:,2]-boot[:,0])/len(h),[.025,.975]).tolist())
    return result


def thresholds(d,cols,target):
    def cut(name,j): return np.sort(d[name][:,j])[-int(M*target)-1]
    i,j=cols
    return [max(cut('null',i),cut('shift',i)),max(cut('null',j),cut('flux',j))]

def lag(u,ax):
    return float((u*np.roll(u,(1,)*len(ax),axis=ax)).mean()/(u*u).mean())

if __name__=='__main__':
    p=psf(np.array([0.]),np.array([0.]),1.4)[0]
    q=psf(np.array([.3]),np.array([-.2]),1.4)[0]
    ctrl=np.random.default_rng(41)
    g=whitening(noise(ctrl,384,.35,'diagonal'))
    for G in (None,g):
        assert score(100*p,150*p,1.4,1.,G)[0,1]<1e-6
        assert score(100*p,100*q,1.4,1.,G)[0,0]<1e-6
    assert np.max(np.abs(transform(p,np.ones((N,N)))-p))<1e-10
    d=make(48201,kinds=('null','flux','shift'))
    t=thresholds(d,(0,1),.006)
    out=dict(numpy=np.__version__,white_thresholds=t,white_calibration=evaluate(d,t,t),splits={})
    for k,sd,a,mode in [('horizontal_055',48211,.55,'horizontal'),('diagonal_035',48221,.35,'diagonal')]:
        blank=noise(np.random.default_rng(sd),384,a,mode)
        g=whitening(blank)
        testblank=noise(np.random.default_rng(sd+1),384,a,mode)
        after=transform(testblank.reshape(-1,N*N),g).reshape(-1,N,N)
        axis=(2,) if mode=='horizontal' else (1,2)
        cal=make(sd+2,a,mode,g,kinds=('null','flux','shift'))
        tmatched=thresholds(cal,(2,3),.006)
        tmatched_raw=thresholds(cal,(0,1),.006)
        ev=make(sd+3,a,mode,g)
        out['splits'][k]=dict(
            lag_before=lag(testblank,axis),lag_after=lag(after,axis),
            matched_thresholds=tmatched,matched_thresholds_raw=tmatched_raw,
            matched_calibration=evaluate(cal,tmatched_raw,tmatched),
            white_transfer=evaluate(ev,t,t),
            matched_calibration_holdout=evaluate(ev,tmatched_raw,tmatched))
        print(k,flush=True)
        with open('result.json','w') as f: json.dump(out,f,indent=2)

