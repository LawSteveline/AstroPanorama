# Tilt · Balance und Parkstellung

## Warum die Kamera kippt

Das Foto zeigt einen hohen Kugelkopf zwischen Kippachse und Kamera. Die Achse verläuft beim kompakten Träger 21 rund 17,5 mm unter der oberen Auflage. Der Kugelkopf und der Abstand zur Objektivachse kommen hinzu. Ohne Masse und Schwerpunktlage des Objektivs ist das reale Moment unbekannt.

[Balance-Rechner](Balance.html) im Browser öffnen. Bei 3 kg bewegter Masse, 140 mm Schwerpunktabstand nach oben und 20° Neigung ergibt sich selbst ohne Längsversatz ein Kippmoment von 1,41 Nm. Bei 30 mm Abstand sinkt es auf 0,30 Nm. Das sind Rechenbeispiele.

## Empfohlener Umbau

1. Für Panorama den Kugelkopf abnehmen, sofern die Montage das zulässt. Das Teleobjektiv mit seiner Stativschelle über eine niedrige, gegen Herausrutschen gesicherte Metallschiene vorn und hinten verschiebbar montieren. Schraubengewinde und wirksame Einschraublänge am realen Teil prüfen.
2. Für den nächsten CAD-Stand eine U-Wiege mit seitlichen, höhenverstellbaren Lagern vorsehen. Ziel ist eine Kippachse durch den gemeinsamen Schwerpunkt der bewegten Teile. Dazu braucht es die Maße der montierten Schelle, der Schiene und die Schwerpunktlage bei beiden Zoom-Enden. Einen festen Gegenballast auf dem jetzigen schmalen Rahmen vermeide ich wegen der zusätzlichen Last.
3. Bei gesicherter Last zuerst die Längsposition für waagerechte Lage ausgleichen, dann das Verhalten bei Neigung in beide Richtungen prüfen. Wenn es in beide Richtungen weiterkippt, liegt der Schwerpunkt zu hoch. Die Balance kann sich beim Zoomen ändern. Für nahe Motive zusätzlich auf Parallaxe achten.
4. Eine zusätzliche Untersetzung 5:1 ergäbe rechnerisch 38,33:1 statt 7,67:1 und bei gleicher Impulsfrequenz ein Fünftel der Geschwindigkeit. Das ist keine Garantie für Selbsthemmung. Vor Auswahl Stellmoment, Spiel, Wirkungsgrad, Bauraum und zulässige Last prüfen. Für stromloses Halten eine dafür dimensionierte, stromlos geschlossene Bremse oder formschlüssige mechanische Arretierung verwenden. Die aktuelle Steuerung schaltet nach der Serie und bei Stopp die gemeinsam freigegebenen Treiber ab. Kein automatischer Bremsenausgang vorhanden.

## Parkgabel · unbelastetes Passmuster

Die Gabel hilft beim Ausrichten des **leeren** Kameraträgers in der Waagerechten. Sie ist keine Lastsicherung, keine Bremse und kein Fahranschlag. Vor jeder Motorbewegung vollständig herausnehmen. Nicht mit montierter Kamera ausprobieren.

- Grundlage sind die STL-Dateien aus Druck_Zwei_Spannschlitten_Update/01 und die separate Trägervariante 21 mit SW14,75. Der STEP-Gesamtexport benennt noch SW11,1.
- Achsmitte Z 35,0 mm, Trägerunterkante Z 24,0 mm, Rahmenoberseite an den Auflagepunkten Z 9,4 mm. Nennspalt 14,6 mm. Am Druckteil nachmessen, auch links und rechts der mittigen Verschraubung.
- Parkgabel.stl flach drucken. 36 × 44 × 14,2 mm, zwei 5 mm breite Zinken, mittig 26 mm frei. Die 0,4 mm Luft lassen etwas Restbewegung zu. Parkgabel.py erzeugt die STL und prüft gerichtete Kantenpaare und Volumen.
- Von der kurzen, offenen Rahmenkante aus unter den waagerechten Träger schieben. Zinken parallel zur Blickrichtung, Griff außen. Bei Widerstand sofort zurückziehen. Spalt an den echten Teilen, Schraubenüberstände und Freigang vor Ort prüfen.
- Die STL-Netze wurden an einzelnen Punkten vermessen. Keine vollständige Kollisionssimulation oder Belastungsprüfung. Einrastung und Lastaufnahme sind bewusst nicht vorgesehen.

Quellen zur Haltung der Last siehe [SEW, Abschnitt Selbsthemmung](https://download.sew-eurodrive.com/download/pdf/27797880.pdf#page=56).
