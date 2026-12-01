"""Gravur-Jig fuer Opinel N°07 (geschlossen, Gravur auf der Griffseite), mehrere Plaetze.

Konstruktion je Platz (Messerkoordinaten x laengs ab Ring-Stirn, y quer ab Rueckenkante):
  - Tasche, Boden auf z = boden; Messer liegt flach auf einer Griffseite
  - Rueckenanschlag mit zwei Auflagepunkten (x 26..34 und 80..88) -> definierte Gerade
  - Endanschlag am Griffende (Auflagepunkt y 6..14)
  - Federzunge auf der Schneidenseite genau zwischen den Auflagepunkten (x = 57): drueckt das
    Messer an den Rueckenanschlag. Statisch bestimmt, unabhaengig von der genauen Griffbreite.
  - Freistich unter dem Ring, damit nur das Holz aufliegt
  - Griffmulde in der Trennwand
Plattenkoordinaten (Draufsicht): u quer, v laengs (Ring oben, Griffende unten), z hoch.
"""
from dataclasses import dataclass

import cv2
import numpy as np
from manifold3d import CrossSection, FillRule, JoinType, Manifold, OpType

from messer import Messer


@dataclass
class JigParams:
    plaetze: int = 3
    seite: str = "logo_unten"       # Gravur auf der Rueckseite (Logo liegt unten) / "logo_oben"
    boden: float = 3.0
    wand_hoehe: float = 10.0        # ueber dem Boden; deckt die breiteste Stelle bis 19 mm Dicke
    wand: float = 4.0
    pad: float = 0.8                # Ueberstand der Auflagepunkte
    pad_ruecken: tuple = ((26.0, 34.0), (80.0, 88.0))
    pad_ende: tuple = (6.0, 14.0)
    tasche_vorn: float = 4.0        # Luft vor der Ring-Stirn (Messer bis 104 mm passt)
    tasche_breite: float = 31.0     # ab Rueckenlinie (Messer ca. 22 mm + Feder + Luft)
    ring_freistich: float = 2.0
    mulde: tuple = (38.0, 56.0)
    # Federzunge
    feder_x: float = 57.0           # Kontaktstelle
    feder_spitze: float = 52.0
    feder_wurzel: float = 88.0
    feder_luft: float = 1.8         # Abstand Zunge <-> Griffkontur an der Spitze
    feder_luft_wurzel: float = 3.2  # ... an der Wurzel (Griff wird dort breiter, Toleranz +1,5 mm)
    feder_vorspannung: float = 1.8  # Eindrueckung des Nockens bei Nennbreite
    feder_dicke: float = 1.2
    feder_nocken_r: float = 2.5
    feder_spalt: float = 0.6        # Druckluft zur Grundplatte (print-in-place)
    feder_hub_reserve: float = 4.0
    rand_unten: float = 9.0         # Streifen fuer Beschriftung und Passkreuze
    federn: bool = True             # False: ohne Federzungen (Pruefung, Laserversion)
    kreuz_tiefe: float = 0.4

    @property
    def top(self):
        return self.boden + self.wand_hoehe

    @property
    def pitch(self):
        return self.tasche_breite + self.pad + self.wand

    @property
    def v_front(self):                # v der Ring-Stirn
        return self.wand + self.tasche_vorn

    def u_ruecken(self, i):           # u der Rueckenlinie von Platz i
        return self.wand + self.pad + i * self.pitch

    @property
    def breite(self):
        return self.wand + self.plaetze * self.pitch

    @property
    def laenge(self):
        return self.v_front + 100.0 + self.pad + self.wand + self.rand_unten


def _box(u0, u1, v0, v1, z0, z1):
    return Manifold.cube([u1 - u0, v1 - v0, z1 - z0]).translate([u0, v0, z0])


def _poly(pts):
    """Polygon unabhaengig vom Umlaufsinn (Achsentausch u<->x kehrt ihn um)."""
    return CrossSection([np.asarray(pts, float)], FillRule.NonZero)


