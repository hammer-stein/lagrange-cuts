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


class Ridge:
    def __init__(self, X: np.ndarray, y: np.ndarray, alpha: float, gewicht: np.ndarray | None = None):
        self.mu, self.sd = X.mean(0), X.std(0) + 1e-9
        Z = (X - self.mu) / self.sd
        w = np.ones(len(y)) if gewicht is None else gewicht
        self.ym = float(np.sum(w * y) / np.sum(w))
        Zw = Z * w[:, None]
        self.w = np.linalg.solve(Z.T @ Zw + alpha * np.eye(Z.shape[1]), Zw.T @ (y - self.ym))

    def __call__(self, X: np.ndarray) -> np.ndarray:
        return ((X - self.mu) / self.sd) @ self.w + self.ym


def anpassen(zl: list[dict], spalten: np.ndarray, modell: str, ziel: str, alphas=ALPHAS) -> tuple[Ridge, float]:
    """Ridge auf den Zuständen zl (je Zustand dict mit X (m × F), name und Ziel-Vektor zl[ziel] im u-Raum);
    α per innerer Kreuzvalidierung über Instanzen."""
    namen = sorted({z["name"] for z in zl})
    innen = innere_faltungen(namen)

    def stapeln(teil):
        return (form(np.vstack([z["X"][:, spalten] for z in teil]), modell),
                np.concatenate([z[ziel] for z in teil]))

    fehler = []
    for a in alphas:
        se = 0.0
        for g in (0, 1):
            Xl, yl = stapeln([z for z in zl if innen[z["name"]] != g])
            Xt, yt = stapeln([z for z in zl if innen[z["name"]] == g])
            se += float(np.sum((Ridge(Xl, yl, a)(Xt) - yt) ** 2))
        fehler.append(se)
    a = alphas[int(np.argmin(fehler))]
    X, y = stapeln(zl)
    return Ridge(X, y, a), a


def ausserhalb(zl: list[dict], spalten: np.ndarray, modell: str, ziel: str) -> dict:
    """Vorhersage û außerhalb der Stichprobe für jeden Zustand (3 äußere Faltungen); schreibt z["u_hat"]."""
    alphas = {}
    for f in FALTEN:
        lern = [z for z in zl if faltung(z["name"]) != f]
        test = [z for z in zl if faltung(z["name"]) == f]
        if not lern or not test:
            continue
        r, a = anpassen(lern, spalten, modell, ziel)
        alphas[f] = a
        for z in test:
            z["u_hat"] = r(form(z["X"][:, spalten], modell))
    return alphas
