# Umbau zwischen Polhöhe und Panorama

Stand 28.12.2026 · Vorentwurf und zwei druckbare Hilfsmittel, keine tragende Verriegelung.

## Prinzip

Die komplette M5-Spindel mit Gewindetraverse als entnehmbare Einheit belassen. Dadurch bleibt die eingedrehte Länge beim Abnehmen erhalten. Eine geteilte Kunststoffmutter mit Schnapphaken könnte unter Last aufspringen. Die lange Schraube allein zu lösen lässt die beiden Führungsbögen als Störkontur stehen.

Für den nächsten Entwurf die zwei schwarzen Flügel jeweils mit ihrem Fuß abnehmbar machen. Die vorhandenen Befestigungspunkte für die Abstützung nutzen und die durchgehende Verbindung mit gesichertem Metallbolzen oder unverlierbarer Schraube ausführen. Für die Spindel ist ein separat zu öffnender Lagerdeckel mit verliersicherer Metallverschraubung vorgesehen. Prüfen, ob die komplette Spindel auch am oberen Lager mit der vorhandenen Geometrie frei herauskommt. Der Schwenkkopf braucht in Panoramastellung eine eigene formschlüssige Sicherung gegen Aufklappen. Eine ungesicherte Scharnierverbindung reicht nicht.

Vor jedem Umbau Kamera entfernen, Kopf von Hand abstützen und Gewinde entlasten. Die ausgebauten Bauteile dürfen erst nach einer unabhängig geprüften Verriegelung unter Last entfallen.

## Geometrie

- OG-Modell der Gewindetraverse im STEP und der importierten FreeCAD-Baugruppe. Gesamtbreite 37,60 mm, Zapfen Ø5 mm, Lager 4668K117 mit Ø5 × Ø16 × 5 mm. Abstand der Spindelachse von der Querachse rund 8,20 mm. Das sind Maße der Referenz, das reale Druckteil kann abweichen.
- Lokale Heavy-Duty-STLs `arcs-for-hd.stl` und `main-bottom-part-hd.stl`. Fuß 12 × 18 mm. Bohrungen am Fuß Ø4,3 mm, je ca. 6 mm tief. Untere Bohrungsmitte 13 mm hinter der stirnseitigen Fläche, stirnseitige Mitte 3 mm über der Unterseite. Im unveränderten STL-Koordinatensystem liegt die Mitte links bei X −47,46 mm am Bogen und −48,46 mm an der Basis. Das kann aus der Exportposition stammen. Beim Ausrichten am Lochbild statt an der Außenkante prüfen.

## Druck und Prüfung

1. **01_HD_Fusslehre** auf die ebene Fläche legen. Der kleine 11,4 × 17,3 × 7 mm Block bildet die beiden Schraubrichtungen mit Ø3,6 mm Prüflöchern nach. Am leeren Sitz mit glatten Prüfstiften die Flucht beider Löcher prüfen. Das Teil ersetzt keinen Flügel und bekommt keine Gewindeeinsätze.
2. **02_Ablage_Spindel** flach auf dem Tisch einsetzen. Bei der ausgebauten Traverse beide Ø16-Lager von oben in die offenen Mulden legen. Die Spindel zur seitlichen Aussparung drehen, ihre freien Enden separat auflegen. Die Ablage dient dem Aufbewahren der voreingestellten Länge. Sie rastet nicht ein und wird nicht auf den Tracker montiert.
3. Beide Modelle sind per FreeCAD erstellt. Je ein gültiger Volumenkörper, geschlossene STL-Netze und kollisionsfreie nominale Lager in der Ablage wurden rechnerisch geprüft. Weder ein Drucktest noch eine Lastprüfung wurden durchgeführt. Zur Freigabe einer Schnellverriegelung fehlen am realen Aufbau die Maße des oberen Spindelendes, die Zugänglichkeit beider Zapfen, das seitliche Lochspiel und der freie Schwenkraum bei flach aufliegendem Kopf.

Die STEP-Dateien sind in Millimetern konstruiert. `Lehren.py` mit der Python-Umgebung von FreeCAD ausführen. Die Ausgabe landet unter `Ausgabe/`.
