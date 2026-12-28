# AstroPanorama – ein Kamerakopf für Sterne und Panoramen

> **Mechanische Grundlage ist der [OG Star Tracker V2](https://www.printables.com/model/348574-og-star-tracker-v2) von [OG Star Tech](https://github.com/OG-star-tech/OG-star-tracker-).**
>
> Für meinen Aufbau habe ich die Heavy-Duty-Variante gedruckt. Vielen Dank an OG Star Tech für die Konstruktion, auf der dieses Projekt aufbaut. Wer den Tracker nachbauen möchte, findet die Originalteile beim V2-Modell. Dieses Repository enthält meine Erweiterungen und [ausgewählte CAD- und Druckdateien](cad/README.md).

Für lange Belichtungen am Nachthimmel muss die Kamera der scheinbaren Bewegung der Sterne folgen. Dafür habe ich den Tracker gebaut. Beim Arbeiten daran kam mir eine zweite Idee. Wenn ich die Drehachse senkrecht stelle und die Kamera zusätzlich nach oben und unten neigen kann, könnte ich mit demselben Aufbau auch ein mehrreihiges Telepanorama aufnehmen.

**Mein Ziel ist, draußen mit einem Kamerakopf zwischen zwei Betriebsarten wechseln zu können.** Motoren, Kamera und Aufnahmeablauf bediene ich in beiden Fällen vom Handy aus. Der Raspberry Pi 3 steuert meine Canon EOS 5D Mark III über USB. Ein Arduino Nano erzeugt die Schrittimpulse für die Motoren.

## 1 · Startracker – dem Sternenhimmel folgen

Für die [Nachführung](Startracker.md) richte ich die X-Achse parallel zur Erdachse aus. Entscheidend ist dabei, wohin die Drehachse zeigt. Die Kamera selbst kann schon auf das Motiv gerichtet sein.

Um die Ausrichtung zu messen, nimmt der Pi drei Sternfelder auf und dreht die X-Achse zwischen den Aufnahmen weiter. Die [Bildverarbeitung](polausrichtung/) gleicht die Sterne mit einem lokalen Katalog ab. Aus den drei Kameralagen, den Aufnahmezeiten und meinem Standort berechnet sie, wie weit ich die Montierung in Höhe und Azimut korrigieren muss. Die Hinweise sehe ich direkt im Bild. Die Stellschrauben bediene ich von Hand.

## 2 · Panorama – den Bildausschnitt abfahren

Für ein [Panorama](Panorama.md) stelle ich die X-Achse senkrecht. Sie schwenkt die Kamera nach links und rechts. Mein zusätzlicher **Tilt-Aufsatz mit Y-Motor** übernimmt die Neigung für die einzelnen Bildreihen.

Im Livebild kann ich das erste Bild oben links anfahren und die gewünschte Breite und Höhe angeben. Alternativ merke ich mir oben links und unten rechts je ein Eckbild. Aus Sensorgröße, Brennweite und gewünschter Überlappung berechnet der Pi die Positionen dazwischen.

Bei 150 mm im Querformat ergeben beispielsweise 60° × 20° Bildbereich und 30 % Überlappung auf meiner Canon **6 Spalten × 3 Reihen, also 18 Fotos**. Die Steuerung fährt die Reihen abwechselnd von links und rechts ab, wartet an jeder Position, bis die Kamera ausgeschwungen ist, und löst aus. Am PC möchte ich die Bilder anhand des Aufnahmeprotokolls in [Panorama Studio](panorama-studio/README.md) importieren und zusammensetzen.

## Was ich als Nächstes weiterentwickeln möchte

- **Polausrichtung im Feld prüfen.** Die Dreipunktmessung mehrfach am selben Standort durchführen und die Korrekturen mit einer unabhängigen Referenz vergleichen.
- **Die Kamera ausbalancieren.** Den Schwerpunkt von Kamera und Teleobjektiv näher an die [Neigeachse](cad/Tilt/Balance/README.md) bringen und prüfen, ob der Aufbau auch ohne Motorstrom sicher hält.
- **Den Umbau vereinfachen.** Mit den [Passmustern für den Schnellwechsel](cad/Schnellwechsel/) testen, wie ich von der Polhöhe zur senkrechten Panoramaachse komme, ohne die lange Gewindespindel ganz zurückdrehen zu müssen.
- **Eine vollständige Serie draußen testen.** Die tatsächlichen Winkel beider Achsen messen und am fertigen Panorama prüfen, ob die geplante Überlappung bis in die Bildecken reicht.

## Bedienung und Quellcode

| Aufgabe | Einstieg | Quellcode |
| --- | --- | --- |
| Sterne nachführen und Polachse ausrichten | [Startracker öffnen](http://startracker.local:8080/) · [Anleitung](Startracker.md) | [Websteuerung](websteuerung/) · [Bildverarbeitung](polausrichtung/) |
| Mehrreihige Panoramen aufnehmen | [Panorama öffnen](http://startracker.local:8080/panorama) · [Einrichtung, Test und Import](Panorama.md) | [Planer und Ablauf](websteuerung/panorama.py) · [Bedienung](websteuerung/panorama.html) |
| Mechanik bauen | [CAD und Druckstände](cad/README.md) | [Tilt-Konstruktion](cad/Tilt/Konstruktion/) |
| Panoramen zusammensetzen | [Panorama Studio](panorama-studio/README.md) | [C++ und Qt](panorama-studio/src/) |

## Erste Schritte

1. Im Netzwerk des Pi den passenden Modus öffnen. Für die Panorama-Vorschau sind weder Nano noch Kamera erforderlich. **Simulation** zeigt den Fahrweg ohne Hardwarebefehle.
2. Vor echten Aufnahmen die [XY-Firmware und Achsen](Panorama.md) einrichten. Beide Achsen zunächst ohne Kamera prüfen. Die XY-Firmware ist auf meinem Nano installiert. Der mechanische Test mit Kameralast steht noch aus.
3. Am PC **Panorama importieren.bat** aufrufen. Danach in **panorama-studio → Panorama starten.bat** die importierte Serie auswählen. Für Grob- und Teleaufnahmen getrennte Serien verwenden.

## Ordner und Daten

| Pfad | Inhalt | Git |
| --- | --- | --- |
| `websteuerung/` | Pi-Dienst, Website, Nano-Firmware und Tests | Quellcode |
| `polausrichtung/` | Python-Auswertung für Sternfelder | Quellcode, ohne lokale Sternkataloge |
| `cad/` | Erweiterungen zum OG V2, Tilt und Schnellwechsel | Eigene Tilt-Quellen und ausgewählte Druckstände |
| `panorama-studio/` | Eigenständige Windows-Anwendung | Code, Tests, Import und Buildskripte |
| `beispiele/` | Verkleinerte Sternfelder | Anonymisierte Vorschauen |
| `src/`, `platformio.ini` | Früherer X-Motortest mit automatischem Anlauf | Historischer Test, nicht für den Webbetrieb flashen |
| `data/` | Feldtests, Sternbilder, Aufnahmegruppen und Videos | Lokal |
| `panorama-studio/Bilder/`, `Pan*_Fein`, `Pan*_Grob`, `panorama-studio/data/` | Bildquellen, Probedaten und Exporte der Windows-App | Lokal |
| `lokal/`, `.venv/` | CAD-Arbeitsdateien, Kopierprotokoll, getrennte HALCON-Schulkopien und Python-Installation | Lokal |

## Entwicklung

Das gemeinsame Repository enthält die Codegeschichte des Trackers ohne die alten
privaten Aufnahmeordner. Die Historie von Panorama Studio ist als eigener
Entwicklungszweig zusammengeführt. Es sind keine Submodule erforderlich.
Die Originalprojekte bleiben als Sicherung erhalten. Für die Weiterentwicklung
nur diesen Ordner öffnen. Für eine Veröffentlichung einen neuen, leeren
Remote verwenden und die Nutzungsrechte der CAD-Bestandteile prüfen.

Die beiden Programme lassen sich separat testen. Die Pi-Software braucht zum
Betrieb zusätzlich Kamera-Bibliotheken und Indexdateien, siehe [Pi und Kamera](Startracker.md)
und [Polausrichtung](polausrichtung/README.md). Der PC-Test der Panoramaaufnahme
benötigt nur Python ab 3.11.

```powershell
.\.venv\Scripts\python.exe websteuerung\tests\panorama_test.py
.\.venv\Scripts\python.exe websteuerung\tests\field_test.py
```

Ein späteres Stacking-Modul kann die Bildquellen und Protokolle derselben
Aufnahmen lesen. Stacking ist noch nicht implementiert.

## Eigene Daten und Entwicklung

- **[beispiele/](beispiele/README.md)** enth?lt die freigegebenen Sternfelder. Neue Dateien bleiben zun?chst ignoriert. Vor einer Freigabe Bildinhalt, Metadaten und Rechte pr?fen.
- **data/** bleibt lokal f?r bestehende Importe, RAW-Dateien und Messreihen. **privat/** ist f?r eigene Einstellungen reserviert. Beide Ordner separat sichern. Git sch?tzt sie weder vor lokalem Zugriff noch vor einem erzwungenen Hinzuf?gen.
- F?r den Windows-Import kann eine lokale Datei **privat/pi.cmd** die Variablen PI_USER und SCHLUESSEL setzen. Letztere verweist auf den SSH-Schl?ssel im Benutzerprofil.
- Auf dem Pi liegt die Software unter **~/startracker/**. In **~/startracker/privat/nano-port** steht der vollst?ndige Pfad des eigenen Nano unter **/dev/serial/by-id/** in einer Zeile. Die Dienstvorlage verwendet den Beispielbenutzer pi. Vor der Installation eine lokale Kopie an den eigenen Benutzer und dessen Home-Verzeichnis anpassen.
- Vor einem Push mit **git diff --cached** die vorgemerkten ?nderungen pr?fen. Die lokale Pr?fung l?sst sich nach dem Klonen mit **git config --local core.hooksPath .githooks** aktivieren.
- Die beiden RAW-Benchmarks nutzen die Umgebungsvariable ASTRO_TEST_RAW als lokalen Bildpfad.
