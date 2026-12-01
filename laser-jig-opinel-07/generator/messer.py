"""Opinel N°07 (geschlossen) als Rechenmodell.

Koordinaten des Messers (Draufsicht, Messer liegt auf einer Griffseite):
    x  entlang der Achse, 0 = Stirn des Rings (vorne), LAENGE = Griffende
    y  quer, 0 = gerade Rueckenkante, positiv zur Schneidenseite (Klingenschlitz)
    z  nach oben, 0 = Auflageflaeche

Werte: Laenge 100 mm laut Hersteller (Griff 10 cm). Alle anderen Masse sind aus dem
Nutzerfoto geschaetzt (Massstab ueber die Laenge, Perspektive ca. +-1,5 mm). Das Jig ist so
gebaut, dass diese Unsicherheit keine Rolle fuer die Lage spielt: Rueckenkante und Griffende
liegen an Anschlaegen, die Schneidenseite hat Luft und Federn. Mit Messschieber-Werten
(siehe ANLEITUNG) koennen die Zahlen hier ersetzt werden.
"""
from dataclasses import dataclass, field

import numpy as np
from manifold3d import Manifold, OpType


@dataclass
class Messer:
    laenge: float = 100.0            # Ring-Stirn bis Griffende (Hersteller: 10 cm)
    ring_d: float = 14.1             # Virobloc-Ring Durchmesser (Foto)
    ring_l: float = 18.5             # Ringlaenge (Foto)
    ring_rueckenabstand: float = 0.7  # Ringkante liegt etwas innerhalb der Rueckenlinie
    # Schneidenseite y_s(x) (Breite in der Draufsicht), Stuetzpunkte aus dem Foto
    profil: list = field(default_factory=lambda: [
        (18.5, 16.3), (30.0, 16.8), (45.0, 17.5), (60.0, 18.5), (75.0, 19.5),
        (85.0, 20.6), (90.0, 21.2), (95.0, 22.1), (98.0, 22.4)])
    end_radius_ruecken: float = 2.0  # Rundung Griffende an der Rueckenkante
    end_radius_schneide: float = 4.0  # Rundung Griffende an der Schneidenseite
    dicke_vorn: float = 14.5         # Griffdicke (liegend = Hoehe) hinter dem Ring, Schaetzung
    dicke_hinten: float = 16.5       # Griffdicke am Ende, Schaetzung
    klingenspitze_x: float = 89.0    # Ende des Klingenschlitzes (Klinge 8 cm ab Drehpunkt)

    def breite(self, x):
        """Breite y_s(x) der Holzschale (Draufsicht)."""
        px, py = zip(*self.profil)
        return float(np.interp(x, px, py))

    def dicke(self, x):
        t = np.clip((x - self.ring_l) / (self.laenge - self.ring_l), 0, 1)
        return self.dicke_vorn + (self.dicke_hinten - self.dicke_vorn) * t

    def umriss(self, n=160):
        """Draufsicht-Umriss (Holz + Ring) als geschlossenes Polygon [(x, y), ...]."""
        r1, r2, L = self.end_radius_ruecken, self.end_radius_schneide, self.laenge
        pts = [(self.ring_l, 0.0), (L - r1, 0.0)]
        for a in np.linspace(-np.pi / 2, 0, 8)[1:]:                       # Ecke Ruecken/Ende
            pts.append((L - r1 + r1 * np.cos(a), r1 + r1 * np.sin(a)))
        ye = self.breite(L - r2)
        for a in np.linspace(0, np.pi / 2, 10)[1:]:                       # Ecke Ende/Schneide
            pts.append((L - r2 + r2 * np.cos(a), ye - r2 + r2 * np.sin(a)))
        for x in np.linspace(L - r2, self.ring_l, n)[1:]:                 # Schneidenseite
            pts.append((x, self.breite(x)))
        ra, rb = self.ring_rueckenabstand, self.ring_rueckenabstand + self.ring_d
        pts += [(self.ring_l, rb), (0.0, rb), (0.0, ra), (self.ring_l, ra)]
        return pts

    def koerper(self, stationen=40):
        """Grobes 3D-Volumen (fuer Vorschau und Kollisionspruefung): Holzschale aus
        elliptischen Querschnitten, Ring als Zylinder. Liegt auf z = 0."""
        parts = []
        xs = np.linspace(self.ring_l, self.laenge - 0.6, stationen)

        def ellipse(x, n=28):
            w, t = self.breite(x), self.dicke(x)
            if x > self.laenge - self.end_radius_schneide:            # Griffende abrunden
                k = (x - (self.laenge - self.end_radius_schneide)) / self.end_radius_schneide
                s = np.sqrt(max(1 - k * k, 0.15))
                w, t = w * s, t * (0.5 + 0.5 * s)
            a = np.linspace(0, 2 * np.pi, n, endpoint=False)
            return [(x, w / 2 + w / 2 * np.cos(q), t / 2 + t / 2 * np.sin(q)) for q in a]

        for x0, x1 in zip(xs[:-1], xs[1:]):
            parts.append(Manifold.hull_points(ellipse(x0) + ellipse(x1)))
        zc = self.dicke(self.ring_l) / 2
        yc = self.ring_rueckenabstand + self.ring_d / 2
        ring = (Manifold.cylinder(self.ring_l, self.ring_d / 2, self.ring_d / 2, 48)
                .rotate([0, 90, 0]).translate([0, yc, zc]))
        parts.append(ring)
        return Manifold.batch_boolean(parts, OpType.Add)
