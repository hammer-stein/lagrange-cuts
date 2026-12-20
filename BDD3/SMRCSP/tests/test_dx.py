"""R0: Einheitstests für den Nachbau von Deng & Xie (smrcsp/dx.py).

1. Stren-LP an Beispiel 3.5 des Papers: genau η = (−3,8; −2,8), also π = (−1,8; −0,8); ohne No-Good unzulässig.
2. Stren-LP an der Funktion aus Beispiel 3.2 (Q = 8, 4, 4, 2): jeder Cut an jedem x̂ ist gültig.
3. SMRCSP-Kleininstanz: R-, L-Shaped-, Benders- und SB-Cuts an allen zulässigen x̂ sind an allen zulässigen ersten
   Stufen gültig (x aufgezählt, z im ungünstigsten Fall), für alle Lesarten; R ist nie schwächer als L-Shaped.
4. Alle Arme in Haupt- und Multi-Cut-Lesart treffen das Optimum der erweiterten Form.
"""
from __future__ import annotations

import itertools

import numpy as np
import pytest

from smrcsp.daten import erzeugen
from smrcsp.dx import ARME, DX, Lesart, StrenLP
from smrcsp.ef import loese_ef

# ---------------------------------------------------------------------------------------------------------------------
# Beispielfunktion aus dem Paper: Q(x) = min{2y1 + 2y2 : 0,2y1 + y2 + x1 + 0,5x2 ≥ 2,4, y ∈ {0,1,2}²}
BSP_Q = {(0, 0): 8.0, (1, 0): 4.0, (0, 1): 4.0, (1, 1): 2.0}


def _bsp(nogood=True):
    zeilen = [({0: 1.0, 1: 0.5, 2: 0.2, 3: 1.0}, ">", 2.4)]
    return StrenLP(2, np.array([2.0, 2.0]), zeilen, np.array([1.0, 1.0, 2.0, 2.0]), [0, 1], nogood=nogood)


def test_beispiel_3_5():
    status, pi = _bsp().loese(np.array([1.0, 1.0]), Q=2.0, L=0.0)
    assert status == "opt"
    assert pi == pytest.approx([-1.8, -0.8], abs=1e-9)
    status, pi = _bsp(nogood=False).loese(np.array([1.0, 1.0]), Q=2.0, L=0.0)
    assert status == "ls"                                   # Paper: ohne No-Good unzulässig
    assert pi == pytest.approx([2.0, 2.0])                  # L-Shaped-Steigung (Q − L)·χ


@pytest.mark.parametrize("L", [0.0, 2.0])
def test_beispiel_3_2_gueltig(L):
    st = _bsp()
    for xh, Qh in BSP_Q.items():
        status, pi = st.loese(np.array(xh, float), Q=Qh, L=L)
        for x, Qx in BSP_Q.items():
            assert Qx >= Qh + pi @ (np.array(x) - np.array(xh)) - 1e-9, (xh, x, status, pi)


# ---------------------------------------------------------------------------------------------------------------------
def _punkte(d: DX):
    """Alle zulässigen x (aufgezählt) mit erzwungenen z (Kapazität in 1..T0 überschritten)."""
    I = d.I
    for starts in itertools.product(*[list(I.fenster(j)) for j in range(I.nJ)]):
        v = np.zeros(d.n)
        for j, t in enumerate(starts):
            v[d.xpos[(j, t)]] = 1.0
        zwang = np.zeros(d.n, bool)
        for t in range(1, I.T0 + 1):
            for k in range(I.K):
                last = sum(I.r[j][k] for j in range(I.nJ) if starts[j] <= t <= starts[j] + I.p[j] - 1)
                if last > I.R[k] + 1e-9:
                    zwang[d.zpos[(t, k)]] = True
        v[zwang] = 1.0
        yield v, zwang


LESARTEN = [Lesart(), Lesart(cut_var="x"), Lesart(L="null"), Lesart(zielschnitt=True), Lesart(feste=True),
            Lesart(cut_var="x", feste=True), Lesart(cut_var="x", feste=True, L="stern", zielschnitt=True),
            Lesart(cut_var="x", feste=True, L_R="stern", zielschnitt=True)]
