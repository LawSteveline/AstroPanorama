"""Synthetic mount geometry, time and field projection. No hardware needed."""
import math
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'polausrichtung'))
from feldanalyse import axis_from_poses, mark, timestamp, annotate, combined
from overlay_bild import correct_vector

lat = 48.91
def pointing(alt, az):
    a,z = np.deg2rad([alt,az])
    return np.array([np.cos(a)*np.cos(z),np.cos(a)*np.sin(z),np.sin(a)])

axis = pointing(51.5, 358.)
base = cv2.Rodrigues(np.array([.25,-.9,.45]))[0]
mount = [cv2.Rodrigues(axis*math.radians(a))[0]@base for a in (0,-5,-10)]
solved, angles, spread = axis_from_poses(mount, lat)
assert np.allclose(angles, [5,5]) and spread<1e-4
assert np.allclose(solved, axis)
f = dict(cd=[[-.01,0],[0,.01]], breite=1200, hoehe=800, radial=0,
         ra=45.,dec=-15.,datei='test',zeit_utc='',matches=80,rms_px=.3,sekunden=.1)
model = dict(axis_camera=mount[-1].T@solved,gruppe='test',standort={'breite':lat})
for basis in mount:
    label = annotate(f,model,basis)
    c = label['korrektur']
    assert np.allclose([c['alt_korrektur'],c['az_korrektur']], [lat-51.5,2])
    fixed = np.column_stack([correct_vector(v,lat-51.5,2) for v in basis.T])
    assert np.allclose(fixed@model['axis_camera'],pointing(lat,0))
    p = annotate(f,model,fixed)['punkte']['polar']
    assert p['sichtbar'] and np.allclose([p['x'],p['y']],[.5,.5])
for bad in ([base]*3,[mount[0],mount[1],mount[0]]):
    try:
        axis_from_poses(bad,lat)
    except ValueError:
        pass
    else:
        raise AssertionError('Stationary or inconsistent movement accepted')
assert timestamp({'handy_referenz':{'zeit_utc_ms':100000},'exif':{'ExposureTime':'1/4'}})==(100.125,.25)
p=mark(f,[.2,.1,1])
assert not p['sichtbar'] and p['x']>1 and p['y']<0
p=mark(f,[-.1,-.1,-.9])
assert not p['sichtbar'] and p['x']<.5 and p['y']>.5
assert mark(f,[0,0,-1])['x'] is None
print('OK: rotation, correction, time reference and off-frame arrows')

stars=np.zeros((220,330),np.uint8)
for pt in [(62,50),(138,57),(100,137),(243,95),(190,178)]:
    cv2.circle(stars,pt,2,210,-1)
stationary,used,aligned=combined([stars]*10)
assert np.array_equal(stationary,stars) and used==10 and not aligned
shifted=[np.roll(stars,(i-4)*5,axis=1) for i in range(10)]
stack,used,aligned=combined(shifted)
assert aligned and used==10 and np.array_equal(stack,stars)
print('OK: motion compensation, quiet frames and center timestamps')

