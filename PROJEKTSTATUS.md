# Projektstatus

**Stand: 01.12.2026** · `main` enthält alle fertigen Arbeiten · Arbeitszweig
`claude/beautiful-mendel-b054dg` ist gleich `main`

## Überblick

| Projekt | Version | Zustand |
|---|---|---|
| `leder-praegung-auto` (Muscle-Car-Patch) | 1.1.0 | fertig, alle Prüfungen bestanden, Druck-/Prägetest beim Nutzer offen |
| `logo-anhaenger-popko` (Popko-Logo + PKD-Emblem) | 1.0.0 | fertig, alle Prüfungen bestanden, Druck-/Prägetest beim Nutzer offen |
| `laser-jig-opinel-07` (Gravur-Jig für xTool F1 Ultra) | 1.0.0 | fertig, alle Prüfungen bestanden, Probedruck/Gravurtest beim Nutzer offen |
| `gemeinsam/` (Werkzeugbau-Bibliothek) | – | Prägeprojekte nutzen alles, das Jig nur `mesh.py`/Vorschau |

## gemeinsam/ – Werkzeugbau-Bibliothek (seit 15.11.2026)
- `dies.py` (Matrize/Patrize als Höhenfelder, Stifte, Sacklöcher, Anschläge, Beschriftung),
  `mesh.py` (wasserdichtes Netz, Reduktion, STL/3MF), `werkzeugsatz.py` (Gesamtablauf,
  Vorschauen, Prüfungen, Prüfbericht) und `pruefe_ausgabe.py` (unabhängige Dateiprüfung).
- Nach dem Umbau ist das Auto-Werkzeug geometrisch identisch zu v1.1 (Raycast-Vergleich
  0,0000 mm, gleiche Volumina, 23/23 und 35/35 Prüfungen).

## leder-praegung-auto – Prägewerkzeug „Muscle-Car-Patch“ · Version 1.1.0

### Umgesetzt
- Relief aus dem Foto abgeleitet: Kontur segmentiert, Ledernarbung entfernt, Plastik per
  Shape-from-Shading, Tiefenebenen (Scheiben, Räder, Grill, Einlass, Scheinwerfer, Spiegel),
  Karosseriefugen auf druckbare Breite, Naht-, Trenn- und Schnittkanten-Rille.
- 1 Matrize (spiegelverkehrt) und 3 Patrizen (Leder 1,2 / 1,6 / 2,0 mm). Platten 126 × 78 mm,
  Patch 90 × 41 mm, Zuschnitt 100 × 52 mm. Passstifte mit Verdrehschutz, Sacklöcher, Anschläge.
- v1.1: Patrize beruhigt, die Unruhe aus der reinen Erosion („Golfball“) ist weg.
- Prüfungen: `generate.py` 23/23, `check.py` 35/35.

### Bekannte Einschränkungen
- Die Plastik ist aus einem einzigen Foto rekonstruiert und kein Messwert. Die Fugen um die
  Scheibenwischer sind leicht unruhig, das ferne Hinterrad ist weniger scharf als das Vorderrad.

## logo-anhaenger-popko – Popko-Design Logo · Version 1.0.0

### Umgesetzt
- Vorlage: Pfad-SVG des Nutzers (Schrift „abnes“ in Pfade umgewandelt).
- **Gesamtlogo:** Anhänger 60 × 30 mm, Logo 48,5 × 8,8 mm (Ring, POPKO, DESIGN). DESIGN von
  0,34 auf 0,40 mm verstärkt. PKD im kleinen Ring weggelassen, es wäre nur 0,7 mm hoch.
- **PKD-Emblem:** rund, Ø 45 mm (Vorgabe: höchstens 50 mm), Ring Ø 33 mm, P/K/D 5,4 mm hoch.
- Machart: Nahtrand, gepolstertes Feld, Logo erhaben durch Kantenabschrägung (0,38 mm).
  Die Patrize ist ein glattes Kissen. Je Form 1 Matrize und 3 Patrizen (1,2 / 1,6 / 2,0 mm).
- Prüfungen: `generate.py` 28/28 (Logo) und 26/26 (Emblem), `check.py` 35/35 je Form.

## laser-jig-opinel-07 – Gravur-Jig Opinel N°07 · Version 1.0.0 (01.12.2026)

### Umgesetzt
- Messermodell aus dem Nutzerfoto: Länge 100 mm (Hersteller), Ring Ø 14,1 × 18,5 mm,
  Griffbreite 16,3 → 22,4 mm, Dicke 14,5–16,5 mm (Schätzung, ±1,5 mm).
