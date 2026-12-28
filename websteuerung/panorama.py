"""Rectilinear panorama planner and stoppable capture sequence. No device I/O on import."""
from pathlib import Path
import math
import os
import json
import threading
import time
import hashlib

LIMIT=2000
MAX_TRAVEL=2000000
Y_RATIO=23/3

def number(d,k,lo,hi,integer=False):
    v=d.get(k)
    if type(v) not in (int,float) or not lo<=v<=hi or (integer and v!=int(v)):
        raise ValueError(f'{k} außerhalb des Bereichs {lo} bis {hi}')
    return int(v) if integer else float(v)

def flag(d,k):
    if type(d.get(k)) is not bool:
        raise ValueError(f'{k} fehlt')
    return d[k]

def text(d,k):
    value=d.get(k)
    if not isinstance(value,str) or not 1<=len(value.strip())<=60 or not value.isprintable():
        raise ValueError(f'{k} fehlt oder ist zu lang')
    return value.strip()

def profile(d):
    # For Y, use the measured number of pulses per MOTOR turn, independent of X.
    return dict(y_turn=number(d,'y_turn',0,102400,True),
                y_ratio=number(d,'y_ratio',1,500),
                invert_x=flag(d,'invert_x'),invert_y=flag(d,'invert_y'),
                xmin=number(d,'xmin',-360,0),xmax=number(d,'xmax',0,360),
                ymin=number(d,'ymin',-90,0),ymax=number(d,'ymax',0,90))

DEFAULT=dict(y_turn=0,y_ratio=Y_RATIO,invert_x=False,invert_y=False,xmin=-90,xmax=90,ymin=-20,ymax=20)

def centers(a,b,span,fraction):
    # First/last frame reach the requested outer edges. Equalize overlaps.
    extent=b-a
    if extent<=span:
        return [(a+b)/2]
    intervals=math.ceil((extent-span)/(span*(1-fraction)))
    if intervals>=LIMIT:
        raise ValueError('Zu viele Positionen. Ausschnitt verkleinern.')
    return [a+span/2+(extent-span)*i/intervals for i in range(intervals+1)]

def between(a,b,span,overlap):
    """Image centers at both endpoints, including the single-row case."""
    intervals=math.ceil(abs(b-a)/(span*(1-overlap)))
    if intervals>=LIMIT:
        raise ValueError('Zu viele Positionen.')
    return [a+(b-a)*i/max(1,intervals) for i in range(intervals+1)]

