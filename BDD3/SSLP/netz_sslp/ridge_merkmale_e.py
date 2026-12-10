"""Erweiterte Merkmalsfamilien E1–E7 für die Ridge (A.F2, 10.12.2026): Information, die A–D für späte Runden fehlt.

Gleiche Form wie `ridge_merkmale.merkmale`: eine Zeile je Anlage j, globale Größen in jeder Zeile gleich, Größen in
Zielfunktionseinheiten als slog(Wert · sk). Alles online in NLrb gleich berechenbar (nur Master, Cut-Protokoll, LP bei
x̂ und Verlauf echter Cuts; nichts aus der Zukunft, nichts aus eigenen Vorschlägen).

- E1 Hülle an x̂: Steigung des höchsten Cuts von s an x̂ (λ = −b/a), Streuung der Steigungen der (fast) bindenden
  Cuts; global Zahl bindender Cuts, Abstand zum zweithöchsten Cut, Zahl der Cuts von s.
- E2 Ganzzahligkeit des Rekurs-LP bei x̂: je Anlage Anteil gebrochen zugeordneter Kunden, gebrochener Bedarf / u,
  freie Kapazität bei nur ganzen Zuordnungen; global Anteil gebrochenen Bedarfs.
- E3 Empfindlichkeit: Q_LP(x̂ mit x_j = 0) − Q_LP(x̂) und Q_LP(x̂ mit x_j = 1) − Q_LP(x̂) (2m LPs).
- E4 ähnlichkeitsgewichteter Verlauf: letzte echte Cut-Steigung jedes anderen Szenarios, gewichtet mit der Jaccard-
  Ähnlichkeit der anwesenden Kunden; Steigung des ähnlichsten Szenarios; global größte Ähnlichkeit, vorhanden.
- E5 Bewegung des Masters: x̂ − Anker der Vorrunde, Zahl der Kippungen von x_j über die Anker; global mittlere Bewegung.
- E6 Erfolg des letzten Cuts von s (global): vorhanden, eingefügt, relative Höhe am eigenen Anker, bindet an x̂.
- E7 Lage des Laufs (global): relativer LB-Anstieg der letzten Runde und seit Runde 1, Cuts je Szenario.
"""
from __future__ import annotations

import numpy as np

from netz_sslp.ridge_merkmale import skala, slog

E_SPALTEN: list[tuple[str, str]] = [
    ("e1_steig", "1"), ("e1_streu", "1"), ("e1_nbind", "1"), ("e1_abst", "1"), ("e1_ncut", "1"),
    ("e2_nbruch", "2"), ("e2_bruchbed", "2"), ("e2_frei", "2"), ("e2_anteil", "2"),
    ("e3_ab", "3"), ("e3_auf", "3"),
    ("e4_aehnl", "4"), ("e4_naechst", "4"), ("e4_wmax", "4"), ("e4_da", "4"),
    ("e5_dx", "5"), ("e5_kipp", "5"), ("e5_norm", "5"),
    ("e6_da", "6"), ("e6_cut", "6"), ("e6_h", "6"), ("e6_bindet", "6"),
    ("e7_anstieg", "7"), ("e7_gesamt", "7"), ("e7_ncuts", "7"),
]
E_NAMEN = [n for n, _ in E_SPALTEN]
E_FAMILIE = np.array([f for _, f in E_SPALTEN])
TOL = 1e-6


class Verlauf:
    """Je Instanz vorberechnet: Anker je Runde, Jaccard-Ähnlichkeit der Szenarien."""

    def __init__(self, inst, b):
        self.b = b
        r = np.asarray(b["runde"], int)
        self.erst = {int(k): int(np.flatnonzero(r == k)[0]) for k in np.unique(r)}      # erster Zustand je Runde
        H = (np.asarray(inst.h, float) > 0).astype(float)                              # n × S
        inter = H.T @ H
        tot = H.sum(0)
        self.jac = inter / np.maximum(tot[:, None] + tot[None, :] - inter, 1.0)


