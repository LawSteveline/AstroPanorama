# Konstruktion und Prüfumfang

Die vollständige Baugruppe liegt in `../CAD/og-star-tracker-v3-Tilt.stp`. Im Original-STEP sind nur die losen Instanzen von Motor mit Ritzel und Riemen ersetzt. Der Aufsatz verwendet die Motor- und Ritzelgeometrie des Exports. Der Motor wurde neu ausgerichtet, das Ritzel auf der Welle verschoben. Die beiden neuen Riemenkörper zeigen nur die Rücken entlang der berechneten Bahn. Die gedruckten Scheiben tragen gerundete Zahnlücken im 2-mm-Raster. Lager, Gewinde, Normteile und Einsätze sind vereinfacht.

## Nachvollziehen

In FreeCAD 1.1 die Datei `Tilt.FCStd` oder `Platzprobe_Tele.FCStd` öffnen. Im Baum „Neigung einstellen“ anklicken. Den Wert „Neigung“ unter Daten ändern. Die gemeinsame Kippachse verläuft entlang X, das Objektiv zeigt bei 0° nach +Y. Die rote Auflage definiert Z = 0. Die Bewegung ist geometrisch gekoppelt. Es gibt keine automatische Kollisionssperre. Die Schrauben, Kugeln und Riemenzähne werden nicht als einzelne bewegliche Kontakte simuliert.

Die Rahmenbreite folgt aus 80 mm links und 94 mm rechts von der optischen Achse. Die Unterseite der Kameraauflage liegt bei 39, die Oberseite bei 53 und die Kippachse bei 128 mm. Der kurze Fuß einer Stativschelle ist als Kontaktfläche günstiger als das Gehäusegewinde einer Kamera mit langem Objektiv. Der gesamte Verstellweg beträgt 88 mm. Beim Prüfkörper ist der Bolzen mittig. Andere Positionen bitte separat prüfen.

## Berechnung

Für eine offene Riemenführung mit Teilkreisradien r und R, Abstand c und α = asin((R − r) / c) ergibt sich die Wirklänge aus 2 c cos(α) + π (R + r) + 2 α (R − r). Das Skript löst diese Gleichung für 122 mm. Die Mittelpunkte liegen bei Z = 73,396 / 100,455 / 128,000. Die Zahneingriffe am kleinen Rad betragen nominal 6,03 und 7,11 Zähne. Die Untersetzung ist (48 / 16) × (46 / 18) = 23 / 3. Pro Grad Neigung werden Motorschritte pro Umdrehung × Mikroschrittfaktor × 23 / 1080 benötigt. Keine Annahme über Treiber, Strom oder Motordrehmoment.

Die Langlöcher ergeben theoretische Verstellwege von ±1,35 an der Zwischenachse und ±2,25 am Motor. Die Endlagen der Langlöcher sind Montagehilfen. Vor dem Anziehen die Freigängigkeit zu Motorgehäuse, Schraubenköpfen und Flanschen prüfen. Eine Welle mit abweichender Länge kann eine andere Ritzelstellung erfordern. Zentrierbund Ø 22, Lochbild 31 × 31, Welle Ø 5, Riemenmitte 22,5 vor Motorflansch.

## Prüfumfang am Ausgabestand

- Beide STEP-Dateien wurden erneut importiert. 53 Positionen und 76 Volumenkörper im Aufsatz, vier direkte Unterbaugruppen und 614 Volumenkörper im Gesamtmodell. Die Originaldatei bleibt unverändert.
- Neu konstruierte Druckteile wurden als Einzelkörper geprüft. Bei allen 14 STLs sind alle Kanten paarweise entgegengesetzt orientiert, das Volumen positiv, ohne entartete Dreiecke.
- Die Prüfung der Nennlage erfasste Schnittvolumen zwischen Bauteilen mit überlappenden Hüllquadern sowie den Anschluss an rote Auflage und Fotobolzen. Motor und sein Originalritzel sind als zusammengehörende Referenz behandelt. Wellen, Schrauben und Muttern verwenden vereinfachte Nennmaße. Die Prüfung umfasst keine Toleranzrechnung oder Montagewegsimulation.
- Stichproben an der leeren Wiege mit gelöster Parkposition zwischen −90° und +90°. Separate Prüfung der Tele-Hülle von −30° bis +30° in 1°-Schritten gegen den Rahmen und einen reservierten Zylinder R 145 von Z −180 bis Z 0. Erster Übertritt in diesen konservativen Bereich bei −24° bzw. +22°. Die Zylindergrenze ist keine gemessene reale Endlage. Untergrund, Kabel, Sonnenblende, ausgefahrener Zoom und konkretes Stativ zusätzlich prüfen.
- Der Testkörper ist ein frei gewählter großer DSLR-Bauraum. Er enthält keine belastbare Massenverteilung. Bei 3 kg und nur 10 mm Schwerpunktversatz entstehen allein durch die Schwerkraft bereits rund 0,29 Nm. Das ist ein Rechenbeispiel. Die mechanischen Reserven von Tracker, Riemen und Aufsatz sind nicht bekannt.

## Neu aufbauen

Im CAD-Ordner neben der Original-STP ausführen. Die Skripte ersetzen die generierten CAD- und Druckdateien. Für Änderungen in einer Arbeitskopie arbeiten. Die Konstanten am Anfang von `Tilt.py` steuern die Hauptmaße. Bei geänderten Maßen auch Achslängen, Prüfkörper und Anschläge kontrollieren. Die bebilderte Anleitung beschreibt den gelieferten Stand.

```powershell
& 'C:\Program Files\FreeCAD 1.1\bin\freecadcmd.exe' -c "exec(open('Tilt/Konstruktion/Tilt.py',encoding='utf8').read())"
& 'C:\Program Files\FreeCAD 1.1\bin\python.exe' 'Tilt/Konstruktion/STEP_Export.py'
& 'C:\Program Files\FreeCAD 1.1\bin\python.exe' 'Tilt/Konstruktion/STL_Pruefung.py'
```

Der zweite Schritt ist auf den vorhandenen Inventor-Export vom 25.12.2026 und die STEP-Struktur von FreeCAD 1.1.3 zugeschnitten. Dessen ursprüngliche Baugruppen und Farben werden beim Einfügen des Tilt-Aufbaus beibehalten. Ein anderer STEP-Export kann andere Instanznummern besitzen.

## Projektbezug

Grundmodell [OG Star Tracker](https://www.printables.com/model/348574-og-star-tracker), lokale Fassung `og-star-tracker-v2.stp`. Anpassung um die abnehmbare motorisierte Tilt-Achse. Lizenzhinweis des mitgelieferten OG-Projekts [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Die Teilung, Riemen und Lager wurden am Modell und mit den Angaben zum vorhandenen Material abgeglichen. Der [2GT-Profilquerschnitt von MISUMI](https://in.misumi-ec.com/pdf/fa/2014/p1_1459.pdf) dient als geometrische Referenz, mit Druckzugabe. Die [Canon 5D Mark III](https://www.usa.canon.com/support/p/eos-5d-mark-iii) dient nur zur Größenorientierung. Die [Bundhülse](https://www.ekinsun.com/de/gewindeadapter/stativgewinde-adapter/) vor dem Druck anhand der angegebenen Sollmaße auswählen.
