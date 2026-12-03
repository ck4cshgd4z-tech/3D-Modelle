# Gravur-Jig für Opinel N°07 auf dem xTool F1 Ultra – Anleitung (v2)

Halter für **3 geschlossene Opinel N°07**: einlegen, lasern, rausnehmen. Seit v2 liegt jedes
Messer in einem **Nest**, das die untere Griffhälfte nach deinen Messschieber-Werten nachformt
(0,4 mm Luft). Der Klingenschlitz liegt dabei **waagerecht**, die Klinge parallel zur Auflage.

![Jig mit drei Messern](ausgabe/vorschau_3d_LogoUnten.png)

## So hält das Jig das Messer

- **Drehlage:** Das breite, flache Griffende (25,3 × 17,6 mm) passt nur waagerecht ins Nest.
  Das Messer kann sich höchstens etwa 3° verdrehen (geprüft).
- **Länge:** Die Taille bei 70 mm und das Griffende halten das Messer in Längsrichtung
  (Spiel 0,2 mm).
- **Quer:** Spiel ±0,4 mm.
- **Einlegen:** Der Nestrand liegt 1 mm unter der Klingenebene, das Messer fällt senkrecht
  hinein. Es gibt keine Federn und nichts klemmt.
- **Herausnehmen:** Der Griff ragt etwa 9 mm über das Jig. Eine Fingermulde an der Schlitzseite
  hilft beim Greifen.

**Maße:**
- Jig 96,3 × 119,9 × 12 mm, passt mit viel Luft ins Arbeitsfeld des F1 Ultra.
- Fokus: Die Griffoberseite liegt im Gravurfeld **21,4–22,6 mm** über der Unterseite des Jigs.

## Varianten

| Kürzel | Messer liegt … | graviert wird … |
|---|---|---|
| **LogoUnten** (Standard) | mit dem Opinel-Aufdruck nach unten | die freie Griffseite |
| LogoOben | mit dem Aufdruck nach oben | die Aufdruck-Seite |

Ein Probestück mit 1 Platz gibt es für beide Varianten.

## Dateien (`ausgabe/`)

| Ordner | Inhalt |
|---|---|
| `3d-druck/` | `Opinel07_Jig_3x_LogoUnten.3mf`/`.stl`, `…_1x_…_Probe`, dazu die LogoOben-Varianten |
| `laser/` | `…_Lage1von4.svg` bis `…_Lage4von4.svg`: 4 Lagen aus 3-mm-Platten (rot = schneiden, blau = gravieren) |
| `xcs-vorlage/` | Gravurvorlage mit Jig-Umriss, Nestern, Messerkontur, **Gravurfeldern 60 × 8 mm** und Passkreuzen |

## Variante A: 3D-Druck (Bambu Lab P2S), empfohlen

- **Material:** PLA oder PETG, 0,2 mm Schichthöhe, 3 Wände, 15 % Füllung.
- **Stützen:** keine. Das Nest ist offen nach oben, es gibt keine Überhänge.
- **Tipp:** Zuerst das **Probestück** drucken (36 × 120 mm, etwa 40 g). Wenn ein Messer zu stramm
  sitzt, `--luft 0.5` verwenden, wenn es zu lose sitzt, `--luft 0.3` (siehe unten).

## Variante B: Laserschnitt

- 4 Lagen aus 3-mm-Sperrholz, jede Lage einmal schneiden.
- Lage 1 ist die volle Grundplatte, Lage 4 trägt Passkreuze und Beschriftung.
- In der Reihenfolge 1 → 4 verleimen. Zwei Dübel Ø 3 mm in den Löchern sorgen dafür, dass alles
  fluchtet.
- Die Lagen bilden die Mulde als Treppe nach. Das Messer liegt dann auf den Stufenkanten, sitzt
  aber genauso fest.

## Arbeitsablauf am xTool F1 Ultra

1. **Jig fixieren:** mittig ins Arbeitsfeld legen und mit Malerkrepp sichern.
2. **Vorlage ausrichten:** die passende `xcs-vorlage/…svg` in xTool Creative Space importieren und
   im Kamerabild über die Passkreuze ausrichten. Mit der Rahmenfunktion kontrollieren.
3. **Gestalten:** Text oder Logo in die roten Gravurfelder setzen. Alle Hilfslinien auf „nicht
   bearbeiten“ stellen oder löschen.
4. **Fokus:** auf die Griffoberseite stellen, etwa 22 mm.
5. **Serie:** einlegen (Ring zeigt weg von der Beschriftung des Jigs), gravieren, herausnehmen,
   nächste 3 einlegen.

## Anpassen

Die Messwerte stehen in `generator/messer.py`.

```bash
python3 generator/generate.py --luft 0.3      # strammer
python3 generator/generate.py --plaetze 4
python3 generator/check.py
```
