"""Gravur-Jig fuer Opinel N°07 (v2): formschluessiges Nest je Platz.

Das Nest ist die untere Messerhaelfte mit radialer Luft (Standard 0,4 mm). Die Klingenebene liegt
waagerecht, der Nestrand liegt 1 mm unter der Klingenebene (keine Hinterschneidung, Messer faellt
senkrecht hinein). Laenge, Seite und Drehlage sind durch die Griffform festgelegt: Taille bei 70 mm
und breites, flaches Griffende (25,3 x 17,6) verhindern Verschieben und Verdrehen.
Plattenkoordinaten (Draufsicht): u quer, v laengs (Ring oben, Griffende unten), z hoch.
"""
from dataclasses import dataclass, replace

import cv2
import numpy as np
from manifold3d import CrossSection, FillRule, Manifold, OpType

from messer import Messer


@dataclass
class JigParams:
    plaetze: int = 3
    seite: str = "logo_unten"       # Gravur der freien Seite (Logo liegt unten) / "logo_oben"
    luft: float = 0.4               # radiale Luft im Nest
    boden: float = 3.0              # Mindestbodendicke unter der dicksten Stelle
    rand_unter_achse: float = 1.0   # Nestrand liegt so weit unter der Klingenebene
    steg: float = 4.0               # Wand zwischen zwei Nestern (an der breitesten Stelle)
    rand: float = 5.0               # Aussenrand
    vorn: float = 5.0               # Rand vor der Ring-Stirn
    rand_unten: float = 9.0         # Streifen fuer Beschriftung und Passkreuze
    mulde_r: float = 7.0            # Griffmulde (Fingerausschnitt) an der Schlitzseite
    mulde_x: float = 45.0
    kreuz_tiefe: float = 0.4

    def z_achse(self, m: Messer):
        hmax = max(max(h for _, h in m.hoehe_profil), max(d for _, _, d in m.ring))
        return self.boden + hmax / 2 + self.luft

    def z_oben(self, m: Messer):
        return self.z_achse(m) - self.rand_unter_achse

    def nestbreite(self, m: Messer):
        return max(b for _, b in m.breite_profil) + 2 * self.luft

    def pitch(self, m: Messer):
        return self.nestbreite(m) + self.steg

    def u_ruecken(self, m: Messer, i):          # u der Rueckenlinie von Platz i
        return self.rand + self.luft + i * self.pitch(m)

    @property
    def v_front(self):                          # v der Ring-Stirn
        return self.vorn + self.luft

    def breite(self, m: Messer):
        return 2 * self.rand + self.plaetze * self.nestbreite(m) + (self.plaetze - 1) * self.steg

    def laenge(self, m: Messer):
        return self.v_front + m.laenge + self.luft + self.vorn + self.rand_unten


def _poly(pts):
    """Polygon unabhaengig vom Umlaufsinn (Achsentausch u<->x kehrt ihn um)."""
    return CrossSection([np.asarray(pts, float)], FillRule.NonZero)


