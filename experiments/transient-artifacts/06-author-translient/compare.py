"""Paired known-position benchmark on Arara stage-02 stamps, using upstream z_statistic."""
import importlib.util
import inspect
import json
import os
from pathlib import Path
import subprocess
import sys

import numpy as np

base, upstream = map(lambda x: Path(x).resolve(), sys.argv[1:3])
base = base / 'experiments/transient-artifacts/02-separate-flux-motion'

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

a = load('arara_stage02', base / 'followup.py')
u = load('author_translient', upstream / 'utils.py')
original = a.scores
center = a.C
width = a.N

def motion_channels(r, n, p, s):
    zx, zy = u.z_statistic(r, n, p, p, s, 1.2*s)
    return np.stack((zx, zy))

def standardizer(p, s):
    impulse = np.zeros_like(p)
    impulse[center, center] = 1
    h = motion_channels(np.zeros_like(p), impulse, p, s).reshape(2, -1)
    cov = (s*s + (1.2*s)**2) * (h @ h.T)
    return np.linalg.cholesky(cov)

p = a.profile(np.zeros(1), np.zeros(1), 1.4)[0].reshape(width, width)
q = a.profile(np.array([.3]), np.array([-.2]), 1.4)[0].reshape(width, width)
z = np.zeros_like(p)
assert np.max(abs(motion_channels(100*p, 100*p, p, 1))) == 0
assert np.linalg.norm(motion_channels(100*p, 155*p, p, 1)[:,center,center]) < 1e-8
mv = motion_channels(100*p, 100*q, p, 1)
assert np.linalg.norm(mv[:,center,center]) > .1
swap = u.z_statistic(100*q, 100*p, p, p, 1.2, 1)
assert np.allclose(np.stack(swap), -mv, atol=1e-10)
# Validate impulse-derived covariance against exact response at the chosen output pixel.
response = []
for i in range(width * width):
    inp = z.copy()
    inp.flat[i] = 1
    response.append(motion_channels(z, inp, p, 1)[:,center,center])
response = np.asarray(response)
L = standardizer(p, 1)
assert np.allclose(L @ L.T, (1+1.2**2)*response.T@response, atol=1e-12, rtol=1e-11)

def scores(r, n, w, s):
    old = original(r,n,w,s)
    p = a.profile(np.zeros(1), np.zeros(1), w)[0].reshape(width,width)
    L = standardizer(p,s)
    z = np.array([motion_channels(x.reshape(width,width), y.reshape(width,width), p, s)[:,center,center] for x,y in zip(r,n)])
    m = np.linalg.norm(np.linalg.solve(L, z.T), axis=0)
    ans = np.column_stack((old[:,0], old[:,2], old[:,3], m))
    assert np.isfinite(ans).all()
    return ans

a.scores = scores
cal = a.make(45405)
# Existing known-position Arara generator, same patches and same trial seeds.
# Brightness negative controls: null and shift; motion: null and flux.
th = np.r_[a.cutoff(cal, ('null','shift'), slice(0,2)), a.cutoff(cal, ('null','flux'), slice(2,4))]
assert all(np.all((cal[k][:,:2]>th[:2]).sum(axis=0)<=24) for k in ('null','shift'))
assert all(np.all((cal[k][:,2:]>th[2:]).sum(axis=0)<=24) for k in ('null','flux'))

def summarize(d):
    rng=np.random.default_rng(132061)
    out={}
    for k, v in d.items():
        hit=v>th
        diff=hit[:,3].astype(int)-hit[:,2]
        p=[np.mean(diff==i) for i in (-1,0,1)]
        bt=rng.multinomial(len(v),p,10000)
        out[k]={'n':len(v),'counts':hit.sum(axis=0).tolist(),
                'paired_motion_delta_95pct':np.quantile((bt[:,2]-bt[:,0])/len(v),[.025,.975]).tolist(),
                'both_arara_flux_and_fit_motion':int((hit[:,1]&hit[:,2]).sum()),
                'both_arara_flux_and_translient':int((hit[:,1]&hit[:,3]).sum())}
    return out

def sha(path):
    return subprocess.check_output(['git','-C',str(path),'rev-parse','HEAD'],text=True).strip()
print(json.dumps({'numpy':np.__version__,'arara':sha(base),'upstream':sha(upstream),
                  'controls_passed':5,
                  'columns':['arara_matched_filter_flux','arara_fit_flux','arara_fit_motion','author_translient_z_motion'],
                  'thresholds':th.tolist(),'calibration':summarize(cal),
                  'white_holdout':summarize(a.make(45406)),'correlated_holdout':summarize(a.make(45407,True))},indent=2))
