# -*- coding: utf-8 -*-
"""Panorama-Tilt für OG Star Tracker. In FreeCADCmd aus dem CAD-Ordner ausführen.
Koordinaten in mm, Null auf der roten Auflage, Blick der Kamera in +Y.
Rekonstruktion der Neuteile. Referenzteile aus dem STEP-Export vom 25.12.2026.
"""
import FreeCAD as App, Part, MeshPart, Import
import math, os, json
from pathlib import Path
from math import sin,cos,pi,sqrt,asin,atan2,hypot,radians,degrees
from FreeCAD import Vector as V, Rotation as R, Placement as P
ROOT=Path.cwd()
out=ROOT/'Tilt'
work=ROOT/'_work'
for d in (out/'CAD',out/'Druck',work/'mesh',work/'parts'):d.mkdir(exist_ok=True,parents=True)
log=open(work/'build.txt','w',encoding='utf8')
def note(*a):print(*a,file=log,flush=True)
# Hauptmaße – nach Änderung Freigang, Schraubenlängen und Toleranzen prüfen
H=128.0               # Kippachse über roter Planfläche
DROP=75.0             # Kippachse über Auflage
L=80.0                # Lichte Weite links von der optischen Achse
D=94.0                # Lichte Weite rechts
SEAT=16.10            # Sitz 625
BELT=122.0
A=-L-38.0             # linke Turm-Innenfläche
B=D+14.0              # rechte Turm-Innenfläche
PL=H-DROP
Y0=0
X,Y,Z,O=V(1,0,0),V(0,1,0),V(0,0,1),V()
def distance(n,m):
    delta=(m-n)/pi
    c=(BELT-n-m)/2
    for _ in range(14):
        a=asin(delta/c)
        c-=(2*c*cos(a)+n+m+2*delta*a-BELT)/(2*cos(a))
    note('Stufe',n,m,c,'Umschlingung klein',180-2*degrees(a),'Eingriff',n*(.5-a/pi))
    return c
c1=distance(16,48)
c2=distance(18,46)
J=H-c2
M=J-c1
note('Hoehen',H,J,M,PL)
def read(p):
    s=Part.Shape()
    s.read(str(p))
    return s
def box(a,b,c,d,e,f):
    return Part.makeBox(b-a,d-c,f-e,V(a,c,e))
def cyl(r,a,b,y=0,z=0):
    return Part.makeCylinder(r,b-a,V(a,y,z),X)
def vz(r,a,b,x=0,y=0):
    return Part.makeCylinder(r,b-a,V(x,y,a))
def move(s,v=O,rot=None):
    s=s.copy()
    s.Placement=P(v,rot or R()).multiply(s.Placement)
    return s
def spun(s,ang):
    return move(move(s,V(0,0,-H)),V(0,0,H),R(X,ang))
def prism(vertices,vec):
    return Part.Face(Part.makePolygon(vertices+[vertices[0]])).extrude(vec)
def yz(a,b,pts):
    return prism([V(a,y,z) for y,z in pts],X*(b-a))
def xy(a,b,pts):
    return prism([V(x,y,a) for x,y in pts],Z*(b-a))
def hexagon(af,phi=0):
    return [(af/sqrt(3)*cos(i*pi/3+phi),af/sqrt(3)*sin(i*pi/3+phi)) for i in range(6)]
def hex_x(af,x1,x2,y,z,phi=0):
    return yz(x1,x2,[(a+y,b+z) for a,b in hexagon(af,phi)])
def hex_z(af,z1,z2,x,y,phi=0):
    return xy(z1,z2,[(a+x,b+y) for a,b in hexagon(af,phi)])
def roundbox(x1,x2,y1,y2,z1,z2,r):
    s=box(x1,x2,y1,y2,z1,z2)
    return s.makeFillet(r,[e for e in s.Edges if e.BoundBox.ZLength>z2-z1-.001])
def union(*s):
    return s[0].multiFuse(list(s[1:])).removeSplitter()
def cut(s,*tools):
    return s.cut(list(tools)).removeSplitter()
def slot(r,x1,x2,y,z,d):
    return union(cyl(r,x1,x2,y,z+d),cyl(r,x1,x2,y,z-d),box(x1,x2,y-r,y+r,z-d,z+d))
def washer(x1,x2,z,ro,ri=2.62):
    return cyl(ro,x1,x2,0,z).cut(cyl(ri,x1-.1,x2+.1,0,z))
def nutx(af,di,x1,x2,y,z,phi=0):
    return hex_x(af,x1,x2,y,z,phi).cut(cyl(di/2,x1-.1,x2+.1,y,z))