def _text_cs(text, height_mm, center_uv, res=0.05, max_w=None):
    """Beschriftung als 2D-Polygone (Hershey-Schrift, gerastert und vektorisiert)."""
    font, th = cv2.FONT_HERSHEY_SIMPLEX, max(1, int(round(0.5 / res)))
    fs = height_mm / res / 22.0
    (tw, tht), base = cv2.getTextSize(text, font, fs, th)
    if max_w and tw * res > max_w:
        fs *= max_w / (tw * res)
        (tw, tht), base = cv2.getTextSize(text, font, fs, th)
    img = np.zeros((tht + base + 2 * th + 4, tw + 2 * th + 4), np.uint8)
    cv2.putText(img, text, (th + 2, tht + th + 2), font, fs, 255, th, cv2.LINE_AA)
    cnts, _ = cv2.findContours((img > 127).astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    H, W = img.shape
    polys = [np.column_stack([center_uv[0] + (c[:, 0, 0] - W / 2) * res, center_uv[1] + (c[:, 0, 1] - H / 2) * res])
             for c in cnts if len(c) >= 3]
    return CrossSection(polys, FillRule.EvenOdd) if polys else CrossSection()


def _kreuz(uc, vc, l=6.0, w=0.6):
    return (CrossSection.square([l, w], True) + CrossSection.square([w, l], True)).translate([uc, vc])


def passkreuze(m: Messer, p: JigParams):
    vk = p.laenge(m) - p.rand_unten / 2
    return [(4.5, vk), (p.breite(m) - 4.5, vk)]


def messer_im_platz(m: Messer, p: JigParams, i, body=None, drehung=0.0, versatz=(0.0, 0.0)):
    """Messerkoerper in Platz i (u, v, z). drehung: Grad um die Messerachse; versatz: (dx, dy)."""
    body = body if body is not None else m.koerper()
    if drehung:
        body = body.translate([0, -m.achse_y, 0]).rotate([drehung, 0, 0]).translate([0, m.achse_y, 0])
    # (x, y, z) -> (u = u0 + y, v = v0 + x, z = z_achse + z): Vertauschen x<->y = Spiegelung
    return body.mirror([1, -1, 0]).translate([p.u_ruecken(m, i) + versatz[1], p.v_front + versatz[0], p.z_achse(m)])


def nest_2d(m: Messer, p: JigParams):
    """Nestoeffnung aller Plaetze an der Oberkante (fuer Vorlage und Vorschau)."""
    nest = Messer(**{**m.__dict__, "zugabe": p.luft})
    cs = CrossSection()
    for i in range(p.plaetze):
        cs = cs + _poly([(p.u_ruecken(m, i) + y, p.v_front + x) for x, y in nest.umriss()])
    return cs


def build_jig_3d(m: Messer, p: JigParams, label):
    """3D-Druck-Jig in Plattenkoordinaten u, v (v nach unten = Griffende)."""
    top = p.z_oben(m)
    block = Manifold.cube([p.breite(m), p.laenge(m), top])
    nest_m = Messer(**{**m.__dict__, "zugabe": p.luft})
    body = nest_m.koerper()
    cuts = []
    for i in range(p.plaetze):
        cuts.append(messer_im_platz(nest_m, p, i, body))
        # Griffmulde an der Schlitzseite (Finger greift unter die Oberkante)
        uc = p.u_ruecken(m, i) + m.breite(p.mulde_x) + 1.0
        cuts.append(Manifold.cylinder(top, p.mulde_r, p.mulde_r, 48)
                    .translate([uc, p.v_front + p.mulde_x, p.z_achse(m) - 5.0]))
    jig = block - Manifold.batch_boolean(cuts, OpType.Add)
    marks = CrossSection()
    for (uc, vc) in passkreuze(m, p):
        marks = marks + _kreuz(uc, vc)
    marks = marks + _text_cs(label, 3.2, (p.breite(m) / 2, p.laenge(m) - p.rand_unten / 2), max_w=p.breite(m) - 20.0)
    jig = jig - marks.extrude(p.kreuz_tiefe + 0.01).translate([0, 0, top - p.kreuz_tiefe])
    return jig


def laser_lagen(jig: Manifold, top, dicke=3.0):
    """Treppen-Naeherung fuer Laserschnitt: jede Lage = Schnitt des Jigs an ihrer Oberkante
    (dort ist die Nestoeffnung innerhalb der Lage am groessten, das Messer passt also)."""
    n = int(round(top / dicke))
    return [jig.slice(min((k + 1) * dicke, top) - 0.05) for k in range(n)]


def to_plate(man, m: Messer, p: JigParams):
    """u, v (v laengs nach unten) -> X, Y (Y nach oben, Ring oben). Bei 'logo_oben' gespiegelt."""
    out = man.mirror([0, 1, 0]).translate([0, p.laenge(m), 0])
    if p.seite == "logo_oben":
        out = out.mirror([1, 0, 0]).translate([p.breite(m), 0, 0])
    return out