- Jig mit 3 Plätzen, 111,4 × 121,8 × 15 mm. Rückenanschlag mit 2 Auflagepunkten, Endanschlag,
  Federzunge (print-in-place), Ringfreistich 2 mm, Griffmulden, Passkreuze, Beschriftung.
- Ausgaben: 3D-Druck (3 Plätze und 1-Platz-Probestück, je LogoUnten/LogoOben), Laserschnitt-Lagen
  (SVG, 3-mm-Platten), Gravurvorlage für xTool Creative Space (SVG mit Gravurfeldern 60 × 8 mm).
- Prüfungen: `generate.py` 36/36 (Kollision, Toleranz ±1,5 mm, Federweg und -spannung, Höhen,
  Arbeitsfeld), `check.py` 27/27.

### Offen
- Probedruck und Gravurtest. Messschieber-Werte des Nutzers (Länge, Breite am Ende, Dicke, Ring)
  fehlen noch. Damit `generator/messer.py` aktualisieren und neu erzeugen.

## Offen / nur beim Nutzer prüfbar
- Probedruck auf der Bambu Lab P2S und Prägetest mit echtem Leder für alle drei Formen (Auto,
  Gesamtlogo, Emblem). Rückmeldung des Nutzers steht noch aus.
- Je nach Testergebnis feinjustieren: Prägetiefe, Anschlaghöhe (`stop_factor`), Stiftspiel
  (`hole_clear`), beim Logo `bevel_depth` und die Mindeststriche.

## Vorschläge (nicht umgesetzt)
- Lederempfehlung in die Anleitungen übernehmen: Vorderteil 1,6 mm pflanzlich gegerbt,
  Rückenteil 1,0–1,2 mm, Hohlräume hinterfüttern. Im Chat beantwortet, Übernahme angeboten.
- Variante für die 0,2-mm-Düse mit feineren Fugen, Lamellen und DESIGN-Buchstaben.
- Schablonen für Rückenteil und Schlüssellasche; Goldakzente des Logos per Heißfolie.

## Übergabe
- **Stand 01.12.2026:** Neues Projekt `laser-jig-opinel-07` v1.0.0 ist fertig, geprüft (36/36 und
  27/27) und in `main`. `gemeinsam/werkzeugsatz.oblique_render` hat den optionalen Parameter
  `colors` bekommen. Regressionstest: Auto-, Logo- und Emblem-Werkzeuge sind geometrisch identisch
  (Raycast 0,0 mm, gleiche Volumina), alle Vorschauen pixelgleich, 23/23, 28/28 und 26/26
  Prüfungen. Die Repo-Dateien dieser Projekte sind deshalb unverändert geblieben.
- **Für den Nutzer:**
  - **Opinel-Jig:** Probestück (1 Platz) drucken und testen. Dann mit dem Messschieber messen
    (Länge, Griffbreite am Ende, Dicke, Ring) und die Werte zurückmelden. Anleitung:
    `laser-jig-opinel-07/ANLEITUNG.md`.
  - **Prägewerkzeuge:** Druck- und Prägetest stehen noch aus.
  - **Übergabe-ZIPs:** `Opinel07_Gravur_Jig_v1.0.zip`, `Popko_Logo_Praegung_v1.0.zip`,
    `Lederpraegung_MuscleCar_v1.1.zip`.
- **Für den nächsten Assistenten:**
  - Zuerst `CLAUDE.md` lesen, dann `git fetch` und `git pull`.
  - Druckdateien nur über die Generatoren erzeugen, danach das jeweilige `generator/check.py`
    ausführen. Beides muss mit Exit-Code 0 enden.
  - Änderungen an `gemeinsam/` betreffen alle Projekte: neu erzeugen (am besten in einen
    Testordner mit `--ausgabe`) und Geometrie und Vorschauen mit dem Repo-Stand vergleichen.
  - Eine reine Neuerzeugung ändert die 3MF-Bytes (zufällige IDs), solche Dateien nicht unnötig
    committen.
  - Nach jedem Arbeitsschritt diese Übergabe aktualisieren, committen und hochladen. Fertiges
    nach `main` (dauerhaft freigegeben).
- **Umgebung:** Python 3.13, Pakete in `requirements.txt` (OpenCV mit contrib-Modulen,
  svgelements, manifold3d). Laufzeit: Auto etwa 2 Minuten, Logo etwa 5 Minuten, Jig unter
  1 Minute.
