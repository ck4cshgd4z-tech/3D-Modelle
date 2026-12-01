# Gravur-Jig für Opinel N°07 auf dem xTool F1 Ultra – Anleitung

Halter für **3 geschlossene Opinel N°07** zur Gravur der Griffseite: einlegen, lasern, rausnehmen.
Jedes Messer liegt reproduzierbar an derselben Stelle, das Gravurlayout muss nur einmal
ausgerichtet werden.

![Jig mit drei Messern](ausgabe/vorschau_3d_LogoUnten.png)

## So hält das Jig das Messer

- **Rückenkante** (gerade Seite gegenüber dem Klingenschlitz) liegt an zwei Auflagepunkten einer
  Anschlagleiste.
- **Griffende** liegt am Endanschlag.
- **Federzunge:** Sie sitzt auf der Schlitzseite genau zwischen den beiden Auflagepunkten und
  drückt das Messer an die Leiste. Damit ist die Lage eindeutig, auch wenn Griffbreiten etwas
  streuen. Die Zunge ist mitgedruckt und muss nicht montiert werden.
- **Ring:** Er liegt über einem Freistich, damit nur das Holz aufliegt und das Messer nicht kippt.
- **Griffmulden** in den Trennwänden erleichtern das Herausnehmen.

**Maße:**
- Jig 111,4 × 121,8 × 15 mm, passt ins Arbeitsfeld des F1 Ultra (220 × 220 mm).
- Die Griffoberseite liegt etwa **17,5–19,5 mm** über der Auflagefläche, dort fokussieren.

## Welche Variante?

| Datei-Kürzel | Messer liegt … | graviert wird … |
|---|---|---|
| **LogoUnten** (Standard) | mit dem Opinel-Aufdruck nach unten | die freie Griffseite (so personalisiert auch Opinel selbst) |
| LogoOben | mit dem Aufdruck nach oben | die Aufdruck-Seite |

Beide Varianten sind gespiegelt, weil die gerade Rückenkante auf der jeweils anderen Seite liegt.

## Dateien (`ausgabe/`)

| Ordner | Inhalt |
|---|---|
| `3d-druck/` | `Opinel07_Jig_3x_LogoUnten.3mf`/`.stl` (3 Plätze), `…_1x_…_Probe` (1 Platz zum Testen), dazu die LogoOben-Varianten |
| `laser/` | `…_Lage0_Grundplatte_1x.svg` und `…_Lage1-3_Rahmen_3x.svg` für Laserschnitt aus 3-mm-Platten (rot = schneiden, blau = gravieren) |
| `xcs-vorlage/` | `Opinel07_Gravurvorlage_3x_….svg` mit Jig-Umriss, Taschen, Messerkontur, **Gravurfeldern 60 × 8 mm** und Passkreuzen |

## Variante A: 3D-Druck (Bambu Lab P2S), empfohlen

- **Material:** PETG ist ideal für die Federzungen, PLA geht auch. Am Jig selbst wird nicht gelasert.
- **Einstellungen:** 0,2 mm Schichthöhe, 3 Wände, 15–20 % Füllung, keine Stützen. Flach drucken,
  so wie die Datei liegt.
- **Nach dem Druck:** Prüfen, ob die Federzungen frei federn (leicht mit dem Finger drücken).
  Falls eine an der Bodenplatte hängt, mit einem Cuttermesser vorsichtig freischneiden.
- **Tipp:** Zuerst das **Probestück mit 1 Platz** drucken (etwa 40 × 122 mm) und mit einem Messer
  testen.

## Variante B: Laserschnitt (ohne Federn)

1. Material: 3-mm-Sperrholz oder -Pappelholz (oder Acryl), 4 Zuschnitte, je etwa 112 × 122 mm.
2. Schneiden: `Lage0_Grundplatte` **1×**, `Lage1-3_Rahmen` **3×**. Die blaue Gravur (Passkreuze,
   Beschriftung) nur auf dem obersten Rahmen ausführen.
3. Verkleben: Lagen mit Holzleim stapeln. Zwei Dübel Ø 3 mm (oder Zahnstocher) in die Löcher
   stecken, damit alles fluchtet. Die gravierte Lage kommt nach oben.
4. Diese Version hat **keine Federzunge**: Das Messer beim Einlegen kurz an Rückenleiste und
   Endanschlag schieben.

## Arbeitsablauf am xTool F1 Ultra

1. **Jig einmal fixieren:** mittig ins Arbeitsfeld legen und mit Malerkrepp oder doppelseitigem
   Klebeband sichern, damit es sich zwischen den Durchgängen nicht verschiebt.
2. **Vorlage laden:** `xcs-vorlage/Opinel07_Gravurvorlage_3x_LogoUnten.svg` in xTool Creative Space
   importieren und im Kamerabild auf das Jig legen (blauer Umriss und Passkreuze). Mit der
   Rahmen- bzw. Vorschaufunktion kontrollieren, dass die Kreuze auf den gravierten Kreuzen am Jig
   sitzen.
3. **Gestalten:** Text oder Logo in die **roten Gravurfelder** setzen. Alle Hilfslinien (blau,
   grau, gestrichelt, rot) auf „nicht bearbeiten“ stellen oder löschen.
4. **Fokus:** auf die Oberseite eines eingelegten Messergriffs fokussieren (etwa 18–19 mm).
5. **Serie:** 3 Messer mit dem Logo nach unten einlegen (Ring zeigt nach oben, weg von der
   Beschriftung des Jigs), gravieren, herausnehmen, die nächsten 3 einlegen.

Gravurparameter für Buchenholz (Diodenlaser) liefert die Materialbibliothek von xTool Creative
Space. Am besten zuerst einen Testlauf mit dem Probestück machen.

## Genauigkeit und Anpassung

Opinel veröffentlicht nur die Länge (10 cm geschlossen). Breiten, Dicke und Ring habe ich aus
deinem Foto geschätzt, auf etwa ±1,5 mm genau. Das Jig ist so gebaut, dass das reicht: Die Lage
bestimmen Rückenkante und Griffende, die Federzunge gleicht ±1,5 mm Griffbreite aus (geprüft).

Für den letzten Feinschliff miss bitte ein Messer mit dem Messschieber:
1. Gesamtlänge geschlossen (Ringvorderkante bis Griffende)
2. Griffbreite an der breitesten Stelle am Griffende (Rücken bis Schlitzseite)
3. Griffdicke (Seite zu Seite) an der dicksten Stelle
4. Ringdurchmesser und Ringlänge

Mit diesen Werten in `generator/messer.py` erzeugt `python3 generator/generate.py` alles neu.
`python3 generator/check.py` prüft die Ausgaben.
