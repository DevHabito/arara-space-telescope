"""Equal-PSF specialization of the S and motion filters. Not upstream code."""
import numpy as np

def _flux_hat(r, n, p, sn, sr):
    return np.fft.fft2(n-r)*np.conj(np.fft.fft2(np.fft.ifftshift(p)))/(sn*sn+sr*sr)

def s_statistic(r,n,pr,pn,sr,sn):
    return np.fft.ifft2(_flux_hat(r,n,pr,sn,sr)).real

def z_statistic(r,n,pr,pn,sr,sn):
    h=_flux_hat(r,n,pr,sn,sr)
    fy,fx=np.meshgrid(np.fft.fftfreq(r.shape[0]),np.fft.fftfreq(r.shape[1]),indexing='ij')
    return tuple(np.fft.ifft2(2j*np.pi*f*h).real for f in (fx,fy))
