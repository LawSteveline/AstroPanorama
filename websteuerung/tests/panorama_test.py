"""HTTP acceptance test. No serial port or camera is opened."""
import json, tempfile, time, sys, types, urllib.request, urllib.error, threading
from pathlib import Path
web=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(web),str(web.parent/'panorama-studio'/'scripts')]
import panorama
from aufnahme_import import import_group
sys.modules['serial']=types.SimpleNamespace(SerialException=OSError)
sys.modules['gphoto2']=types.SimpleNamespace()
app={}
exec((web/'server.py').read_text(encoding='utf-8').split('\nthreading.Thread(target=worker,daemon=True).start()')[0],app)
cfg=dict(panorama.DEFAULT,name='Probe',camera='EOS 5D Mark III',width=5760,height=3840,
         sensor_w=36,sensor_h=24,portrait=False,overlap=30,focal=150,
         left=-30,right=30,bottom=-10,top=10,settle=0,exposure=.05)
assert panorama.plan(cfg,1296000)['issues']
cfg['y_turn']=3200
for lens in [150,600]:
    for portrait in (False,True):
        plan=panorama.plan(dict(cfg,focal=lens,portrait=portrait),1296000)
        pts=plan['points']
        assert not plan['issues']
        assert plan['overlap_x']>=30 and plan['overlap_y']>=30
        assert abs(pts[0]['x']-plan['fov_x']/2+30)<1e-5
        assert pts[0]['y']+plan['fov_y']/2>=10
        assert pts[plan['cols']]['col']==plan['cols']
        assert pts[plan['cols']-1]['px']==pts[plan['cols']]['px']
        print(lens,portrait,plan['cols'],plan['rows'],len(pts))
assert panorama.plan(dict(cfg,ymax=1),1296000)['issues']
for bad in [dict(overlap=95),dict(focal=0),dict(left=35),dict(settle=float('nan')),dict(width=True)]:
    try:panorama.plan(dict(cfg,**bad),1296000)
    except ValueError:pass
    else:raise AssertionError(bad)
class Port:
    supported=True
    commands=[]
    def reset_input_buffer(self):pass
    def readline(self):return b'PANO,2\n' if self.supported else b''
    def write(self,line):
        self.commands.append(line)
        if line.startswith(b'P'):
            x,y,i=map(int,line[1:].split(b','))
            n=max(abs(x),abs(y))
            app['move_state'].update(state='D',id=i,done=n,target=n)
        return len(line)