def allen(x,y,z,length,diam,head,h,key,sign=1):
    s=union(cyl(diam/2,0,length),cyl(head/2,-h,0))
    return move(s.cut(hex_x(key,-h-.1,-h*.42,0,0)),V(x,y,z),R(Z,180 if sign<0 else 0))
def abolt(x,y,z,l):
    return move(allen(0,0,0,l,4,7,4,3),V(x,y,z),R(Y,-90))
colors={'base':'#34465b','arm':'#40566d','platform':'#da593d','wheel':'#f6ad3d','belt':'#242931','steel':'#b0c1ce','brass':'#d09136','motor':'#838e9b','dark':'#202f40','pin':'#4da998'}
items=[]
doc=App.newDocument('Tilt')
tags={}
def mesh(s,p,fine=False):
    m=MeshPart.meshFromShape(Shape=s,LinearDeflection=.018 if fine else .065,AngularDeflection=.115 if fine else .23,Relative=False)
    m.write(str(p))
    return m
def add(label,s,color,kind='Fix',printname=None,bed=Z,ref=False):
    # Druckteile einzeln, bereits mit Auflagefläche auf z=0
    note(label,'V',round(s.Volume,2),'n',len(s.Solids))
    if printname:
        assert len(s.Solids)==1 and s.isValid() and s.Volume>0,label
        q=move(s,O,R(bed,Z))
        bb=q.optimalBoundingBox(False)
        q.translate(V(-bb.Center.x,-bb.Center.y,-bb.ZMin))
        m=mesh(q,out/'Druck'/(printname+'.stl'),True)
        note('STL',printname,round(bb.XLength,2),round(bb.YLength,2),round(bb.ZLength,2),m.isSolid(),m.CountFacets)
    name='%02d_'%(len(items)+1)+label
    s.exportBrep(str(work/'parts'/(name+'.brep')))
    mesh(s,work/'mesh'/(name+'.stl'),bool(printname))
    obj=doc.addObject('Part::Feature','Teil')
    obj.Label=name
    obj.Shape=s
    obj.addProperty('App::PropertyString','Baugruppe','Tilt')
    obj.Baugruppe=kind
    obj.addProperty('App::PropertyString','Fertigung','Tilt')
    obj.Fertigung=printname or ('Referenz aus STEP' if ref else 'Normteil / Kaufteil')
    if App.GuiUp:
        obj.ViewObject.ShapeColor=tuple(int(colors[color][i:i+2],16)/255 for i in [1,3,5])
    items.append(dict(name=name,color=colors[color],kind=kind,print=printname,ref=ref))
    return s
# Drehfuß. Durchgriff für Flanschadapter, zwei lose Passstifte.
foot=roundbox(A-13,B+13,-32,32,0,16,5)
tools=[vz(5.85,-1,18),vz(11.25,10.4,18)]
for x in [-15,15]:
    tools.append(vz(2.94,-1,9.3,x))
for x in [A-6,B+6]:
    dx=.19 if x<0 else .7
    tools.append(box(x-6-(dx if x>0 else 2),x+6+(dx if x<0 else 2),-30.3,30.3,12,17))
    for y in [-22,0,22]:
        tools.extend([vz(2.22 if x<0 else 2.75,-1,18,x,y),vz(4.5,-1,4.4,x,y)])
# Leichtbauöffnungen mit geschlossenen Randgurten
for lo,hi in [(A+13,-32),(32,B-13)]:
    tools.append(roundbox(lo,hi,-16,16,-1,17,10))
foot=add('Bruecke',cut(foot,*tools),'base','Fix','01_Bruecke')
for i,x in enumerate([-15,15]):
    peg=union(vz(2.80,-3.5,9,x),Part.makeCone(2.25,2.8,.5,V(x,0,-4)))
    add('Passstift',peg,'pin','Fix','02_Passstift_2x' if i==0 else None,-Z)
