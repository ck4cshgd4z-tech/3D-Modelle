#!/usr/bin/env python3
"""Gravur-Jig fuer Opinel N°07 auf dem xTool F1 Ultra: 3D-Druck-, Laserschnitt- und Gravurvorlagen.

Version 2: formschluessiges Nest nach Messschieber-Werten (generator/messer.py).
Aufruf (aus dem Projektordner laser-jig-opinel-07):
    python3 generator/generate.py               # Standard: 3 Plaetze, beide Seiten-Varianten
    python3 generator/generate.py --plaetze 2 --luft 0.3
Ausgabe: ausgabe/3d-druck, ausgabe/laser, ausgabe/xcs-vorlage, Vorschauen, pruefbericht.json
"""
import argparse
import json
import sys
from dataclasses import asdict, replace
from pathlib import Path

import cv2
import numpy as np
import trimesh
from manifold3d import CrossSection

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "gemeinsam"))
import jig as J  # noqa: E402
import mesh as gm  # noqa: E402  (gemeinsam/mesh.py: Export STL/3MF, Netzbericht)
from messer import Messer  # noqa: E402

VERSION = "2.0.0"
F1_FELD, F1_HOEHE, P2S_BETT = 220.0, 145.0, 256.0
SEITEN = {"logo_unten": "LogoUnten", "logo_oben": "LogoOben"}
ZONE = (25.0, 85.0, 8.0)       # Gravurfeld: von x, bis x, Hoehe (mm)


def to_trimesh(man):
    mg = man.to_mesh()
    return trimesh.Trimesh(np.asarray(mg.vert_properties)[:, :3], np.asarray(mg.tri_verts), process=True)


# ----------------------------------------------------------------------------- SVG
class Blatt:
    def __init__(self, m, p):
        self.m, self.p, self.W, self.L = m, p, p.breite(m), p.laenge(m)

    def flip(self, pts):
        return [(self.W - u, v) if self.p.seite == "logo_oben" else (u, v) for u, v in pts]

    def paths(self, cs, style):
        out = []
        for poly in cs.to_polygons():
            pts = self.flip([(float(u), float(v)) for u, v in poly])
            out.append("M " + " L ".join(f"{u:.3f},{v:.3f}" for u, v in pts) + " Z")
        return f'<path d="{" ".join(out)}" fill-rule="evenodd" {style}/>' if out else ""

    def doc(self, title, body):
        return (f'<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" '
                f'width="{self.W:.3f}mm" height="{self.L:.3f}mm" viewBox="0 0 {self.W:.3f} {self.L:.3f}">\n'
                f'<title>{title}</title>\n{body}\n</svg>\n')


def zone_cs(m, p, i):
    x0, x1, h = ZONE
    yc = float(np.mean([m.y_mitte(x) for x in np.linspace(x0, x1, 31)]))
    return CrossSection.square([h, x1 - x0]).translate([p.u_ruecken(m, i) + yc - h / 2, p.v_front + x0])


def write_laser(out, m, p, jig_uv, label):
    """Laserschnitt aus 3-mm-Platten: jede Lage ist der Hoehenschnitt des Jigs an ihrer Oberkante."""
    b = Blatt(m, p)
    lagen = J.laser_lagen(jig_uv, p.z_oben(m))
    duebel = CrossSection()
    for uc in (14.0, b.W - 14.0):
        duebel = duebel + CrossSection.circle(1.5, 32).translate([uc, b.L - p.rand_unten / 2])
    marks = CrossSection()
    for (uc, vc) in J.passkreuze(m, p):
        marks = marks + J._kreuz(uc, vc)
    marks = marks + J._text_cs(label, 3.2, (b.W / 2, b.L - p.rand_unten / 2), max_w=b.W - 20.0)
    cut = 'fill="none" stroke="#ff0000" stroke-width="0.1"'
    eng = 'fill="#0000ff" stroke="none"'
    files = []
    for k, lage in enumerate(lagen):
        teil = (CrossSection.square([b.W, b.L]) if k == 0 else lage + marks.offset(0.01)) - duebel
        body = b.paths(teil, cut) + ("\n" + b.paths(marks, eng) if k == len(lagen) - 1 else "")
        name = f"Opinel07_Jig_{p.plaetze}x_{SEITEN[p.seite]}_Lage{k + 1}von{len(lagen)}.svg"
        (out / name).write_text(b.doc(f"Lage {k + 1} von {len(lagen)} (3 mm, von unten)", body), encoding="utf-8")
        files.append(name)
    return files, lagen


