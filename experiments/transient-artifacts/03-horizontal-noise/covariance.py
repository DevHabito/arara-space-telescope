"""Arara covariance pilot: estimate correlations on blank images only."""
import numpy as np, json

N=32; C=N//2; M=3600; TARGET=.01
Y,X=np.mgrid[:N,:N].reshape(2,-1)-C
F=np.fft.rfftfreq(N)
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
    rho=(blank*np.roll(blank,1,axis=2)).mean()/(blank**2).mean()
    rho=np.clip(rho,-.49,.49)
    a=2*rho/(1+np.sqrt(1-4*rho*rho))
    gain=np.hypot(1,a)/abs(1+a*np.exp(-2j*np.pi*F))
    return float(rho),float(a),gain

def transform(v,g):
    if g is None: return v
    q=v.reshape(-1,N,N)
    return np.fft.irfft(np.fft.rfft(q,axis=2)*g,n=N,axis=2).reshape(v.shape)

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

def make(seed,a=0.,orientation='horizontal'):
    rng=np.random.default_rng(seed)
    if a:
        blank=noise(np.random.default_rng(seed+100),384,a,orientation)
        rho,est,g=whitening(blank)
        verify=transform(noise(np.random.default_rng(seed+200),384,a,orientation).reshape(-1,N*N),g).reshape(-1,N,N)
        remaining=float((verify*np.roll(verify,1,axis=2)).mean()/(verify**2).mean())
    else: rho=est=remaining=0.;g=None
    out={}
    for kind in CLASSES:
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
    return out,dict(horizontal_lag=rho,estimated_ma=est,residual_horizontal_lag=remaining)

def wilson(k,n):
    p=k/n; z=1.96; z2=z*z
    a=(p+z2/(2*n))/(1+z2/n)
    b=z*np.sqrt((p*(1-p)+z2/(4*n))/n)/(1+z2/n)
    return [a-b,a+b]

def evaluate(d,t):
    rng=np.random.default_rng(381001)
    result={}
    for k,v in d.items():
        h=v>np.tile(t,2)
        delta=h[:,2].astype(int)-h[:,0]
        boot=rng.multinomial(len(h),[(delta==-1).mean(),(delta==0).mean(),(delta==1).mean()],size=10000)
        counts=h.sum(0).tolist()
        result[k]=dict(n=len(h),counts=counts,wilson=[wilson(c,len(h)) for c in counts],both=[int((h[:,0]&h[:,1]).sum()),int((h[:,2]&h[:,3]).sum())],flux_diff_ci=np.quantile((boot[:,2]-boot[:,0])/len(h),[.025,.975]).tolist())
    return result

if __name__=='__main__':
    p=psf(np.array([0.]),np.array([0.]),1.4)[0]
    q=psf(np.array([.3]),np.array([-.2]),1.4)[0]
    for gain in (None,whitening(noise(np.random.default_rng(7),384,.35,'horizontal'))[2]):
        assert score(100*p,150*p,1.4,1.,gain)[0,1]<1e-6
        assert score(100*p,100*q,1.4,1.,gain)[0,0]<1e-6
        assert score(100*p,100*q,1.4,1.,gain)[0,1]>1
    idata,_=make(38100)
    cutoff=lambda name,col: np.sort(idata[name][:,col])[-int(M*TARGET)-1]
    t=[max(cutoff('null',0),cutoff('shift',0)),max(cutoff('null',1),cutoff('flux',1))]
    out=dict(numpy=np.__version__,threshold=t,calibration=evaluate(idata,t),splits={})
    for name,seed,a,direction in [('white',38101,0.,'horizontal'),('horizontal_035',38102,.35,'horizontal'),('horizontal_055',38103,.55,'horizontal'),('diagonal_035',38104,.35,'diagonal')]:
        data,est=make(seed,a,direction)
        out['splits'][name]=dict(noise_estimate=est,results=evaluate(data,t))
        print(name,flush=True)
        with open('result.json','w') as f: json.dump(out,f,indent=2)

