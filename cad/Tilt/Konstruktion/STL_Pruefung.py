from pathlib import Path
import numpy as np
from collections import Counter
out=Path('Tilt')
for p in sorted((out/'Druck').glob('*.stl')):
    f=np.fromfile(p,offset=84,dtype='3f4,(3,3)f4,u2')['f1'].astype(float)
    uv,idx=np.unique(f.reshape(-1,3),axis=0,return_inverse=True)
    t=idx.reshape(-1,3)
    edges=np.column_stack((idx.ravel(),np.roll(t,-1,axis=1).ravel()))
    c=Counter(map(tuple,edges))
    err=sum(1 for (a,b),v in c.items() if a==b or v!=1 or c.get((b,a),0)!=1)
    cross=np.cross(f[:,1]-f[:,0],f[:,2]-f[:,0])
    vol=(cross*f[:,0]).sum()/6
    neg=(np.linalg.norm(cross,axis=1)<1e-10).sum()
    print(p.stem,len(f),'wrong edges',err,'flat',neg,'vol',round(vol,1),'zmin',round(uv[:,2].min(),4),'dims',np.round(np.ptp(uv,axis=0),2))
    assert err==neg==0 and vol>0 and uv[:,2].min()>-.01
print('OK')
