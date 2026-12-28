# Panorama Studio

Eine lokale Windows-11-Desktop-App für sehr große, mehrstufige RAW-Panoramen.

Panorama Studio setzt eine Weitwinkelserie zusammen und ergänzt passende Details aus Teleaufnahmen. Die Verarbeitung erfolgt in RAW-Bildgruppen und überlappenden Kacheln.

## Erster Build nach dem Klonen

Das Repository enthält den Quellcode, die Tests und die Startskripte. Die EXE,
persönliche Fotos und Exporte bleiben lokal. Für Windows werden MSYS2 UCRT64
unter `C:\msys64`, ein C++20-Compiler, CMake, Ninja, Qt 6.5 oder neuer,
OpenCV ab 4.8, LibRaw (raw_r), TIFF und JPEG benötigt.

Im Projektordner in PowerShell ausführen:

```powershell
$env:Path = "C:\msys64\ucrt64\bin;$env:Path"
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel 8
```

## Start

Unter Windows im Projektordner auf **Panorama starten.bat** doppelklicken.
Die eigenen Aufnahmeordner wählen, zum Beispiel **Pan1_Grob** für Weitwinkel und **Pan1_Fein** für Tele.
**Rasterspalten** auf **Automatisch** und **Projektion** auf **Kugelprojektion** stellen.
Bei unterschiedlich langen Reihen keine feste Spaltenzahl eintragen.
Ein neuer Dateiname schützt frühere Exporte vor dem Überschreiben.
Für dunkle Motive gibt es die optionale Einstellung **JPEG aufhellen und schärfen**
(auf der Kommandozeile `--view-jpeg`). Sie hebt Schatten an und verstärkt feine Kanten.
Das BigTIFF wird unabhängig von dieser Einstellung geschrieben.

Zum Neubauen mit MSYS2 UCRT64, Qt 6, OpenCV, LibRaw (raw_r), TIFF und JPEG
bei freigegebener PowerShell-Skriptausführung:

```powershell
.\scripts\build.ps1
.\scripts\run.ps1
```

Im Fenster wählst du den Weitwinkel- und den Tele-Ordner. Arbeitsdateien und Exporte
werden standardmäßig unter `data\work` bzw. `data\exports` abgelegt. Original-RAWs
bleiben unverändert an ihrem Ort.

Links werden Quelle, Ausgabe und Leistung gewählt. Rechts zeigt die App beim Start
die letzte Vorschau oder ein aktuelles JPEG im Ausgabeordner. Die Schaltfläche **100 %**
lädt die volle JPEG-Auflösung, sofern die Größe es zulässt. Ein Doppelklick zeigt das
Gesamtbild. Das Protokoll und die erweiterten Optionen können eingeblendet werden.

## Weitwinkel-Basis und Tele-Details

Unter **Auflösung** legt der Faktor die Breite und Höhe relativ zum beschnittenen
Weitwinkelpanorama fest. In allen Weitwinkelmodi bleibt dessen Bildausschnitt
erhalten. Als Basis ist auch ein einzelnes Bild möglich. Die Rasterspalten beziehen
sich auf die Basis.

| Auswahl | `--wide-scale` | Wirkung |
| --- | --- | --- |
| Weitwinkel 1× | `1` | Native Größe der Basis mit eingepassten Details |
| Weitwinkel 2× | `2` | Vorgabe mit vierfacher Pixelzahl |
| Weitwinkel 4× | `4` | 16-fache Pixelzahl, entsprechend mehr Arbeitsspeicher und Platz für Zwischendateien |
| Teleauflösung | `-1` | Maßstab der feinsten passenden Serie, geschätzt als 95. Perzentil der gemessenen Maßstäbe |
| Tele-Raster wie bisher | `0` | Die Teleaufnahmen bestimmen Ausschnitt und Größe, ein Weitwinkelbild kann Lücken füllen |

Die Option heißt in `scripts/run-headless.ps1` auch `-WideScale`. Bei sehr großen
Ausgaben **BigTIFF** wählen. JPEG erlaubt maximal 65.500 Pixel je Seite, das
lineare DNG muss einschließlich Vorschau und Kacheln unter 4 GiB bleiben.

