"""Shared analysis for full-frame Canon previews and MJPEG frames."""
from functools import lru_cache
from pathlib import Path
import cv2
import numpy as np
import rawpy
from astropy.io import fits
from astropy.wcs import WCS
from auswertung import Detections, solve_field


def preview(path):
    if Path(path).suffix.lower() == '.cr2':
        with rawpy.imread(str(path)) as raw:
            thumb = raw.extract_thumb()
            if thumb.format != rawpy.ThumbFormat.JPEG:
                raise ValueError('Keine JPEG-Vorschau in der CR2')
            return cv2.imdecode(np.frombuffer(thumb.data, np.uint8), cv2.IMREAD_REDUCED_GRAYSCALE_4)
    return cv2.imdecode(np.fromfile(str(path), np.uint8), cv2.IMREAD_GRAYSCALE)


def detect(gray):
    if gray is None:
        raise ValueError('Vorschau nicht lesbar')
    h,w = gray.shape
    signal = cv2.subtract(gray, cv2.blur(gray,(21,21)))
    sample = signal[::5,::5]
    limit = max(4, int(np.percentile(sample,99.5)))
    _, binary = cv2.threshold(signal,limit,255,cv2.THRESH_BINARY)
    count,labels,stats,centers = cv2.connectedComponentsWithStats(binary,8)
    valid = np.flatnonzero((stats[:,4]>=2)&(stats[:,4]<=170)&(stats[:,2]<=20)&(stats[:,3]<=20))
    if len(valid) < 6:
        raise ValueError('Zu wenige Sternkandidaten')
    # Sum signal for all components without a Python loop over noise pixels.
    yy,xx=np.nonzero(binary)
    ids=labels[yy,xx]
    weights=signal[yy,xx].astype(float)
    flux=np.bincount(ids,weights,minlength=count)
    best=valid[np.argsort(-flux[valid])[:200]]
    x=np.bincount(ids,weights*xx,minlength=count)[best]/flux[best]
    y=np.bincount(ids,weights*yy,minlength=count)[best]/flux[best]
    return Detections(np.column_stack((x,y)),flux[best],w,h,gray)


def match(d, directory, focal=150, limit=900):
    scale=206264.806*36/(float(focal)*d.width)
    return solve_field(d, directory, min_scale=.83*scale, max_scale=1.17*scale,
                       max_sources=100, maximum_quads=limit, sip_order=0,
                       positional_noise_pixels=1.3)


@lru_cache(maxsize=1)
def catalog(directory):
    """Local 4111 star table, used for a second, denser correspondence check."""
    with fits.open(Path(directory)/'index-4111.fits') as hd:
        table=next(h for h in hd if h.header.get('TTYPE1')=='kdtree_data_stars')
        limits=next(h for h in hd if h.header.get('TTYPE1')=='kdtree_range_stars')
        bounds=np.frombuffer(limits.data.tobytes(),'<f8')
        xyz=np.frombuffer(table.data.tobytes(),'<u4').reshape(-1,3)/bounds[6]+bounds[:3]
        if not np.allclose((xyz*xyz).sum(axis=1),1.,atol=1e-6):
            raise ValueError('Sternkatalog 4111 hat ein unbekanntes Format')
        return xyz


def refine(d, solution, directory):
    """Fit pointing, roll, plate scale and radial distortion about the sensor center."""
    seed=solution.wcs
    center=np.array([(d.width+1)/2,(d.height+1)/2])
    ra,dec=np.deg2rad(seed.all_pix2world([center],1)[0])
    cd=np.deg2rad(seed.pixel_scale_matrix)
    parity=np.sign(np.linalg.det(cd))
    xy=np.column_stack((d.xy[:,0]+1,d.height-d.xy[:,1]))-center
    xy[:,1]*=parity
    cd[:,1]*=parity
    r2=np.sum(xy**2,axis=1)/(d.width/2)**2
    distortion=0.
    stars=catalog(str(directory))
    for step,gate in enumerate((8.,4.,2.,1.5)):
        c=np.array([np.cos(ra)*np.cos(dec),np.sin(ra)*np.cos(dec),np.sin(dec)])
        east=np.array([-np.sin(ra),np.cos(ra),0])
        basis=np.column_stack((east,np.cross(c,east)))
        if not step:
            stars=stars[stars@c>np.cos(0.7*d.width*np.linalg.norm(cd[:,0]))]
        uv=(stars@basis)/(stars@c)[:,None]
        # Match in pixels. Keep one measurement per catalog star.
        predicted=uv@np.linalg.inv(cd).T
        measured=xy*(1+distortion*r2[:,None])
        if len(predicted)<8 or len(predicted)>15000:
            raise ValueError('Ungeeigneter Katalogausschnitt')
        distances=(measured[:,0,None]-predicted[:,0])**2+(measured[:,1,None]-predicted[:,1])**2
        near=distances.argmin(axis=1)
        err=distances[np.arange(len(near)),near]
        ids=np.argsort(err)
        ids=ids[err[ids]<gate**2]
        ids=ids[np.unique(near[ids],return_index=True)[1]]
        if len(ids)<8 or np.ptp(xy[ids,0])<d.width*.23 or np.ptp(xy[ids,1])<d.height*.23:
            raise ValueError('Zu wenige verteilte Katalogtreffer. Ruhig halten und Fokus prüfen.')
        x,y=xy[ids].T
        z=np.zeros_like(x); o=z+1
        # Tangent-plane offsets, similarity coefficients, radial scale term.
        u,v=(xy[ids]@cd.T*r2[ids,None]).T
        design=np.vstack((np.column_stack((o,z,x,-y,u)),np.column_stack((z,o,y,x,v))))
        target=uv[near[ids]].T.ravel()
        dx,dy,a,b,k=np.linalg.lstsq(design,target,rcond=None)[0]
        cd=np.array([[a,-b],[b,a]])
        distortion=np.clip(k,-.03,.03)
        new=c+dx*east+dy*basis[:,1]
        ra,dec=np.arctan2(new[1],new[0]),np.arctan2(new[2],np.hypot(*new[:2]))
    rms=float(np.sqrt(err[ids].mean()))
    if not np.isfinite(rms) or rms>1.1:
        raise ValueError('Zu große Abweichung im Sternabgleich')
    w=WCS(naxis=2)
    w.wcs.crval=[np.rad2deg(ra)%360,np.rad2deg(dec)]
    w.wcs.crpix=center
    cd[:,1]*=parity
    w.wcs.cd=np.rad2deg(cd)
    w.wcs.ctype=['RA---TAN','DEC--TAN']
    return w, len(ids), rms, float(distortion)
