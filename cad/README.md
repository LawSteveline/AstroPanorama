# Mechanik und Druckstände

Die Ordner enthalten unterschiedliche Varianten. Die Dateinamen der Einzelteile
wurden beibehalten, damit CAD-Verknüpfungen innerhalb der Baugruppen erhalten bleiben.

| Aufgabe | Ablage im vollständigen lokalen Projekt |
| --- | --- |
| OG Star Tracker V2, CAD und Druckteile | `OG-V2/Cad model/`, `OG-V2/V2 files/` und `og-star-tracker-v2.stp` |
| Gedruckte Heavy-Duty-Variante | `OG-V2/Heavy duty/` mit vier STL-Dateien |
| Frühere eigene Inventor-Baugruppen | `Inventor-Eigenbau/` mit `TiltAufsatz.iam` und `og-star-tracker-v2.iam` |
| Referenz von OG Star Tech | `OG-Referenz/` mit Lizenz, Firmware, Stückliste und Druckteilen |
| Panorama-Aufsatz und ältere Varianten | `Tilt/CAD/` mit STEP, FreeCAD und Inventor |
| Montage und Platzprobe des ersten Entwurfs | `Tilt/Montage.pdf`, `Tilt/Vorschau.png` und `Tilt/CAD/Platzprobe_Tele.FCStd` |

## Neigung für die Panoramaaufnahme

- [Letzter STEP-Export mit zwei Spannschlitten](Tilt/CAD/TiltAufsatz_Zwei_Spannschlitten.stp) vom 27.12.2026.
- [Basisteile der Kompaktvariante mit Riemenrand](Tilt/Druck_Kompakt_Riemenrand/).
- [Drei geänderte Druckteile](Tilt/Druck_Zwei_Spannschlitten_Update/) für Positionen 01, 25 und 44. Dieser Update-Ordner ist kein vollständiger Drucksatz. Der lokale ZIP-Export liegt daneben.
- [Zusätzliche Variante für Bauteil 21](Tilt/CAD/TiltAufsatz_Kompakt_Riemenrand/21_Kameratraeger_mit_Sechskant_SW14.75.stl).
- [Berechnungen und Grenzen der ersten Konstruktion](Tilt/Konstruktion/README.md). Die erste FreeCAD-Quelle rekonstruiert nicht alle späteren Inventor-Änderungen.

Die Dateizeit bestimmt hier den letzten Konstruktionsstand. Welcher Satz
tatsächlich auf dem Drucker liegt, ist nicht dokumentiert. Die Kopien wurden
dateiweise geprüft. Externe Inventor-Referenzen und die mechanische Passung
der Teile sind separat zu prüfen.

Die Originaldateien aus dem [OG-Projekt](https://github.com/OG-star-tech/OG-star-tracker-)
und vom [V2-Modell](https://www.printables.com/model/348574-og-star-tracker-v2)
bleiben lokal. Wer nur das Git-Repository erhält, braucht für den vollständigen
Nachbau zusätzlich die zugehörigen Originale und Referenzteile.

## Umbauversuche vom 28.12.2026

- [Balance der Neigeachse und Parkgabel](Tilt/Balance/README.md) mit [interaktivem Momentenrechner](Tilt/Balance/Balance.html).
- [Schnellwechsel der Polhöhenverstellung](Schnellwechsel/) mit Passmustern für den unbelasteten Aufbau.

Die bisherigen Druckstände bleiben unverändert. Die neuen Muster dienen der Passprobe ohne Kamera.