Das Programm sucht jedes Telebild unabhängig von der Reihenfolge auf der
zusammengesetzten Übersicht. Es prüft die Lage anhand lokaler Strukturen.
Die Belichtung und die Farben kommen von der Basis. Nur dort, wo die Strukturen
auch lokal übereinstimmen, werden feine Helligkeitsdetails weich eingemischt.
Bei unsicheren Stellen, bewegten Motiven oder fehlender Teleabdeckung bleibt
die skalierte Übersicht erhalten. Hochskalieren erzeugt dort keine zusätzlichen
Motivdetails. Der Qualitätsbericht trennt zugeordnete Bilder und tatsächlich
genutzte Bildfläche. `detailPixels` zählt Pixel mit mehr als 2 % Tele-Gewicht.
Die Layout-Vorschau zeigt die Basis. Die feineren Details sieht man im Export.

## Lightroom

Für die Bearbeitung **Lineares DNG** wählen. Das Original-CR2 bleibt die einzige
Fassung mit dem unveränderten Sensormuster. Das Panorama ist demosaiziert, mit
Kamera-Weißabgleich, korrigierter Belichtung und Projektion. Bei gewähltem DNG
erfolgt die Verarbeitung in linearem ProPhoto RGB. Ein gleichzeitig gewähltes TIFF
oder JPEG wird daraus für die Anzeige umgerechnet. Die JPEG-Aufhellung betrifft nur das JPEG.

- Alle Eingaben müssen RAW-Dateien sein. Das unkomprimierte DNG 1.4 hat drei
  Kanäle mit je 16 Bit, eine kleine Vorschau und eine Größenobergrenze von 4 GiB.
  Für größere Projekte DNG abwählen und BigTIFF verwenden.
- In Lightroom Classic die DNG-Datei importieren, **Entwickeln → Details → Entrauschen**
  prüfen. Adobe führt lineare DNGs als unterstützte Formate auf. Die Erkennung
  einer extern erstellten DNG-Datei kann je nach Version und System abweichen.
  Die Originale für eine eventuelle Entrauschung vor dem Zusammenfügen behalten.
