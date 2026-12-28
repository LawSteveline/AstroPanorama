"""Plate solving and alignment for saved CR2 images and short Live View bursts."""
import json
import math
import os
import sys
import time
import base64
from fractions import Fraction
from pathlib import Path

import cv2
import numpy as np
from astropy.coordinates import EarthLocation
from astropy.time import Time
from astropy import units as u
from astropy.wcs import WCS

from auswertung import camera_basis, axis_correction
from overlay_bild import TARGETS, correct_vector
from schnell import detect, match, preview, refine

INDEX = Path.home().joinpath('startracker/astro/indizes')
VERSION = 2
cv2.setNumThreads(3)


def save(path, data):
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2), encoding='utf-8')
    os.replace(tmp, path)


def emit(**data):
    print(json.dumps(data, allow_nan=False), flush=True)


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def timestamp(meta):
    ms = (meta.get('handy_referenz') or {}).get('zeit_utc_ms')
    if not ms:
        raise ValueError('Handyzeit fehlt in den Aufnahmedaten. Zeit synchronisieren und neu aufnehmen.')
    try:
        seconds = float(Fraction(str(meta['exif']['ExposureTime'])))
    except (ValueError, KeyError, ZeroDivisionError, TypeError):
        seconds = 0.
    return ms/1000 + seconds/2, seconds


def focal_length(meta, default=150):
    value = meta.get('exif', {}).get('FocalLength') or meta.get('brennweite_eingabe_mm')
    return float(str(value or default).split()[0])


def solve_gray(gray, focal, live=False):
    d = detect(gray)
    try:
        s = match(d, INDEX, focal, 24 if live else 240)
    except ValueError:
        if live:
            raise ValueError('Kein stabiles Sternmuster. Kurz stillhalten oder Foto verwenden.')
        # Recover when lens metadata or the entered focal length is wrong.
        from auswertung import solve_field
        s = solve_field(d, INDEX, min_scale=2, max_scale=160, maximum_quads=400,
                        max_sources=100, sip_order=0, positional_noise_pixels=1.3)
    w, count, rms, distortion = refine(d, s, INDEX)
    return dict(breite=d.width, hoehe=d.height, ra=float(w.wcs.crval[0]),
                dec=float(w.wcs.crval[1]), cd=w.wcs.cd.tolist(), sterne=len(d.xy),
                matches=count, rms_px=round(rms,3), radial=distortion, mm=focal)


def photo(path):
    meta_path = path.with_name(path.name[:2]+'_daten.json')
    meta = read(meta_path)
    epoch, seconds = timestamp(meta)
    stamp = [VERSION, path.name, path.stat().st_size, path.stat().st_mtime_ns, meta_path.stat().st_mtime_ns]
    cache = path.with_suffix('.feld.json')
    image = path.with_suffix('.feld.jpg')
    if image.exists() and cache.exists():
        try:
            f = read(cache)
            if f.get('quelle') == stamp:
                return f
        except (OSError, ValueError):
            pass
    start = time.monotonic()
    gray = preview(path)
    f = solve_gray(gray, focal_length(meta))
    f.update(datei=path.name, bildgruppe=path.parent.name, quelle=stamp, epoch=epoch,
             belichtung_s=seconds, sollwinkel_grad=meta.get('sollwinkel_grad'),
             motorimpulse=meta.get('motorimpulse_seit_start'),
             sekunden=round(time.monotonic()-start,3))
    tmp = path.with_suffix('.tmp.jpg')
    if not cv2.imwrite(str(tmp), gray, [cv2.IMWRITE_JPEG_QUALITY,92]):
        raise IOError('Bild konnte nicht gespeichert werden')
    os.replace(tmp, image)
    save(cache,f)
    return f


def wcs_of(f):
    w = WCS(naxis=2)
    w.wcs.crpix = [(f['breite']+1)/2,(f['hoehe']+1)/2]
    w.wcs.crval = [f['ra'], f['dec']]
    w.wcs.cd = np.array(f['cd'])
    w.wcs.ctype = ['RA---TAN','DEC--TAN']
    return w


