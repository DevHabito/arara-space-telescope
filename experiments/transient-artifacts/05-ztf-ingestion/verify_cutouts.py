"""Geometry/ingestion check for public ZTF cutouts; not a detector benchmark."""
import hashlib
import json
from pathlib import Path
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS

def read(name):
    path = Path(name)
    with fits.open(path) as hdul:
        hdul.verify("exception")
        header = hdul[0].header.copy()
        data = np.array(hdul[0].data)
    wcs = WCS(header).celestial
    assert data.ndim == 2 and wcs.has_celestial
    meta = dict(
        sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        shape_yx=list(data.shape), finite=int(np.isfinite(data).sum()),
        axes=[header["CTYPE1"], header["CTYPE2"]],
        header={key: header[key] for key in (
            "FIELDID", "CCDID", "QID", "FILTER", "INFOBITS", "OBSMJD", "OBSJD", "UTSHUT", "NFRAMES"
        ) if key in header},
    )
    return data, wcs, meta

def map_pixels(src, dest, shape):
    y,x=np.indices(shape, dtype=float)
    ra,dec=src.pixel_to_world_values(x,y)
    u,v=dest.world_to_pixel_values(ra,dec)
    return x,y,u,v

def match(a,b):
    ap,aw,am=a; bp,bw,bm=b
    x,y,u,v=map_pixels(aw,bw,ap.shape)
    good=np.isfinite(u)&np.isfinite(v)&(u>=0)&(u<=bp.shape[1]-1)&(v>=0)&(v<=bp.shape[0]-1)
    return dict(mapped_centers_inside=int(good.sum()), source_pixels=ap.size,
                median_shift_px=float(np.median(np.hypot((u-x)[good],(v-y)[good]))))

def count_masks(science, mask):
    data,ws,_=science; flags,wm,_=mask
    x,y,u,v=map_pixels(ws,wm,data.shape)
    assert np.max(np.hypot(u-x,v-y))<.01 and flags.shape==data.shape
    return int((flags!=0).sum())

first,second=(read(name) for name in ("smoke.fits","second.fits"))
m1,m2=(read(name) for name in ("first-mask.fits","second-mask.fits"))
ref=read("ref.fits")
for k in ("FIELDID","CCDID","QID","FILTER","INFOBITS"):
    assert first[2]["header"][k]==second[2]["header"][k]
assert first[2]["sha256"] != second[2]["sha256"]
obs_keys=set(first[2]["header"]) & set(second[2]["header"]) & {"UTSHUT","OBSMJD","OBSJD"}
assert obs_keys and all(first[2]["header"][k]!=second[2]["header"][k] for k in obs_keys)
result=dict(first=first[2],second=second[2],first_mask=m1[2],second_mask=m2[2],
            reference_geometry_only=ref[2],first_to_second=match(first,second),
            second_to_first=match(second,first),first_to_reference=match(first,ref),
            masked_pixels=[count_masks(first,m1),count_masks(second,m2)])
assert result["first_to_second"]["mapped_centers_inside"] > 2250
assert result["second_to_first"]["mapped_centers_inside"] > 2250
print(json.dumps(result,indent=2))
