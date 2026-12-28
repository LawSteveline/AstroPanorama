import FreeCAD as App,Part,MeshPart
from pathlib import Path
V=App.Vector
out=Path('Ausgabe')
out.mkdir(exist_ok=True)
def write(s,n):
    assert s.isValid() and len(s.Solids)==1
    mesh=MeshPart.meshFromShape(Shape=s,LinearDeflection=.03,AngularDeflection=.12,Relative=False)
    assert mesh.isSolid()
    mesh.write(str(out/(n+'.stl')))
    s.exportStep(str(out/(n+'.step')))
    print(n,s.Volume,mesh.CountFacets,mesh.isSolid())
# Base interface only. 0.3 clearance each side, front shortened by .35.
a=Part.makeBox(11.4,17.3,7,V(-5.7,.35,0))
for point,direction in [(V(0,-1,3),V(0,1,0)),(V(0,13,-1),V(0,0,1))]:
    a=a.cut(Part.makeCylinder(1.8,9,point,direction))
write(a,'01_HD_Fusslehre')
# U-shaped bench dock for loose lower trunnion with two 16 mm bearings.
s=Part.makeBox(56,24,4,V(-28,-12,0))
for x in (-16.2,16.2):
    p=V(x-2,0,14)
    b=Part.makeBox(3.6,23,13,V(x-1.8,-11.5,4))
    b=b.cut(Part.makeCylinder(8.3,4,p,V(1,0,0))).cut(Part.makeBox(4,16.6,8,V(x-2,-8.3,14)))
    s=s.fuse(b)
s=s.cut(Part.makeBox(7,9,10,V(-3.5,4.7,-1))).removeSplitter()
for x in (-16.2,16.2):
    nominal=Part.makeCylinder(8,5,V(x-2.5,0,14),V(1,0,0))
    assert nominal.common(s).Volume<1e-6
write(s,'02_Ablage_Spindel')