# Zentraler Adapter als Metallhülse, Abmessungen vor dem Druck messen.
adapt=union(vz(4.7625,.4,10.4),vz(10,10.4,12.4))
adapt=cut(adapt,vz(3.26,0,13),box(-11,11,-.86,.86,11.3,13))
add('Wechselhuelse_1-4_UNC',move(adapt,V(.36863,.453,0)),'steel')
for side,x in [(-1,A),(1,B)]:
    xa,xb=sorted((x,x+side*12))
    tower=yz(xa,xb,[(-30,12),(30,12),(30,M+25),(16,H),(12,H+10),(8,H+14),(-8,H+14),(-12,H+10),(-16,H),(-30,M+25)])
    tools=[cyl(6.6,xa-1,xb+1,0,H)]
    if side==-1:
        tools.extend([cyl(SEAT/2,x-10,x+1,0,H),slot(2.65,x-13,x+1,0,J,1.35),
            box(x-13,x-7,-23,23,M-28,J+8),slot(11.45,x-13,x+1,0,M,2.25)])
        # 31-mm-Lochbild mit getrenntem Spannweg
        for y in (-15.495,15.495):
            for z in (M-15.495,M+15.495):tools.append(slot(1.75,x-13,x+1,y,z,2.25))
    else:
        tools.append(cyl(SEAT/2,x-1,x+10,0,H))
        tools.append(slot(11.5,x-1,x+13,0,69,21))
        tools.append(cyl(2.72,x-1,x+13,0,H-19))
    # M4-Quermuttern in Einschubtaschen, Öffnung zur Mitte
    for y in [-22,0,22]:
        xc=x+side*6
        tools.append(vz(2.22,10,31,xc,y))
        aa,bb=sorted([x-side,xc+side*4.45])
        tools.append(box(aa,bb,y-3.68,y+3.68,24.3,27.88))
    tower=cut(tower,*tools)
    add('Antriebswange' if side<0 else 'Gegenwange',tower,'arm','Fix','03_Antriebswange' if side<0 else '04_Gegenwange',-X)
    for y in [-22,0,22]:
        xc=x+side*6
        nut=hex_z(7,24.3,27.5,xc,y).cut(vz(2.04,24,28,xc,y))
        add('Fuss_M4x25',abolt(xc,y,4.4,25),'steel')
        add('Mutter_M4',nut,'steel')
# Bilaterale Schwenklager. Zwei Ringpaare je Seite mit 10 mm Gesamtbreite.
def bearing(a,z,group):
    # Nennmaße 625. Hüllkörper für Außenring, Innenring und Deckscheiben.
    s=Part.makeCompound([washer(a,a+5,z,8,6.65),washer(a,a+5,z,4.1,2.5),washer(a+.25,a+4.75,z,6.64,4.11)])
    add('Lager_625',s,'steel',group)
for x in [A-10,A-5,B,B+5]:bearing(x,H,'Lager')
# Wiege als zusammenhängendes Druckteil mit Versteifungen am Fuß
xl,xr=A+26,B-2
deck=roundbox(xl,xr,-29,29,PL-14,PL,4)
rail=roundbox(-26,26,-58,58,PL-14,PL,8)
deck=union(deck,rail)
for x1,x2,sg in [(xl,xl+12,1),(xr-12,xr,-1)]:
    wall=yz(x1,x2,[(-27,PL-13),(27,PL-13),(27,PL+8),(16,H),(12,H+11),(7,H+15),(-7,H+15),(-12,H+11),(-16,H),(-27,PL+8)])
    xi=x2 if sg>0 else x1
    rib=prism([V(xi,-24,PL-2),V(xi+sg*14,-24,PL-2),V(xi,-24,PL+17)],Y*48)
    deck=union(deck,wall,rib)
tools=[roundbox(-3.55,3.55,-47.55,47.55,PL-16,PL+2,3.54),
       cyl(2.65,xl-1,xr+1,0,H),hex_x(8.35,xl+7.7,xl+13,0,H),hex_x(8.35,xr-13,xr-7.7,0,H)]
boltpts=[(6.85*cos(t),H+6.85*sin(t)) for t in (0,2*pi/3,4*pi/3)]
for y,z in boltpts:tools.append(cyl(2.11,xl-1,xl+6.35,y,z))
tools.append(cyl(2.72,xr-13,xr+1,0,H-19))
deck=add('Kamerawiege',cut(deck,*tools),'platform','Tilt','05_Kamerawiege')
for x in [xl+7.7,xr-11.7]:add('Mutter_M5',nutx(8,5.1,x,x+4,0,H),'steel','Tilt')
for y,z in boltpts:
    insert=cyl(2.10,xl,xl+5.7,y,z).cut(cyl(1.54,xl-1,xl+6,y,z))
    add('Einsatz_M3x5.7',insert,'brass','Tilt')
