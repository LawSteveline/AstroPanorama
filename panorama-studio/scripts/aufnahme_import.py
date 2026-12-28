"""Import one Pi manifest and its camera-card files without altering either source."""
import argparse
import hashlib
import json
import re
import shutil
from pathlib import Path, PurePosixPath

def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').digest()

def import_group(manifest,card,dest):
    data=json.loads(manifest.read_text(encoding='utf-8-sig'))
    if not re.fullmatch(r'\d{19,22}',data['id']):
        raise ValueError('Ungültige Gruppenkennung')
    items=[s for s in data['shots'] if s.get('status')=='gespeichert']
    if not items:
        raise ValueError('Keine bestätigten Fotos in diesem Protokoll.')
    wanted={}
    for s in items:
        name=PurePosixPath(s['file']).name
        if not re.fullmatch(r'[A-Za-z0-9_.-]+\.(?:cr2|cr3|jpe?g)',name,re.I):
            raise ValueError('Unzulässiger Kameradateiname')
        wanted[name.casefold()]=[]
    for p in card.rglob('*'):
        if p.name.casefold() in wanted and p.is_file():
            wanted[p.name.casefold()].append(p)
    sources=[]
    for s in items:
        path=PurePosixPath(s['file'])
        matches=wanted[path.name.casefold()]
        exact=[p for p in matches if p.parent.name.casefold()==path.parent.name.casefold()]
        if len(exact)==1:
            matches=exact
        if len(matches)!=1 or matches[0] in sources:
            raise ValueError(f'{path.name} fehlt oder ist nicht eindeutig. Richtige Karte wählen.')
        sources.append(matches[0])
    output=dest/data['id']
    output.mkdir(parents=True,exist_ok=False)
    shutil.copy2(manifest,output/'manifest.json')
    for s,src in zip(items,sources):
        name=f"{int(s['index']):04d}_R{int(s['row']):03d}_C{int(s['col']):03d}_{src.name}"
        dst=output/name
        shutil.copy2(src,dst)
        if digest(src)!=digest(dst):
            raise IOError(f'Kopierfehler bei {src.name}')
    return output,len(items),data['plan']['cols'],data['status']

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest',type=Path)
    parser.add_argument('karte',type=Path)
    parser.add_argument('--ziel',type=Path,default=Path(__file__).resolve().parents[1]/'Bilder'/'Pi')
    args=parser.parse_args()
    output,n,cols,status=import_group(args.manifest,args.karte,args.ziel)
    print(f'{status} · {n} Fotos · {cols} Rasterspalten\n{output}')
