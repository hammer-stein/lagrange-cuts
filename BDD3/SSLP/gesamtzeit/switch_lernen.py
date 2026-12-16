"""Nachtlauf Block S2 (15.12.2026, `netz_sslp/NACHTLAUF_PLAN.md`): Lässt sich der Wechsel Wurzel → B&C aus online
verfügbaren Größen lernen? Grundlage sind die Labels aus Block S1 (`labels.json`: je Stand Gesamtzeit Wirt + B&C) und
der Verlauf des Quelllaufs (`ergebnis.json`).

**Merkmale je Stand** (nur, was online zum Zeitpunkt des Standes bekannt ist):
- kp1, kp2: ΔLB der letzten und vorletzten vollständigen Phase in % (die Größe der Abbruchregel KP), als log10;
- d10: relativer LB-Anstieg in den letzten 10 % der verstrichenen Zeit (%, log10);
- leer: Anteil der Runden ohne Cut unter den letzten 20 Runden;
- zeilen: Zahl der Master-Zeilen / |S| (log);
- zeit: log10 der Wirtszeit; m, S: Instanzgröße (log).
Keine Lücke: z* ist online unbekannt.

**Label je Aufruf** (Plan): Zwischen zwei Ständen wird die Gesamtzeit log-linear in der Wirtszeit interpoliert
(log(T + 10 s)); zensierte Stände zählen mit der Kappe. Aufrufe vor dem ersten und nach dem letzten Stand fallen weg, je
Lauf höchstens 300 Aufrufe, gleichmäßig verteilt. Ein Aufruf ist „wechseln“ (1), wenn seine Gesamtzeit höchstens 5 %
über der besten des Laufs liegt.

**Regel und Simulation:** Die Aufrufe eines Laufs in Zeitfolge; gewechselt wird am ersten Aufruf mit p ≥ 0,5. Feuert die
Regel nie, gilt der Bezug KP 0,5 %. Gesamtzeit = interpolierte Zeit des Aufrufs. Bewertet nach Instanzen geteilt
(leave-one-instance-out, je Quelle und über alle Quellen zusammen). Modelle: logistische Regression (L2, Stärke 1) und
ein Baum der Tiefe 2 (Gini). Vergleich: KP 0,5 %, beste feste Regel aus S1 (im Nachhinein gewählt) und der beste Stand.

**Nicht enthalten:** Streuung eines Netz-Ensembles (die Zustände der Online-Aufrufe sind nicht gespeichert) und eine
geschätzte Lücke über Q̂ (Q̂ ist je Instanz und nur offline gelernt).

Aufruf (aus BDD3/SSLP, .venv-g10): python -m gesamtzeit.switch_lernen <s1-lauf> [<s1-lauf> …]
Ausgabe: `netz_sslp/nacht/S2_<zeit>/ERGEBNIS.md` und `daten.npz`.
"""
from __future__ import annotations

import datetime as dt
import json
import math
import sys
from pathlib import Path

import numpy as np

HIER = Path(__file__).resolve().parent
SSLP = HIER.parent
sys.path.insert(0, str(SSLP))

from gesamtzeit.lauf import SHIFT, phasen  # noqa: E402
from gesamtzeit.switch_staende import ZIELE, _ziel_T  # noqa: E402

MERKMALE = ["kp1", "kp2", "d10", "leer", "zeilen", "zeit", "m", "S"]
TOL = 1.05


def _sgm(w) -> float:
    w = np.asarray(list(w), float)
    return float(np.exp(np.mean(np.log(w + SHIFT))) - SHIFT)


def merkmale(erg: dict, arm: str, i: int, m: int, S: int) -> list[float]:
    v = erg["verlauf"]
    ph = [p for p in phasen(erg, arm, S) if p["i"] <= i]
    kp1 = ph[-1]["dlb"] if len(ph) >= 1 else 100.0
    kp2 = ph[-2]["dlb"] if len(ph) >= 2 else 100.0
    t = v[i]["zeit"]
    j = next(k for k in range(i + 1) if v[k]["zeit"] >= 0.9 * t)
    lb0 = v[j]["lb"]
    d10 = 100 * (v[i]["lb"] - lb0) / max(abs(lb0), 1e-9)
    letzte = v[max(0, i - 19):i + 1]
    leer = float(np.mean([e["cuts"] == 0 for e in letzte]))
    lg = lambda x: math.log10(max(x, 1e-6))
    return [lg(kp1), lg(kp2), lg(d10), leer, math.log(v[i]["n_cuts"] / S), lg(t), math.log(m), math.log(S)]


