"""One warm astronomy interpreter, plus metadata for the phone's group picker."""
import json
import os
import re
import subprocess
import threading
import time
from pathlib import Path

BASE=Path.home().joinpath('startracker')
GROUPS=BASE/'kalibrierungen'
VIDEOS=BASE/'videos'


def read(path):
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError,ValueError):
        return {}


def valid_id(value):
    return isinstance(value,str) and bool(re.fullmatch(r'\d{19,22}',value))


def files(path):
    return sorted(p.name for p in path.iterdir()
                  if re.fullmatch(r'0[1-3]_[A-Za-z0-9_.-]+\.CR2',p.name,re.I) and p.is_file())


def group_info(path):
    names=files(path)
    meta=read(path/'01_daten.json')
    info=read(path/'gruppe.json')
    model=path/'polmodell.json'
    times=[(read(path/(n[:2]+'_daten.json')).get('handy_referenz') or {}).get('zeit_utc_ms') for n in names]
    return dict(id=path.name,files=names,modell=model.is_file(),name=info.get('name',''),
                zeit=(times[0] if times else None) or info.get('zeit'),zeiten=times,
                winkel=info.get('winkel', read(path/'02_daten.json').get('sollwinkel_grad')),
                mm=info.get('mm') or meta.get('brennweite_eingabe_mm') or meta.get('exif',{}).get('FocalLength'),
                modellzeit=str(model.stat().st_mtime_ns) if model.exists() else None,
                quelle=info.get('quelle'))


def list_groups():
    groups=[]
    if GROUPS.is_dir():
        for path in GROUPS.iterdir():
            if valid_id(path.name) and path.is_dir():
                g=group_info(path)
                if g['files'] or g['zeit']:
                    groups.append(g)
    groups.sort(key=lambda g:(g['zeit'] or 0,g['id']),reverse=True)
    videos=[]
    if VIDEOS.is_dir():
        for path in sorted(VIDEOS.iterdir()):
            if not valid_id(path.name) or not (path/'vorschau.avi').is_file():
                continue
            stamps=read(path/'zeiten.json')
            offsets=stamps.get('sekunden_pro_bild',[])
            start=stamps.get('start_utc_ms') or read(path/'zeitanker.json').get('start_utc_ms')
            if start and len(offsets)>=10:
                videos.append(dict(id=path.name,zeit=start,bilder=len(offsets),
                                   dauer=round(offsets[-1],1),geschaetzt=not stamps.get('start_utc_ms')))
    return dict(groups=groups,videos=videos)


class Worker:
    def __init__(self):
        self.lock=threading.Lock()
        self.process=None

    def start(self):
        if self.process is None or self.process.poll() is not None:
            self.process=subprocess.Popen(
                [str(BASE/'astro-env/bin/python'),'-u',str(BASE/'astro/feldanalyse.py')],
                stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding='utf-8',
                env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1'))
        return self.process

    def run(self,args,progress=lambda message: None,wait=True):
        if not self.lock.acquire(blocking=wait):
            raise ValueError('Die Bildauswertung läuft bereits')
        try:
            process=self.start()
            timer=threading.Timer(100 if wait else 35,process.kill)
            timer.daemon=True
            timer.start()
            try:
                process.stdin.write(json.dumps(args)+'\n')
                process.stdin.flush()
                for line in process.stdout:
                    try:
                        message=json.loads(line)
                    except ValueError:
                        continue
                    if 'stage' in message:
                        progress(message['stage'])
                    if 'error' in message:
                        raise ValueError(message['error'])
                    if 'result' in message:
                        return message['result']
                raise ValueError('Bildanalyse beendet oder Zeitlimit erreicht. Bitte erneut versuchen.')
            finally:
                timer.cancel()
        finally:
            self.lock.release()