def write_xcs_template(out, m, p):
    b = Blatt(m, p)
    body = ['<g id="jig_ausrichtung">' + b.paths(CrossSection.square([b.W, b.L]),
                                                 'fill="none" stroke="#1e6fd9" stroke-width="0.3"')
            + b.paths(J.nest_2d(m, p), 'fill="none" stroke="#9aa5b1" stroke-width="0.2"')]
    kreuze = CrossSection()
    for (uc, vc) in J.passkreuze(m, p):
        kreuze = kreuze + J._kreuz(uc, vc)
    body.append(b.paths(kreuze, 'fill="#1e6fd9" stroke="none"') + "</g>")
    knife = "".join(b.paths(J._poly([(p.u_ruecken(m, i) + y, p.v_front + x) for x, y in m.umriss()]),
                            'fill="none" stroke="#6b7280" stroke-width="0.2" stroke-dasharray="1,0.8"')
                    for i in range(p.plaetze))
    zones = "".join(b.paths(zone_cs(m, p, i), 'fill="none" stroke="#e11d48" stroke-width="0.3"')
                    for i in range(p.plaetze))
    body += [f'<g id="messer_kontur">{knife}</g>', f'<g id="gravurfelder_{ZONE[1] - ZONE[0]:.0f}x{ZONE[2]:.0f}mm">{zones}</g>']
    name = f"Opinel07_Gravurvorlage_{p.plaetze}x_{SEITEN[p.seite]}.svg"
    (out / name).write_text(b.doc("Gravurvorlage Opinel N°07 (blau = Ausrichtung, rot = Gravurfeld)", "\n".join(body)),
                            encoding="utf-8")
    return name