with tempfile.TemporaryDirectory() as td:
    root=Path(td)
    port=Port()
    job=app['panorama_job']
    job.root=root/'panos'
    job.profile_path=job.root/'achsen.json'
    app['CAPTURE_META']=str(root/'last.json')
    app['motor_config'].update(microsteps=32,gear_ratio=101.25)
    app['motor_config_error']=None
    card=root/'DCIM'/'100EOS5D'
    card.mkdir(parents=True)
    photos=[]
    def fake(*args):
        if args[0]=='--get-config':return b'Current: 1/100\n'
        if args[0]=='--capture-image':
            name=f'IMG_{len(photos)+1:04d}.CR2'
            photos.append(name)
            (card/name).write_bytes(b'fake')
            return f'New file is in location /store_0001/DCIM/100EOS5D/{name} on the camera'.encode()
        return b''
    app['camera_command']=fake
    class Quiet(app['Handler']):
        def log_message(self,*a):pass
    httpd=app['http'].server.ThreadingHTTPServer(('127.0.0.1',0),Quiet)
    threading.Thread(target=httpd.serve_forever,daemon=True).start()
    def call(path,payload=None,error=0):
        request=urllib.request.Request('http://127.0.0.1:'+str(httpd.server_port)+path,
                 json.dumps(payload).encode() if payload is not None else None,{'Content-Type':'application/json'})
        try:
            with urllib.request.urlopen(request,timeout=4) as res:
                assert not error
                return res.read() if path=='/stop' else json.load(res)
        except urllib.error.HTTPError as e:
            assert e.code==error,(e.code,e.read())
    def wait():
        for _ in range(250):
            s=job.status()
            if not s['active']:return s
            time.sleep(.025)
        raise TimeoutError(job.status())
    plan=call('/panorama/plan',cfg)
    assert len(plan['points'])==18
    args=dict(settings=cfg,revision=plan['revision'],confirmed=True)
    call('/panorama/capture',args,400)
    call('/panorama/demo',args)
    call('/panorama/stop',{})
    assert wait()['phase']=='Abgebrochen' and not photos and not port.commands
    app['ser']=port
    app['state'].update(motor='aus',verbindung='verbunden')
    call('/panorama/save',cfg)
    assert call('/panorama/config')['y_turn']==3200
    call('/panorama/capture',dict(args,confirmed=False),400)
    call('/panorama/capture',dict(args,revision='stale'),400)
    port.supported=False
    call('/panorama/capture',args)
    assert 'Firmware' in wait()['phase'] and not photos
    port.supported=True
    call('/panorama/test',dict(axis='y',pulses=10,confirmed=True))
    assert wait()['done']==1 and not photos
    assert any(line.startswith(b'P0,10,') for line in port.commands)
    call('/panorama/capture',args)
    for endpoint in ['/start','/camera/capture','/calibration/new','/motor-config']:
        call(endpoint,{},409)
    done=wait()
    assert done['done']==18 and port.commands[-1]==b'S\n',done
    manifest=job.root/done['id']/'manifest.json'
    assert len(call('/panorama/files/'+done['id'])['shots'])==18
    dst,count,cols,status=import_group(manifest,card,root/'out')
    assert count==18 and cols==6 and (dst/'0007_R002_C006_IMG_0007.CR2').exists()
    call('/panorama/capture',args)
    call('/stop',{})
    assert wait()['phase']=='Abgebrochen' and len(photos)==18
    def frame_cmd(op,**kwargs):
        cur=job.status()['frame']
        call('/panorama/'+op,dict(token=cur and cur['token'],**kwargs))
        return wait()['frame']
    manual=dict(cfg,method='first',spanX=8,spanY=5,invert_y=True)
    call('/panorama/arm',dict(settings=manual),400)
    zero=frame_cmd('arm',settings=manual,confirmed=True)
    call('/start',{},409)
    call('/panorama/save',cfg,400)
    call('/panorama/jog',dict(token=zero['token'],direction='down',steps=5000),400)
    first=frame_cmd('jog',direction='up',steps=200)
    assert first['pulses']==(0,-200)
    call('/panorama/jog',dict(token=zero['token'],direction='up',steps=200),400)
    def take(settings):
        layout=call('/panorama/plan',settings)
        i=len(port.commands)
        call('/panorama/capture',dict(settings=settings,revision=layout['revision'],confirmed=True))
        complete=wait()
        assert complete['phase']=='Serie abgeschlossen' and not complete['frame'],complete
        return layout,port.commands[i:]
    layout,commands=take(manual)
    assert layout['points'][0]['py']==-200 and commands==[b'S\n']
    frame_cmd('arm',settings=manual,confirmed=True)
    pair=dict(manual,method='corners',focal=600)
    call('/panorama/plan',pair,400)
    frame_cmd('jog',direction='left',steps=200)
    frame_cmd('mark',corner='a')
    frame_cmd('jog',direction='right',steps=500)
    frame_cmd('jog',direction='down',steps=500)
    b=frame_cmd('mark',corner='b')
    assert b['b'][0]>b['a'][0] and b['b'][1]<b['a'][1]
    layout,commands=take(pair)
    assert commands[0].startswith(b'P-500,-500,') and commands[-1]==b'S\n'
    assert layout['rows']>2 and layout['cols']==2
    assert any(p['px']==300 and p['py']==500 for p in layout['points'])
    frame_cmd('arm',settings=manual,confirmed=True)
    call('/panorama/stop',{})
    assert not job.status()['frame'] and port.commands[-1]==b'S\n'
    frame_cmd('arm',settings=manual,confirmed=True)
    app['move_state']['state']='A'
    assert not call('/panorama/status')['frame']
    print('OK: arm, four directions, stale commands, limits, first photo, corner return, lost hold')
    job.shoot=lambda: (_ for _ in ()).throw(RuntimeError('SD voll'))
    call('/panorama/capture',args)
    assert 'SD voll' in wait()['phase'] and port.commands[-1]==b'S\n'
    httpd.shutdown()
    httpd.server_close()
    print('OK: HTTP, mock XY + camera, conflicts, stop, SD failure, manifest and SD import')