def pose(f, coords):
    site = EarthLocation.from_geodetic(coords['laenge']*u.deg,coords['breite']*u.deg)
    instant = Time(f['epoch'], format='unix', scale='utc')
    basis = camera_basis(wcs_of(f),f['breite'],f['hoehe'],instant,site)
    f.update(zeit_utc=instant.isot+'Z',alt=float(np.rad2deg(np.arcsin(basis[2,2]))),
             az=float(np.rad2deg(np.arctan2(basis[1,2],basis[0,2]))%360))
    return basis


def axis_from_poses(bases, lat):
    # A rotation of the fixed camera around the shaft leaves one common direction
    # invariant. Use the complete orientation, including roll, in the local frame.
    pole = np.array([math.cos(math.radians(lat)),0.,math.sin(math.radians(lat))])
    if lat < 0:
        pole = -pole
    axes, angles = [], []
    for first, last in zip(bases,bases[1:]):
        rotation = last @ first.T
        if np.linalg.det(rotation)<.99:
            raise ValueError('Bildorientierung hat gewechselt')
        v = cv2.Rodrigues(rotation)[0].ravel()
        angle = float(np.degrees(np.linalg.norm(v)))
        if not 1.0 <= angle <= 90:
            raise ValueError('Ungeeigneter Drehwinkel. Drei unterschiedliche Achsstellungen aufnehmen.')
        angles.append(angle)
        axes.append(v/np.linalg.norm(v))
    spread = float(np.degrees(np.arccos(np.clip(axes[0]@axes[1],-1,1))))
    if spread>2:
        raise ValueError(f'Drehachsen weichen um {spread:.2f}° voneinander ab. Montierung und Bilder prüfen.')
    axis = np.average(axes,axis=0,weights=np.square(angles))
    axis /= np.linalg.norm(axis)
    if axis@pole < 0:
        axis = -axis
    return axis, angles, spread


def mark(f, vector):
    # Camera basis columns are right, up and forward; display rows grow down.
    x,y,z = vector
    sep = float(np.degrees(np.arctan2(np.hypot(x,y),z)))
    focal_px = 180/math.pi/np.sqrt(abs(np.linalg.det(f['cd'])))
    dx,dy = focal_px*x/f['breite'], -focal_px*y/f['hoehe']
    if z>0:
        dx,dy = dx/z,dy/z
        if abs(dx)<.65 and abs(dy)<.65:
            # Invert the measured radial distortion near the sensor.
            u0,v0=dx,dy
            for _ in range(4):
                factor=1+f['radial']*4*(dx*dx+(dy*f['hoehe']/f['breite'])**2)
                dx,dy=u0/factor,v0/factor
    elif np.hypot(dx,dy)>1e-8:
        dx,dy=np.array([dx,dy])/np.hypot(dx,dy)
    else:
        return dict(x=None,y=None,sichtbar=False,abstand_grad=sep)
    return dict(x=float(.5+dx), y=float(.5+dy), sichtbar=bool(z>0 and abs(dx)<=.5 and abs(dy)<=.5),
                abstand_grad=sep)


def annotate(f, model, basis=None):
    coords = model['standort']
    if basis is None:
        basis=pose(f,coords)
    correction=axis_correction(basis@model['axis_camera'],coords['breite'])
    da=correction['alt_korrektur']*(1 if coords['breite']>=0 else -1)
    goal=correct_vector(basis[:,2],da,correction['az_korrektur'])
    points={'polar':mark(f,basis.T@goal)}
    # Sky directions in the tangent frame stay meaningful outside the image,
    # including the opposite hemisphere where a TAN projection is undefined.
    ra,dec=np.deg2rad([f['ra'],f['dec']])
    east=np.array([-np.sin(ra),np.cos(ra),0])
    c=np.array([np.cos(ra)*np.cos(dec),np.sin(ra)*np.cos(dec),np.sin(dec)])
    tangent=np.column_stack((east,np.cross(c,east)))
    cd=np.array(f['cd'])
    directions=tangent@cd/np.sqrt(abs(np.linalg.det(cd)))
    for key,pos in TARGETS.items():
        a,b=np.deg2rad(pos)
        v=np.array([np.cos(a)*np.cos(b),np.sin(a)*np.cos(b),np.sin(b)])
        points[key]=mark(f, [*(v@directions), v@c])
    return dict(bild=f['datei'],bildgruppe=f.get('bildgruppe'),gruppe=model['gruppe'],
                zeit_utc=f['zeit_utc'],punkte=points,korrektur=correction,
                matches=f['matches'],rms_px=f['rms_px'],sekunden=f['sekunden'])


