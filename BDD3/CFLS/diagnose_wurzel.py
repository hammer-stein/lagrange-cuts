"""Diagnose 28.12.2026 (Nutzerauftrag): Warum bleibt die Orakel-Wurzel von NLrb auf CFL-S stehen?

Befund Teil 1 (WS08, Suite 20261227-100402_paket_c): Orakel-Arm (σ 0,1) endet die Wurzel bei 0,66–1,88 % Lücke,
RLS* bei 0,02–0,45 %; spät bringt NLrb nur 54–82 Cuts je Durchlauf (|S| = 250), RLS* ~250.

Zwei Arme auf einer Instanz (Standard cap104-b3), Wurzel bis zur Paper-Regel, danach B&C am Paper-Stand:
- `sigma0`: NLrb Bauform C wie der Orakel-Arm, aber λ* ungestört (σ = 0). Prüft H1 (Rauschboden durch σ).
- `lbb`:    Lbb (L&G-Gerüst, Batches 5 %, RLS-Separation, kein Vorschlag). Prüft H2 (Batch-Gerüst).

Lesart (vorab festgelegt, Bezug = Wurzel-Ende-Lücke zur besten bekannten UB):
- σ 0 ≤ 0,10 %        → H1: σ 0,1 erzeugt den Rauschboden; CFL-S braucht deutlich genauere λ als SSLP.
- σ 0 und Lbb ≥ 0,5 % → H2: das Gerüst (Master nach jedem Batch) bremst auf CFL-S, nicht der Vorschlag.
- dazwischen          → beides trägt bei; Bericht mit Cuts je Durchlauf.

Aufruf (Mac, aus BDD3/CFLS): ../SSLP/.venv-g10/bin/python diagnose_wurzel.py [--instanz cap104-b3] [--pool 5]
Beide Arme laufen gleichzeitig als eigene Prozesse; Ergebnisse unter ergebnisse/<zeit>_diagnose_<instanz>/.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import subprocess
import sys
import time
from pathlib import Path

CFLS = Path(__file__).resolve().parent
sys.path.insert(0, str(CFLS))
from cfls import paket_c as C  # noqa: E402

K = C.K
UB_BEKANNT = {"cap104-b3": 842929.0}        # beste UB aus Teil 1 (WS08, B&C beider Arme)
VERGLEICH = CFLS / "ergebnisse" / "20261227-100402_paket_c" / "S3_E"


def sigma0(ordner: Path, n: str, zeit: float, pool: int) -> None:
    w = C.wirt()
    w.ORAKEL_POOL = pool
    k = w.nlrb_konfig(zeit, False, sigma=0.0)
    K.schreiben(ordner / "auftrag.json", dict(instanz=n, arm="orakel", modell=None, zeit=zeit, voll=False, konfig=k))
    K.einzel(w, ordner)


def lbb(ordner: Path, n: str, zeit: float) -> None:
    from gesamtzeit.lauf import paper_index, phasen
    from sslp_wirte.lg import KonfigLG, lg_lag
    w = C.wirt()
    ic = w.laden(n)
    t0 = time.time()
    k = KonfigLG(K=w.rk["K"], delta=w.rk["delta"], zeitlimit=zeit, mip=True, newn=True, early=False, threads=1,
                 paper_stopp=True)
    K.schreiben(ordner / "auftrag.json", dict(instanz=n, arm="lbb", zeit=zeit, konfig=k.__dict__))
    z = w.zustand(ic)
    wurzel = lg_lag(ic, k, zustand=z)
    w.cuts_speichern(z, ordner / "cuts.npz")
    cuts = K.cuts_laden(ordner / "cuts.npz")
    v = wurzel["verlauf"]
    stand = {-1: dict(zeit=z.aufbauzeit, n_cuts=None, lb=wurzel["lp_schranke"])}
    for q in phasen(wurzel, "lg", ic.S):
        stand[q["i"]] = dict(zeit=z.aufbauzeit + v[q["i"]]["zeit"], n_cuts=v[q["i"]]["n_cuts"], lb=v[q["i"]]["lb"])
    ende = len(v) - 1
    stand[ende] = dict(zeit=z.aufbauzeit + v[ende]["zeit"], n_cuts=v[ende]["n_cuts"], lb=v[ende]["lb"])
    K.schreiben(ordner / "wurzel.json", dict(art="lg", paper=paper_index(wurzel, "lg", ic.S), ende=ende,
                                             abbruch=wurzel["abbruch"], n_cuts=len(cuts),
                                             staende={str(i): s for i, s in stand.items()}))
    kp = K.kandidat(w, ic, cuts, stand[ende], zeit, ordner, ende)
    K.schreiben(ordner / "ergebnis.json", dict(instanz=n, arm="lbb", abbruch=wurzel["abbruch"],
                                               lp_schranke=wurzel["lp_schranke"], wandzeit=time.time() - t0,
                                               kandidaten={} if kp is None else {str(ende): kp}))


def kurz(ordner: Path, ub: float | None) -> dict:
    """Wurzel-Ende-Lücke, Durchläufe, Cuts je Durchlauf in den letzten 3 Durchläufen, B&C am Ende."""
    wz, e = K.lesen(ordner / "wurzel.json"), K.lesen(ordner / "ergebnis.json")
    st = [wz["staende"][k] for k in sorted(wz["staende"], key=int) if int(k) >= 0]
    lb = st[-1]["lb"]
    if ub is None:
        ub = min([c["wert"] for c in e["kandidaten"].values() if c.get("wert")] or [float("nan")])
    spaet = [s["n_cuts"] for s in st[-4:] if s["n_cuts"] is not None]
    b = next(iter(e["kandidaten"].values()), None)
    return dict(luecke_wurzel=100 * (ub - lb) / ub, lb=lb, wurzel_zeit=st[-1]["zeit"], staende=len(st),
                abbruch=e["abbruch"], cuts_je_stand_spaet=(spaet[-1] - spaet[0]) / max(1, len(spaet) - 1) if spaet else None,
                bnc=None if b is None else dict(zeit=b["zeit"], optimal=b["optimal"], gesamt=b["gesamt"]),
                wandzeit=e.get("wandzeit"), orakel_zeit=e.get("orakel_zeit"))


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("stufe", nargs="?", default="alle", choices=("alle", "sigma0", "lbb", "bericht"))
    p.add_argument("--instanz", default="cap104-b3")
    p.add_argument("--zeit", type=float, default=3600.0, help="Grenze auf der Wirtsuhr (Wurzel + B&C)")
    p.add_argument("--pool", type=int, default=5)
    p.add_argument("--ordner", type=Path)
    a = p.parse_args()
    if a.stufe == "alle":
        suite = CFLS / "ergebnisse" / f"{dt.datetime.now():%Y%m%d-%H%M%S}_diagnose_{a.instanz}"
        suite.mkdir(parents=True)
        pr = []
        for arm in ("sigma0", "lbb"):
            (suite / arm).mkdir()
            log = open(suite / arm / "konsole.log", "w")
            pr.append(subprocess.Popen([sys.executable, __file__, arm, "--instanz", a.instanz, "--zeit", str(a.zeit),
                                        "--pool", str(a.pool), "--ordner", str(suite / arm)],
                                       cwd=CFLS, stdout=log, stderr=subprocess.STDOUT))
        rc = [q.wait() for q in pr]
        print("Rückgaben", rc)
        a.ordner = suite
        a.stufe = "bericht"
    if a.stufe == "sigma0":
        return sigma0(a.ordner, a.instanz, a.zeit, a.pool)
    if a.stufe == "lbb":
        return lbb(a.ordner, a.instanz, a.zeit)
    ub = UB_BEKANNT.get(a.instanz)
    zeilen = {}
    for arm, ordner in (("rls (WS08)", VERGLEICH / f"{a.instanz}__rls"), ("orakel σ0,1 (WS08)", VERGLEICH / f"{a.instanz}__orakel"),
                        ("orakel σ0", a.ordner / "sigma0"), ("lbb", a.ordner / "lbb")):
        if (ordner / "ergebnis.json").exists() and (ordner / "wurzel.json").exists():
            zeilen[arm] = kurz(ordner, ub)
    s0, lb = zeilen.get("orakel σ0"), zeilen.get("lbb")
    if s0 and s0["luecke_wurzel"] <= 0.10:
        lesart = "H1: σ 0,1 erzeugt den Rauschboden"
    elif s0 and lb and s0["luecke_wurzel"] >= 0.5 and lb["luecke_wurzel"] >= 0.5:
        lesart = "H2: das Batch-Gerüst bremst"
    else:
        lesart = "beides trägt bei (Zwischenbereich)"
    K.schreiben(a.ordner / "diagnose.json", dict(instanz=a.instanz, ub=ub, arme=zeilen, lesart=lesart))
    for arm, z in zeilen.items():
        print(f"{arm:20s} Lücke Wurzel {z['luecke_wurzel']:.2f} %  Stände {z['staende']}  Cuts/Stand spät "
              f"{z['cuts_je_stand_spaet']}  Wurzel {z['wurzel_zeit']:.0f} s  B&C {z['bnc']}")
    print("LESART", lesart)


if __name__ == "__main__":
    main()