def plan(d,x_turn,frame=None):
    cfg=profile(d)
    f=number(d,'focal',10,2000)
    w=number(d,'sensor_w',3,100)
    h=number(d,'sensor_h',2,100)
    nx=number(d,'width',100,200000,True)
    ny=number(d,'height',100,200000,True)
    portrait=flag(d,'portrait')
    if portrait:
        w,h,nx,ny=h,w,ny,nx
    overlap=number(d,'overlap',10,85)/100
    settle=number(d,'settle',0,30)
    exposure=number(d,'exposure',0,120)
    fovx,fovy=[math.degrees(2*math.atan(v/(2*f))) for v in (w,h)]
    # At horizontal image corners the vertical angular extent is narrower.
    safe_y=math.degrees(2*math.atan(h/math.hypot(2*f,w)))
    method=d.get('method','center')
    if method not in ('center','first','corners'):
        raise ValueError('Planungsart unbekannt.')
    y_turn=cfg['y_turn']*cfg['y_ratio']
    if frame:
        if cfg!=frame['profile'] or frame['x_turn']!=x_turn:
            raise ValueError('Für andere Achseinstellungen zuerst die Positionierung beenden.')
        if method=='center':
            raise ValueError('Für den bisherigen Modus zuerst die Positionierung beenden.')
    if method=='center':
        x0=number(d,'left',-360,360)
        x1=number(d,'right',-360,360)
        y0=number(d,'bottom',-90,90)
        y1=number(d,'top',-90,90)
        if x0>=x1 or x1-x0>360 or y0>=y1:
            raise ValueError('Links muss kleiner als rechts sein (max. 360°), unten kleiner als oben.')
        xs=centers(x0,x1,fovx,overlap)
        ys=centers(y0,y1,safe_y,overlap)[::-1]
    elif method=='first':
        x,y=frame['pos'] if frame else (0,0)
        xs=between(x,x+max(0,number(d,'spanX',.01,360)-fovx),fovx,overlap)
        ys=between(y,y-min(180,max(0,number(d,'spanY',.01,180)-safe_y)),safe_y,overlap)
    else:
        if not frame or not frame.get('a') or not frame.get('b'):
            raise ValueError('Zuerst das obere linke und dann das untere rechte Bild merken.')
        x,y=frame['a']
        u,v=frame['b']
        if u-x>360:
            raise ValueError('Der Schwenk ist größer als 360°.')
        xs=between(x,u,fovx,overlap)
        ys=between(y,v,safe_y,overlap)
    bounds=dict(left=xs[0]-fovx/2,right=xs[-1]+fovx/2,
                bottom=ys[-1]-fovy/2,top=ys[0]+fovy/2)
    if len(xs)*len(ys)>LIMIT:
        raise ValueError(f'Höchstens {LIMIT} Fotos je Serie. Bereich verkleinern.')
    points=[]
    issues=[]
    if not (cfg['xmin']<=xs[0]<=xs[-1]<=cfg['xmax'] and cfg['ymin']<=ys[-1]<=ys[0]<=cfg['ymax']):
        issues.append('Der Fahrweg überschreitet die eingetragenen Grenzen.')
    if cfg['y_turn']<200 and any(abs(y)>1e-8 for y in ys):
        issues.append('Y zuerst messen und Impulse pro Motorumdrehung eintragen.')
    if not 200<=x_turn<=4000000:
        issues.append('X-Übersetzung prüfen.')
    origin=frame['pulses'] if frame else (0,0)
    last=origin
    travel=0
    for row,y in enumerate(ys):
        columns=range(len(xs)) if row%2==0 else reversed(range(len(xs)))
        for col in columns:
            x=xs[col]
            # Quantize absolute targets once, never add rounded step sizes.
            px=round(x*x_turn/360)*(-1 if cfg['invert_x'] else 1)
            py=round(y*y_turn/360)*(-1 if cfg['invert_y'] else 1)
            length=max(abs(px-last[0]),abs(py-last[1]))
            if length>MAX_TRAVEL and 'Fahrweg zu lang.' not in issues:
                issues.append('Fahrweg zu lang.')
            if points and not length and not issues:
                issues.append('Impulsauflösung zu niedrig für dieses Raster.')
            if length:
                travel+=length*.002+min(1.07,length*.0266)
            points.append(dict(index=len(points)+1,row=row+1,col=col+1,x=round(x,6),y=round(y,6),px=px,py=py))
            last=(px,py)
    def cover(a,span):
        return round(100*(1-abs(a[1]-a[0])/span),2) if len(a)>1 else None
    ox,oy=cover(xs,fovx),cover(ys,safe_y)
    info=dict(name=text(d,'name'),camera=text(d,'camera'),focal=f,rows=len(ys),cols=len(xs),
              width=nx,height=ny,fov_x=fovx,fov_y=fovy,overlap_x=ox,overlap_y=oy,
              image_width=round(nx*(1+(xs[-1]-xs[0])/fovx)),
              image_height=round(ny*(1+(ys[0]-ys[-1])/fovy)),
              estimate=round(travel+(settle+exposure)*len(points)),settle=settle,
              profile=cfg,x_turn=x_turn,issues=issues,points=points)
    info.update(origin=origin,bounds=bounds,method=method)
    info['revision']=hashlib.sha256(json.dumps([d,x_turn,frame],sort_keys=True).encode()).hexdigest()[:20]
    return info

def atomic(path,data):
    temp=path.with_suffix('.tmp')
    temp.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False,indent=2),encoding='utf-8')
    os.replace(temp,path)

