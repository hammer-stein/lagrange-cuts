"""Ridge-Regression je Koordinate mit gemeinsamen Gewichten (RIDGE_PLAN.md): Faltungen, α-Wahl, Vorhersage.

Ziel je Koordinate u = slog(λ · sk), Vorhersage λ̂ = islog(û) / sk. Merkmale standardisiert; „quad“ = linear plus
alle Produkte zweier Merkmale. Faltungen über Instanzen wie im Plan: 3 äußere, je Größe eine Instanz je Faltung;
α innen über die 8 Lerninstanzen mit 2 inneren Faltungen (je Größe eine Instanz je innerer Faltung).
"""
from __future__ import annotations

import numpy as np

ALPHAS = (0.1, 1.0, 10.0, 100.0, 1000.0, 10000.0)
FALTEN = {0: ("gen101", "gen104", "gen107", "gen110"), 1: ("gen102", "gen105", "gen108", "gen111"),
          2: ("gen103", "gen106", "gen109", "gen112")}


def faltung(name: str) -> int:
    kurz = name.split("_")[0]
    return next(f for f, n in FALTEN.items() if kurz in n)


def groesse(name: str) -> str:
    return "_".join(name.split("_")[1:3])


def innere_faltungen(namen: list[str]) -> dict[str, int]:
    """Je Größe die Lerninstanzen der Reihe nach auf 2 innere Faltungen verteilen."""
    aus, zaehl = {}, {}
    for n in sorted(namen):
        g = groesse(n)
        aus[n] = zaehl.get(g, 0) % 2
        zaehl[g] = zaehl.get(g, 0) + 1
    return aus


def form(X: np.ndarray, modell: str) -> np.ndarray:
    if modell == "lin":
        return X
    iu = np.triu_indices(X.shape[1])
    return np.column_stack([X, (X[:, :, None] * X[:, None, :])[:, iu[0], iu[1]]])


class Summen:
    """Hinreichende Statistiken einer Zustandsmenge (roh, unstandardisiert): n, Σx, XᵀX, Σy, Xᵀy, Σy².
    Damit lässt sich jede Ridge auf einer Vereinigung von Instanzen ohne die volle Merkmalsmatrix rechnen
    (quadratisch: 377 Spalten, rund 320.000 Zeilen; speicherarm auch auf dem Mac)."""

    def __init__(self, F: int):
        self.n, self.sx, self.xx = 0, np.zeros(F), np.zeros((F, F))
        self.sy, self.xy, self.yy = 0.0, np.zeros(F), 0.0

    def dazu(self, X: np.ndarray, y: np.ndarray) -> "Summen":
        self.n += len(y)
        self.sx += X.sum(0)
        self.xx += X.T @ X
        self.sy += float(y.sum())
        self.xy += X.T @ y
        self.yy += float(y @ y)
        return self

    def __add__(self, o: "Summen") -> "Summen":
        s = Summen(len(self.sx))
        s.n, s.sx, s.xx, s.sy, s.xy, s.yy = (self.n + o.n, self.sx + o.sx, self.xx + o.xx, self.sy + o.sy,
                                             self.xy + o.xy, self.yy + o.yy)
        return s


class Ridge:
    """Ridge auf standardisierten Merkmalen (Mittel und Standardabweichung der Lernmenge), Achsenabschnitt = Mittel
    des Ziels; Vorhersage ŷ = Xa + b."""

    def __init__(self, s: Summen, alpha: float):
        mu = s.sx / s.n
        sd = np.sqrt(np.maximum(np.diag(s.xx) / s.n - mu ** 2, 0.0)) + 1e-9
        ym = s.sy / s.n
        zz = (s.xx - s.n * np.outer(mu, mu)) / np.outer(sd, sd)
        zy = (s.xy - s.n * mu * ym) / sd
        w = np.linalg.solve(zz + alpha * np.eye(len(mu)), zy)
        self.a = w / sd
        self.b = float(ym - mu @ self.a)

    def __call__(self, X: np.ndarray) -> np.ndarray:
        return X @ self.a + self.b

    def sse(self, s: Summen) -> float:
        """Σ (ŷ − y)² auf einer anderen Menge, nur aus deren Summen."""
        a, b = self.a, self.b
        return float(a @ s.xx @ a + 2 * b * (a @ s.sx) + s.n * b * b - 2 * (a @ s.xy) - 2 * b * s.sy + s.yy)


def summen_je_instanz(zl: list[dict], spalten: np.ndarray, modell: str, ziel: str) -> dict[str, Summen]:
    aus: dict[str, Summen] = {}
    for z in zl:
        X = form(z["X"][:, spalten], modell)
        aus.setdefault(z["name"], Summen(X.shape[1])).dazu(X, z[ziel])
    return aus


def _summe(teile: list[Summen]) -> Summen:
    s = teile[0]
    for t in teile[1:]:
        s = s + t
    return s


def anpassen(zl: list[dict], spalten: np.ndarray, modell: str, ziel: str, alphas=ALPHAS,
             summen: dict[str, Summen] | None = None) -> tuple[Ridge, float]:
    """Ridge auf den Zuständen zl (je Zustand dict mit X (m × F), name und Ziel-Vektor zl[ziel] im u-Raum);
    α per innerer Kreuzvalidierung über Instanzen."""
    namen = sorted({z["name"] for z in zl})
    S = summen or summen_je_instanz(zl, spalten, modell, ziel)
    innen = innere_faltungen(namen)
    fehler = []
    for a in alphas:
        se = 0.0
        for g in (0, 1):
            r = Ridge(_summe([S[n] for n in namen if innen[n] != g]), a)
            se += r.sse(_summe([S[n] for n in namen if innen[n] == g]))
        fehler.append(se)
    a = alphas[int(np.argmin(fehler))]
    return Ridge(_summe([S[n] for n in namen]), a), a


def ausserhalb(zl: list[dict], spalten: np.ndarray, modell: str, ziel: str) -> dict:
    """Vorhersage û außerhalb der Stichprobe für jeden Zustand (3 äußere Faltungen); schreibt z["u_hat"]."""
    S = summen_je_instanz(zl, spalten, modell, ziel)
    alphas = {}
    for f in FALTEN:
        lern = [z for z in zl if faltung(z["name"]) != f]
        test = [z for z in zl if faltung(z["name"]) == f]
        if not lern or not test:
            continue
        r, a = anpassen(lern, spalten, modell, ziel, summen=S)
        alphas[f] = a
        for z in test:
            z["u_hat"] = r(form(z["X"][:, spalten], modell))
    return alphas