def group(path, lat, lon):
    files=sorted(path.glob('*.CR2'))
    if len(files)!=3:
        raise ValueError('Genau drei Fotos erforderlich')
    meta=read(path/'01_daten.json')
    phone=meta.get('handy_referenz') or {}
    if phone.get('breite') is not None and phone.get('laenge') is not None:
        lat,lon=phone['breite'],phone['laenge']
    coords=dict(breite=lat,laenge=lon)
    frames=[]; bases=[]
    for i,p in enumerate(files,1):
        emit(stage=f'Bild {i}/3 · Sterne und Katalog')
        f=photo(p)
        if frames and f['epoch']<=frames[-1]['epoch']:
            raise ValueError('Aufnahmezeiten sind nicht aufsteigend')
        if frames and abs(f['mm']/frames[0]['mm']-1)>.02:
            raise ValueError('Brennweite innerhalb der Reihe geändert')
        bases.append(pose(f,coords))
        frames.append(f)
    axis,angles,spread=axis_from_poses(bases,lat)
    warn='Belichtungsmitte geschätzt. Kamera und Stativ bis zur Nachkontrolle fest montiert lassen.'
    if spread>.5:
        warn=f'Achsen streuen um {spread:.2f}°. Kalibrierung prüfen. '+warn
    model=dict(version=VERSION,gruppe=path.name,standort=coords,bilder=frames,
               korrektur=axis_correction(axis,lat),axis_camera=(bases[-1].T@axis).tolist(),
               referenz=files[-1].name,drehungen=angles,streuung_grad=spread,warnung=warn)
    model['markierungen']=[annotate(f,model,b) for f,b in zip(frames,bases)]
    save(path/'polmodell.json',model)
    return model


def single(path,model):
    f=photo(path)
    point=annotate(f,model)
    return dict(gruppe=model['gruppe'],bild=f,korrektur=point['korrektur'],
                markierungen=[point],warnung='Nur bei unveränderter Kameramontage und gleichem Standort gültig.')


def peaks(im):
    """Return up to twelve spatially separated peaks for frame registration."""
    smooth=cv2.blur(im,(3,3))
    _,maxv,_,(x,y)=cv2.minMaxLoc(smooth)
    _,mask=cv2.threshold(smooth,max(29,maxv*.15),255,cv2.THRESH_BINARY)
    count=cv2.countNonZero(mask)
    if count==0 or count>5000:return np.array([[x,y]])
    pts=cv2.findNonZero(mask).reshape(-1,2)
    v=smooth[pts[:,1],pts[:,0]]
    idx=np.argsort(-v)
    found=[]
    while len(idx) and len(found)<12:
        p=pts[idx[0]]
        found.append(p)
        idx=idx[np.sum((pts[idx]-p)**2,axis=1)>13**2]
    return np.array(found)


