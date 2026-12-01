#!/usr/bin/env python3
"""Gravur-Jig fuer Opinel N°07 auf dem xTool F1 Ultra: 3D-Druck-, Laserschnitt- und Gravurvorlagen.

Aufruf (aus dem Projektordner laser-jig-opinel-07):
    python3 generator/generate.py               # Standard: 3 Plaetze, beide Seiten-Varianten
    python3 generator/generate.py --plaetze 2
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

VERSION = "1.0.0"
F1_FELD = 220.0          # xTool F1 Ultra: Arbeitsfeld 220 x 220 mm, Objekthoehe bis 145 mm
F1_HOEHE = 145.0
P2S_BETT = 256.0
PLA_E = 3500.0           # MPa
PLA_GRENZ = 25.0         # MPa, zulaessige Biegespannung Federzunge (Dauerbetrieb, PLA)
SEITEN = {"logo_unten": "LogoUnten", "logo_oben": "LogoOben"}


def log(msg):
    print(msg, flush=True)


def to_trimesh(man):
    mg = man.to_mesh()
    return trimesh.Trimesh(np.asarray(mg.vert_properties)[:, :3], np.asarray(mg.tri_verts), process=True)


# ----------------------------------------------------------------------------- SVG
def _flip_u(p, pts):
    return [(p.breite - u, v) if p.seite == "logo_oben" else (u, v) for u, v in pts]


def svg_paths(cs, p, style):
    out = []
    for poly in cs.to_polygons():
        pts = _flip_u(p, [(float(u), float(v)) for u, v in poly])
        d = "M " + " L ".join(f"{u:.3f},{v:.3f}" for u, v in pts) + " Z"
        out.append(d)
    if not out:
        return ""
    return f'<path d="{" ".join(out)}" fill-rule="evenodd" {style}/>'


def svg_doc(p, title, body):
    return (f'<?xml version="1.0" encoding="UTF-8"?>\n'
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{p.breite:.3f}mm" height="{p.laenge:.3f}mm" '
            f'viewBox="0 0 {p.breite:.3f} {p.laenge:.3f}">\n<title>{title}</title>\n{body}\n</svg>\n')


def laser_layers(m, p, label):
    """2D-Teile fuer Laserschnitt aus 3-mm-Platten: Grundplatte + 3 gleiche Rahmen (ohne Federn)."""
    outer = CrossSection.square([p.breite, p.laenge])
    duebel = CrossSection()
    for uc in (14.0, p.breite - 14.0):
        duebel = duebel + CrossSection.circle(1.5, 32).translate([uc, p.laenge - p.rand_unten / 2])
    grund = outer - J.freistich_2d(m, p) - duebel
    rahmen = outer - J.taschen_2d(m, p) - duebel
    marks = CrossSection()
    for (uc, vc) in J.passkreuze(p):
        marks = marks + J._kreuz(uc, vc)
    marks = marks + J._text_cs(label, 3.2, (p.breite / 2, p.laenge - p.rand_unten / 2), max_w=p.breite - 20.0)
    return grund, rahmen, marks


def write_laser(out, m, p, label):
    grund, rahmen, marks = laser_layers(m, p, label)
    cut = 'fill="none" stroke="#ff0000" stroke-width="0.1"'
    eng = 'fill="#0000ff" stroke="none"'
    tag = SEITEN[p.seite]
    files = []
    f1 = out / f"Opinel07_Jig_{p.plaetze}x_{tag}_Lage0_Grundplatte_1x.svg"
    f1.write_text(svg_doc(p, "Grundplatte 3 mm (1x schneiden)", svg_paths(grund, p, cut)), encoding="utf-8")
    f2 = out / f"Opinel07_Jig_{p.plaetze}x_{tag}_Lage1-3_Rahmen_3x.svg"
    f2.write_text(svg_doc(p, "Rahmen 3 mm (3x schneiden, oberste Lage mit Gravur)",
                          svg_paths(rahmen, p, cut) + "\n" + svg_paths(marks, p, eng)), encoding="utf-8")
    files += [f1.name, f2.name]
    return files, grund, rahmen


def write_xcs_template(out, m, p):
    """Gravurvorlage fuer xTool Creative Space: Jig-Umriss, Taschen, geschaetzte Messerkontur,
    Gravurfelder und Passkreuze in Jig-Koordinaten (mm)."""
    body = []
    outline = CrossSection.square([p.breite, p.laenge])
    body.append('<g id="jig_ausrichtung">' + svg_paths(outline, p, 'fill="none" stroke="#1e6fd9" stroke-width="0.3"')
                + svg_paths(J.taschen_2d(m, p, mit_mulde=False), p, 'fill="none" stroke="#9aa5b1" stroke-width="0.2"'))
    kreuze = CrossSection()
    for (uc, vc) in J.passkreuze(p):
        kreuze = kreuze + J._kreuz(uc, vc)
    body.append(svg_paths(kreuze, p, 'fill="#1e6fd9" stroke="none"') + '</g>')
    knife = []
    zones = []
    for i in range(p.plaetze):
        u0, v0 = p.u_ruecken(i), p.v_front
        pts = [(u0 + y, v0 + x) for x, y in m.umriss()]
        knife.append(svg_paths(J._poly([(u, v) for u, v in pts]), p,
                               'fill="none" stroke="#6b7280" stroke-width="0.2" stroke-dasharray="1,0.8"'))
        z = CrossSection.square([8.0, 60.0]).translate([u0 + 5.0, v0 + 25.0])
        zones.append(svg_paths(z, p, 'fill="none" stroke="#e11d48" stroke-width="0.3"'))
    body.append('<g id="messer_kontur_geschaetzt">' + "".join(knife) + '</g>')
    body.append('<g id="gravurfelder_60x8mm">' + "".join(zones) + '</g>')
    f = out / f"Opinel07_Gravurvorlage_{p.plaetze}x_{SEITEN[p.seite]}.svg"
    f.write_text(svg_doc(p, "Gravurvorlage Opinel N°07 (blau = Ausrichtung, rot = Gravurfeld)", "\n".join(body)),
                 encoding="utf-8")
    return f.name


# ----------------------------------------------------------------------------- Pruefungen
def run_checks(m, p, jig_man, infos):
    res = []
    add = lambda n, ok, d: res.append((n, bool(ok), d))
    bb = jig_man.bounding_box()
    dims = [round(bb[3] - bb[0], 2), round(bb[4] - bb[1], 2), round(bb[5] - bb[2], 2)]
    add("Jig passt ins Arbeitsfeld F1 Ultra (220 x 220 mm, Hoehe <= 145 mm)",
        dims[0] <= F1_FELD and dims[1] <= F1_FELD and dims[2] + m.dicke_hinten <= F1_HOEHE, dict(jig_mm=dims))
    add("Jig passt aufs Druckbett P2S (256 x 256 mm)", dims[0] <= P2S_BETT and dims[1] <= P2S_BETT, dict(jig_mm=dims))
    add("Jig ist ein zusammenhaengendes Teil", len(jig_man.decompose()) == 1, dict(teile=len(jig_man.decompose())))

    # Kollision Messer (Nennmass) gegen Jig ohne Federn; Federn muessen eingreifen
    ohne_federn = J.build_jig_3d(m, replace(p, federn=False), "X")[0]
    body = m.koerper()
    for i in range(p.plaetze):
        k = J.messer_im_platz(m, p, i, body)
        ov = (k ^ ohne_federn).volume()
        add(f"Platz {i + 1}: Messer passt ohne Kollision (Ruecken/Ende auf Anschlag)", ov < 1.0,
            dict(ueberschneidung_mm3=round(ov, 3)))
    # Federweg und Spannung ueber den Toleranzbereich der geschaetzten Griffbreite
    info = infos[0]
    L, t, h = info["laenge_wirksam"], p.feder_dicke, p.top + 2.0
    for dw in (-1.5, 0.0, 1.5):
        delta = p.feder_vorspannung + dw
        sigma = 3 * PLA_E * t * max(delta, 0) / (2 * L * L)
        force = 3 * PLA_E * (h * t ** 3 / 12) * max(delta, 0) / L ** 3
        add(f"Feder bei Griffbreite {dw:+.1f} mm: greift (>= 0,2 mm) und Spannung <= {PLA_GRENZ:.0f} MPa",
            delta >= 0.2 and sigma <= PLA_GRENZ,
            dict(federweg_mm=round(delta, 2), spannung_mpa=round(sigma, 1), kraft_n=round(force, 2)))
    # Zunge beruehrt das Messer nur am Nocken (auch bei +1,5 mm breiterem Griff)
    feder, anker, _ = J.feder_polygone(m, p, 0.0, 0.0)
    nocken = CrossSection.circle(p.feder_nocken_r + 0.05, 40).translate(
        [info["nocken_scheitel_y"] + p.feder_nocken_r, p.feder_x])
    zunge = (feder + anker) - nocken
    breit = Messer(**{**asdict(m), "profil": [(x, y + 1.5) for x, y in m.profil]})
    kont = J._poly([(y, x) for x, y in breit.umriss()])
    add("Zunge und Anker beruehren das Messer nur am Nocken (Griff +1,5 mm breiter)",
        (zunge ^ kont).area() < 0.05, dict(ueberschneidung_mm2=round((zunge ^ kont).area(), 3)))
    room = p.tasche_breite - (info["zunge_innen_y"] + p.feder_dicke) - (p.feder_vorspannung + 1.5)
    add("Federweg frei bis zur Wand (+0,5 mm Reserve)", room >= 0.5, dict(freiraum_mm=round(room, 2)))
    add("Durchbruch unter der Zunge reicht fuer den Federweg", p.feder_hub_reserve >= p.feder_vorspannung + 1.5 + 0.5,
        dict(hubreserve_mm=p.feder_hub_reserve))
    add("Druckspalt Feder <-> Platte >= 0,5 mm (print-in-place)", p.feder_spalt >= 0.5, dict(spalt_mm=p.feder_spalt))
    # Hoehen: Anschlag erfasst die breiteste Stelle, Oberseite des Messers ragt frei heraus
    need = p.boden + (m.dicke_hinten + 1.5) / 2 + 0.5
    add("Rueckenanschlag reicht ueber die breiteste Stelle (Dicke bis +1,5 mm)", p.top >= need,
        dict(oberkante_mm=p.top, benoetigt_mm=round(need, 2)))
    proud = p.boden + m.dicke_vorn - 1.5 - p.top
    add("Griffoberseite ragt >= 2 mm ueber den Rahmen (Laser frei, gut greifbar)", proud >= 2.0,
        dict(ueberstand_mm=round(proud, 2)))
    add("Laengenreserve fuer laengere Messer >= 3 mm", p.tasche_vorn >= 3.0, dict(reserve_mm=p.tasche_vorn))
    return res


# ----------------------------------------------------------------------------- Vorschau
def preview_top(out, m, p, grund, rahmen, name):
    s = 6.0
    W, H = int(p.breite * s) + 1, int(p.laenge * s) + 1
    img = np.full((H, W, 3), 255, np.uint8)

    def fill(cs, color):
        for poly in cs.to_polygons():
            pts = np.array(_flip_u(p, [(float(u), float(v)) for u, v in poly])) * s
            cv2.fillPoly(img, [pts.astype(np.int32)], color, lineType=cv2.LINE_AA)

    fill(CrossSection.square([p.breite, p.laenge]), (205, 220, 235))
    fill(J.taschen_2d(m, p), (245, 245, 245))
    for i in range(p.plaetze):
        u0, v0 = p.u_ruecken(i), p.v_front
        fill(J._poly([(u0 + y, v0 + x) for x, y in m.umriss()]), (140, 185, 225))
        fe, an, _ = J.feder_polygone(m, p, u0, v0)
        fill(fe + an, (90, 120, 160))
        z = CrossSection.square([8.0, 60.0]).translate([u0 + 5.0, v0 + 25.0])
        for poly in z.to_polygons():
            pts = np.array(_flip_u(p, [(float(u), float(v)) for u, v in poly])) * s
            cv2.polylines(img, [pts.astype(np.int32)], True, (60, 30, 220), 2, cv2.LINE_AA)
    cv2.imwrite(str(out / f"vorschau_draufsicht_{name}.png"), img)


def heightfield(m, p, res=0.15):
    """Hoehenfeld von Jig (3D-Druck-Version) und eingelegten Messern fuer die Schraegansicht.
    Rueckgabe: Z (Zeile 0 = Ring-Seite oben), Farbmaske (True = Messer)."""
    nu, nv = int(round(p.breite / res)) + 1, int(round(p.laenge / res)) + 1
    Z = np.full((nv, nu), p.top, np.float32)

    def rast(cs, value, where=None):
        mask = np.zeros_like(Z, np.uint8)
        polys = [np.round(np.asarray(q) / res * 16).astype(np.int32) for q in cs.to_polygons()]
        if polys:
            cv2.fillPoly(mask, polys, 1, lineType=cv2.LINE_8, shift=4)
        sel = mask > 0 if where is None else (mask > 0) & where
        Z[sel] = value
        return mask > 0

    rast(J.taschen_2d(m, p), p.boden)
    rast(J.freistich_2d(m, p), p.boden - p.ring_freistich)
    for i in range(p.plaetze):
        fe, an, _ = J.feder_polygone(m, p, p.u_ruecken(i), p.v_front)
        frei = (fe + fe.translate([p.feder_hub_reserve, 0])).hull().offset(p.feder_spalt) - an
        rast(frei, 0.0, where=Z <= p.boden + 1e-3)
        rast(fe, p.top + 2.0)
        rast(an, p.top)
    U, V = np.meshgrid(np.arange(nu) * res, np.arange(nv) * res)
    knife = np.zeros_like(Z, bool)
    for i in range(p.plaetze):
        x, y = V - p.v_front, U - p.u_ruecken(i)
        um = np.zeros_like(Z, np.uint8)
        poly = np.array([(p.u_ruecken(i) + yy, p.v_front + xx) for xx, yy in m.umriss()]) / res
        cv2.fillPoly(um, [np.round(poly * 16).astype(np.int32)], 1, lineType=cv2.LINE_8, shift=4)
        inside = um > 0
        w = np.interp(x, *zip(*m.profil))
        T = np.vectorize(m.dicke)(np.clip(x, m.ring_l, m.laenge))
        wood = p.boden + T / 2 + T / 2 * np.sqrt(np.clip(1 - ((y - w / 2) / (w / 2)) ** 2, 0, 1))
        yc, r = m.ring_rueckenabstand + m.ring_d / 2, m.ring_d / 2
        ring = p.boden + m.dicke(m.ring_l) / 2 + np.sqrt(np.clip(r * r - (y - yc) ** 2, 0, None))
        zk = np.where(x < m.ring_l, ring, wood)
        sel = inside & (zk > Z)
        Z[sel] = zk[sel]
        knife |= sel
    if p.seite == "logo_oben":
        Z, knife = Z[:, ::-1], knife[:, ::-1]
    return Z, knife, res


def preview_3d(out, m, p, name):
    import werkzeugsatz as ws
    Z, knife, res = heightfield(m, p)
    nv, nu = Z.shape
    X = (np.arange(nu) * res - p.breite / 2)[None, :].repeat(nv, 0)
    Y = (p.laenge / 2 - np.arange(nv) * res)[:, None].repeat(nu, 1)
    colors = np.where(knife[..., None], np.array([0.88, 0.70, 0.48]), np.array([0.72, 0.78, 0.86]))
    img = ws.oblique_render(Z, X, Y, res, (0.7, 0.7, 0.7), (p.breite / 2 + 1, p.laenge / 2 + 1),
                            elev_deg=45, colors=colors)
    cv2.imwrite(str(out / f"vorschau_3d_{name}.png"), img)


# ----------------------------------------------------------------------------- Ablauf
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ausgabe", default=str(HERE.parent / "ausgabe"))
    ap.add_argument("--plaetze", type=int, default=3)
    a = ap.parse_args()
    out = Path(a.ausgabe)
    d3, dl, dx = out / "3d-druck", out / "laser", out / "xcs-vorlage"
    for d in (d3, dl, dx):
        d.mkdir(parents=True, exist_ok=True)
    m = Messer()
    files, checks, federinfo = [], [], None
    for seite, tag in SEITEN.items():
        for n in sorted({a.plaetze, 1}, reverse=True):
            p = J.JigParams(plaetze=n, seite=seite)
            label = f"OPINEL 07 - {'LOGO UNTEN' if seite == 'logo_unten' else 'LOGO OBEN'}"
            if n == 1:
                label = f"07 {'UNTEN' if seite == 'logo_unten' else 'OBEN'}"
            log(f"[{tag}, {n} Platz/Plaetze] Jig aufbauen")
            jig_uv, infos = J.build_jig_3d(m, p, label)
            stem = f"Opinel07_Jig_{n}x_{tag}" + ("_Probe" if n == 1 else "")
            tm = to_trimesh(J.to_plate(jig_uv, p))
            gm.export(tm, d3 / stem)
            files += [f"3d-druck/{stem}.stl", f"3d-druck/{stem}.3mf"]
            rep = gm.mesh_report(tm)
            checks.append((f"Netz {stem}: wasserdicht/mannigfaltig",
                           rep["watertight"] and rep["winding_consistent"] and rep["volume_ok"], rep))
            if n == a.plaetze:
                checks += [(f"[{tag}] {c}", ok, d) for c, ok, d in run_checks(m, p, jig_uv, infos)]
                lf, grund, rahmen = write_laser(dl, m, p, label)
                files += [f"laser/{x}" for x in lf]
                files.append("xcs-vorlage/" + write_xcs_template(dx, m, p))
                preview_top(out, m, p, grund, rahmen, tag)
                preview_3d(out, m, p, tag)
                federinfo = infos[0]
    report = dict(version=VERSION, plaetze=a.plaetze, messer=asdict(m), feder=federinfo,
                  parameter=asdict(J.JigParams(plaetze=a.plaetze)), dateien=files,
                  fokushoehe_mm=[round(3.0 + m.dicke_vorn, 1), round(3.0 + m.dicke_hinten, 1)],
                  pruefungen=[dict(name=n_, ok=bool(ok), detail=d) for n_, ok, d in checks])
    (out / "pruefbericht.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    failed = [n_ for n_, ok, _ in checks if not ok]
    for n_, ok, d in checks:
        print(("  OK    " if ok else "  FEHLER") + f"  {n_}  {d}")
    print("fertig" if not failed else f"{len(failed)} Pruefung(en) fehlgeschlagen")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
