"""Lokaler STEP-Export mit Farben. Nur für den konkreten Inventor-Export aus diesem Projekt."""
import json,re,shutil
from pathlib import Path
w=Path('_work')
tilt=(w/'tilt.step').read_text(encoding='latin1')
items=json.loads((w/'list.json').read_text())
solids={}
curr=None
for line in tilt.splitlines():
    p=re.search(r"= PRODUCT\('(\d\d)_",line)
    if p:curr=items[int(p[1])-1]
    m=re.match(r'#(\d+) = MANIFOLD_SOLID_BREP',line)
    if m:solids[int(m[1])]=curr['color']
e=dict((int(k),v) for k,v in re.findall(r'#(\d+) = ([^;]+);',tilt))
contexts={}
for v in e.values():
    if v.startswith(('ADVANCED_BREP_SHAPE_REPRESENTATION','SHAPE_REPRESENTATION','MANIFOLD_SURFACE_SHAPE_REPRESENTATION')):
        refs=list(map(int,re.findall(r'#(\d+)',v)))
        for j in refs[:-1]:
            if j in solids:contexts[j]=refs[-1]
assert len(contexts)==len(solids)
def entity(s):
    k=len(e)+1
    e[k]=s
    return '#'+str(k)
def style(col):
    rgb=','.join(f'{int(col[i:i+2],16)/255:.6f}' for i in (1,3,5))
    c=entity(f"COLOUR_RGB('',{rgb})")
    c=entity(f"FILL_AREA_STYLE_COLOUR('',{c})")
    c=entity(f"FILL_AREA_STYLE('',({c}))")
    c=entity(f"SURFACE_STYLE_FILL_AREA({c})")
    c=entity(f"SURFACE_SIDE_STYLE('',({c}))")
    c=entity(f"SURFACE_STYLE_USAGE(.BOTH.,{c})")
    return entity(f"PRESENTATION_STYLE_ASSIGNMENT(({c}))")
colors={col:style(col) for col in sorted(set(solids.values()))}
for k,col in solids.items():
    c=entity(f"STYLED_ITEM('',({colors[col]}),#{k})")
    entity(f"MECHANICAL_DESIGN_GEOMETRIC_PRESENTATION_REPRESENTATION('',({c}),#{contexts[k]})")
def body(offset):
    data='\n'.join(f'#{k} = {s};' for k,s in e.items())
    if not offset:return data
    return re.sub(r'#(\d+)',lambda m:'#'+str(int(m[1])+offset),data.replace('Context #1','Context 1'))
end='\nENDSEC;\nEND-ISO-10303-21;\n'
cad=Path('Tilt/CAD')
(cad/'Tilt.step').write_text(tilt.split('DATA;')[0]+'DATA;\n'+body(0)+end,encoding='latin1')
shutil.copyfile(w/'Tilt.FCStd',cad/'Tilt.FCStd')
src=Path('og-star-tracker-v2.stp').read_text(encoding='latin1').rsplit('ENDSEC;',1)[0]
assert "#1397=ITEM_DEFINED_TRANSFORMATION($,$,#529388,#530178)" in src and "#1019346,#1019589" in src and '#1019346,#1019592' in src
# Die beiden losen Instanzen werden durch die vollständige Baugruppe ersetzt.
updates={1397:'ITEM_DEFINED_TRANSFORMATION($,$,#1100011,#530178)',
    1736:"(REPRESENTATION_RELATIONSHIP($,$,#1100010,#1019098) REPRESENTATION_RELATIONSHIP_WITH_TRANSFORMATION(#1397) SHAPE_REPRESENTATION_RELATIONSHIP())",
    2414:"NEXT_ASSEMBLY_USAGE_OCCURRENCE('Tilt:1','Tilt:1','Tilt',#1019346,#1100005,'Tilt:1')",
    1019098:"SHAPE_REPRESENTATION('',(#493957,#530175,#530176,#530177,#530178),#1018013)",
    1017762:"CARTESIAN_POINT('',(-0.26383013810,-36.63759554886,27.94385623792))",
    643733:"DIRECTION('',(0.,-0.6988865427183,0.7152325498796))",
    643734:"DIRECTION('',(1.,0.,0.))"}
for k in (1398,1737,2076,2415,1019097):updates[k]=None
found=set()
def repl(m):
    k=int(m[1])
    found.add(k)
    return '#%d=%s;'%(k,updates[k]) if updates[k] else ''
src=re.sub(r'^#('+'|'.join(map(str,updates))+r')=[^;]*;',repl,src,flags=re.M)
assert found==set(updates)
src=src.replace("'og-star-tracker-v2'","'OG Star Tracker + Panorama Tilt'").replace("'og-star-tracker-v2.stp'","'og-star-tracker-v3-Tilt.stp'")
(cad/'og-star-tracker-v3-Tilt.stp').write_text(src+'\n'+body(1100000)+end,encoding='latin1')
print('Baugruppe gespeichert.',len(solids),'farbige Koerper')