# ----------------------------------------------------------------------------- Pruefungen
def run_checks(m, p, jig_uv):
    res = []
    add = lambda n, ok, d: res.append((n, bool(ok), d))
    bb = jig_uv.bounding_box()
    dims = [round(bb[3] - bb[0], 2), round(bb[4] - bb[1], 2), round(bb[5] - bb[2], 2)]
    top_knife = p.z_achse(m) + max(h for _, h in m.hoehe_profil) / 2
    add("Jig passt ins Arbeitsfeld F1 Ultra (220 x 220 mm, Hoehe <= 145 mm)",
        dims[0] <= F1_FELD and dims[1] <= F1_FELD and top_knife <= F1_HOEHE, dict(jig_mm=dims))
    add("Jig passt aufs Druckbett P2S (256 x 256 mm)", max(dims[:2]) <= P2S_BETT, dict(jig_mm=dims))
    add("Jig ist ein zusammenhaengendes Teil", len(jig_uv.decompose()) == 1, dict(teile=len(jig_uv.decompose())))

    body = m.koerper()
    ov = lambda i=0, **kw: (J.messer_im_platz(m, p, i, body, **kw) ^ jig_uv).volume()
    for i in range(p.plaetze):
        v = ov(i)
        add(f"Platz {i + 1}: Messer (Messwerte) liegt ohne Kollision im Nest", v < 0.05,
            dict(ueberschneidung_mm3=round(v, 3)))
    gross = Messer(**{**m.__dict__, "zugabe": 0.75 * p.luft})
    v = (J.messer_im_platz(gross, p, 0) ^ jig_uv).volume()
    add(f"Streuung Holz: ein um {0.75 * p.luft:.2f} mm (radial) dickeres Messer passt noch", v < 0.05,
        dict(ueberschneidung_mm3=round(v, 3)))

    def grenze(f, step, lim):
        a = 0.0
        while a < lim and f(a + step) < 0.05:
            a += step
        return round(a, 2)
    laengs = (grenze(lambda a: ov(versatz=(a, 0)), 0.05, 3), grenze(lambda a: ov(versatz=(-a, 0)), 0.05, 3))
    quer = (grenze(lambda a: ov(versatz=(0, a)), 0.05, 3), grenze(lambda a: ov(versatz=(0, -a)), 0.05, 3))
    dreh = grenze(lambda a: ov(drehung=-a), 0.25, 15)
    add("Laengsspiel <= 0,5 mm (Taille und Griffende halten das Messer)", sum(laengs) <= 0.5,
        dict(plus_mm=laengs[0], minus_mm=laengs[1]))
    add("Querspiel <= 2 x Luft", sum(quer) <= 2 * p.luft + 0.11, dict(plus_mm=quer[0], minus_mm=quer[1]))
    add("Verdrehen zur Rueckenseite <= 5° (Schlitz bleibt waagerecht)", dreh <= 5.0, dict(grad=dreh))

    xs = np.linspace(ZONE[0], ZONE[1], 61)
    zt = p.z_achse(m) + np.array([m.hoehe(x) / 2 for x in xs])
    add("Fokushoehe im Gravurfeld schwankt <= 1,5 mm", float(np.ptp(zt)) <= 1.5,
        dict(min_mm=round(float(zt.min()), 2), max_mm=round(float(zt.max()), 2)))
    ueber = p.z_achse(m) + min(h for _, h in m.hoehe_profil) / 2 - p.z_oben(m)
    add("Griff ragt >= 6 mm ueber die Oberkante (greifbar, Laser frei)", ueber >= 6.0, dict(ueberstand_mm=round(ueber, 2)))
    add("Nestrand unter der Klingenebene (keine Hinterschneidung)", p.rand_unter_achse > 0,
        dict(rand_unter_achse_mm=p.rand_unter_achse))
    boden = p.z_achse(m) - p.luft - max(max(h for _, h in m.hoehe_profil), 16.7) / 2
    add("Bodendicke unter dem Nest >= 2,5 mm", boden >= 2.5, dict(boden_mm=round(boden, 2)))
    return res, dict(laengsspiel=laengs, querspiel=quer, drehspiel_ruecken_grad=dreh,
                     fokus_mm=[round(float(zt.min()), 2), round(float(zt.max()), 2)])


# ----------------------------------------------------------------------------- Vorschau
def heightfield(m, p, res=0.15):
    """Hoehenfeld von Jig und eingelegten Messern (Schraegansicht). Zeile 0 = Ring-Seite."""
    W, L = p.breite(m), p.laenge(m)
    nu, nv = int(round(W / res)) + 1, int(round(L / res)) + 1
    U, V = np.meshgrid(np.arange(nu) * res, np.arange(nv) * res)
    Z = np.full((nv, nu), p.z_oben(m), np.float32)
    nest = Messer(**{**m.__dict__, "zugabe": p.luft})
    knife = np.zeros_like(Z, bool)
    for i in range(p.plaetze):
        x, y = V - p.v_front, U - p.u_ruecken(m, i)
        zn = p.z_achse(m) - nest.oberseite_z(x, y)
        Z = np.where(~np.isnan(zn), np.minimum(Z, zn), Z)
        uc = p.u_ruecken(m, i) + m.breite(p.mulde_x) + 1.0
        mul = np.hypot(U - uc, V - p.v_front - p.mulde_x) <= p.mulde_r
        Z = np.where(mul, np.minimum(Z, p.z_achse(m) - 5.0), Z)
        zk = p.z_achse(m) + m.oberseite_z(x, y)
        sel = ~np.isnan(zk) & (zk > Z)
        Z = np.where(sel, zk, Z)
        knife |= sel
    if p.seite == "logo_oben":
        Z, knife = Z[:, ::-1], knife[:, ::-1]
    return Z.astype(np.float32), knife, res