def daten(s1: list[Path]) -> dict:
    from sslp_wirte.daten import laden
    X, y, T, gruppe, quelle, zeit, aus_inst, halte = [], [], [], [], [], [], {}, []
    for lauf in s1:
        meta = json.loads((lauf / "meta.json").read_text(encoding="utf-8"))
        labels = json.loads((lauf / "labels.json").read_text(encoding="utf-8"))
        q = SSLP / meta["quelle"] if not Path(meta["quelle"]).is_absolute() else Path(meta["quelle"])
        kappe = meta["kappe"]
        for arm, je in labels.items():
            for n, e in je.items():
                erg = json.loads((q / arm / n / "ergebnis.json").read_text(encoding="utf-8"))
                inst = laden(n)
                st = sorted(e["staende"], key=lambda s: s["zeit"])
                if not st:
                    continue
                Tb = min([s["T"] for s in st if s["T"] is not None] + [e["t_ref"]])
                g = f"{lauf.name}/{arm}/{n}"           # Bewertungseinheit: Instanz × Arm (Korrektur 16.12.)
                h = f"{lauf.name}/{n}"                 # Auslassgruppe: ganze Instanz mit allen Armen
                ref_fest = {str(z): _ziel_T(e, z, kappe) for z in ZIELE}
                aus_inst[g] = dict(t_ref=e["t_ref"], best=Tb, kappe=kappe, fest=ref_fest, quelle=lauf.name)
                v = erg["verlauf"]
                zs_ = np.array([s["zeit"] for s in st])
                lt = np.log(np.array([(s["T"] if s["T"] is not None else kappe) for s in st]) + SHIFT)
                ii = [i for i, r in enumerate(v) if zs_[0] - 1e-9 <= r["zeit"] <= zs_[-1] + 1e-9]
                if len(ii) > 300:
                    ii = [ii[int(round(q))] for q in np.linspace(0, len(ii) - 1, 300)]
                for i in ii:
                    tt = float(np.exp(np.interp(v[i]["zeit"], zs_, lt)) - SHIFT)
                    X.append(merkmale(erg, arm, i, inst.m, inst.S))
                    T.append(tt)
                    y.append(int(tt <= TOL * Tb))
                    gruppe.append(g)
                    halte.append(h)
                    quelle.append(lauf.name)
                    zeit.append(v[i]["zeit"])
    return dict(X=np.asarray(X), y=np.asarray(y), T=np.asarray(T), g=np.asarray(gruppe), q=np.asarray(quelle),
                zeit=np.asarray(zeit), inst=aus_inst, h=np.asarray(halte))


class Logit:
    def fit(self, X, y, C=1.0):
        self.mu, self.sd = X.mean(0), X.std(0) + 1e-9
        Z = np.c_[(X - self.mu) / self.sd, np.ones(len(X))]

        w = np.zeros(Z.shape[1])
        R = np.eye(len(w)) / C
        R[-1, -1] = 0.0
        for _ in range(50):                            # Newton (ohne scipy)
            pz = 1 / (1 + np.exp(-(Z @ w)))
            g = Z.T @ (pz - y) + R @ w
            Hm = Z.T @ (Z * (pz * (1 - pz))[:, None]) + R + 1e-9 * np.eye(len(w))
            d = np.linalg.solve(Hm, g)
            w -= d
            if np.abs(d).max() < 1e-8:
                break
        self.w = w
        return self

    def p(self, X):
        return 1 / (1 + np.exp(-(np.c_[(X - self.mu) / self.sd, np.ones(len(X))] @ self.w)))


class Baum:
    """Tiefe 2, Gini, Schwellen an den Merkmalswerten."""

    def _split(self, X, y):
        best = (np.inf, None, None)
        for j in range(X.shape[1]):
            for s in np.unique(X[:, j])[:-1]:
                l = X[:, j] <= s
                g = sum(len(t) * 2 * t.mean() * (1 - t.mean()) for t in (y[l], y[~l]) if len(t))
                if g < best[0] and min(l.sum(), (~l).sum()) >= 3:
                    best = (g, j, s)
        return best[1], best[2]

    def fit(self, X, y):
        self.j, self.s = self._split(X, y)
        self.kinder = []
        if self.j is None:
            self.blatt = y.mean()
            return self
        for l in (X[:, self.j] <= self.s, X[:, self.j] > self.s):
            jj, ss = self._split(X[l], y[l]) if l.sum() >= 6 else (None, None)
            if jj is None:
                self.kinder.append((None, None, y[l].mean(), y[l].mean()))
            else:
                ll = X[l][:, jj] <= ss
                self.kinder.append((jj, ss, y[l][ll].mean(), y[l][~ll].mean()))
        return self

    def p(self, X):
        if self.j is None:
            return np.full(len(X), self.blatt)
        aus = np.empty(len(X))
        for k, x in enumerate(X):
            jj, ss, a, b = self.kinder[0 if x[self.j] <= self.s else 1]
            aus[k] = a if jj is None or x[jj] <= ss else b
        return aus

    def text(self):
        if self.j is None:
            return f"Blatt {self.blatt:.2f}"
        t = [f"{MERKMALE[self.j]} ≤ {self.s:.3g}"]
        for seite, (jj, ss, a, b) in zip(("ja", "nein"), self.kinder):
            t.append(f"  {seite}: " + (f"p {a:.2f}" if jj is None else f"{MERKMALE[jj]} ≤ {ss:.3g} → p {a:.2f}, sonst {b:.2f}"))
        return "\n".join(t)