def align(images):
    """Require three different peak pairs to agree on a translation."""
    mid=images[4]
    origin=peaks(mid)
    total=mid.astype(np.uint16)
    n=1
    moves=0
    h,w=mid.shape
    for i,im in enumerate(images):
        if i==4:continue
        targets=peaks(im)
        delta=(origin[:,None]-targets).reshape(-1,2)
        delta=delta[np.max(abs(delta),axis=1)<=140]
        if len(delta)<3:continue
        # Peak spacing exceeds the vote radius, so no peak can vote twice.
        near=np.sum((delta[:,None]-delta)**2,axis=2)<=3**2
        vote=near.sum(axis=1)
        if vote.max()<3:continue
        dx,dy=np.rint(np.median(delta[near[vote.argmax()]],axis=0)).astype(int)
        moves+=abs(dx)+abs(dy)
        # Edges outside the common frame contribute zero, without wraparound.
        x1,x2=max(0,dx),min(w,w+dx)
        y1,y2=max(0,dy),min(h,h+dy)
        total[y1:y2,x1:x2]+=im[y1-dy:y2-dy,x1-dx:x2-dx]
        n+=1
    if n==1:return mid,n,moves
    return (total//n).astype(np.uint8),n,moves


def combined(images):
    """Align moving stars to frame 5, use the unshifted mean for quiet scenes."""
    if len(images)!=10 or any(im.shape!=images[0].shape for im in images):
        raise ValueError('Livebild unvollständig oder Auflösung gewechselt')
    mid=images[4]
    avg=np.mean(images,axis=0,dtype=np.float32).astype(np.uint8)
    # A strong drop of the brightest star in the mean indicates motion blur.
    if avg.max()>=.74*float(mid.max()):
        return avg,10,False
    adjusted,n,movement=align(images)
    return adjusted,n,bool(movement)


def burst(frames):
    images=[]
    for data in frames:
        a=cv2.imdecode(np.frombuffer(data,np.uint8),cv2.IMREAD_GRAYSCALE)
        if a is None:
            raise ValueError('Livebild unvollständig')
        images.append(a)
    return combined(images)


def live(gray,epoch,model):
    t=time.monotonic()
    f=solve_gray(gray,model['bilder'][-1].get('mm',150),True)
    f.update(epoch=epoch,datei='live.jpg',sekunden=0)
    result=annotate(f,model)
    result['sekunden']=round(time.monotonic()-t,3)
    return result


def execute(args):
    mode,path,*rest=args
    path=Path(path)
    if mode=='gruppe':
        return group(path,*rest)
    model=read(Path(rest[0]))
    if mode=='einzel':
        return single(path,model)
    if mode in ('live','video'):
        start=time.monotonic()
        if mode=='live':
            gray,used,aligned=burst([f.read_bytes() for f in sorted(path.glob('*.jpg'))])
            epoch=rest[1]
        else:
            timestamps=read(path/'zeiten.json')
            offsets=timestamps['sekunden_pro_bild']
            anchor=timestamps.get('start_utc_ms')
            if not anchor:
                anchor=read(path/'zeitanker.json')['start_utc_ms']
            idx=int(rest[1])
            if idx<0 or idx+10>len(offsets):
                raise ValueError('Videoende erreicht')
            video=cv2.VideoCapture(str(path/'vorschau.avi'))
            try:
                if not video.set(cv2.CAP_PROP_POS_FRAMES,idx):
                    raise ValueError('Videoposition nicht lesbar')
                images=[]
                for _ in range(10):
                    ok,img=video.read()
                    if not ok:
                        raise ValueError('Videobild nicht lesbar')
                    images.append(cv2.cvtColor(img,cv2.COLOR_BGR2GRAY))
                gray,used,aligned=combined(images)
            finally:
                video.release()
            epoch=anchor/1000+offsets[idx+4]
        # Send exactly the evaluated frame. Stretch only the displayed brightness.
        ok,jpg=cv2.imencode('.jpg',cv2.convertScaleAbs(gray,alpha=3),[cv2.IMWRITE_JPEG_QUALITY,85])
        if not ok:
            raise ValueError('Livebild nicht darstellbar')
        result={'jpeg':base64.b64encode(jpg).decode('ascii'),'frames':used,'stabilisiert':aligned}
        try:
            result['mark']=live(gray,epoch,model)
        except ValueError as exc:
            result['fehler']=str(exc)
        result['dauer']=round(time.monotonic()-start,3)
        return result
    raise ValueError('Unbekannte Aufgabe')


if __name__=='__main__':
    # Load time transformation tables once, while the HTTP server is starting.
    from astropy.coordinates import SkyCoord, AltAz
    try:
        SkyCoord(0*u.deg,0*u.deg).transform_to(AltAz(
            obstime=Time.now(),location=EarthLocation.from_geodetic(0*u.deg,0*u.deg)))
    except Exception:
        pass  # The request still reports errors for its actual epoch and site.
    for line in sys.stdin:
        try:
            emit(result=execute(json.loads(line)))
        except Exception as exc:
            emit(error=str(exc))