- [Adobe zu unterstützten Formaten](https://helpx.adobe.com/lightroom-classic/desktop/process-and-develop-photos/enhance-details.html)

## Helligkeitsunterschiede vermeiden

Für eine zusammenhängende Serie die Kamera auf **M** stellen, **Auto-ISO ausschalten**
und ISO, Verschlusszeit, Blende und Weißabgleich für alle Reihen beibehalten.
Vor der Serie die hellsten Motivteile prüfen. Sind die Farbkanäle dort bereits
abgeschnitten, kann der Abgleich die fehlenden Details nicht zurückholen.
Für eine bewusst aufgenommene Belichtungsreihe zuerst je Kameraposition ein
HDR-Bild erzeugen. Das Programm führt keine HDR-Fusion durch.

Bei gleicher Kamera und vollständigen RAW-Metadaten vergleicht Panorama Studio
die Belichtung der verbundenen Telebilder. Ab 0,2 EV Unterschied wird automatisch
ein gemeinsamer Weißabgleich verwendet, sofern die Kamera Multiplikatoren liefert.
Das Programm berücksichtigt ISO, Zeit und Blende und misst in überlappenden
Motivstellen nach. Die Korrektur wird vor der Tonkurve angewendet. Überstrahlte
Bereiche werden nach Möglichkeit durch intakte Überlappungen ersetzt. Bei
konstanter Belichtung bleibt der bisherige lokale Farbabgleich aktiv.

Der Abschlussdialog und der Qualitätsbericht nennen die Spanne und die verbleibende
Abweichung in EV. Die Zahlen beziehen sich auf die Mediane auswertbarer
Überlappungen, nicht auf jedes einzelne Pixel. Bei der automatischen Korrektur
kann ein lineares DNG dunkler erscheinen als die Anzeige, da es keine angehobene
Tonkurve enthält.

## Geschwindigkeit

**CPU-Threads** steuert die OpenCV-Parallelität. Automatisch lässt zwei logische
Prozessoren frei, soweit möglich. Die RAW-Entwicklung verwendet bis zu vier
parallele Decoder. Mit OpenMP teilt sich deren interne Verarbeitung das Threadbudget.
Das RAM-Budget begrenzt die RAW-Gruppen und die parallelen Kacheln. Es ist kein
hartes Limit für den gesamten Prozess. Beim erneuten Export im gleichen Arbeitsordner
entfällt die Nahtsuche, wenn projizierte Bilddaten, Masken und Positionen identisch
sind und die gespeicherten Masken die Integritätsprüfung bestehen.

Für einen langen Lauf ohne Oberfläche steht zusätzlich ein Kommando zur Verfügung:

```powershell
.\scripts\run-headless.ps1 -Base .\Pan1_Grob -Detail .\Pan1_Fein -Name pan1
```

Direkt an der EXE kann das RAM-Limit auch für einen langen Headless-Lauf gesetzt werden:

```powershell
.\build\bin\PanoramaStudio.exe --headless --base .\Pan1_Grob --detail .\Pan1_Fein --work .\data\work\pan1 --output .\data\exports --memory-gb 12
```

Mit `--analyze-only` berechnet die EXE die Verbindungen und den Qualitätsbericht
ohne abschließenden Export. Im Weitwinkelmodus wird dafür die Basis vollständig
entwickelt, damit die Telebilder präzise zugeordnet werden können.

Zusätzliche Optionen für die EXE sind `--dng`, `--no-tiff`, `--no-jpeg`
und `--threads 0` für automatische Parallelität. Beispiel für DNG und JPEG bei gleichem Arbeitsordner:

```powershell
.\build\bin\PanoramaStudio.exe --headless --base .\Pan1_Grob --detail .\Pan1_Fein --work .\data\work\pan1 --output .\data\exports --name pan1-dng --dng --no-tiff --threads 0
```

## Ausrichtung und Qualität

- Die Analyse nutzt halb aufgelöste RAW-Entwicklungen in derselben Orientierung wie der Export, mit einer Tonkurve zur Strukturerkennung. Die verkleinerten Vorschauen werden als PNG zwischengespeichert.
- Automatik mit 2 bis 128 Bildern der Basisserie gleicher Größe und gleicher gemeldeter Brennweite ab 35 mm verwendet ein gemeinsames Objektivmodell. Die Startschätzung geht von 36 mm Sensorbreite an der langen Kante aus. Bildpaare werden unabhängig von ihrer Dateireihenfolge verglichen.
- Die Optimierung bestimmt Drehungen, Brennweite und radiale Verzeichnung. Ein lokales Korrekturgitter kommt nur zum Einsatz, wenn sich Median und 90. Perzentil der Abweichungen auf zurückgehaltenen Punkten verbessern. Diese Punkte wurden zur globalen Ausrichtung verwendet. Die Messwerte beziehen sich auf die Vorschau, nicht direkt auf die RAW-Auflösung.
- Bei unzureichender Übereinstimmung, abweichenden Metadaten oder manueller Spaltenzahl greift die alternative OpenCV-Rasterausrichtung. Der automatische Beschnitt sucht ein zusammenhängendes Rechteck mit Bildabdeckung. Im bisherigen Tele-Modus gilt zusätzlich die folgende Regel. Weitwinkelbilder und nachträglich zugeordnete Telebilder außerhalb dieses Ausschnitts überspringt das Programm vor der RAW-Entwicklung und nennt sie im Qualitätsbericht. Das Weitwinkelbild füllt nur tatsächlich fehlende Pixel innerhalb dieses Ausschnitts.
- Die Projektion korrigiert die Objektivgeometrie in einem Abtastschritt. Ein räumlicher Farbabgleich, Graph-Cut-Nahtsuche und eine Laplace-Pyramide mit fünf Bändern reduzieren sichtbare Übergänge. Jede Kachel hat 64 Pixel Rand für die Berechnung.
- Das BigTIFF speichert 16 Bit je Farbkanal mit verlustfreier Kompression. Das JPEG nutzt 8 Bit und 4:4:4. Für die Weiterbearbeitung das TIFF verwenden.
- Der Bericht unter `reports/quality-report.json` nennt die verbundenen Telebilder. Der historische Wert `qualityScore` misst nur den Anteil verbundener Aufnahmen auf einer Skala bis 10000. Bewegte Wolken, Parallaxe und Motivwechsel können trotz vollständiger Abdeckung sichtbar bleiben.

## Tests für Kacheln, Ausrichtung und DNG

In einer UCRT64-Umgebung mit CMake und Ninja:

```powershell
cmake -S . -B build/verify -G Ninja -DCMAKE_BUILD_TYPE=Release -DPANORAMA_TESTS=ON
cmake --build build/verify --target PanoramaStudio blend_test alignment_test matcher_test projected_overlap_test tele_detail_test dng_test exposure_test
ctest --test-dir build/verify --output-on-failure
```
