#!/bin/sh
# Manual invocation only. Mechanically secure the camera and remove motor power.
set -eu
cd $HOME/startracker
port=$(cat "$HOME/startracker/privat/nano-port")
case "$port" in /dev/serial/by-id/*) ;; *) echo "Nano-Port pruefen"; exit 1 ;; esac
test -c "$port" || { echo 'Bekannter Nano nicht angeschlossen.'; exit 1; }
test -s steuerung_xy.hex
python3 - <<'PY'
import urllib.request,json
def get(path):
    return json.load(urllib.request.urlopen('http://127.0.0.1:8080/'+path,timeout=4))
s=get('status')
pan=get('panorama/status')
if (s['motor']!='aus' or s['verbindung']!='verbunden' or pan['active'] or pan.get('frame')
    or get('calibration/status')['busy'] or get('motor-test/status')['busy']
    or get('series/status')['active'] or get('astro/status')['busy']
    or get('experiments/status')['video']['active'] or get('camera/raw-status')['state']=='läuft'):
    raise SystemExit('Vor dem Update alle Aufträge und Motoren stoppen.')
PY
pid=$(systemctl show -p MainPID --value startracker.service)
test "$pid" -gt 1
trap 'kill -USR2 "$pid" 2>/dev/null || true' EXIT
kill -USR1 "$pid"
sleep 2
if fuser "$port" >/dev/null 2>&1; then echo 'Schnittstelle belegt'; exit 1; fi
backup=$(mktemp -d $HOME/startracker/firmware-vor-xy-XXXXXXXX)
avrdude -c arduino -p m328p -P "$port" -b 115200 -U "flash:r:$backup/backup.hex:i"
echo "Sicherung $backup/backup.hex"
avrdude -c arduino -p m328p -P "$port" -b 115200 -D -U flash:w:steuerung_xy.hex:i
python3 - "$port" <<'PY'
import serial,time,sys
with serial.Serial(sys.argv[1],9600,timeout=2) as nano:
    time.sleep(2)
    nano.reset_input_buffer()
    for cmd,reply in [(b'Q\n',b'PANO,2'),(b'R\n',b'RAMP,3'),(b'H\n',b'STOP')]:
        nano.write(cmd)
        if nano.readline().strip()!=reply:
            raise SystemExit('Versions- oder Stoppprüfung fehlgeschlagen.')
    print('XY-Firmware bestätigt, Motoren aus.')
PY