INSTANZEN = [(3, 3, 6, 3, 7), (3, 3, 8, 3, 7), (4, 3, 7, 2, 3)]   # (|J|, |J_B|, T, N, Saat); Saat 7: ein Job mit p = T


@pytest.mark.parametrize("inst", INSTANZEN, ids=lambda t: "_".join(map(str, t)))
@pytest.mark.parametrize("les", LESARTEN, ids=["haupt", "nur_x", "L_null", "zielschnitt", "feste", "nur_x_feste", "x_feste_stern_ziel",
                                 "x_feste_LR_stern_ziel"])
def test_cuts_gueltig(les, inst):
    nJ, nB, T, N, saat = inst
    I = erzeugen(nJ, nB, T, N, saat=saat, K=2)
    d = DX(I, les)
    d.vorbereiten()
    P = list(_punkte(d))
    X = np.array([v for v, _ in P])
    Z = np.array([z for _, z in P])
    zspalten = np.arange(d.nx, d.n)
    verletzt, staerker, n_cuts = 0, 0, 0
    for s in range(I.N):
        Qall = np.array([d.Q(s, v) for v in X])
        for h, (xh, _) in enumerate(P):
            Qh = Qall[h]
            pl = d.lshaped(s, xh, Qh)
            pr = d.relu(s, xh, Qh)
            _, kb, gb = d.benders(s, xh)
            ksb = d.sb_achse(s, gb)
            for konst, g in [(Qh - pl @ xh, pl), (Qh - pr @ xh, pr), (kb, gb), (ksb, gb)]:
                n_cuts += 1
                # ungünstigstes z je Punkt: frei wählbare z auf 1, wo die Steigung positiv ist
                gz = g[zspalten]
                zbeitrag = np.where(Z[:, zspalten], gz, np.maximum(gz, 0.0)).sum(1)
                wert = konst + X[:, : d.nx] @ g[: d.nx] + zbeitrag
                verletzt += int(np.sum(Qall < wert - 1e-6 * (1 + np.abs(Qall))))
            # R dominiert L-Shaped an allen Punkten (Dominanzbedingung), meist strikt
            wl = Qh + (X - xh) @ pl
            wr = Qh + (X - xh) @ pr
            assert np.all(wr >= wl - 1e-6 * (1 + np.abs(wl)))
            staerker += int(np.any(wr > wl + 1e-6))
    # mit L = L* stützt das schwache Rekurs-LP (Big-M) keine Verstärkung über den L-Shaped-Cut hinaus
    print(f"\n{I.name} {les}: {len(P)} Punkte, {n_cuts} Cuts geprüft, {staerker} R-Cuts strikt stärker als L-Shaped, Stren: "
          f"opt {d.stat['stren_opt']}, box {d.stat['stren_box']}, ls {d.stat['stren_ls']}")
    assert verletzt == 0
    assert staerker > 0 or "stern" in (les.L, les.L_R)


# ---------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("multi", [False, True], ids=["single", "multi"])
@pytest.mark.parametrize("arm", ARME)
def test_optimum_gleich(arm, multi):
    I = erzeugen(3, 3, 6, 4, saat=7, K=2)
    ef = loese_ef(I, 60)["ObjVal"]
    e = DX(I, Lesart(multi=multi)).loese(arm, zeit=120)
    assert e["status"] == 2
    assert e["ObjVal"] == pytest.approx(ef, rel=2e-4)


@pytest.mark.parametrize("arm", ARME)
def test_optimum_rauchklasse(arm):
    """Klasse (5,5,10,10), Saat 1, K = 3 wie der Rauchtest von V1 (Optimum 224,5), Lesart „Muster D&X“
    (Cuts über x, feste Variablen raus, R mit L* und Zielschnitt). Die Lesart cut_var = "xz" löst diese Instanz
    in 120 s nicht (Master weicht über z aus) und ist deshalb hier nicht dabei."""
    I = erzeugen(5, 5, 10, 10, saat=1, K=3)
    e = DX(I, Lesart(cut_var="x", feste=True, L_R="stern", zielschnitt=True)).loese(arm, zeit=120)
    print(arm, {k: e[k] for k in ("ObjVal", "TotalTime", "Nodes", "WurzelLB", "mipsol", "cuts")})
    assert e["status"] == 2
    assert e["ObjVal"] == pytest.approx(224.5, rel=2e-4)
