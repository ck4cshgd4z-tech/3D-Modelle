"""Opinel N°07 (geschlossen) als Rechenmodell, nach Messschieber-Werten des Nutzers (03.12.2026).

Koordinaten des Messers (liegt mit waagerechter Klingenebene, Schlitz zeigt zur Seite):
    x  laengs, 0 = Stirn des Rings (vorn), laenge = Griffende
    y  quer in der Klingenebene, 0 = gerade Rueckenkante, positiv zur Schlitzseite
    z  senkrecht zur Klingenebene, 0 = Klingenebene (Messerachse)

Messwerte: Gesamtlaenge 100,1; Ring 6,5 mm Ø15,3 / 5,1 mm Ø16,7 / 7,5 mm Ø16,3 (19,1 mm lang);
Breite B (Klingenebene) 19,15 / 18,1 / 17,5 / 23,3 bei 30 / 50 / 70 / 92 mm, am Ende 25,3;
Hoehe H (quer zur Klinge) 19,15 / 18,8 / 16,9 / 17,6 bei 30 / 50 / 70 / 92 mm; Schlitz 1,8 mm;
45°-Fase am Griffende. Abgeleitet (nicht gemessen): Uebergang Ring/Holz = Ringdurchmesser 16,3,
Fase 3 mm, Querschnitt elliptisch, Rueckenkante gerade.
"""
from dataclasses import dataclass, field

import numpy as np
from manifold3d import Manifold, OpType


@dataclass
class Messer:
    laenge: float = 100.1
    # Ringabschnitte: (x_von, x_bis, Durchmesser)
    ring: list = field(default_factory=lambda: [(0.0, 6.5, 15.3), (6.5, 11.6, 16.7), (11.6, 19.1, 16.3)])
    # Breite B(x) in der Klingenebene (Ruecken -> Schlitzseite)
    breite_profil: list = field(default_factory=lambda: [
        (19.1, 16.3), (30.0, 19.15), (50.0, 18.1), (70.0, 17.5), (92.0, 23.3), (97.1, 25.3)])
    # Hoehe H(x) quer zur Klinge
    hoehe_profil: list = field(default_factory=lambda: [
        (19.1, 16.3), (30.0, 19.15), (50.0, 18.8), (70.0, 16.9), (92.0, 17.6), (97.1, 17.6)])
    fase: float = 3.0                 # 45°-Fase am Griffende
    schlitz: float = 1.8
    zugabe: float = 0.0               # radiale Zugabe (fuer Nest, Toleranzpruefung)

    @property
    def ring_l(self):
        return self.ring[-1][1]

    @property
    def achse_y(self):                 # Ringachse = Mitte des Holzes am Ring
        return self.ring[-1][2] / 2

    def _fase(self, x):
        return np.clip(x - (self.laenge - self.fase), 0, None) * 2.0

    def breite(self, x):
        px, py = zip(*self.breite_profil)
        return np.interp(x, px, py) - self._fase(x) + 2 * self.zugabe

    def hoehe(self, x):
        px, py = zip(*self.hoehe_profil)
        return np.interp(x, px, py) - self._fase(x) + 2 * self.zugabe

    def ring_d(self, x):
        for a, b, d in self.ring:
            if a <= x < b + 1e-9:
                return d + 2 * self.zugabe
        return None

    def y_mitte(self, x):
        """Querschnittsmitte; Rueckenkante bleibt bei y = -zugabe (gerade)."""
        return self.breite(x) / 2 - self.zugabe

    def umriss(self, n=200):
        """Draufsicht (Schnitt in der Klingenebene) als Polygon [(x, y), ...]."""
        xs = np.linspace(self.ring_l, self.laenge + self.zugabe, n)
        pts = [(x, -self.zugabe) for x in xs]
        pts += [(x, self.breite(min(x, self.laenge)) - self.zugabe) for x in xs[::-1]]
        for a, b, d in reversed(self.ring):
            r = d / 2 + self.zugabe
            pts += [(b, self.achse_y + r), (a - (self.zugabe if a == 0 else 0), self.achse_y + r)]
        for a, b, d in self.ring:
            r = d / 2 + self.zugabe
            pts += [(a - (self.zugabe if a == 0 else 0), self.achse_y - r), (b, self.achse_y - r)]
        return pts

    def schnitt(self, x, n=40):
        """Querschnitt bei x als Punktliste (x, y, z)."""
        a = np.linspace(0, 2 * np.pi, n, endpoint=False)
        d = self.ring_d(x) if x < self.ring_l else None
        if d is not None:
            r = d / 2
            return [(x, self.achse_y + r * np.cos(q), r * np.sin(q)) for q in a]
        b, h, yc = self.breite(x), self.hoehe(x), self.y_mitte(x)
        return [(x, yc + b / 2 * np.cos(q), h / 2 * np.sin(q)) for q in a]

    def koerper(self, schritt=2.0):
        """3D-Volumen (konvexe Huellen zwischen Querschnitten), Klingenebene bei z = 0."""
        parts = []
        for a, b, d in self.ring:
            r = d / 2 + self.zugabe
            a0 = a - (self.zugabe if a == 0 else 0)
            parts.append(Manifold.cylinder(b - a0, r, r, 64).rotate([0, 90, 0])
                         .translate([a0, self.achse_y, 0]))
        xs = np.arange(self.ring_l, self.laenge, schritt).tolist() + [self.laenge - 0.01]
        for x0, x1 in zip(xs[:-1], xs[1:]):
            parts.append(Manifold.hull_points(self.schnitt(x0) + self.schnitt(x1)))
        if self.zugabe > 0:                           # Stirnluft am Griffende
            parts.append(Manifold.hull_points(self.schnitt(self.laenge - 0.01) +
                                              [(p[0] + self.zugabe, p[1], p[2]) for p in self.schnitt(self.laenge - 0.01)]))
        return Manifold.batch_boolean(parts, OpType.Add)

    def oberseite_z(self, x, y):
        """Hoehe der Oberseite ueber der Klingenebene (fuer Fokus und Vorschau), nan ausserhalb."""
        x, y = np.asarray(x, float), np.asarray(y, float)
        out = np.full(np.broadcast(x, y).shape, np.nan)
        xb, yb = np.broadcast_arrays(x, y)
        ring_r = np.full(xb.shape, np.nan)
        for a, b, d in self.ring:
            ring_r = np.where((xb >= a) & (xb < b), d / 2, ring_r)
        sel = ~np.isnan(ring_r)
        dy = yb - self.achse_y
        out = np.where(sel & (np.abs(dy) <= ring_r), np.sqrt(np.clip(ring_r ** 2 - dy ** 2, 0, None)), out)
        wood = (xb >= self.ring_l) & (xb <= self.laenge)
        b, h = self.breite(np.clip(xb, 0, self.laenge)), self.hoehe(np.clip(xb, 0, self.laenge))
        t = (yb - b / 2) / (b / 2)
        out = np.where(wood & (np.abs(t) <= 1), h / 2 * np.sqrt(np.clip(1 - t ** 2, 0, None)), out)
        return out
