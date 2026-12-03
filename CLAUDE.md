# Regeln für KI-Assistenten (identisch mit AGENTS.md)

Dieses Repository wird abwechselnd von mehreren KI-Assistenten bearbeitet (Claude, Codex u. a.).
`CLAUDE.md` und `AGENTS.md` haben **immer denselben Inhalt**. Wer eine der beiden Dateien ändert,
ändert die andere mit.

## Zusammenarbeit
1. **Vor jeder Aufgabe** den neuesten Stand holen (`git fetch` und `git pull` auf `main` bzw. dem
   Arbeitszweig) und `PROJEKTSTATUS.md` lesen, besonders den Abschnitt „Übergabe“.
2. Auf einem eigenen Arbeitszweig arbeiten. Fertige und **getestete** Arbeit selbst nach `main`
   übernehmen (Merge, dann Push).
3. **Nach jeder Aufgabe** die „Übergabe“ in `PROJEKTSTATUS.md` neu schreiben: Stand, was erledigt
   ist, was offen ist, worauf der Nächste achten muss.
4. Wichtige technische oder fachliche Entscheidungen kurz in `ENTSCHEIDUNGEN.md` festhalten.
5. Klar trennen zwischen *umgesetzt*, *geplant* und *nur vorgeschlagen*. Nie behaupten, etwas sei
   getestet, wenn kein Test lief.
6. Dokumentation und Nutzertexte auf Deutsch, kompakt und widerspruchsfrei halten.

## Projektstruktur
- Jedes Modell bekommt einen eigenen Ordner, z. B. `leder-praegung-auto/`, mit:
  `quelle/` (Vorlagen), `generator/` (reproduzierbare Skripte), `ausgabe/` (Druckdateien und
  Vorschauen) und `ANLEITUNG.md`.
- `gemeinsam/` enthält den projektübergreifenden Werkzeugbau: `dies.py`, `mesh.py`,
  `werkzeugsatz.py` (Ablauf, Vorschauen, Prüfungen) und `pruefe_ausgabe.py`. Projekte liefern
  nur ihre Sichtseite (`F_form`, `grooves`, `outer`). Keine Kopien dieses Codes in Projekte!
  Wer `gemeinsam/` ändert, erzeugt **alle** Projekte neu und prüft sie (Geometrie-Vergleich mit
  dem letzten Stand).
- Druckdateien werden **nur über den Generator** erzeugt, nie von Hand bearbeitet. Zuerst
  Parameter oder Code ändern, dann neu erzeugen.
- `*.stl` wird nicht versioniert (Größe). Versioniert werden `.3mf`, Vorschauen und Prüfbericht.
  STL-Dateien entstehen lokal über den Generator oder werden als ZIP übergeben.

## Projekt `leder-praegung-auto` (Prägewerkzeug Leder)
- Pipeline: `relief.py` (Foto → Höhenkarte der Leder-Sichtseite F) → `gemeinsam/` (Matrize,
  Patrizen, Netz, Vorschauen, Prüfungen) über `generate.py`, danach `check.py` (unabhängige
  Dateiprüfung).
- Koordinaten: Plattenmitte = Ursprung, x nach rechts, y nach oben. Array-Zeile 0 = oberer Rand
  (+y). Fotozeilen laufen nach unten, deshalb beim Umrechnen y spiegeln (`relief_to_plate`).
- Die **Matrize** trägt die Sichtseite F und das volle Detail. Sie wird zum Druck um die y-Achse
  gewendet und ist dadurch spiegelverkehrt. Die **Patrize** entsteht aus der Formfläche (ohne
  schmale Rillen): flache Mulden werden begrenzt aufgefüllt, dann folgen Kugel-Erosion um die
  Lederstärke, Glättung der Erosionsgrate und halbe erhabene Mitteldetails. Der Mindestspalt
  beträgt 0,85 × Lederstärke. Eine reine Erosion ergibt eine unruhige „Golfball“-Oberfläche
  (siehe ENTSCHEIDUNGEN Nr. 12).
  **Alle schmalen Rillen** (Karosseriefugen, Naht-, Trenn- und Schnittkanten-Rille) gibt es nur in
  der Matrize. Die Verdichtung an diesen Rillen darf höchstens 50 % betragen (wird geprüft).
- Nachgezeichnete Bildbereiche (`shapes.py`) gelten nur für `quelle/foto.jpg`. Bei einem neuen
  Foto neu zeichnen und mit `generate.py --kontrollbild` kontrollieren.
- Abnahmekriterium: `generate.py` und `check.py` enden mit Exit-Code 0 (alle Prüfungen OK).

## Projekt `logo-anhaenger-popko` (Logo-Prägung)
- Vorlage ist die Pfad-SVG (`quelle/popko_design_logo_pfade.svg`). Die Schrift „abnes“ ist nicht
  installiert, deshalb nie die Text-SVG verwenden.
- Zwei Formen in `generator/generate.py` (`VARIANTEN`): `logo` (60 × 30 mm, ohne PKD-Buchstaben,
  weil sie zu klein wären) und `emblem` (PKD im Kreis, Ø 45 mm, höchstens 50 mm laut Nutzer).
- Logo erhaben durch Kantenabschrägung in der Matrize (`grooves`). Die Patrize ist ein glattes
  Kissen. Mindeststrich 0,40 mm (0,4-mm-Düse), Verdichtung höchstens 50 % (wird geprüft).

## Projekt `laser-jig-opinel-07` (Gravur-Jig)
- Prismatische Teile, darum CAD-Volumen mit `manifold3d` (`generator/jig.py`), kein Höhenfeld.
  Für Export und Netzbericht wird `gemeinsam/mesh.py` mitbenutzt.
- Seit v2 sind die Messermaße in `generator/messer.py` Messschieber-Werte des Nutzers
  (`quelle/massskizze_nutzer.jpg`). Das Jig ist ein formschlüssiges Nest (Unterhälfte + 0,4 mm
  Luft), der Klingenschlitz liegt waagerecht. Prüfungen: keine Kollision, Längs-, Quer- und
  Drehspiel, Fokusschwankung, Bodendicke.
- Varianten `LogoUnten` (Standard: Gravur der freien Seite) und `LogoOben` (gespiegelt). 3D-Druck,
  Laserlagen und XCS-Vorlage teilen dieselben Koordinaten.

## Stand sichern und Komprimierung (Regel des Betreibers, 01.12.2026)
- **Laufend sichern:** Nach jedem abgeschlossenen Arbeitsschritt und jeder wichtigen Entscheidung sofort die „Übergabe“ in `PROJEKTSTATUS.md` aktualisieren, committen und hochladen – nicht erst am Ende einer Sitzung und nicht erst vor einer Komprimierung, denn die kommt ohne Vorwarnung.
- **Beim Zusammenfassen (Komprimierung) erhalten:** Auftrag des Betreibers im Wortlaut, erledigte und offene Schritte, Entscheidungen mit Begründung, geänderte Dateien und Arbeitszweig, noch nicht gesicherte Änderungen, Testergebnisse, nächster Schritt.
- **Nach einer Komprimierung:** zuerst `PROJEKTSTATUS.md` und `git status` lesen, nicht gesicherte Änderungen sichern, dann weiterarbeiten.
- **Automatik in Claude Code:** `.claude/settings.json` gibt diese Punkte vor der Komprimierung (Hook `PreCompact`) und danach (Hook `SessionStart`, Auslöser `compact`) aus.
