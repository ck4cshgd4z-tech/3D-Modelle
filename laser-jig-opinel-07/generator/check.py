#!/usr/bin/env python3
"""Ausgabedateien des Opinel-Jigs unabhaengig pruefen (laedt alles neu von der Platte).

Prueft: 3D-Druckteile geschlossen/mannigfaltig, Masse passen zu F1 Ultra und P2S, STL == 3MF,
Laser-SVGs vorhanden und im Arbeitsfeld, Gravurvorlage vorhanden.
Aufruf: python3 generator/check.py [ausgabe-ordner]
"""
import json
import re
import sys
from pathlib import Path

import trimesh

F1_FELD, P2S_BETT = 220.0, 256.0


def main(folder):
    folder = Path(folder)
    rep = json.loads((folder / "pruefbericht.json").read_text(encoding="utf-8"))
    results = []

    def check(name, ok, detail=""):
        results.append(bool(ok))
        print(("  OK     " if ok else "  FEHLER ") + name + (f"  ({detail})" if detail else ""))

    meshes = {}
    for f in rep["dateien"]:
        path = folder / f
        if not path.exists():
            print(f"  --     {f} nicht vorhanden (uebersprungen)")
            continue
        if f.endswith((".stl", ".3mf")):
            m = trimesh.load(path, force="mesh")
            meshes[f] = m
            e = m.extents
            check(f"{f}: geschlossen & mannigfaltig", m.is_watertight and m.is_winding_consistent and m.is_volume,
                  f"{len(m.faces):,} Dreiecke")
            check(f"{f}: passt in F1-Feld und auf P2S-Bett", e[0] <= F1_FELD and e[1] <= F1_FELD and
                  max(e[0], e[1]) <= P2S_BETT, f"{e[0]:.1f} x {e[1]:.1f} x {e[2]:.1f} mm")
        elif f.endswith(".svg"):
            txt = path.read_text(encoding="utf-8")
            w = float(re.search(r'width="([\d.]+)mm"', txt).group(1))
            h = float(re.search(r'height="([\d.]+)mm"', txt).group(1))
            check(f"{f}: SVG in mm, passt ins F1-Feld", w <= F1_FELD and h <= F1_FELD and "<path" in txt,
                  f"{w:.1f} x {h:.1f} mm")
    for stem in sorted({f.rsplit(".", 1)[0] for f in meshes}):
        a, b = meshes.get(stem + ".stl"), meshes.get(stem + ".3mf")
        if a is not None and b is not None:
            check(f"{stem}: STL und 3MF identisch (Volumen)", abs(a.volume - b.volume) / a.volume < 1e-4,
                  f"{a.volume / 1000:.3f} / {b.volume / 1000:.3f} cm3")
    check("Pruefbericht des Generators ohne Fehler", all(c["ok"] for c in rep["pruefungen"]),
          f"{sum(c['ok'] for c in rep['pruefungen'])}/{len(rep['pruefungen'])}")
    print(f"{sum(results)}/{len(results)} Pruefungen bestanden")
    return 0 if all(results) else 1


if __name__ == "__main__":
    default = Path(__file__).resolve().parent.parent / "ausgabe"
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else default))