def feder_polygone(m: Messer, p: JigParams, u0, v0):
    """2D-Umrisse (u, v) von Zunge+Nocken und Anker eines Platzes; plus Fuehrungslinie."""
    xs, xr = p.feder_spitze, p.feder_wurzel
    ys, yr = m.breite(xs) + p.feder_luft, m.breite(xr) + p.feder_luft_wurzel   # Innenflaeche der Zunge
    d = np.array([xr - xs, yr - ys])
    d /= np.linalg.norm(d)
    nrm = np.array([-d[1], d[0]])                                       # zeigt nach +y (aussen)
    if nrm[1] < 0:
        nrm = -nrm
    a, b = np.array([xs, ys]), np.array([xr, yr])
    t = p.feder_dicke
    zunge = [a, b, b + nrm * t, a + nrm * t]
    xc = p.feder_x
    yface = ys + (yr - ys) * (xc - xs) / (xr - xs)
    apex = m.breite(xc) - p.feder_vorspannung
    cy = apex + p.feder_nocken_r
    to_uv = lambda q: [(u0 + y, v0 + x) for x, y in q]
    zunge_cs = _poly(to_uv(zunge))
    nocken = CrossSection.circle(p.feder_nocken_r, 40).translate([u0 + cy, v0 + xc])
    feder = zunge_cs + nocken
    anker = _poly(to_uv([(xr - 0.5, yr), (xr + 6, yr), (xr + 6, p.tasche_breite + 0.5),
                         (xr - 0.5, p.tasche_breite + 0.5)]))
    info = dict(kontakt_x=xc, nocken_scheitel_y=round(apex, 3), zunge_innen_y=round(yface, 3),
                laenge_wirksam=round(float(np.hypot(xr - xc, yr - yface)), 2))
    return feder, anker, info