class Sequence:
    def __init__(self,root,drive,prepare,shoot,clock):
        self.root=Path(root)
        self.drive,self.prepare,self.shoot,self.clock=drive,prepare,shoot,clock
        self.lock=threading.Lock()
        self.stop_event=threading.Event()
        self.state=dict(active=False,phase='Bereit',done=0,total=0,id='',index=0,mode='')
        self.profile_path=self.root/'achsen.json'
        self.frame=None

    def config(self):
        if not self.profile_path.exists():
            return dict(DEFAULT)
        return profile(json.loads(self.profile_path.read_text(encoding='utf-8')))

    def update(self,**changes):
        with self.lock:
            self.state.update(changes)

    def status(self):
        with self.lock:
            if self.frame and not self.state['active']:
                try:
                    self.drive.check_hold()
                except RuntimeError as err:
                    self.frame=None
                    self.state.update(phase=str(err))
                    self.drive.release()
            return dict(self.state,frame=self.frame)

    def position(self,action,d,x_turn):
        """Only completed, acknowledged moves replace the immutable snapshot."""
        with self.lock:
            old=self.frame
            if self.state['active']:
                raise ValueError('Bewegung läuft.')
            if action=='arm':
                if old or d.get('confirmed') is not True:
                    raise ValueError('Aufbau sichern und Nullpunkt bestätigen.')
                cfg=profile(d['settings'])
                if cfg['y_turn']<200 or not 200<=x_turn<=4000000:
                    raise ValueError('Achsen zuerst einmessen.')
                new=dict(profile=cfg,x_turn=x_turn,pos=(0,0),pulses=(0,0),a=None,b=None)
                dx=dy=0
            else:
                if not old or d.get('token')!=old['token']:
                    raise ValueError('Position geändert. Anzeige aktualisieren.')
                self.drive.check_hold()
                new=dict(old)
                if action=='mark':
                    if d.get('corner')=='a':
                        new.update(a=old['pos'],b=None)
                    elif d.get('corner')=='b' and old['a']:
                        x,y=old['a']
                        u,v=old['pos']
                        if u<x or v>y or (u==x and v==y):
                            raise ValueError('B muss rechts oder unterhalb von A liegen.')
                        new['b']=old['pos']
                    else:
                        raise ValueError('Oben links zuerst merken.')
                    new['token']=str(time.monotonic_ns())
                    self.frame=new
                    return
                cfg=old['profile']
                n=number(d,'steps',1,5000,True)
                direction=d.get('direction')
                if direction not in ('left','right','up','down'):
                    raise ValueError('Ungültige Richtung.')
                sx=-1 if cfg['invert_x'] else 1
                sy=-1 if cfg['invert_y'] else 1
                dx=sx*n*((direction=='right')-(direction=='left'))
                dy=sy*n*((direction=='up')-(direction=='down'))
                px,py=old['pulses']
                px+=dx; py+=dy
                x=360*px*sx/old['x_turn']
                y=360*py*sy/(cfg['y_turn']*cfg['y_ratio'])
                if not (cfg['xmin']<=x<=cfg['xmax'] and cfg['ymin']<=y<=cfg['ymax']):
                    raise ValueError('Fahrgrenze erreicht. Kleinere Impulszahl wählen.')
                new.update(pos=(x,y),pulses=(px,py))
            self.stop_event.clear()
            self.state=dict(active=True,mode=action,phase='Positioniere …',id='',index=0,total=0,done=0)
        def finish():
            try:
                if not old:
                    self.drive.verify()
                self.drive.move(dx,dy,self.stop_event)
                with self.lock:
                    self.check()
                    new['token']=str(time.monotonic_ns())
                    self.frame=new
                    self.state.update(active=False,phase='Position gehalten')
            except Exception as exc:
                try:
                    self.drive.release()
                finally:
                    with self.lock:
                        self.frame=None
                        self.state.update(active=False,phase='Position verworfen · '+(str(exc) or 'Stopp'))
        try:
            threading.Thread(target=finish,daemon=True).start()
        except Exception:
            self.update(active=False,phase='Start fehlgeschlagen')
            raise

    def stop(self):
        with self.lock:
            if not self.state['active'] and not self.frame:
                return
            self.frame=None
            self.stop_event.set()
            real=self.state['mode']!='demo'
            self.state['phase']='Stopp angefordert' if self.state['active'] else 'Positionierung beendet'
            if real:
                self.drive.release()

    def check(self):
        if self.stop_event.is_set():
            raise InterruptedError('Abgebrochen')

    def start(self,mode,d,x_turn):
        frame=self.status()['frame']
        if frame and mode!='capture':
            raise ValueError('Positionierung zuerst beenden.')
        if mode not in ('demo','capture','test'):
            raise ValueError('Unbekannter Modus')
        if mode!='demo' and d.get('confirmed') is not True:
            raise ValueError('Zuerst Aufbau und freien Weg bestätigen.')
        if mode=='test':
            steps=number(d,'pulses',-400,400,True)
            if steps==0 or d.get('axis') not in ('x','y'):
                raise ValueError('Testachse oder Impulszahl ungültig')
            test_x=d['axis']=='x'
            p=dict(points=[dict(index=1,px=steps if test_x else 0,py=0 if test_x else steps)])
        else:
            p=plan(d['settings'],x_turn,frame)
            if p['revision']!=d.get('revision'):
                raise ValueError('Einstellungen geändert. Plan neu berechnen.')
            if mode=='capture' and p['issues']:
                raise ValueError(' '.join(p['issues']))
        with self.lock:
            if self.state['active'] or self.frame is not frame:
                raise ValueError('Es läuft bereits eine Serie.')
            self.frame=None
            self.stop_event.clear()
            sid=str(time.time_ns()) if mode=='capture' else ''
            self.state=dict(active=True,mode=mode,id=sid,done=0,total=len(p['points']),
                            phase='Prüfe Geräte' if mode!='demo' else 'Simulation',index=0,
                            settings=d.get('settings') if mode!='test' else None,
                            revision=p.get('revision',''),reference=frame)
        try:
            threading.Thread(target=self.run,args=(mode,d,p,sid,frame),daemon=True).start()
        except Exception:
            if frame: self.drive.release()
            self.update(active=False,phase='Start fehlgeschlagen')
            raise

    def run(self,mode,d,p,sid,frame=None):
        path=None
        armed=bool(frame)
        outcome='Fertig'
        log={}
        try:
            if mode!='demo':
                self.check()
                if frame:
                    self.drive.check_hold()
                else:
                    self.drive.verify()
                if mode=='capture':
                    self.check()
                    camera_info=self.prepare()
                    path=self.root/sid/'manifest.json'
                    path.parent.mkdir(parents=True,exist_ok=False)
                    log=dict(id=sid,status='läuft',settings=d['settings'],plan=p,reference=frame,
                             camera_info=camera_info,shots=[],start_utc_ms=self.clock())
                    atomic(path,log)
                self.check()
                armed=True
                if not frame:
                    self.drive.move(0,0,self.stop_event)
            last=p.get('origin',(0,0))
            for point in p['points']:
                self.check()
                i=point['index']
                self.update(index=i,phase='Simulation' if mode=='demo' else 'Position anfahren',point=point)
                if mode=='demo':
                    self.stop_event.wait(.38)
                    self.check()
                else:
                    target=point['px'],point['py']
                    if target!=last:
                        self.drive.move(target[0]-last[0],target[1]-last[1],self.stop_event)
                    last=target
                    self.check()
                    if mode=='capture':
                        self.update(phase='Ausschwingen')
                        self.stop_event.wait(p['settle'])
                        self.check()
                        self.drive.check_hold()
                        self.update(phase='Aufnahme auf Kamerakarte')
                        shot=dict(**point,utc_ms=self.clock(),status='auslösen')
                        log['shots'].append(shot)
                        atomic(path,log)
                        self.check()
                        name=self.shoot()
                        if any(s.get('file')==name for s in log['shots'][:-1]):
                            raise RuntimeError('Kamera meldet denselben Dateipfad erneut.')
                        shot.update(file=name,status='gespeichert')
                        atomic(path,log)
                        self.update(done=i,file=name)
                        self.check()
                        self.drive.check_hold()
                self.update(done=i)
            self.check()
            outcome={'demo':'Simulation beendet','test':'Impulstest beendet','capture':'Serie abgeschlossen'}[mode]
        except Exception as e:
            outcome='Abgebrochen' if self.stop_event.is_set() else 'Fehler: '+str(e)
        finally:
            if armed:
                try:
                    self.drive.release()
                except Exception as e:
                    outcome+=' · Stopp prüfen: '+str(e)
            if log:
                log.update(status=outcome,end_utc_ms=self.clock())
                try:
                    atomic(path,log)
                except OSError as e:
                    outcome+=' · Protokollfehler: '+str(e)
            self.update(active=False,phase=outcome)