def simulieren(D: dict, p: np.ndarray, maske: np.ndarray) -> dict:
    aus = {}
    for g in np.unique(D["g"][maske]):
        k = np.flatnonzero((D["g"] == g) & maske)
        k = k[np.argsort(D["zeit"][k])]
        f = next((kk for kk in k if p[kk] >= 0.5), None)
        aus[g] = D["T"][f] if f is not None else D["inst"][g]["t_ref"]
    return aus


def loio(D: dict, maske: np.ndarray, modell: str) -> dict:
    p = np.full(len(D["y"]), np.nan)
    for h in np.unique(D["h"][maske]):
        test = (D["h"] == h) & maske
        lern = maske & ~test
        if len(np.unique(D["y"][lern])) < 2:
            p[test] = D["y"][lern].mean() if lern.any() else 0.0
            continue
        M = Logit().fit(D["X"][lern], D["y"][lern]) if modell == "logit" else Baum().fit(D["X"][lern], D["y"][lern])
        p[test] = M.p(D["X"][test])
    return simulieren(D, p, maske)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    s1 = [Path(a).resolve() for a in sys.argv[1:]]
    D = daten(s1)
    jetzt = dt.datetime.now().astimezone()
    aus = SSLP / "netz_sslp" / "nacht" / f"S2_{jetzt:%Y%m%d-%H%M%S}"
    aus.mkdir(parents=True, exist_ok=True)
    np.savez(aus / "daten.npz", X=D["X"], y=D["y"], T=D["T"], g=D["g"], q=D["q"], zeit=D["zeit"])
    zl = [f"# Block S2: Switch-Eingaben, `{aus.name}`", "",
          f"Quellen: {', '.join(p.name for p in s1)}. {len(D['y'])} Aufrufe, davon {D['y'].sum()} „wechseln“ "
          f"(≤ {TOL:g} × bester). Verfahren im Kopf von `gesamtzeit/switch_lernen.py`. SGM mit Shift {SHIFT:g} s.", ""]
    teile = {q: D["q"] == q for q in np.unique(D["q"])}
    if len(teile) > 1:
        teile["beide"] = np.ones(len(D["y"]), bool)
    for name, maske in teile.items():
        gs = sorted(np.unique(D["g"][maske]))
        ref = [D["inst"][g]["t_ref"] for g in gs]
        best = [D["inst"][g]["best"] for g in gs]
        zl += [f"## {name} ({len(np.unique(D['h'][maske]))} Instanzen, {len(gs)} Instanz × Arm)", "", "| Regel | SGM (s) | / KP 0,5 % | / bester Stand |", "|---|--:|--:|--:|"]

        def zeile(t, text):
            zl.append(f"| {text} | {_sgm(t):.0f} | {_sgm(t) / _sgm(ref):.3f} | {_sgm(t) / _sgm(best):.3f} |")
        zeile(ref, "KP 0,5 % (Bezug)")
        fest = {}
        for z in ZIELE:
            t = [D["inst"][g]["fest"][str(z)] for g in gs]
            t = [D["inst"][g]["t_ref"] if math.isnan(x) else x for g, x in zip(gs, t)]
            fest[str(z)] = t
        bz = min(fest, key=lambda z: _sgm(fest[z]))
        zeile(fest[bz], f"beste feste Regel ({bz}, im Nachhinein gewählt)")
        for modell in ("logit", "baum"):
            sim = loio(D, maske, modell)
            zeile([sim[g] for g in gs], f"{modell}, leave-one-instance-out")
        zeile(best, "bester Stand (Orakel)")
        if maske.sum() and len(np.unique(D["y"][maske])) == 2:
            B = Baum().fit(D["X"][maske], D["y"][maske])
            L = Logit().fit(D["X"][maske], D["y"][maske])
            zl += ["", "Baum auf allen Ständen:", "```", B.text(), "```", "",
                   "Logit-Gewichte (standardisiert): " + ", ".join(f"{m} {w:+.2f}" for m, w in zip(MERKMALE, L.w))]
        zl.append("")
    text = "\n".join(zl) + "\n"
    (aus / "ERGEBNIS.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