def _text_cs(text, height_mm, center_uv, res=0.05, max_w=None):
    """Beschriftung als 2D-Polygone (Hershey-Schrift, gerastert und vektorisiert);
    wird bei Bedarf auf max_w (mm) verkleinert."""
    font, th = cv2.FONT_HERSHEY_SIMPLEX, max(1, int(round(0.5 / res)))
    fs = height_mm / res / 22.0
    (tw, tht), base = cv2.getTextSize(text, font, fs, th)
    if max_w and tw * res > max_w:
        fs *= max_w / (tw * res)
        (tw, tht), base = cv2.getTextSize(text, font, fs, th)
    img = np.zeros((tht + base + 2 * th + 4, tw + 2 * th + 4), np.uint8)
    cv2.putText(img, text, (th + 2, tht + th + 2), font, fs, 255, th, cv2.LINE_AA)
    cnts, hier = cv2.findContours((img > 127).astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    H, W = img.shape
    polys = []
    for c in cnts:
        c = c[:, 0, :].astype(float)
        if len(c) < 3:
            continue
        polys.append(np.column_stack([center_uv[0] + (c[:, 0] - W / 2) * res,
                                      center_uv[1] + (c[:, 1] - H / 2) * res]))
    return CrossSection(polys, FillRule.EvenOdd) if polys else CrossSection()


def _kreuz(uc, vc, l=6.0, w=0.6):
    return (CrossSection.square([l, w], True) + CrossSection.square([w, l], True)).translate([uc, vc])


def passkreuze(p: JigParams):
    vk = p.laenge - p.rand_unten / 2
    return [(4.5, vk), (p.breite - 4.5, vk)]


def taschen_2d(m: Messer, p: JigParams, mit_mulde=True):
    """2D-Ausschnitt aller Taschen (inkl. Auflagepunkte) in (u, v)."""
    cs = CrossSection()
    for i in range(p.plaetze):
        u0, v0 = p.u_ruecken(i), p.v_front
        t = CrossSection.square([p.tasche_breite + p.pad, 100.0 + p.tasche_vorn + p.pad]).translate(
            [u0 - p.pad, v0 - p.tasche_vorn])
        for x0, x1 in p.pad_ruecken:
            t = t - CrossSection.square([p.pad, x1 - x0]).translate([u0 - p.pad, v0 + x0])
        y0, y1 = p.pad_ende
        t = t - CrossSection.square([y1 - y0, p.pad]).translate([u0 + y0, v0 + 100.0])
        cs = cs + t
        if mit_mulde:
            a, b = p.mulde
            cs = cs + CrossSection.square([p.wand + 0.2, b - a]).translate(
                [u0 + p.tasche_breite - 0.1, v0 + a])
    return cs


def freistich_2d(m: Messer, p: JigParams):
    cs = CrossSection()
    for i in range(p.plaetze):
        u0, v0 = p.u_ruecken(i), p.v_front
        cs = cs + CrossSection.square([m.ring_rueckenabstand + m.ring_d + 1.5 + p.pad,
                                       m.ring_l + 2.5 + p.tasche_vorn]).translate([u0 - p.pad, v0 - p.tasche_vorn])
    return cs


def build_jig_3d(m: Messer, p: JigParams, label):
    """3D-Druck-Jig (mit Federzungen) in Plattenkoordinaten u, v (v nach unten = Griffende)."""
    plate = _box(0, p.breite, 0, p.laenge, 0, p.top)
    plate = plate - taschen_2d(m, p).extrude(p.wand_hoehe + 1).translate([0, 0, p.boden])
    plate = plate - freistich_2d(m, p).extrude(p.ring_freistich + 0.01).translate([0, 0, p.boden - p.ring_freistich])
    federn, infos = [], []
    for i in range(p.plaetze if p.federn else 0):
        feder, anker, info = feder_polygone(m, p, p.u_ruecken(i), p.v_front)
        infos.append(info)
        # Durchbruch in der Grundplatte unter Zunge/Nocken inkl. Hubraum nach aussen
        frei = (feder + feder.translate([p.feder_hub_reserve, 0])).hull().offset(p.feder_spalt, JoinType.Round)
        frei = frei - anker
        plate = plate - frei.extrude(p.boden + 0.02).translate([0, 0, -0.01])
        federn.append(feder.extrude(p.top + 2.0))
        federn.append(anker.extrude(p.top))
    jig = Manifold.batch_boolean([plate] + federn, OpType.Add) if federn else plate
    # Passkreuze und Beschriftung (0,4 mm vertieft in der Oberseite)
    marks = CrossSection()
    for (uc, vc) in passkreuze(p):
        marks = marks + _kreuz(uc, vc)
    marks = marks + _text_cs(label, 3.2, (p.breite / 2, p.laenge - p.rand_unten / 2), max_w=p.breite - 20.0)
    jig = jig - marks.extrude(p.kreuz_tiefe + 0.01).translate([0, 0, p.top - p.kreuz_tiefe])
    return jig, infos


def to_plate(man, p: JigParams):
    """u, v (v laengs nach unten) -> X, Y (Y nach oben, Ring oben). Bei 'logo_oben' gespiegelt."""
    out = man.mirror([0, 1, 0]).translate([0, p.laenge, 0])
    if p.seite == "logo_oben":
        out = out.mirror([1, 0, 0]).translate([p.breite, 0, 0])
    return out


def messer_im_platz(m: Messer, p: JigParams, i, body=None, dy=0.0):
    """Messerkoerper in Platz i (u, v, z), Ruecken an der Anschlagslinie, Ende am Endanschlag."""
    body = body or m.koerper()
    # Messerkoordinaten (x laengs, y quer, z) -> (u = u0 + y, v = v0 + x, z = boden + z):
    # Vertauschen von x und y = Spiegelung an der Ebene x = y
    swap = body.mirror([1, -1, 0])
    return swap.translate([p.u_ruecken(i) + dy, p.v_front, p.boden])