add('Achse_M5x50',allen(A-12,0,H,50,5,8.5,5,4),'steel','Tilt')
add('Kopfring_2',washer(A-12,A-10,H,3.95),'pin','Tilt','08_Kopfring_2',X)
add('Achse_M5x25',allen(B+10,0,H,25,5,8.5,5,4,-1),'steel','Tilt')
add('Innenring_L_1.4',washer(A,A+1.4,H,3.95),'pin','Tilt','06_Ring_links_1.4',X)
add('Innenring_R_2',washer(B-2,B,H,3.95),'pin','Tilt','07_Ring_rechts_2',X)
# Fotobolzen 1/4-20 x 3/4 Zoll, vereinfacht
screw=union(vz(3.175,PL-14,PL+5.05),vz(7,PL-18,PL-14))
screw=cut(screw,box(-8,8,-.85,.85,PL-19,PL-16.5))
add('Fotoschraube_1-4x3-4',screw,'steel','Tilt')
note('Mechanik OK')
# 2GT-Profil, Kreisbögen. PDL 0.254, Fußradius 0.555, Flanke 1, Übergang 0.15.
# Kleine radiale Zugabe für den Druck. Die freien Riemenkörper zeigen den Rücken.
def pulley(n,u1,u2,z):
    ro=n/pi-.254
    r0=.555+.032
    r1=1.0+.032
    r2=.15
    p0=(0,ro-.75+.555)
    p1=(-.4,p0[1]+sqrt(.445**2-.4**2))
    q0=(p0[0],p0[1]-r0)
    q1=(.4*r0/.445,p0[1]-(p1[1]-p0[1])*r0/.445)
    h=hypot(*p1)
    g=((ro-r2)**2+h*h-(r1+r2)**2)/(2*h)
    k=sqrt((ro-r2)**2-g*g)
    p2=((g*p1[0]+k*p1[1])/h,(g*p1[1]-k*p1[0])/h)
    q2=tuple(p1[i]+(p2[i]-p1[i])*r1/(r1+r2) for i in [0,1])
    q3=tuple(e*ro/(ro-r2) for e in p2)
    def mid(p,q,w):
        a,b=[atan2(t[1]-w[1],t[0]-w[0]) for t in (p,q)]
        a=a+((b-a+pi)%(2*pi)-pi)/2
        r=hypot(p[0]-w[0],p[1]-w[1])
        return (w[0]+r*cos(a),w[1]+r*sin(a))
    def flip(p):return (-p[0],p[1])
    def pos(t,p):
        y,v=p
        return V(A+u1,y*cos(t)+v*sin(t),z+v*cos(t)-y*sin(t))
    edges=[]
    for i in range(n):
        t=i*2*pi/n
        def arc(p,q,r):edges.append(Part.Arc(pos(t,p),pos(t,q),pos(t,r)).toShape())
        arc(flip(q3),flip(mid(q2,q3,p2)),flip(q2))
        arc(flip(q2),flip(mid(q1,q2,p1)),flip(q1))
        arc(flip(q1),q0,q1)
        arc(q1,mid(q1,q2,p1),q2)
        arc(q2,mid(q2,q3,p2),q3)
        edges.append(Part.Arc(pos(t,q3),pos(t+pi/n,(0,ro)),pos(t+2*pi/n,flip(q3))).toShape())
    return Part.Face(Part.Wire(edges)).extrude(X*(u2-u1))
# Zweite Stufe. Drehmomentübergang durch drei versenkte M3, nicht über die Achsschraube.
drive=union(pulley(46,2.6,10.2,H),cyl(15.95,A+1.4,A+2.6,0,H),cyl(9.95,A+10.2,A+26,0,H))
tools=[cyl(2.64,A,A+27,0,H)]
for y,z in boltpts:
    tools.extend([cyl(1.65,A,A+27,y,z),cyl(2.95,A,A+6.2,y,z)])
    add('Mitnehmer_M3x25',allen(A+6.2,y,z,25,3,5.5,3,2.5),'steel','Tilt')
drive=add('Abtrieb_46Z',cut(drive,*tools),'wheel','Tilt','09_Abtrieb_46Z',X)
# Großrad auf zwei 625, kleines Ritzel integraler Bestandteil. Achse steht fest.
compound=union(pulley(48,10.3,20.8,J),pulley(18,2.45,10.3,J))
compound=cut(compound,cyl(3.82,A,A+22,0,J),cyl(SEAT/2,A+11,A+22,0,J))
add('Doppelrad_48Z_18Z',compound,'wheel','Welle','10_Doppelrad_48_18',-X)
for x in [A+11,A+16]:bearing(x,J,'Welle')
add('Distanzhuelse_11',washer(A,A+11,J,3.52),'pin','Fix','11_Huelse_11',X)
add('Distanzring_3',washer(A-10,A-7,J,4.35),'pin','Fix','12_Ring_3',X)
add('Zwischenachse_M5x35',allen(A-10,0,J,35,5,8.5,5,4),'steel')
add('Mutter_M5',nutx(8,5.1,A+21,A+25,0,J),'steel')
# Originalmotor und Ritzel aus freier Baugruppe. Drehen auf horizontales Lochbild.
mc=V(-74.82813655556,-11.6835823636745,65.2808668673447)
angle=degrees(atan2(.52429937,21.9055514))-45+180
rot=R(X,angle)
motor=move(read(out/'Konstruktion/Referenz/Motor.brep'),V(A-7,0,M)-rot.multVec(mc),rot)
add('Motor_6627T66',motor,'motor','Motor',ref=True)
pr=V(-58.00413655556,mc.y,mc.z)
motorpulley=move(read(out/'Konstruktion/Referenz/Ritzel.brep'),V(A+15.5,0,M)-rot.multVec(pr),rot)
add('Motorritzel_16Z',motorpulley,'steel','Motor',ref=True)
for y in [-15.495,15.495]:
    for z in [M-15.495,M+15.495]:
        add('Motor_M3x10',allen(A,y,z,10,3,5.5,3,2.5,-1),'steel','Motor')