def preview(out, m, p, name):
    import werkzeugsatz as ws
    Z, knife, res = heightfield(m, p)
    nv, nu = Z.shape
    X = (np.arange(nu) * res - p.breite(m) / 2)[None, :].repeat(nv, 0)
    Y = (p.laenge(m) / 2 - np.arange(nv) * res)[:, None].repeat(nu, 1)
    colors = np.where(knife[..., None], np.array([0.88, 0.70, 0.48]), np.array([0.72, 0.78, 0.86]))
    img = ws.oblique_render(Z, X, Y, res, (0.7, 0.7, 0.7), (p.breite(m) / 2 + 1, p.laenge(m) / 2 + 1),
                            elev_deg=45, colors=colors)
    cv2.imwrite(str(out / f"vorschau_3d_{name}.png"), img)
    # Draufsicht mit eingelegten Messern und Gravurfeldern (rot)
    hs = ws.hillshade(Z, res).astype(np.float32) / 255
    top = (np.clip(hs[..., None] * colors[..., ::-1], 0, 1) * 255).astype(np.uint8)
    s = 1 / res
    for i in range(p.plaetze):
        for poly in zone_cs(m, p, i).to_polygons():
            pts = np.array(Blatt(m, p).flip([(float(u), float(v)) for u, v in poly])) * s
            cv2.polylines(top, [pts.astype(np.int32)], True, (60, 30, 220), 2, cv2.LINE_AA)
    cv2.imwrite(str(out / f"vorschau_draufsicht_{name}.png"), top)


# ----------------------------------------------------------------------------- Ablauf
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ausgabe", default=str(HERE.parent / "ausgabe"))
    ap.add_argument("--plaetze", type=int, default=3)
    ap.add_argument("--luft", type=float, default=0.4, help="radiale Luft im Nest (mm)")
    a = ap.parse_args()
    out = Path(a.ausgabe)
    d3, dl, dx = out / "3d-druck", out / "laser", out / "xcs-vorlage"
    for d in (d3, dl, dx):
        d.mkdir(parents=True, exist_ok=True)
    m = Messer()
    files, checks, spiel = [], [], None
    for seite, tag in SEITEN.items():
        for n in sorted({a.plaetze, 1}, reverse=True):
            p = J.JigParams(plaetze=n, seite=seite, luft=a.luft)
            label = f"OPINEL 07 - {'LOGO UNTEN' if seite == 'logo_unten' else 'LOGO OBEN'}" if n > 1 else \
                f"07 {'UNTEN' if seite == 'logo_unten' else 'OBEN'}"
            print(f"[{tag}, {n} Platz/Plaetze] Jig aufbauen", flush=True)
            jig_uv = J.build_jig_3d(m, p, label)
            stem = f"Opinel07_Jig_{n}x_{tag}" + ("_Probe" if n == 1 else "")
            tm = to_trimesh(J.to_plate(jig_uv, m, p))
            gm.export(tm, d3 / stem)
            files += [f"3d-druck/{stem}.stl", f"3d-druck/{stem}.3mf"]
            rep = gm.mesh_report(tm)
            checks.append((f"Netz {stem}: wasserdicht/mannigfaltig",
                           rep["watertight"] and rep["winding_consistent"] and rep["volume_ok"], rep))
            if n == a.plaetze:
                c, s = run_checks(m, p, jig_uv)
                checks += [(f"[{tag}] {x}", ok, d) for x, ok, d in c]
                spiel = spiel or s
                lf, _ = write_laser(dl, m, p, jig_uv, label)
                files += [f"laser/{x}" for x in lf]
                files.append("xcs-vorlage/" + write_xcs_template(dx, m, p))
                preview(out, m, p, tag)
    p0 = J.JigParams(plaetze=a.plaetze, luft=a.luft)
    report = dict(version=VERSION, plaetze=a.plaetze, messer=asdict(m), spiel=spiel,
                  jig_mm=[round(p0.breite(m), 2), round(p0.laenge(m), 2), round(p0.z_oben(m), 2)],
                  parameter=asdict(p0), dateien=files,
                  pruefungen=[dict(name=n_, ok=bool(ok), detail=d) for n_, ok, d in checks])
    (out / "pruefbericht.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    failed = [n_ for n_, ok, _ in checks if not ok]
    for n_, ok, d in checks:
        print(("  OK    " if ok else "  FEHLER") + f"  {n_}  {d}")
    print("fertig" if not failed else f"{len(failed)} Pruefung(en) fehlgeschlagen")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
