"""Passmuster zur unbelasteten Montage. Nur Python-Standardbibliothek."""
from pathlib import Path
from collections import Counter
import struct
from math import hypot

def build(height=14.2):
    # U-Kontur, Griff an der Vorderseite. Koordinaten relativ zur Y-Kippachse.
    contour=[(-18,-31),(18,-31),(18,-18),(18,13),(13,13),
             (13,-18),(-13,-18),(-13,13),(-18,13),(-18,-18)]
    faces=[]
    def pt(i,z):
        x,y=contour[i]
        return (x+18,y+31,z)
    for i in range(len(contour)):
        j=(i+1)%len(contour)
        a,b,c,d=pt(i,0),pt(j,0),pt(j,height),pt(i,height)
        faces.extend([(a,b,c),(a,c,d)])
    for tri in [(0,1,2),(0,2,5),(0,5,6),(0,6,9),(2,3,4),(2,4,5),(6,7,8),(6,8,9)]:
        faces.append(tuple(pt(i,height) for i in tri))
        faces.append(tuple(pt(i,0) for i in reversed(tri)))
    edges=Counter((f[i],f[(i+1)%3]) for f in faces for i in range(3))
    assert all(n==1 and edges[b,a]==1 for (a,b),n in edges.items())
    volume=0
    with Path(__file__).with_name('Parkgabel.stl').open('wb') as out:
        out.write(struct.pack('<80sI',b'Tilt - fit test only',len(faces)))
        for a,b,c in faces:
            x,y,z=(v-u for u,v in zip(a,b))
            i,j,k=(v-u for u,v in zip(a,c))
            n=(y*k-z*j,z*i-x*k,x*j-y*i)
            volume+=sum(v*w for v,w in zip(a,n))/6
            out.write(struct.pack('<12fH',*(v/hypot(*n) for v in n),*a,*b,*c,0))
    assert abs(volume-(36*13+2*5*31)*height)<1e-5
    print(len(faces),'Dreiecke, Volumen',volume)

if __name__=='__main__':
    build()