def band(n,m,u,lo,hi):
    a=asin((m-n)/pi/(hi-lo))
    def path(d):
        r=n/pi+d
        b=m/pi+d
        x=A+u-3
        v=V(x,r*cos(a),lo-r*sin(a))
        w=V(x,b*cos(a),hi-b*sin(a))
        t=V(x,-w.y,w.z)
        p=V(x,-v.y,v.z)
        return Part.Face(Part.Wire([Part.makeLine(v,w),Part.Arc(w,V(x,0,hi+b),t).toShape(),Part.makeLine(t,p),Part.Arc(p,V(x,0,lo-r),v).toShape()]))
    return path(.376).cut(path(-.24)).extrude(6*X)
add('GT2_122x6_Stufe1',band(16,48,15.5,M,J),'belt','Riemen')
add('GT2_122x6_Stufe2',band(18,46,6.4,J,H),'belt','Riemen')
# Kurzprobe für Lagersitz, Hülsen-/Passstiftbohrung und M3-Einsatz
coupon=cut(roundbox(-22,22,-12,12,0,7,3),vz(SEAT/2,1.95,8,-10),vz(6.6,-1,8,-10),vz(2.94,-1,8,7,-5),vz(2.11,-1,8,7,5),vz(2.65,-1,8,16))
mesh(coupon,out/'Druck'/'00_Passprobe.stl',True)
mount_test=foot.common(vz(24,-1,17))
mesh(mount_test,out/'Druck'/'00_Wechselprobe.stl',True)
doc.recompute()
(work/'list.json').write_text(json.dumps(items,indent=2),encoding='utf8')
note('Export',len(items))
Import.export(list(doc.Objects),str(work/'tilt.step'))
# In der nativen Datei können die drei Achsen gemeinsam bewegt werden.
objs=list(doc.Objects)
var=doc.addObject('App::VarSet','Steuerung')
var.Label='Neigung einstellen'
var.addProperty('App::PropertyAngle','Neigung','Antrieb','Neigung der Wiege in Grad').Neigung=0
def group(name,z,scale,which):
    part=doc.addObject('App::Part',name)
    for ind in which:
        o=objs[ind]
        p=o.Placement
        part.addObject(o)
        o.Placement=P(V(0,0,-z),R()).multiply(p)
    part.Placement=P(V(0,0,z),R())
    if scale:part.setExpression('Placement.Rotation','rotation(vector(1;0;0);Steuerung.Neigung * '+scale+')')
    return part
indices=lambda k:[i for i,it in enumerate(items) if it['kind']==k]
group('Schwenkwiege',H,'1',indices('Tilt'))
group('Zwischenrad',J,'46 / 18',indices('Welle'))
group('Ritzel',M,'46 / 18 * 3',[46])
group('Gestell',0,None,[i for i,obj in enumerate(objs) if not obj.getParentGeoFeatureGroup()])
doc.recompute()
doc.saveAs(str(work/'Tilt.FCStd'))
# Separater Prüfkörper für die Stativschelle. Bewusst ohne Herstellerdetails.
probe=union(box(-65,89,-193,-111,H-65,H+55),
            Part.makeCylinder(58,376,V(0,-111,H),Y),
            box(-20,20,-38,38,PL,H-40))
probe=cut(probe,vz(3.35,PL-1,PL+8))
probe.exportBrep(str(work/'probe.brep'))
mesh(probe,work/'probe.stl')
o=doc.addObject('Part::Feature','Bauraum')
o.Label='Pruefkoerper Tele mit Schelle'
doc.getObject('Schwenkwiege').addObject(o)
o.Shape=move(probe,V(0,0,-H))
doc.recompute()
doc.saveAs(str(out/'CAD'/'Platzprobe_Tele.FCStd'))
note('Fertig')
log.close()