def e_merkmale(inst, b, i: int, sz, v: Verlauf) -> np.ndarray:
    """X_e (m × len(E_SPALTEN)) des Zustands i (Hülle aus dem Cut-Protokoll bis n_master[i]);
    `sz` = Szenario von s (sein LP wird hier bei x̂ und an den Kippunkten gelöst)."""
    m, n = inst.m, inst.n
    s, r = int(b["s"][i]), int(b["runde"][i])
    x, th = np.asarray(b["x"][i], float), float(b["theta"][i])
    sk, sc = skala(m, th), max(abs(th), 1.0)
    glob, je = [], []

    # E1 Hülle
    cs = np.asarray(b["cut_s"][: int(b["n_master"][i])], int)
    k = np.flatnonzero(cs == s)
    if len(k):
        a, B, rhs = b["cut_a"][k], b["cut_b"][k], b["cut_rhs"][k]
        val = (rhs - B @ x) / a
        st = -B / a[:, None]
        o = np.argsort(-val)
        nah = val >= val[o[0]] - TOL * sc
        je += [slog(st[o[0]] * sk), slog(st[nah].std(0) * sk)]
        glob += [np.log1p(nah.sum()), slog((val[o[0]] - val[o[1]]) / sc) if len(k) > 1 else 0.0, np.log1p(len(k))]
    else:
        je += [np.zeros(m), np.zeros(m)]
        glob += [0.0, 0.0, 0.0]

    # E2 Ganzzahligkeit (LP bei x̂)
    q0, _, _ = sz.benders(x)
    vv = np.asarray(sz.lp.getAttr("X", sz.lp.getVars()), float)
    y = vv[: n * m].reshape(n, m)
    d = np.asarray(inst.d, float)
    anw = np.asarray(inst.h[:, s], float) > 0
    br = (y > 1e-6) & (y < 1 - 1e-6)
    ganz = y >= 1 - 1e-6
    je += [br.sum(0) / max(anw.sum(), 1), (d * y * br).sum(0) / inst.u, (inst.u * x - (d * ganz).sum(0)) / inst.u]
    gesamt = (d * y).sum()
    glob += [float((d * y * br).sum() / gesamt) if gesamt > 0 else 0.0]

    # E3 Empfindlichkeit
    ab, auf = np.zeros(m), np.zeros(m)
    for j in range(m):
        for wert, ziel in ((0.0, ab), (1.0, auf)):
            if abs(x[j] - wert) < 1e-9:
                continue
            x2 = x.copy()
            x2[j] = wert
            ziel[j] = sz.benders(x2)[0] - q0
    je += [slog(ab * sk), slog(auf * sk)]

    # E4 ähnlichkeitsgewichteter Verlauf (letzte echte Cuts anderer Szenarien vor i)
    letzte = {}
    for j in range(i):
        if bool(b["cut"][j]) and int(b["s"][j]) != s:
            letzte[int(b["s"][j])] = j
    if letzte:
        ss = np.array(list(letzte))
        w = v.jac[s, ss]
        L = np.asarray(b["lam_cl"][[letzte[t] for t in ss]], float)
        je += [slog((w @ L) / max(w.sum(), 1e-12) * sk), slog(L[int(np.argmax(w))] * sk)]
        glob += [float(w.max()), 1.0]
    else:
        je += [np.zeros(m), np.zeros(m)]
        glob += [0.0, 0.0]

    # E5 Bewegung des Masters über die Anker der Runden
    anker = [np.asarray(b["x"][v.erst[t]], float) for t in sorted(v.erst) if t < r] + [x]
    if len(anker) > 1:
        dx = anker[-1] - anker[-2]
        kipp = np.sum(np.abs(np.diff(np.array(anker), axis=0)) > 0.5, 0)
    else:
        dx, kipp = np.zeros(m), np.zeros(m)
    je += [dx, np.log1p(kipp)]
    glob += [float(np.abs(dx).mean())]

    # E6 letzter Zustand desselben Szenarios
    fr = [j for j in range(i) if int(b["s"][j]) == s]
    if fr:
        j = fr[-1]
        hat = bool(b["cut"][j])
        if hat:
            pi, L0, p0 = np.asarray(b["pi"][j], float), float(b["L"][j]), float(b["pi0"][j])
            xj, tj = np.asarray(b["x"][j], float), float(b["theta"][j])
            h_rel = ((L0 - pi @ xj) / p0 - tj) / max(abs(tj), 1.0)
            bindet = float((L0 - pi @ x) / p0 >= th - TOL * sc)
        else:
            h_rel, bindet = 0.0, 0.0
        glob += [1.0, float(hat), float(slog(h_rel)), bindet]
    else:
        glob += [0.0, 0.0, 0.0, 0.0]

    # E7 Lage des Laufs
    lb = {t: float(b["master_wert"][v.erst[t]]) for t in v.erst if t <= r}
    lbr = lb[r]
    glob += [slog((lbr - lb[r - 1]) / max(abs(lbr), 1.0)) if r - 1 in lb else 0.0,
             slog((lbr - lb[min(lb)]) / max(abs(lbr), 1.0)), np.log1p(int(b["n_master"][i]) / inst.S)]

    # Spalten in der Reihenfolge von E_SPALTEN
    G = np.tile(np.asarray(glob, float), (m, 1))
    J = np.column_stack(je)
    X = np.column_stack([J[:, 0:2], G[:, 0:3],              # E1
                         J[:, 2:5], G[:, 3:4],              # E2
                         J[:, 5:7],                          # E3
                         J[:, 7:9], G[:, 4:6],              # E4
                         J[:, 9:11], G[:, 6:7],             # E5
                         G[:, 7:11],                         # E6
                         G[:, 11:14]])                       # E7
    assert X.shape[1] == len(E_SPALTEN)
    return X
