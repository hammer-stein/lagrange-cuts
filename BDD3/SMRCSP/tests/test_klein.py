"""Prüfungen auf Kleinstinstanzen (Sekunden).

1. Jede Masterzeile nach RstrMIP an der Wurzel ist gültig: an allen zulässigen ersten Stufen (x aufgezählt,
   z worst case) gilt sie mit dem exakten Q_s.
2. LBC, BBC und erweiterte Form liefern dasselbe Optimum.
"""
from __future__ import annotations

import itertools
import json
import os
from pathlib import Path

import pytest

from smrcsp import cl_klasse
from smrcsp.daten import erzeugen
from smrcsp.ef import loese_ef


@pytest.fixture
def inst_pfad(tmp_path):
    inst = erzeugen(3, 3, 6, 4, saat=7, K=2)
    pfad = tmp_path / f"{inst.name}.json"
    inst.speichern(pfad)
    (tmp_path / "Results").mkdir()
    alt = os.getcwd()
    os.chdir(tmp_path)
    (tmp_path / "gurobi.env").write_text("Threads 1\n")
    yield pfad
    os.chdir(alt)


def _zulaessige_x(ss):
    I = ss.inst
    for starts in itertools.product(*[list(I.fenster(j)) for j in range(I.nJ)]):
        x = {i: 0.0 for i in range(ss.nx)}
        for j, t in enumerate(starts):
            x[ss.xpos[(j, t)]] = 1.0
        # erzwungene z (Kapazität in 1..T0 überschritten)
        zwang = {}
        for t in range(1, I.T0 + 1):
            for k in range(I.K):
                last = sum(I.r[j][k] for j in range(I.nJ) if starts[j] <= t <= starts[j] + I.p[j] - 1)
                zwang[ss.zpos[(t, k)]] = last > I.R[k] + 1e-9
        yield x, zwang


def test_cuts_gueltig(inst_pfad):
    ss = cl_klasse.SMRCSPinst(inst_pfad)
    ss.readData()
    ss.BuildPrimal()
    ss.IterRstrLag(BDmethod="level", pi0Coef=1.0, tol=1e-6, gapTol=0.5, timeLimit=60, maxNcuts=10, newn=True, mip=True)
    m = ss.PrimalMaster
    zeilen = []
    for s in range(ss.Nscen):
        for c in m.getConstrs():
            row = m.getRow(c)
            koeff = {row.getVar(i).index: row.getCoeff(i) for i in range(row.size())}
            if ss.theta[s].index in koeff:
                zeilen.append((s, koeff.pop(ss.theta[s].index), koeff, c.Sense, c.RHS))
    assert zeilen
    xvars = {ss.x[i].index: i for i in range(ss.Nfv)}
    verletzt = 0
    for x, zwang in _zulaessige_x(ss):
        Q = {s: ss.SolveRecourse(s, {**x, **{i: 0.0 for i in range(ss.nx, ss.Nfv)}}) for s in range(ss.Nscen)}
        for s, kt, koeff, sense, rhs in zeilen:
            lhs = kt * Q[s]
            for vi, a in koeff.items():
                i = xvars[vi]
                if i < ss.nx:
                    lhs += a * x[i]
                else:   # z: kleinster Beitrag über zulässige z
                    lhs += a if zwang[i] else min(0.0, a)
            if sense == ">" and lhs < rhs - 1e-6 * (1 + abs(rhs)):
                verletzt += 1
            if sense == "<" and lhs > rhs + 1e-6 * (1 + abs(rhs)):
                verletzt += 1
    assert verletzt == 0


def test_optimum_gleich(inst_pfad):
    from smrcsp.daten import Instanz
    I = Instanz.laden(inst_pfad)
    ef = loese_ef(I, 60)
    werte = {"ef": ef["ObjVal"]}
    for v, kw in [("lbc", dict(method=4, ifBnC=True, earlyTmn=True, gapTolCoef=0.5, maxNum=10, newn=True, mip=True)),
                  ("bbc", dict(method=1, ifBnC=True))]:
        cl_klasse.lauf(inst_pfad, tTotalLimit=60, **kw)
        datei = f"Results/{I.name}_{'BnC' if v == 'lbc' else 'BendersBnC'}.txt"
        zeile = [z for z in Path(datei).read_text(encoding="utf-8").splitlines() if z.startswith("ObjVal:")][-1]
        werte[v] = float(zeile.split("\t")[0].split(":")[1])
    print(json.dumps(werte))
    assert werte["lbc"] == pytest.approx(werte["ef"], rel=2e-4)
    assert werte["bbc"] == pytest.approx(werte["ef"], rel=2e-4)
