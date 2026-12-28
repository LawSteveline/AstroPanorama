# Panorama aufnehmen

## Vorbereitung

Die [Panoramaseite](http://startracker.local:8080/panorama) gehört zum selben
Pi-Dienst wie der [Startracker](http://startracker.local:8080/). Ein Wechsel der
Seite führt keine mechanische Bewegung aus. Im Panoramabetrieb muss die
X-Achse senkrecht stehen. Die polare Aufstellung eignet sich dafür nicht.
Die aktuelle optische Achse wird bei jedem Start zum Nullpunkt.

Der Aufbau hat keine Positionssensoren. Die Software kennt die ausgegebenen
Impulse. Sie erkennt weder Schrittverluste noch einen rutschenden Riemen.
Die beiden Achsen teilen sich das aktive LOW-Signal D8. Während einer
Panoramaserie bleiben beide Treiber bis zum Ende aktiviert. Bei Stopp, nach
Abschluss oder bei Ausfall der seriellen Überwachung wird die Haltekraft
freigegeben. **Kamera und Neigeachse gegen Absinken sichern.** Die X-Nachführung
ist ein separater Betriebsmodus. Die gemeinsame Freigabe betrifft dort ebenfalls
beide gesteckten Treiber.

### Nano und Firmware

| Achse | Bewegung | STEP | DIR | Impulse je Motorumdrehung | Untersetzung |
| --- | --- | --- | --- | --- | --- |
| X | Schwenk oder Sternnachführung | D5 | D2 | 12.800 bei 0,9° und 1/32 | 101,25 laut Tracker-Einstellung |
| Y | Neigung | D6 | D3 | Messung erforderlich | (48/16) × (46/18) = 23/3 |

Die Y-Belegung folgt der [HW-702-Belegung](https://www.nznelectronics.co.nz/products/cnc-shield-v4-hw-702-arduino-nano-grbl-controller?variant=42914012889184).
X wurde im bisherigen Aufbau geprüft. Für Y fehlt der Test am realen Shield.
Der [TMC2209](https://www.analog.com/en/products/tmc2209.html) unterstützt per
STEP/DIR mehrere Auflösungen. Drei gesteckte Jumper lassen bei diesem Aufbau
keinen verlässlichen Rückschluss auf die reale Impulszahl zu. Die Einstellung
im Webformular ändert ausschließlich die Winkelberechnung.

Die neue HEX-Datei befindet sich auf dem Pi unter `~/startracker/steuerung_xy.hex`.
Zum Flashen zuerst die Kamera abnehmen, Mechanik abstützen, alle Aufträge
beenden und die Motorversorgung ausschalten. Den bekannten Nano über USB
mit dem Pi verbinden. Nach dem Verbindungsaufbau in PowerShell ausführen.

```powershell
ssh pi@startracker.local "sh ~/startracker/firmware_xy_update.sh"
```

Der Ablauf prüft den Leerlauf, sichert den Flash, schreibt und verifiziert
die Firmware und fragt ohne Bewegung `PANO,2` und `STOP` ab. Beim Wechsel
von Treibern, Motorsteckern oder Jumpern den Aufbau vorher vollständig
stromlos machen. Das ältere Programm in `src/main.cpp` gehört zum früheren
Einachstest und startet von selbst.

### Impulstest

1. Unbelastete, abgestützte Achse mit freiem Weg verwenden. Markierung an der Motorwelle anbringen. Im Abschnitt **Achsen und Impulstest** die Achse Y wählen. Mit zehn Impulsen beginnen.
2. Bewegungsrichtung und Drehwinkel an der Motorwelle prüfen. Bei geeigneter freier Mechanik weitere gleichgerichtete Testschritte zählen. Impulse pro Umdrehung ergeben sich aus der Summe der Impulse mal 360 geteilt durch den gemessenen Motorwinkel. Beispiel mit 400 Impulsen und 45° an der Motorwelle ergibt 3.200 Impulse pro Umdrehung.
3. Den tatsächlich gemessenen Wert für Y eintragen. Im Beispiel ergeben sich 3.200 × 23 / 3 / 360 ≈ 68,15 Impulse je Grad Neigung. Wer stattdessen den Abtriebswinkel misst, muss die Untersetzung herausrechnen.
4. Die Vorzeichen so prüfen, dass positive Positionen rechts und oben liegen. Die Testbuttons senden rohe Impulse. Die Optionen zur Umkehr gelten für das Panorama. X übernimmt die Konfiguration aus dem Tracker.
5. Individuell geprüfte Fahrgrenzen setzen und speichern. Die Startwerte ±90° in X und ±20° in Y sind Planungswerte ohne Freigabe für eine bestimmte Montage. Auch innerhalb dieser Grenzen können Stativ, Objektiv oder Kabel anstoßen. Nach dem Test die Ausgangsstellung neu festlegen.

## Planung und Aufnahme

Für das Beispiel werden an der Canon EOS 5D Mark III 36 × 24 mm,
5.760 × 3.840 Pixel, Querformat, 150 mm, X von −30° bis +30°, Y von −10°
bis +10° und 30 % Überlappung gewählt. Der Plan enthält **6 Spalten × 3 Reihen**.
Bei 150° Breite und gleicher Höhe sind es **16 × 3**. Bei 600 mm und 60° × 20°
sind es **25 × 13**. Zuerst eine kleine Reihe ohne Nutzlast testen.

Der Bildwinkel beträgt je Achse 2 × arctan(Sensorlänge / (2 × Brennweite)).
Vertikal rechnet der Planer an den Bildrändern mit einem etwas kleineren Winkel.
Die äußersten Fotos decken die gewünschten Bildränder ab. Die Zwischenräume
werden gleichmäßig verteilt. Bei einem Bereich kleiner als der Bildwinkel
reicht ein mittiges Foto. Überlappung und Pixelmaße sind Näherungen für ein
geradlinig abbildendes Objektiv. Projektionsverzerrung, Parallaxe, Beschnitt
und große Neigungen können die tatsächliche Abdeckung verändern.

- **Simulation** zeigt die Reihenfolge ohne Hardwarezugriff. Oben links beginnt die Fahrt. Jede zweite Zeile wird in Gegenrichtung aufgenommen.
- **Panorama aufnehmen** verwendet die manuell eingestellte Brennweite, feste Kameraeinstellungen, manuellen Fokus und ein einzelnes RAW- oder JPEG-Format. Die Eingabe der Belichtungsdauer dient nur der Zeitprognose. Der Pi prüft die Kameraeinstellungen vor der ersten Bewegung.
- Jeder Punkt wird aus dem absoluten Zielwinkel gerundet. Der Nano verteilt die X- und Y-Impulse auf eine gemeinsame Rampe. Nach Fahrbestätigung und Ausschwingen löst der Pi aus. Erst die bestätigte Kameradatei gibt die nächste Position frei.
- Die bisherige Rampe erreicht maximal 500 Hauptschritte pro Sekunde. Für das erste Beispiel sind etwa 20 Minuten plus USB- und Speicherzeit einzuplanen. Das Handy kann getrennt werden. Der Pi führt die Serie weiter.
- **Stopp** beendet die Fahrt. Ein ausgelöstes Bild kann noch gespeichert werden. Es gibt keine automatische Rückfahrt oder Fortsetzung nach einem Neustart. Anschließend den Nullpunkt neu prüfen.

## Am PC zusammensetzen

1. Auf der Panoramaseite **Aufnahmeprotokolle auf dem Pi** öffnen und die JSON-Datei der Serie herunterladen. Auf dem Pi liegt sie unter `~/startracker/panoramen/<ID>/manifest.json`. Die Originalfotos bleiben auf der Kamerakarte.
2. Karte in den PC einlegen und im Projektordner **Panorama importieren.bat** öffnen. Erst das JSON-Protokoll und dann den DCIM-Ordner auswählen. Die Kopien landen in `panorama-studio/Bilder/Pi/<ID>/`. Die Dateinamen beginnen mit der laufenden Nummer, Zeile und Spalte. Die Quelle bleibt unverändert.
3. **panorama-studio/Panorama starten.bat** öffnen und den importierten Bildordner wählen. Für vollständige Reihen die Spaltenzahl aus dem Plan verwenden. Für eine abgebrochene Reihe den Inhalt zuvor prüfen.
4. Für ein mehrstufiges Panorama an derselben Stelle eine Grob- und eine Tele-Serie separat aufnehmen und importieren. Beide Ordner in [Panorama Studio](panorama-studio/README.md) zuordnen. Das Zoomobjektiv wird von Hand verstellt.

## Quellcode und Tests

Die Weboberfläche steht in `websteuerung/panorama.html`, Planung und Ablauf in
`websteuerung/panorama.py`. `server.py` übernimmt die Geräte und die Sperren.
Die alte Firmware nutzt weiter `V` für das Tracker-Protokoll. Die neue meldet
zusätzlich auf `Q` die Fähigkeit `PANO,2`. Erst eine bestätigte Nullbewegung
aktiviert die koordinierte Fahrt. Ohne regelmäßige Lebenszeichen vom Pi
schaltet der Nano nach rund drei Sekunden ab.

```powershell
.\.venv\Scripts\python.exe websteuerung\tests\panorama_test.py
.\.venv\Scripts\python.exe websteuerung\firmware_bauen.py
```

Der erste Test simuliert beide Geräte und den Import. Der zweite Befehl erzeugt
mit der lokal installierten AVR-Toolchain `websteuerung/steuerung_xy.hex`.
Zum Aktualisieren des Pi gehören die HTML-Dateien, die Python-Module und
das Update-Skript in `~/startracker/`. Der Dienst heißt `startracker`.
