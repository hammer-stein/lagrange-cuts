"""FMCND-Anbindung der eingefrorenen Bauform C an den RLS-Wirt."""
from __future__ import annotations

import time

from gurobipy import GRB

from .rls_wirt import branch_and_cut, cuts_speichern, zustand


def lauf(ic, modell, job, zeit, K, delta, seed=0, orakel_staende=False):
    from netz_sslp.netz13_online import NetzVorschlag
    from reihung.lauf import konfig
    from reihung.wirt import KonfigR, reihung_lag
    from sslp_wirte.benders import Zustand

    start = time.monotonic()
    v = NetzVorschlag(ic, "szen0", modell)
    cfg = konfig("reih_zent_b0.05_s0.1", zeit)
    cfg.update(K=K, delta=delta, paper_stopp=True, vorschlag_uhr=True, orakel_sigma=0.0, threads=1)

    original = Zustand.__dict__["aufbauen"]
    def bauen(cls, inst, threads=1, f32=False):
        z = zustand(inst, threads, seed)
        v.z = z
        z.benders_frist = time.time() + max(zeit - (time.monotonic() - start), 0.0)
        werte = z.master.werte

        def anker():
            x, theta = werte()
            v.n_anker = len(z.master.cuts)
            v.master_wert = float(z.master.md.ObjVal)
            return x, theta

        z.master.werte = anker
        return z

    Zustand.aufbauen = classmethod(bauen)
    try:
        erg = reihung_lag(ic, KonfigR(**cfg), v, ausgabe=job / "wurzel")
    finally:
        Zustand.aufbauen = original
    cuts_speichern(v.z, job / "cuts.npz")
    if orakel_staende:
        from gesamtzeit.lauf import phasen
        from .wechsel import speichere_staende
        ind = [p["i"] for p in phasen(erg, "nlrb", ic.S)]
        speichere_staende(job, [erg["verlauf"][i] for i in ind], offset=erg["aufbauzeit"])
    wurzel = time.monotonic() - start
    rest = zeit - wurzel
    b = (branch_and_cut(v.z, rest, log=str(job / "bnc.log")) if rest > 0 else
         dict(status=GRB.TIME_LIMIT, optimal=False, schranke=erg["lb"], ub_exakt=None, zeit=0.0))
    return dict(verfahren="nlrb", geloest=b["optimal"], lb=b["schranke"], ub=b["ub_exakt"],
                zeit=time.monotonic() - start, wurzel_zeit=wurzel, bnc=b, abbruch=erg["abbruch"])
