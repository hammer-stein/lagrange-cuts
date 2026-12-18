"""Gesamtzeit bis zum Optimum mit Abbruchregel der Wurzel, Stufe 1 auf |S| = 200 (Protokoll `reihung/PROTOKOLL.md`,
Abschnitte „Hauptgröße Gesamtzeit …“ und „Lauf Gesamtzeit, Stufe 1“).

Je Arm und Instanz ein Job aus zwei Prozessen (wie `kipppunkt.lauf`):
1. `wurzel`: der Wirt rechnet ohne eingebaute Regel bis zu seinem eigenen Ende (3.600 s Wirtsuhr, kein_cut bzw.
   RLS-Frühabbruch nur im Arm `cl`); danach alle Zeilen des Masters nach `cuts.npz`.
2. `bnc`: Stände an den Gitterpunkten der Abbruchregel (ΔLB je Phase < g, Phase = |S| bearbeitete Szenarien bzw.
   eine RLS-Runde) und am Ende; B&C (`kipppunkt.bnc`) je Stand von der kleinsten zur größten Lücke, Leiterregel wie im
   Kipppunkt-Lauf.

Arme: NLrb σ 0,1 (Orakel-Cache des Laufs |S| = 200 bis 1 %, danach frisch), σ 0,3 (frisch), NRLS σ 0,1 (RLS mit
zentrierter Suche Z3 um λ' = gestörtes λ*, frisch, mit Cache für den Wiederanlauf), Lbb, RLS ohne Frühabbruch (Regel),
RLS wie veröffentlicht (Frühabbruch, nur der Stand am Ende zählt).

Aufruf aus BDD3/SSLP (Umgebung .venv-g10):
  python -m gesamtzeit.lauf alle [--instanzen s200 | a,b] [--arme …] [--pool-orakel 6] [--pool-wirt 12]
                                 [--orakel-pool 8] [--bnc-limit 3600] [--zeit 3600] [--label gesamtzeit]
  python -m gesamtzeit.lauf alle --fortsetzen <lauf>
  python -m gesamtzeit.lauf bericht <lauf>
Ausgabe: gesamtzeit/laeufe/<zeit>_<label>/<arm>/<instanz>/ (auftrag.json, ergebnis.json, verlauf.jsonl, cuts.npz,
staende.json, bnc.jsonl, orakel_cache.jsonl, stdout.log).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import platform
import shutil
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

HIER = Path(__file__).resolve().parent
SSLP = HIER.parent
AUS = HIER / "laeufe"
NLRB, S03, NRLS = "reih_zent_b0.05_s0.1", "reih_zent_b0.05_s0.3", "nrls_s0.1"
RIDGE = "reih_zent_b0.05_ridge_"     # Stufe 3: NLrb mit Ridge-Vorschlag, Arm = RIDGE + Modellkennung (unten)
ARME = [S03, NRLS, NLRB, "lg", "cl_regel", "cl"]
NAMEN = {NLRB: "NLrb", S03: "NLrb σ 0,3", NRLS: "NRLS σ 0,1", "lg": "Lbb", "cl_regel": "RLS (Regel)",
         "cl": "RLS (veröffentlicht)"}
GITTER = [0.25, 0.5, 0.75, 1.0, 1.5, 2.0]
ZIELE = GITTER + ["ende"]
QUELLE = SSLP / "reihung" / "laeufe" / "20261205-130106_s200"
BNC_LIMIT, SHIFT = 3600.0, 10.0

# Stufe 2 (|S| = 50): feste Schwellen aus Stufe 1 (KP*), Protokoll Abschnitt „Lauf Gesamtzeit, Stufe 2“.
# „frueh“ = Stand, an dem RLS wie veröffentlicht (C&L-Frühabbruch) endet; abgeleitet aus dem Pfad von cl_regel.
S50 = [f"sslp{k}_{g}_50" for g in ("50_40", "40_50", "30_70", "20_100") for k in (1, 2, 3)]
STUFE2 = {NLRB: [1.0], "lg": [0.25, "ende"], "cl_regel": [0.25, "ende", "frueh"]}
ORAKEL_POOL_50 = 4
# Stufe 3 (Online-Test Ridge, 10.12.2026, `netz_sslp/RIDGE_PLAN.md` Schritt 5): NLrb mit Ridge-Vorschlag (Kern A–D +
# E3 + E7, auf allen 12 gen-Instanzen angepasst) statt Orakel, Vorhersage auf der Wirtsuhr; Lbb und RLS wie Stufe 2.
# Modelle je Kennung (`--ridge kennung=pfad,…`, gesetzt von `gesamtzeit/kette_stufe3.py`); Arm = RIDGE + Kennung, der
# erste Ridge-Arm ist bindend. Ohne `--ridge`: die beiden auf den RLS-Daten angepassten Modelle (Ausweichlauf).
RLS_MODELLE = {"rls_k7": "netz_sslp/ridge_online/20261210-163613_k7/modell.npz",      # Kern A–D + E7
               "rls_k37": "netz_sslp/ridge_online/20261210-163108_k37/modell.npz"}    # Kern A–D + E3 + E7
RIDGE_NAMEN = {"nlrb_k7": "NLrb-Ridge NLrb-K7", "nlrb_k37": "NLrb-Ridge NLrb-K37", "rls_k7": "NLrb-Ridge RLS-K7",
               "rls_k37": "NLrb-Ridge RLS-K37"}
NAMEN.update({RIDGE + k: v for k, v in RIDGE_NAMEN.items()})
STUFE3_REST = {"lg": STUFE2["lg"], "cl_regel": STUFE2["cl_regel"]}


# Stufe 3b (11.12.2026, Protokoll „Stufe 3b“): Wiederholung von Stufe 3 ohne RLS-Modelle, NLrb-K37 bindend (1 %),
# NLrb-K7 beschreibend, Lbb und RLS wie Stufe 2. B&C an allen Ständen (Gitter, Ende, Lücken-Stände „L<g>“ = erster
# Stand mit Lücke zu z* ≤ g, nur Diagnose) und je Stand die Diagnose „Stütze am Optimum“ (`stuetze`).
NLRB_MODELLE = {"nlrb_k37": "netz_sslp/ridge_online/20261210-190747_nlrb_k37/modell.npz",
                "nlrb_k7": "netz_sslp/ridge_online/20261210-190747_nlrb_k7/modell.npz"}
LUECKEN = [1.0, 0.5, 0.25]
STUFE3_LAUF = HIER / "laeufe" / "20261210-211649_stufe3_ridge"
X_STERN = HIER / "x_stern_s50.json"


def ziele4(arme: list[str]) -> dict:
    z = GITTER + ["ende"] + [f"L{g:g}" for g in LUECKEN]
    return {a: z + (["frueh"] if a == "cl_regel" else []) for a in arme}


def ridge_arm(arm: str) -> bool:
    return arm.startswith(RIDGE)


# Stufe 5 (13.12.2026, Protokoll „Freigabelauf Netzverfahren 1–3“): Freigabe der Netze auf den 12 gen-Instanzen
# (Training) mit Faltungsmodellen (je Instanz das Modell der Faltung, in der sie Test war; Pfade mit „{f}“), KP 0,5 %
# für alle (Nutzerentscheid 12.12.), dazu 0,25 % und 1 % beschreibend. z* der gen-Instanzen unbekannt: Lücken nur
# beschreibend über den besten Optimalwert der B&C.
NETZ = "reih_zent_b0.05_netz_"        # NLrb mit Netz-Vorschlag (netz_sslp/netz13_online.py), Arm = NETZ + Art
NETZ_ARTEN = {"gnn": "NLrb-Netz 1 GNN", "szen": "NLrb-Netz 2 Szenario-Attention", "unroll": "NLrb-Netz 3 Unrolling"}
NAMEN.update({NETZ + k: v for k, v in NETZ_ARTEN.items()})
NAMEN[RIDGE + "k37"] = "NLrb-Ridge K37 (Faltungen)"
GEN12 = [f"gen{100 + k}_{g}_50" for k, g in zip(range(1, 13), ["20_100"] * 3 + ["30_70"] * 3 + ["40_50"] * 3
                                                    + ["50_40"] * 3)]
STUFE5_ZIELE = [0.25, 0.5, 1.0]
STUFE5_BINDEND = 0.5
FREIGABE_V, FREIGABE_N = 0.90, 7        # Netz / K37: SGM ≤ 0,90 und mindestens 7 von 12 schneller
NLRB_DATEN_LAUF = SSLP / "netz_sslp" / "nlrb_daten" / "20261210-120044"   # Orakel-Cache von NLrb σ 0,1 auf gen
# Stufe 6 (14.12.2026, Protokoll „Lauf |S| = 200“): bindender Lauf für Netz 2 (Szenario-Attention ohne E3) auf den 12
# C&L-Instanzen mit |S| = 200, Endmodelle auf allen 12 gen-Instanzen (`netz13 endmodelle`, modelle_s200.json).
# Bindend G1 Netz 2 / Lbb und Schaden; Zuschreibung Netz 2 / Kern-Ridge (gleiche Eingaben, gleich billig); K37 beschreibend.
ARME6 = [NETZ + "szen", RIDGE + "kern", RIDGE + "k37", "lg"]
NAMEN[RIDGE + "kern"] = "NLrb-Ridge Kern (Kostenkontrolle)"


# Stufe 7 (Nachtlauf 2, 16.12.2026, `netz_sslp/PLAN_NACHT2.md`): 12 frische Instanzen gen201–212 (gleiche Größen wie
# gen101–112), Endmodelle auf allen 12 gen-Instanzen (`netz_sslp.nacht2`, modelle.json mit Feld „ziele“ je Arm).
# Hauptvergleich: Paper-Regel (C&L-Frühabbruch als Wechselregel, Phase = |S| bearbeitete Szenarien) für alle Arme;
# Nebenvergleich KP 0,25 % (Mischformen: „u0.25k2“ = KP 0,25 % erst ab k = 2 Netz-2-Phasen nach der Übergabe);
# Lbb zusätzlich am Ende (wie veröffentlicht). Ohne Leiterregel: jeder Stand wird gerechnet.
FRISCH12 = [f"gen{200 + k}_{g}_50" for k, g in zip(range(1, 13), ["20_100"] * 3 + ["30_70"] * 3 + ["40_50"] * 3
                                                      + ["50_40"] * 3)]
STUFE7_ZIELE = {"normal": ["paper", 0.25], "misch": ["paper", "u0.25k2"], "lg": ["paper", "ende"], "cl": ["paper"]}
# Stufe 8 (Bauform-Lauf U-B, 17.12.2026, `netz_sslp/PLAN_BAUFORM.md`): wie Stufe 7 (gen201–212, Modelle aus
# `<Lauf>/online/modelle.json`, hier von `netz_sslp.bauform`), aber nur die Netz-Arme und B&C nur am Paper-Stand.
# Stufe 9 (Schlusslauf, gleicher Plan): gewählte U-B-Bauform mit 3 Saaten (`<Lauf>/online/modelle_schluss.json`) gegen
# RLS (veröffentlicht) und Lbb auf 24 frischen Instanzen gen301–324; B&C am Paper-Stand, Orakel danach aus `cuts.npz`.
# Stufe 10 (|S|=200-Lauf, 18.12.2026, `netz_sslp/KONZEPT_S200_UB.md`): U-B A und C mit Saaten 1–3
# (`<Lauf>/online/modelle_s200.json`) gegen RLS und Lbb auf den 12 sslp*_200; Wirtslimit 7.200 s, aber der Wirt endet
# am Paper-Stand (`paper_stopp`, RLS an seinem Frühabbruch); B&C am Paper-Stand.
FRISCH24 = [f"gen{300 + k}_{g}_50" for k, g in zip(range(1, 25), ["20_100"] * 6 + ["30_70"] * 6 + ["40_50"] * 6
                                                      + ["50_40"] * 6)]


def ziele7(arme: list[str], modelle: dict | None) -> dict:
    aus = {}
    for a in arme:
        if a in ("lg", "cl"):
            aus[a] = list(STUFE7_ZIELE[a])
            continue
        kenn = a[len(NETZ):] if netz_arm(a) else a[len(RIDGE):]
        e = (modelle or {}).get(kenn)
        aus[a] = list(STUFE7_ZIELE["misch" if isinstance(e, dict) and e.get("modell2") else "normal"])
    return aus


def netz_arm(arm: str) -> bool:
    return arm.startswith(NETZ)


def vorschlag_arm(arm: str) -> bool:
    """NLrb mit gelerntem Vorschlag auf der Wirtsuhr (Ridge oder Netz)."""
    return ridge_arm(arm) or netz_arm(arm)


def _modellpfad(eintrag, name: str, schluessel: str = "modell") -> str | None:
    """Modellpfad aus einem Eintrag (Text oder dict); „{f}“ wird durch die Faltung der Instanz ersetzt."""
    from netz_sslp.ridge import faltung
    p = eintrag if isinstance(eintrag, str) else eintrag.get(schluessel)
    return None if p is None else p.replace("{f}", str(faltung(name))) if "{f}" in p else p


def ziele5(arme: list[str]) -> dict:
    # RLS veröffentlicht (Paket BNC 16.12.): B&C nur am eigenen Ende (C&L-Frühabbruch), wie Stufe 1
    return {a: ["ende"] if a == "cl" else list(STUFE5_ZIELE) for a in arme}


def ziele_stufe(stufe: int, arme: list[str], modelle: dict | None = None) -> dict | None:
    f = {2: lambda: STUFE2, 3: lambda: ziele3(arme), 4: lambda: ziele4(arme), 5: lambda: ziele5(arme),
         6: lambda: ziele5(arme), 7: lambda: ziele7(arme, modelle), 8: lambda: {a: ["paper"] for a in arme},
         9: lambda: {a: ["paper"] for a in arme}, 10: lambda: {a: ["paper"] for a in arme}}.get(stufe)
    return f() if f else None


def ziele3(arme: list[str]) -> dict:
    return {a: ([1.0] if ridge_arm(a) else STUFE3_REST[a]) for a in arme}


STUFE2_LAUF = HIER / "laeufe" / "20261209-130727_stufe2"          # Bezug NLrb-Orakel σ 0,1 (anderer Lauf)
# z* der |S|=50-Instanzen: ObjVal aus den C&L-Dateien `<instanz>_BnC.txt` (Results_in_the_paper)
Z50 = {"sslp1_20_100_50": -884.6199764480679, "sslp2_20_100_50": -883.2399762254155,
       "sslp3_20_100_50": -876.4399756714702, "sslp1_30_70_50": -586.819984652452,
       "sslp2_30_70_50": -552.6999844498932, "sslp3_30_70_50": -590.6799884413297,
       "sslp1_40_50_50": -390.799988068638, "sslp2_40_50_50": -372.93999238729464,
       "sslp3_40_50_50": -402.8199897638459, "sslp1_50_40_50": -286.7999939012026,
       "sslp2_50_40_50": -285.67999276789, "sslp3_50_40_50": -312.33999118378506}


def z_stern(name: str) -> float | None:
    """z* der C&L-Instanzen; für erzeugte Instanzen (gen…) unbekannt: None."""
    from reihung.lauf import Z_STERN
    if name.startswith("gen"):
        return None
    return {**Z_STERN, **Z50}[name]


def orakel_arm(arm: str) -> bool:
    return arm.startswith(("reih", "zykl", "nrls")) and not vorschlag_arm(arm)


def rls_art(arm: str) -> bool:
    """Phase = eine Runde (RLS-Gerüst) statt |S| bearbeitete Szenarien (Lbb-Gerüst)."""
    return arm.startswith(("cl", "nrls"))


def luecke(z_stern: float | None, lb: float) -> float:
    return float("nan") if z_stern is None else 100 * (z_stern - lb) / abs(z_stern)


# ---------- Wurzel ----------

class NrlsHook:
    """NRLS mit Orakel: zu Beginn jeder Runde λ* für alle Szenarien der Auswahl (parallel, Uhr steht), gestört mit σ
    wie bei NLrb (`reihung.orakel_r.OrakelR`, Cache je Aufruf = je Runde); die Separation ist Z3 um λ'."""

    def __init__(self, orakel):
        self.orakel, self.antw, self.exakt = orakel, {}, {}

    def runde_start(self, ktx, auswahl) -> None:
        self.antw = {}
        if not auswahl:
            return
        x = np.asarray(ktx.x, dtype=float)
        self.antw = self.orakel([(s, x.copy(), float(ktx.theta[s]), [list(h) for h in ktx.historie[s]],
                                  self.exakt.get(s)) for s in auswahl])
        for s, r in self.antw.items():
            if r["pi_exakt"] is not None:
                self.exakt[s] = r["pi_exakt"]

    def vorschlag(self, s: int, ktx, richtungen):
        r = self.antw.get(s)
        if r is None or r["pi"] is None or not np.all(np.isfinite(r["pi"])) or np.abs(r["pi"]).max() == 0:
            return None
        return -np.asarray(r["pi"], dtype=float)          # Code-Vorzeichen g = −λ


def _einzellauf(ordner: Path) -> None:
    a = json.loads((ordner / "auftrag.json").read_text(encoding="utf-8"))
    arm = a["arm"]
    if ridge_arm(arm):
        from netz_sslp.ridge_online import lauf_nlrb
        lauf_nlrb(ordner, a)
        return
    if netz_arm(arm):
        from netz_sslp.netz13_online import lauf_nlrb as lauf_netz
        lauf_netz(ordner, a)
        return
    if arm.startswith(("reih", "zykl")) or arm == "lg":
        from reihung.lauf import einzellauf
        return einzellauf(ordner)
    from sslp_wirte.cl import KonfigCL, rstr_lag
    from sslp_wirte.daten import laden
    inst = laden(a["instanz"])
    t0 = time.time()
    if arm in ("cl", "cl_regel"):
        erg = rstr_lag(inst, KonfigCL(**a["konfig"]), ausgabe=ordner / "ergebnis")
    else:
        from reihung.orakel_r import OrakelR
        orakel = OrakelR(inst.name, a["orakel_pool"], a["orakel_budget"], a["sigma"], cache=ordner / "orakel_cache.jsonl",
                         abbruch_nach=a.get("orakel_abbruch", 0))
        if orakel.alt:
            print(f"Wiederanlauf: {len(orakel.alt)} Orakelaufrufe im Cache", flush=True)
        hook = NrlsHook(orakel)
        try:
            erg = rstr_lag(inst, KonfigCL(**a["konfig"]), ausgabe=ordner / "ergebnis", vorschlag=hook.vorschlag,
                           runde_start=hook.runde_start)
        finally:
            print(f"Orakel-Cache: {orakel.treffer} Treffer, {orakel.abweichungen} Abweichungen, "
                  f"{orakel.neu} neu gerechnet", flush=True)
            orakel.schliessen()
    print(f"fertig: LB {erg['lb']}, Runden {erg['runden']}, Abbruch {erg['abbruch']}, Zeit {erg['zeit']:.0f} s, "
          f"Wandzeit {time.time() - t0:.0f} s", flush=True)


def wurzel(ordner: Path) -> None:
    from sslp_wirte import benders
    gebaut = []
    alt = benders.Zustand.aufbauen.__func__

    def aufbauen(cls, *a, **kw):
        z = alt(cls, *a, **kw)
        gebaut.append(z)
        return z

    benders.Zustand.aufbauen = classmethod(aufbauen)
    _einzellauf(ordner)
    assert len(gebaut) == 1, f"{len(gebaut)} Zustände gebaut"
    z = gebaut[0]
    c = z.master.cuts
    if z.n_cuts != len(c):
        raise RuntimeError(f"n_cuts {z.n_cuts} != Zeilen im Master {len(c)}")
    tmp = ordner / "cuts.tmp.npz"                      # erst vollständig schreiben, dann umbenennen (Stopp-fest)
    np.savez_compressed(tmp, s=np.array([t[0] for t in c], np.int32),
                        art=np.array([t[1] for t in c], np.int8), a=np.array([t[2] for t in c], float),
                        b=np.array([t[3] for t in c], float), rhs=np.array([t[4] for t in c], float))
    os.replace(tmp, ordner / "cuts.npz")
    print(f"Master-Zeilen gesichert: {len(c)}", flush=True)


# ---------- Phasen und Stände ----------

def phasen(erg: dict, arm: str, S: int) -> list[dict]:
    """Vollständige Phasen: Ende (Index im Verlauf), LB davor und danach, ΔLB in %."""
    v, lb_alt, aus = erg["verlauf"], erg["lp_schranke"], []
    if rls_art(arm):
        enden = list(range(len(v)))
    else:
        enden, summe, naechste = [], 0, S
        for i, e in enumerate(v):
            summe += e["szenarien"]
            if summe >= naechste:
                enden.append(i)
                naechste = (summe // S + 1) * S
    for i in enden:
        lb = v[i]["lb"]
        aus.append(dict(i=i, lb_vor=lb_alt, lb=lb, dlb=100 * (lb - lb_alt) / abs(lb_alt)))
        lb_alt = lb
    return aus


def frueh_index(erg: dict) -> int | None:
    """Index im Verlauf, an dem RLS mit C&L-Frühabbruch (`KonfigCL.early`) endete: Die Schranken-Liste bekommt je
    Runde zwei Einträge (Rundenbeginn, Rundenende); geprüft wird nach dem Rundenende wie in `sslp_wirte/cl.py`.
    In Stufe 1 auf allen 4 Frühabbrüchen gleich Runde und Zeilenzahl des eigenen Arms `cl`."""
    s = erg["schranken"]
    for r in range(1, len(erg["verlauf"]) + 1):
        t = s[:2 * r + 1]
        if len(t) >= 6 and t[-1] - t[-6] < 0.01 * (t[-1] - t[0]):
            return r - 1
    return None


def paper_index(erg: dict, arm: str, S: int) -> int | None:
    """Abbruchregel des C&L-Papers als Wechselregel für alle Verfahren (Paket BNC, 16.12.): Wechsel am Ende der ersten
    Phase p ≥ 5, deren LB-Anstieg über die letzten 5 Phasen kleiner ist als 1 % des Gesamtanstiegs seit der
    LP-Schranke. Phase wie `phasen` (|S| bearbeitete Szenarien, bei RLS eine Runde); RLS selbst: `frueh_index`."""
    if arm in ("cl", "cl_regel"):
        return frueh_index(erg)
    ph = phasen(erg, arm, S)
    t = [erg["lp_schranke"]] + [q["lb"] for q in ph]
    for p in range(5, len(t)):
        if t[p] - t[p - 5] < 0.01 * (t[p] - t[0]):
            return ph[p - 1]["i"]
    return None


def uebergabe_phase(ordner: Path) -> int | None:
    """Phase (1-basiert, wie `phasen`), an deren Ende die Mischform auf modell2 umschaltete; sonst None."""
    f = ordner / "vorschlag.json"
    if not f.exists():
        return None
    u = json.loads(f.read_text(encoding="utf-8")).get("umgeschaltet")
    return int(u["phase"]) if u else None


def ziel_u(g) -> tuple[float, int] | None:
    """„u0.25k2“ → (0.25, 2): KP g, aber erst ab Phase Übergabe + k (k volle Netz-2-Phasen nach der Übergabe)."""
    if isinstance(g, str) and g.startswith("u") and "k" in g:
        a, b = g[1:].split("k")
        return float(a), int(b)
    return None


def staende(erg: dict, arm: str, S: int, z_stern: float, ziele: list | None = None,
            uebergabe: int | None = None) -> list[dict]:
    """Je Schwelle g der Stand am Ende der ersten Phase mit ΔLB < g (sonst Ende); gleiche Stände zusammengefasst,
    sortiert nach Lücke. `ziele` = None: Gitter und Ende (Stufe 1); sonst feste Schwellen, „ende“, „frueh“, „paper“,
    „L<g>“ und „u<g>k<k>“ (Mischform: erste Phase p ≥ uebergabe + k mit ΔLB < g; ohne Übergabe wie KP g)."""
    v, ph = erg["verlauf"], phasen(erg, arm, S)
    aus: dict[int, dict] = {}

    def eintragen(i: int, ziel, phase) -> None:
        e = v[i]
        d = aus.setdefault(e["n_cuts"], dict(n=e["n_cuts"], zeit=e["zeit"], lb=e["lb"], i=i, ziele=[], phase=phase,
                                             luecke=luecke(z_stern, e["lb"])))
        d["ziele"].append(ziel)

    if ziele is None:
        ziele = ([] if arm == "cl" else GITTER) + ["ende"]   # RLS veröffentlicht: nur das Ende (Gitter = cl_regel)
    for g in ziele:
        if g == "ende":
            eintragen(len(v) - 1, g, None)
        elif g == "frueh":
            i = frueh_index(erg)
            eintragen(len(v) - 1 if i is None else i, g, None)
        elif g == "paper":
            i = paper_index(erg, arm, S)
            i = len(v) - 1 if i is None else i
            eintragen(i, g, next((k + 1 for k, q in enumerate(ph) if q["i"] == i), None))
        elif ziel_u(g) is not None:
            gu, kk = ziel_u(g)
            ab = 0 if uebergabe is None else uebergabe + kk      # p (1-basiert) ≥ ab
            p = next((k for k, q in enumerate(ph) if k + 1 >= ab and q["dlb"] < gu), None)
            if p is None:
                eintragen(len(v) - 1, g, None)
            else:
                eintragen(ph[p]["i"], g, p + 1)
        elif isinstance(g, str) and g.startswith("L"):        # Diagnose: erster Stand mit Lücke ≤ g (braucht z*)
            i = next((k for k, e in enumerate(v) if luecke(z_stern, e["lb"]) <= float(g[1:])), None)
            if i is not None:                                  # Lücke nie erreicht: kein Stand
                eintragen(i, g, None)
        else:
            p = next((k for k, q in enumerate(ph) if q["dlb"] < g), None)
            if p is None:
                eintragen(len(v) - 1, g, None)
            else:
                eintragen(ph[p]["i"], g, p + 1)
    return sorted(aus.values(), key=lambda d: -d["lb"])     # = Lücke aufsteigend (z* fest), auch ohne z*


def cuts_ok(ordner: Path) -> bool:
    """Gesicherte Master-Zeilen vorhanden und lesbar (eine beim Stopp halb geschriebene Datei zählt als fehlend)."""
    f = ordner / "cuts.npz"
    if not f.exists():
        return False
    try:
        with np.load(f) as z:
            return all(len(z[k]) == len(z["s"]) for k in ("art", "a", "b", "rhs"))
    except Exception:
        return False


def zeilenende(datei: Path) -> None:
    """JSONL-Datei endet mit Zeilenumbruch (sonst hinge die nächste Zeile an einer abgeschnittenen)."""
    if datei.exists() and datei.stat().st_size > 0:
        with open(datei, "rb+") as fh:
            fh.seek(-1, os.SEEK_END)
            if fh.read(1) != b"\n":
                fh.write(b"\n")


def stuetze(inst, cuts: dict, n: int, x_stern, zs: float) -> dict:
    """Diagnose „Stütze am Optimum“ (Stufe 3b): Masterschranke der ersten n Cuts an ganzzahligen Punkten y,
    M(y) = cᵀy + Σ_s p_s max_k (rhs_k − b_kᵀy) / a_k über die Cuts k von s (reine Auswertung, kein LP).
    - stuetze_x: Lücke bei x*, (z* − M(x*)) / |z*| in %;
    - Nachbarn von x* (eine Anlage auf oder zu, ein Tausch offen ↔ zu): Anteil mit M(y) < z* (per Schranke nicht
      abschneidbar, der B&C muss sie anders ausschließen) und Median ihrer Lücke (z* − M(y)) / |z*| in %."""
    s, a, b, r = (np.asarray(cuts[k][:n]) for k in ("s", "a", "b", "rhs"))
    if np.any(a < -1e-12):
        raise RuntimeError("Cut mit negativem Faktor vor θ")
    x = np.asarray(x_stern, float)
    Y = [x]
    for j in range(len(x)):
        y = x.copy()
        y[j] = 1 - y[j]
        Y.append(y)
    for i in np.flatnonzero(x > 0.5):
        for k in np.flatnonzero(x < 0.5):
            y = x.copy()
            y[i], y[k] = 0.0, 1.0
            Y.append(y)
    Y = np.array(Y)
    ok = a > 1e-12
    th = np.full((inst.S, len(Y)), -np.inf)
    np.maximum.at(th, s[ok].astype(int), (r[ok, None] - b[ok] @ Y.T) / a[ok, None])
    M = Y @ np.asarray(inst.c, float) + np.asarray(inst.p, float) @ th
    lu = 100 * (zs - M) / abs(zs)
    return dict(stuetze_x=float(lu[0]), nachbarn=len(Y) - 1,
                nachbarn_offen=float(np.mean(M[1:] < zs - 1e-9 * abs(zs))), nachbarn_luecke=float(np.median(lu[1:])))


def bnc_rechnen(datei: Path, inst, cuts: dict, st_liste: list[dict], limit: float, zs: float,
                x_stern: list | None = None, leiter: bool = True) -> None:
    """B&C je Stand von der kleinsten zur größten Lücke (Leiterregel: nach dem ersten Stand ohne Optimum werden alle
    weiteren übersprungen); fertige Stände aus `datei` bleiben (Wiederanlauf). Mit `x_stern` je Stand auch die Diagnose
    `stuetze` (auch an übersprungenen Ständen) und ob die B&C-Lösung x* ist."""
    from kipppunkt.bnc import branch_and_cut, master_lp_wert
    fertig = {}
    if datei.exists():
        for z in datei.read_text(encoding="utf-8").splitlines():
            if z.strip():
                try:
                    d = json.loads(z)
                except json.JSONDecodeError:              # beim Stopp abgeschnittene Zeile: Stand neu rechnen
                    continue
                fertig[d["n"]] = d
    abbruch = any(not d["optimal"] for d in fertig.values())
    for st in st_liste:
        if st["n"] in fertig:
            continue
        zeile = dict(st)
        if x_stern is not None:
            zeile.update(stuetze(inst, cuts, st["n"], x_stern, zs))
        if abbruch:
            zeile.update(optimal=False, uebersprungen=True)
        else:
            lp = master_lp_wert(inst, cuts, st["n"])
            zeile["lp_abweichung"] = (lp - st["lb"]) / max(abs(st["lb"]), 1.0)
            if abs(zeile["lp_abweichung"]) > 1e-6:
                raise RuntimeError(f"Stand {st['n']}: LP {lp} != Verlauf {st['lb']}")
            r = branch_and_cut(inst, cuts, st["n"], limit)
            zeile.update({f"bnc_{k}": v for k, v in r.items() if k != "optimal"}, optimal=r["optimal"],
                         uebersprungen=False, zeit_bnc=r["zeit"] - r["aufbau"],
                         optimum_abweichung=None if r["wert"] is None or zs is None else (r["wert"] - zs) / abs(zs))
            if x_stern is not None and r["optimal"]:
                zeile["x_gleich"] = r["x"] == list(x_stern)
            print(f"Stand {st['ziele']} (Lücke {st['luecke']:.2f} %, {st['n']} Zeilen, Wirt {st['zeit']:.0f} s): "
                  f"{'optimal' if r['optimal'] else 'Limit'} nach {zeile['zeit_bnc']:.0f} s, {r['knoten']} Knoten"
                  + (f", Lücke bei x* {zeile['stuetze_x']:.2f} %, Nachbarn offen {zeile['nachbarn_offen']:.2f}"
                     if x_stern is not None else ""), flush=True)
            abbruch = leiter and not r["optimal"]
        with open(datei, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(zeile, default=float) + "\n")
            fh.flush()
            os.fsync(fh.fileno())


def bnc(ordner: Path) -> None:
    from sslp_wirte.daten import laden
    a = json.loads((ordner / "auftrag.json").read_text(encoding="utf-8"))
    inst = laden(a["instanz"])
    zs, limit = z_stern(inst.name), float(a["bnc_limit"])
    erg = json.loads((ordner / "ergebnis.json").read_text(encoding="utf-8"))
    ueb = uebergabe_phase(ordner)
    st_liste = staende(erg, a["arm"], inst.S, zs, a.get("ziele"), ueb)
    (ordner / "staende.json").write_text(json.dumps(dict(phasen=phasen(erg, a["arm"], inst.S), staende=st_liste,
                                                         uebergabe=ueb), indent=1, default=float), encoding="utf-8")
    x_stern = None
    if a.get("stuetze"):
        x_stern = json.loads(X_STERN.read_text(encoding="utf-8"))["x"][inst.name]
    bnc_rechnen(ordner / "bnc.jsonl", inst, dict(np.load(ordner / "cuts.npz")), st_liste, limit, zs, x_stern,
                a.get("leiter", True))
    (ordner / "bnc_fertig").write_text("1", encoding="utf-8")


# ---------- Start ----------

def auftrag(arm: str, name: str, zeit: float, bnc_limit: float, orakel_pool: int, ziele: list | None = None,
            modelle: dict | None = None) -> dict:
    from reihung.lauf import WAND_MAX, konfig
    a = dict(instanz=name, arm=arm, bnc_limit=bnc_limit)
    if ziele is not None:                            # Stufe 2: feste Schwellen
        a["ziele"] = ziele
    if vorschlag_arm(arm):                           # wie NLrb σ 0,1, aber gelernter Vorschlag auf der Wirtsuhr
        k = konfig(NLRB, zeit)
        k.update(wand_max=WAND_MAX, orakel_sigma=0.0, vorschlag_uhr=True)
        kenn = arm[len(RIDGE):] if ridge_arm(arm) else arm[len(NETZ):]
        a.update(konfig=k, modell=_modellpfad(modelle[kenn], name))
        if netz_arm(arm):
            # Nachtlauf Block O (15.12.): weitere Modelle derselben Art als Arm NETZ + "<art>_<kennung>"
            e = modelle[kenn]
            art = e.get("netz_art") if isinstance(e, dict) and e.get("netz_art") else kenn.split("_")[0]
            a.update(netz_art=art, start_modell=_modellpfad(modelle[kenn], name, "start_modell"))
            e = modelle[kenn]
            if isinstance(e, dict) and e.get("modell2"):   # Paket BNC: Mischform Kopf → Netz 2
                a.update(modell2=_modellpfad(e, name, "modell2"), umschalt=float(e["umschalt"]))
    elif arm.startswith(("reih", "zykl")):          # NLrb ohne Ende bei 1 % (kein z*), sonst wie im Lauf |S| = 200
        k = konfig(arm, zeit)
        k.update(wand_max=WAND_MAX, orakel_pool=orakel_pool)
        a.update(konfig=k, cache=True, orakel_abbruch=0)
    elif arm == "lg":
        k = konfig(arm, zeit)
        k["laufend"] = True
        a["konfig"] = k
    elif arm == "cl":
        a["konfig"] = dict(early=True, zeitlimit=zeit)
    elif arm == "cl_regel":
        a["konfig"] = dict(early=False, zeitlimit=zeit)
    elif arm.startswith("nrls_s"):
        a.update(konfig=dict(early=False, zeitlimit=zeit, uhr_ohne_vorschlag=True, vorschlag_modus="zentriert"),
                 sigma=float(arm.split("_s")[1]), orakel_pool=orakel_pool, orakel_budget=120.0, cache=True,
                 orakel_abbruch=0)
    else:
        raise ValueError(f"unbekannter Arm {arm}")
    return a


PROBE_N, PROBE_TAKT = 30_000_000, 300.0


def probe() -> None:
    """Lastprobe: feste Rechenarbeit in einem Prozess mit 1 Thread; die Dauer zeigt, wie schnell ein Kern gerade
    rechnet (Turbo, geteilte Kerne). Gibt Sekunden aus."""
    t0 = time.perf_counter()
    s = 0
    for i in range(PROBE_N):
        s += (i * i) % 7
    print(f"{time.perf_counter() - t0:.4f}")


def alle(instanzen: list[str], arme: list[str], zeit: float, label: str, pool_orakel: int, pool_wirt: int,
         orakel_pool: int, bnc_limit: float, quelle: Path | None, fortsetzen: Path | None = None,
         rauch_abbruch: int = 0, stufe: int = 1, modelle: dict | None = None, hinweis: str | None = None) -> Path:
    import gurobipy
    from reihung.lauf import _beiseite
    jetzt = dt.datetime.now().astimezone()
    if fortsetzen is not None:
        lauf = fortsetzen
        meta = json.loads((lauf / "meta.json").read_text(encoding="utf-8"))
        instanzen, arme = meta["instanzen"], meta["arme"]   # wie beim Anlegen, nicht aus der Kommandozeile
        meta.setdefault("fortsetzungen", []).append(jetzt.isoformat(timespec="seconds"))
        meta.setdefault("belegungen", []).append(dict(ab=jetzt.isoformat(timespec="seconds"), pool_orakel=pool_orakel,
                                                      pool_wirt=pool_wirt, orakel_pool=orakel_pool))
        for f in list(lauf.glob("*/*/orakel_cache.jsonl")) + list(lauf.glob("*/*/bnc.jsonl")):
            zeilenende(f)
        for f in lauf.glob("*/*/auftrag.json"):           # Rauchtest-Abbruch beim Fortsetzen aus
            a = json.loads(f.read_text(encoding="utf-8"))
            if a.get("orakel_abbruch"):
                a["orakel_abbruch"] = 0
                f.write_text(json.dumps(a, indent=1), encoding="utf-8")
    else:
        lauf = AUS / f"{jetzt:%Y%m%d-%H%M%S}_{label}"
        meta = dict(start=jetzt.isoformat(timespec="seconds"), befehl=" ".join(sys.argv), stufe=stufe,
                    ziele=ziele_stufe(stufe, arme, modelle), instanzen=instanzen,
                    ridge_modelle=modelle,
                    hinweis=hinweis,
                    arme=arme, zeitlimit=zeit, bnc_limit=bnc_limit, gitter=GITTER, pool_orakel=pool_orakel,
                    pool_wirt=pool_wirt, orakel_pool=orakel_pool,
                    quelle=None if quelle is None else str(quelle.relative_to(SSLP)), rechner=platform.platform(),
                    gurobi=".".join(map(str, gurobipy.gurobi.version())), rueckgaben={})
        for arm in arme:
            for name in instanzen:
                o = lauf / arm / name
                o.mkdir(parents=True)
                zz = ziele_stufe(stufe, arme, modelle)
                a = auftrag(arm, name, zeit, bnc_limit, orakel_pool, zz[arm] if zz else None, modelle)
                if stufe == 4:
                    a["stuetze"] = True
                if stufe in (7, 8, 9, 10):
                    a["leiter"] = False
                if stufe == 10 and arm != "cl":
                    # |S|=200-Lauf (18.12.): Wirt endet am Paper-Stand, das Wirtslimit kann die Läufe nur kürzen
                    a["konfig"]["paper_stopp"] = True
                if rauch_abbruch and orakel_arm(arm):
                    a["orakel_abbruch"] = rauch_abbruch
                (o / "auftrag.json").write_text(json.dumps(a, indent=1), encoding="utf-8")
                if quelle is not None and (quelle / arm / name / "orakel_cache.jsonl").exists():
                    shutil.copy2(quelle / arm / name / "orakel_cache.jsonl", o / "orakel_cache.jsonl")
                if stufe == 5 and orakel_arm(arm) and (NLRB_DATEN_LAUF / name / "orakel_cache.jsonl").exists():
                    shutil.copy2(NLRB_DATEN_LAUF / name / "orakel_cache.jsonl", o / "orakel_cache.jsonl")
    print(lauf, flush=True)
    sperre = threading.Lock()

    def schreiben():
        (lauf / "meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")

    schreiben()
    env = dict(os.environ, PYTHONUNBUFFERED="1")
    halt = threading.Event()

    def lastprobe() -> None:                         # alle 5 min; Ergebnis in lastprobe.jsonl (Zeit = Epoche)
        while not halt.is_set():
            try:
                aus = subprocess.run([sys.executable, "-m", "gesamtzeit.lauf", "probe"], cwd=SSLP, env=env,
                                     capture_output=True, text=True, timeout=600)
                with open(lauf / "lastprobe.jsonl", "a", encoding="utf-8") as fh:
                    fh.write(json.dumps(dict(t=time.time(), sekunden=float(aus.stdout.strip()))) + "\n")
            except Exception as e:                   # die Probe darf den Lauf nie stören
                print(f"Lastprobe: {e}", flush=True)
            halt.wait(PROBE_TAKT)

    threading.Thread(target=lastprobe, daemon=True).start()

    def job(arm: str, name: str) -> None:
        o = lauf / arm / name
        if (o / "bnc_fertig").exists():
            return
        t_start = time.time()
        rc = 0
        with open(o / "stdout.log", "a", encoding="utf-8") as log:
            if not cuts_ok(o):
                if fortsetzen is not None:
                    _beiseite(o)
                    log.write(f"\n=== Fortsetzung {dt.datetime.now().astimezone().isoformat(timespec='seconds')}\n")
                    log.flush()
                with sperre:
                    print(f"Start Wurzel {arm} {name}", flush=True)
                rc = subprocess.call([sys.executable, "-m", "gesamtzeit.lauf", "wurzel", str(o)], cwd=SSLP,
                                     stdout=log, stderr=subprocess.STDOUT, env=env)
            if rc == 0:
                rc = subprocess.call([sys.executable, "-m", "gesamtzeit.lauf", "bnc", str(o)], cwd=SSLP,
                                     stdout=log, stderr=subprocess.STDOUT, env=env)
        with sperre:
            meta["rueckgaben"][f"{arm}/{name}"] = rc
            meta.setdefault("jobzeiten", {}).setdefault(f"{arm}/{name}", []).append([t_start, time.time()])
            schreiben()
            print(f"fertig {arm} {name}: Rückgabe {rc}", flush=True)

    # Orakel-Arme in eigenem Pool (je Job bis zu 1 + orakel_pool Prozesse), teuerste zuerst; Wirte daneben
    # instanzweise verschränkt über die Arme (gleiche Last für alle Arme einer Instanz; Lehre aus Stufe 1)
    oj = [(arm, n) for n in instanzen for arm in arme if orakel_arm(arm)]
    wj = [(arm, n) for n in instanzen for arm in arme if not orakel_arm(arm)]
    with ThreadPoolExecutor(max(pool_orakel, 1)) as eo, ThreadPoolExecutor(max(pool_wirt, 1)) as ew:
        fs = [eo.submit(job, *t) for t in oj] + [ew.submit(job, *t) for t in wj]
        for f in fs:
            f.result()
    halt.set()
    meta["ende"] = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    schreiben()
    return lauf


# ---------- Bericht ----------

def _sgm(werte: list[float]) -> float:
    return math.exp(sum(math.log(v + SHIFT) for v in werte) / len(werte)) - SHIFT


def _jsonl(datei: Path) -> list[dict]:
    """Zeilen einer JSONL-Datei; eine beim Stopp abgeschnittene Zeile wird übersprungen."""
    aus = []
    if datei.exists():
        for z in datei.read_text(encoding="utf-8").splitlines():
            try:
                aus.append(json.loads(z))
            except json.JSONDecodeError:
                pass
    return aus


def laden_lauf(lauf: Path) -> tuple[dict, dict]:
    meta = json.loads((lauf / "meta.json").read_text(encoding="utf-8"))
    d = {}
    for arm in meta["arme"]:
        for name in meta["instanzen"]:
            o = lauf / arm / name
            st = _jsonl(o / "bnc.jsonl")
            erg = json.loads((o / "ergebnis.json").read_text(encoding="utf-8")) if (o / "ergebnis.json").exists() else None
            d[arm, name] = dict(staende=st, ergebnis=erg)
    return d, meta


def gesamtzeit(eintrag: dict, ziel, kappe: float) -> tuple[float, str]:
    for st in eintrag["staende"]:
        if ziel in st["ziele"]:
            if st.get("optimal"):
                return st["zeit"] + st["zeit_bnc"], "ok"
            return kappe, "übersprungen" if st.get("uebersprungen") else "Limit"
    return kappe, "fehlt"


def regel_g1(t_a: list[float], t_b: list[float]) -> dict:
    """Form G1: SGM-Verhältnis ≤ 0,75, auf mindestens 3/4 der Instanzen schneller, kein Einzel > 1,25."""
    r = [(a + SHIFT) / (b + SHIFT) for a, b in zip(t_a, t_b)]
    v = math.exp(sum(map(math.log, r)) / len(r))
    schneller, langsamer = sum(q < 1 for q in r), sum(q > 1 for q in r)
    ok = v <= 0.75 and schneller >= math.ceil(0.75 * len(r)) and max(r) <= 1.25
    return dict(v=v, schneller=schneller, langsamer=langsamer, max=max(r), ueber=sum(q > 1.25 for q in r), ok=ok)


VERFAHREN2 = [("NLrb σ 0,1 (1 %)", NLRB, 1.0), ("Lbb mit Regel (0,25 %)", "lg", 0.25), ("Lbb ohne Regel", "lg", "ende"),
              ("RLS mit Regel (0,25 %)", "cl_regel", 0.25), ("RLS ohne Regel", "cl_regel", "ende"),
              ("RLS wie veröffentlicht", "cl_regel", "frueh")]


def lastfaktoren(lauf: Path, meta: dict) -> dict:
    """Je Job: mittlere Dauer der Lastprobe während der Laufzeit des Jobs / Median aller Proben (> 1 = langsamer)."""
    pr = _jsonl(lauf / "lastprobe.jsonl")
    if not pr:
        return {}
    ref = float(np.median([q["sekunden"] for q in pr]))
    aus = {}
    for job, fenster in meta.get("jobzeiten", {}).items():
        a, b = fenster[-1]
        w = [q["sekunden"] for q in pr if a <= q["t"] <= b]
        if w:
            aus[job] = float(np.mean(w)) / ref
    return aus


def tafeln_staende(D: dict, arme: list[str], namen: list[str], kappe: float, limit: float) -> list[str]:
    """Beschreibende Tafeln über alle Stände (Stufe 3b, `gesamtzeit.nachbnc`): Gesamtzeit je Schwelle, jeder Stand
    gegen Lbb mit Regel (0,25 %), gleiche Lücke zu z* (B&C), Diagnose Stütze am Optimum. D[(arm, instanz)] = Stände."""
    nm = lambda a: NAMEN.get(a, a)
    regel = GITTER + ["ende"]
    gname = lambda g: "Ende" if g == "ende" else f"KP {g:g} %"

    def eintrag(a, n, ziel):
        return next((s for s in D.get((a, n), []) if ziel in s["ziele"]), None)

    def gz(a, n, ziel):
        s = eintrag(a, n, ziel)
        return s["zeit"] + s["zeit_bnc"] if s and s.get("optimal") else kappe

    med = lambda w, f: f.format(float(np.median(w))) if len(w) else "–"
    zl = ["## Alle Stände der Abbruchregel (beschreibend, Schwelle nachträglich gewählt)", "",
          "Zelle: SGM der Gesamtzeit (s) und gelöste Instanzen.", "",
          "| Arm | " + " | ".join(gname(g) for g in regel) + " |", "|---|" + "--:|" * len(regel)]
    for a in arme:
        zl.append(f"| {nm(a)} | " + " | ".join(
            f"{_sgm([gz(a, n, g) for n in namen]):.0f} ({sum(bool((eintrag(a, n, g) or {}).get('optimal')) for n in namen)}"
            f"/{len(namen)})" for g in regel) + " |")
    if "lg" in arme:
        tb = [gz("lg", n, 0.25) for n in namen]
        zl += ["", "Gegen Lbb mit Regel (0,25 %): SGM-Verhältnis (schneller / langsamer, schlechtestes Einzel).", "",
               "| Arm | " + " | ".join(gname(g) for g in regel) + " |", "|---|" + "--:|" * len(regel)]
        for a in [x for x in arme if x != "lg"]:
            z = []
            for g in regel:
                r = regel_g1([gz(a, n, g) for n in namen], tb)
                z.append(f"{r['v']:.3f} ({r['schneller']}/{r['langsamer']}, {r['max']:.2f})")
            zl.append(f"| {nm(a)} | " + " | ".join(z) + " |")
    zl += ["", "## Gleiche Lücke zu z* (Diagnose, erster Stand mit Lücke ≤ g)", "",
           "Zelle: Median über die Instanzen, die die Lücke erreichen: B&C (s, Limit zählt "
           f"{limit:.0f}) / Knoten / Zeilen / Wirt (s); in Klammern erreicht, davon ohne Optimum oder übersprungen.", "",
           "| Arm | " + " | ".join(f"Lücke ≤ {g:g} %" for g in LUECKEN) + " |", "|---|" + "--:|" * len(LUECKEN)]
    for a in arme:
        z = []
        for g in LUECKEN:
            e = [x for x in (eintrag(a, n, f"L{g:g}") for n in namen) if x is not None]
            ge = [x for x in e if not x.get("uebersprungen")]
            if not e:
                z.append("–")
                continue
            z.append(f"{med([x['zeit_bnc'] if x['optimal'] else limit for x in ge], '{:.0f}')} / "
                     f"{med([x['bnc_knoten'] for x in ge], '{:.0f}')} / {med([x['n'] for x in e], '{:.0f}')} / "
                     f"{med([x['zeit'] for x in e], '{:.0f}')} ({len(e)}, {sum(not x['optimal'] for x in e)})")
        zl.append(f"| {nm(a)} | " + " | ".join(z) + " |")
    if any("stuetze_x" in s for v in D.values() for s in v):
        punkte = [("KP 1 %", 1.0), ("KP 0,25 %", 0.25)] + [(f"Lücke ≤ {g:g} %", f"L{g:g}") for g in LUECKEN]
        zl += ["", "## Stütze am Optimum (Diagnose, `stuetze` in `gesamtzeit/lauf.py`)", "",
               "Zelle: Median über Instanzen: Lücke bei x* (%) / Anteil der Nachbarn von x* mit Masterschranke < z* / "
               "Median von (z* − M(y)) / |z*| über die Nachbarn (%; > 0 = per Schranke nicht abschneidbar). Nachbarn: eine "
               "Anlage auf oder zu, ein Tausch offen ↔ zu.", "",
               "| Arm | " + " | ".join(p[0] for p in punkte) + " |", "|---|" + "--:|" * len(punkte)]
        for a in arme:
            z = []
            for _, g in punkte:
                e = [x for x in (eintrag(a, n, g) for n in namen) if x is not None and "stuetze_x" in x]
                z.append("–" if not e else f"{med([x['stuetze_x'] for x in e], '{:.2f}')} / "
                         f"{med([x['nachbarn_offen'] for x in e], '{:.2f}')} / "
                         f"{med([x['nachbarn_luecke'] for x in e], '{:.2f}')}")
            zl.append(f"| {nm(a)} | " + " | ".join(z) + " |")
        xg = [s["x_gleich"] for v in D.values() for s in v if "x_gleich" in s]
        zl += ["", f"B&C-Lösung = x*: {sum(xg)} von {len(xg)} gelösten Ständen."]
    return zl + [""]


def bericht2(lauf: Path, ziel: Path | None = None) -> str:
    d, meta = laden_lauf(lauf)
    namen, limit, zeit = meta["instanzen"], meta["bnc_limit"], meta["zeitlimit"]
    kappe = zeit + limit
    stufe = meta.get("stufe", 2)
    rid = [a for a in meta["arme"] if ridge_arm(a)]  # Stufe 3: bindend ist der erste Ridge-Arm in meta["arme"]
    VV = ([(f"{NAMEN.get(a, a)} (1 %)", a, 1.0) for a in rid] + VERFAHREN2[1:]) if stufe in (3, 4) else VERFAHREN2
    V = [v for v in VV if v[1] in meta["arme"]]

    T = {(v[0], n): gesamtzeit(d[v[1], n], v[2], kappe) for v in V for n in namen}
    t = lambda name: [T[name, n][0] for n in namen]
    st = lambda v, n: next((s for s in d[v[1], n]["staende"] if v[2] in s["ziele"]), None)
    titel = {4: "3b"}.get(stufe, str(stufe))
    zl = [f"# Gesamtzeit bis zum Optimum, Stufe {titel} (|S| = 50): Ergebnis `{lauf.name}`", "",
          f"Lauf `{lauf.name}`, Rechner {meta['rechner']}, Gurobi {meta['gurobi']}, {len(namen)} Instanzen. Wirt bis "
          f"{zeit:.0f} s Wirtsuhr ({'NLrb-Ridge mit Vorhersagezeit' if stufe in (3, 4) else 'NLrb ohne Orakelzeit'}), "
          f"B&C-Limit {limit:.0f} s, Leiterregel. Gesamtzeit = Wirtszeit bis "
          f"zum Stand + B&C-Zeit (ohne Aufbau); nicht gelöst oder übersprungen: {kappe:.0f} s. SGM mit Shift {SHIFT:g} s. "
          "Feste Schwellen aus Stufe 1 (KP*); RLS wie veröffentlicht = Stand des C&L-Frühabbruchs auf dem Pfad von RLS "
          f"mit Regel (bzw. Ende). Regeln: `reihung/PROTOKOLL.md`, Abschnitt „Lauf Gesamtzeit, Stufe {titel}“.", "",
          "## Gesamtzeit je Verfahren", "",
          "| Verfahren | SGM (s) | gelöst | Lücke beim Abbruch (Median) | Wirt (s, Median) | B&C (s, Median gelöste) |",
          "|---|--:|--:|--:|--:|--:|"]
    for v in V:
        ss = [st(v, n) for n in namen]
        ok = [s for s in ss if s and s.get("optimal")]
        med = lambda w, f="{:.0f}": f.format(float(np.median(w))) if w else "–"
        zl.append(f"| {v[0]} | {_sgm(t(v[0])):.0f} | {sum(T[v[0], n][1] == 'ok' for n in namen)}/{len(namen)} | "
                  f"{med([s['luecke'] for s in ss if s], '{:.2f} %')} | {med([s['zeit'] for s in ss if s])} | "
                  f"{med([s['zeit_bnc'] for s in ok])} |")
    zl += ["", "## Vorab-Regel und Vergleiche", "",
           "| Regel | Vergleich | SGM-Verhältnis | schneller / langsamer | schlechtestes Einzel | Urteil |",
           "|---|---|--:|--:|--:|---|"]
    lf = lastfaktoren(lauf, meta)
    if meta.get("hinweis"):
        zl[1:1] = ["", f"**{meta['hinweis']}**"]
    vn = {v[0]: v for v in V}

    def vergleich(titel, a, b, bindend=False, zeiten=None):
        if a not in vn or b not in vn:
            return None
        ta, tb = (zeiten or t)(a), (zeiten or t)(b)
        r = regel_g1(ta, tb)
        u = ("**erfüllt**" if r["ok"] else "**nicht erfüllt**") if bindend else "–"
        zl.append(f"| {titel} | {a} / {b} | {r['v']:.3f} | {r['schneller']} / {r['langsamer']} | {r['max']:.2f} | {u} |")
        return r

    NL, LR = V[0][0], VERFAHREN2[1][0]
    r_g1 = vergleich("**G1 (bindend)**", NL, LR, True)
    if stufe in (3, 4) and r_g1 is not None:
        zl.append(f"| **Schaden (bindend)** | {NL} / {LR} | {r_g1['v']:.3f} | – | – | "
                  f"{'**Schaden** (SGM-Verhältnis > 1,00)' if r_g1['v'] > 1.0 else 'kein Schaden'} |")
    for b in [VERFAHREN2[3][0], VERFAHREN2[5][0], VERFAHREN2[2][0], VERFAHREN2[4][0]]:
        vergleich("beschreibend", NL, b)
    for v in V[1:]:                                  # Stufe 3: weitere Ridge-Arme nur beschreibend
        if ridge_arm(v[1]):
            vergleich("beschreibend", v[0], LR)
            vergleich("beschreibend", NL, v[0])
    vergleich("Regel gegen ohne", VERFAHREN2[1][0], VERFAHREN2[2][0])
    vergleich("Regel gegen ohne", VERFAHREN2[3][0], VERFAHREN2[4][0])
    vergleich("Regel gegen veröffentlicht", VERFAHREN2[3][0], VERFAHREN2[5][0])
    zl += ["", "G1: SGM-Verhältnis ≤ 0,75, auf mindestens 3/4 der Instanzen schneller, kein Einzelverhältnis "
           "(t_a + 10) / (t_b + 10) > 1,25." + (" Schaden: SGM-Verhältnis > 1,00 (RIDGE_PLAN.md Schritt 5)."
                                                if stufe in (3, 4) else ""), ""]
    if stufe == 4 and (STUFE3_LAUF / "meta.json").exists():
        d3, m3 = laden_lauf(STUFE3_LAUF)
        k3 = m3["zeitlimit"] + m3["bnc_limit"]
        zl += ["## Bezug Stufe 3 (gleiche Wirte und Modelle, anderer Lauf, `" + STUFE3_LAUF.name + "`; beschreibend)",
               "", "| Arm, Stand | SGM-Verhältnis Stufe 3b / Stufe 3 | schneller / langsamer | schlechtestes Einzel |",
               "|---|--:|--:|--:|"]
        for v in V:
            if v[1] in m3["arme"] and all((v[1], n) in d3 for n in namen):
                r = regel_g1(t(v[0]), [gesamtzeit(d3[v[1], n], v[2], k3)[0] for n in namen])
                zl.append(f"| {v[0]} | {r['v']:.3f} | {r['schneller']} / {r['langsamer']} | {r['max']:.2f} |")
        zl.append("")
    if stufe == 4:
        zl += tafeln_staende({k: e["staende"] for k, e in d.items()}, meta["arme"], namen, kappe, limit)
    if stufe in (3, 4) and (STUFE2_LAUF / "meta.json").exists():
        d2, m2 = laden_lauf(STUFE2_LAUF)
        k2 = m2["zeitlimit"] + m2["bnc_limit"]
        t2 = lambda arm, g: [gesamtzeit(d2[arm, n], g, k2)[0] for n in namen]
        zl += ["## Bezug Stufe 2 (anderer Lauf, `" + STUFE2_LAUF.name + "`; beschreibend, Lastrauschen zwischen "
               "Läufen ±30 %)", "",
               "| Vergleich | SGM-Verhältnis | schneller / langsamer | schlechtestes Einzel |", "|---|--:|--:|--:|"]
        for titel, ta, tb in ((f"{NL} / NLrb-Orakel σ 0,1 (Stufe 2)", t(NL), t2(NLRB, 1.0)),
                              ("NLrb-Orakel σ 0,1 (Stufe 2) / Lbb mit Regel (Stufe 2)", t2(NLRB, 1.0), t2("lg", 0.25)),
                              (f"Lbb mit Regel: Stufe {titel} / Stufe 2", t(LR), t2("lg", 0.25))):
            r = regel_g1(ta, tb)
            zl.append(f"| {titel} | {r['v']:.3f} | {r['schneller']} / {r['langsamer']} | {r['max']:.2f} |")
        zl.append("")
        for arm in rid:
            vs = [json.loads((lauf / arm / n / "vorschlag.json").read_text(encoding="utf-8"))
                  for n in namen if (lauf / arm / n / "vorschlag.json").exists()]
            wz = [d[arm, n]["ergebnis"]["zeit"] for n in namen if d[arm, n]["ergebnis"]]
            if vs and wz:
                zl.append(f"- {NAMEN.get(arm, arm)} (`{meta['ridge_modelle'][arm[len(RIDGE):]]}`): {sum(v['vorschlaege'] for v in vs)} Vorschläge, Anteil an der Wirtszeit "
                          f"{sum(v['zeit_vorschlag'] for v in vs) / sum(wz):.1%}, gekappt {sum(v['gekappt'] for v in vs)}.")
        zl.append("")
    zl += ["## Gesamtzeit je Instanz (s; * = nicht gelöst)", "", "| Verfahren | " + " | ".join(namen) + " |",
           "|---|" + "--:|" * len(namen)]
    for v in V:
        zl.append(f"| {v[0]} | " + " | ".join(f"{T[v[0], n][0]:.0f}" + ("" if T[v[0], n][1] == "ok" else "*")
                                             for n in namen) + " |")
    zl += ["", "## Wirte", "", "| Arm | " + " | ".join(namen) + " |", "|---|" + "---|" * len(namen)]
    for arm in meta["arme"]:
        zellen = []
        for n in namen:
            e = d[arm, n]["ergebnis"]
            zellen.append("–" if e is None else f"{e['runden']} / {e['abbruch']} / {e['zeit']:.0f}")
        zl.append(f"| {NAMEN.get(arm, arm)} | " + " | ".join(zellen) + " |")
    zl += ["", "Zelle: Iterationen bzw. Runden / Abbruch / Wirtszeit (s).", ""]
    # Last
    zl += ["## Last (Lastprobe alle 5 min, feste Rechenarbeit auf 1 Kern)", ""]
    if lf:
        for arm in meta["arme"]:
            w = [lf[f"{arm}/{n}"] for n in namen if f"{arm}/{n}" in lf]
            if w:
                zl.append(f"- {NAMEN.get(arm, arm)}: Lastfaktor geometrisch {math.exp(sum(map(math.log, w)) / len(w)):.2f} "
                          f"({min(w):.2f}–{max(w):.2f}; 1 = Median aller Proben, größer = langsamer).")
        arm_von = {v[0]: v[1] for v in V}

        def bereinigt(name):
            return [T[name, n][0] / lf.get(f"{arm_von[name]}/{n}", 1.0) if T[name, n][1] == "ok" else T[name, n][0]
                    for n in namen]
        zl += ["", "Empfindlichkeit (nicht vorab geregelt): gelöste Gesamtzeiten durch den Lastfaktor ihres Jobs:", "",
               "| Regel | Vergleich | SGM-Verhältnis | schneller / langsamer | schlechtestes Einzel | Urteil |",
               "|---|---|--:|--:|--:|---|"]
        vergleich("G1 lastbereinigt", NL, LR, False, bereinigt)
    else:
        zl.append("- keine Lastproben vorhanden.")
    # Prüfungen
    abw = [abs(s["optimum_abweichung"]) for e in d.values() for s in e["staende"]
           if s.get("optimal") and s.get("optimum_abweichung") is not None]
    lp = [abs(s["lp_abweichung"]) for e in d.values() for s in e["staende"] if "lp_abweichung" in s]
    zl += ["", "## Prüfungen und Orakel", "",
           f"- Optimum des B&C gegen z*: größte relative Abweichung {max(abw) if abw else float('nan'):.2e} über "
           f"{len(abw)} gelöste Stände.",
           f"- LP-Wert der Stände gegen die Schranke im Verlauf: größte relative Abweichung "
           f"{max(lp) if lp else float('nan'):.2e} über {len(lp)} Stände.",
           f"- Rückgaben: {sum(v == 0 for v in meta['rueckgaben'].values())} von {len(meta['rueckgaben'])} mit 0."]
    for arm in meta["arme"]:
        if not orakel_arm(arm):
            continue
        suchen, h = 0, 0.0
        for n in namen:
            for x in _jsonl(lauf / arm / n / "orakel_cache.jsonl"):
                for r in x["ergebnisse"].values():
                    suchen += 1
                    h += r["zeit"] / 3600
        zl.append(f"- {NAMEN.get(arm, arm)}: {suchen} Orakelsuchen, {h:.0f} CPU-h.")
    text = "\n".join(zl) + "\n"
    (ziel or lauf / "ERGEBNIS.md").write_text(text, encoding="utf-8")
    return text


def bericht5(lauf: Path, ziel: Path | None = None) -> str:
    """Freigabelauf Netzverfahren 1–3 (Stufe 5): Gesamtzeit an KP 0,5 % (bindend), Freigaberegel Netz / K37,
    beschreibend gegen Lbb und NLrb-Orakel σ 0,1 und an KP 0,25 / 1 %."""
    d, meta = laden_lauf(lauf)
    arme, namen = meta["arme"], meta["instanzen"]
    limit, zeit = meta["bnc_limit"], meta["zeitlimit"]
    kappe = zeit + limit
    s6 = meta.get("stufe") == 6
    kurz = lambda a: ("NLrb-Orakel σ 0,1" if a == NLRB else "NLrb-Ridge K37" if s6 and a == RIDGE + "k37"
                      else NAMEN.get(a, a))
    T = {(a, n, g): gesamtzeit(d[a, n], g, kappe) for a in arme for n in namen for g in STUFE5_ZIELE}
    sgm = {(a, g): _sgm([T[a, n, g][0] for n in namen]) for a in arme for g in STUFE5_ZIELE}
    b = STUFE5_BINDEND

    def stand(a, n, g=b):
        return next((st for st in d[a, n]["staende"] if g in st["ziele"]), None)

    def anteil(a, n):
        f = lauf / a / n / "vorschlag.json"
        e = d[a, n]["ergebnis"]
        if not f.exists() or not e:
            return None
        return json.loads(f.read_text(encoding="utf-8"))["zeit_vorschlag"] / max(e["zeit"], 1e-9)

    zl = [(f"# Lauf |S| = 200, Netz 2 (Endmodelle): `{lauf.name}`" if s6 else
           f"# Freigabelauf Netzverfahren 1–3 (gen-Instanzen, Faltungsmodelle): `{lauf.name}`"), "",
          f"Rechner {meta['rechner']}, Gurobi {meta['gurobi']}, Wirt bis {zeit:.0f} s Wirtsuhr (Orakelzeit nicht "
          f"gezählt, Zeit gelernter Vorschläge gezählt), B&C-Limit {limit:.0f} s, {len(namen)} Instanzen × "
          f"{len(arme)} Arme. Gesamtzeit = Wirtszeit bis zum Stand + B&C-Zeit; nicht gelöst: {kappe:.0f} s. SGM mit "
          f"Shift {SHIFT:g} s. Bindend KP {b:g} % für alle Verfahren. Modelle: `{meta.get('netz13', '?')}`. Regeln: "
          + ("`reihung/PROTOKOLL.md`, „Lauf |S| = 200“." if s6 else
             "`reihung/PROTOKOLL.md`, „Freigabelauf Netzverfahren 1–3“."), "",
          "## Gesamtzeit (SGM, s)", "",
          "| Arm | " + " | ".join(f"KP {g:g} %" for g in STUFE5_ZIELE) + f" | gelöst bei {b:g} % | Wirt bis Stand (Median, s) "
          "| B&C (Median, s) | Vorschlag / Wirtszeit (Median) |", "|---|" + "--:|" * (len(STUFE5_ZIELE) + 4)]
    for a in arme:
        st = [stand(a, n) for n in namen]
        wz = [s["zeit"] for s in st if s]
        bz = [s["zeit_bnc"] for s in st if s and s.get("optimal")]
        an = [v for v in (anteil(a, n) for n in namen) if v is not None]
        zl.append(f"| {kurz(a)} | " + " | ".join(f"{sgm[a, g]:.0f}" for g in STUFE5_ZIELE)
                  + f" | {sum(T[a, n, b][1] == 'ok' for n in namen)}/{len(namen)} | "
                  + (f"{np.median(wz):.0f}" if wz else "–") + " | " + (f"{np.median(bz):.0f}" if bz else "–") + " | "
                  + (f"{np.median(an):.2f}" if an else "–") + " |")
    k37 = RIDGE + "k37"
    if s6:
        zl += bindend6(T, arme, namen, b, kurz)
    zl += [] if s6 else ["", f"## Freigabe (Vorab-Regel): Netz / NLrb-Ridge K37 bei KP {b:g} %: SGM-Verhältnis ≤ {FREIGABE_V:g} und "
           f"mindestens {FREIGABE_N} von {len(namen)} Instanzen schneller", "",
           "| Netz | SGM-Verhältnis | schneller / langsamer | größtes Einzelverhältnis | Freigabe |", "|---|--:|--:|--:|---|"]
    frei = {}
    for a in [a for a in arme if netz_arm(a) and not s6]:
        if k37 not in arme:
            break
        r = regel_g1([T[a, n, b][0] for n in namen], [T[k37, n, b][0] for n in namen])
        ok = r["v"] <= FREIGABE_V and r["schneller"] >= FREIGABE_N
        frei[a] = ok
        zl.append(f"| {kurz(a)} | {r['v']:.3f} | {r['schneller']} / {r['langsamer']} | {r['max']:.2f} | "
                  f"**{'ja' if ok else 'nein'}** |")
    zl += [] if s6 else ["", f"## Beschreibend: Verhältnis zu Lbb und zum Orakel σ 0,1 (KP {b:g} %, Form G1)", "",
           "| Arm | / Lbb | schneller / langsamer | / NLrb-Orakel σ 0,1 | schneller / langsamer |", "|---|--:|--:|--:|--:|"]
    for a in ([] if s6 else arme):
        if a in ("lg", NLRB):
            continue
        zz = []
        for ref in ("lg", NLRB):
            if ref in arme:
                r = regel_g1([T[a, n, b][0] for n in namen], [T[ref, n, b][0] for n in namen])
                zz += [f"{r['v']:.3f}", f"{r['schneller']} / {r['langsamer']}"]
            else:
                zz += ["–", "–"]
        zl.append(f"| {kurz(a)} | " + " | ".join(zz) + " |")
    if NLRB in arme and "lg" in arme:
        r = regel_g1([T[NLRB, n, b][0] for n in namen], [T["lg", n, b][0] for n in namen])
        zl.append(f"| {kurz(NLRB)} | {r['v']:.3f} | {r['schneller']} / {r['langsamer']} | – | – |")
    # Prüfungen: gleiche Optimalwerte über Arme und Stände; Lastfaktoren
    abw = 0.0
    for n in namen:
        w = [st["bnc_wert"] for a in arme for st in d[a, n]["staende"] if st.get("optimal") and st.get("bnc_wert") is not None]
        if len(w) > 1:
            abw = max(abw, (max(w) - min(w)) / max(abs(min(w)), 1.0))
    lf = lastfaktoren(lauf, meta)
    rc = meta.get("rueckgaben", {})
    zl += ["", f"Prüfungen: Rückgabe 0 in {sum(v == 0 for v in rc.values())}/{len(rc)} Jobs; Optimalwerte der B&C über alle "
           f"Arme und Stände je Instanz größte relative Spanne {abw:.1e}"
           + (f"; Lastfaktoren {min(lf.values()):.2f}–{max(lf.values()):.2f}" if lf else "") + "."]
    txt = "\n".join(zl) + "\n"
    (ziel or lauf / "ERGEBNIS.md").write_text(txt, encoding="utf-8")
    return txt


def bindend6(T: dict, arme: list, namen: list, b: float, kurz) -> list[str]:
    """Stufe 6: G1 und Schaden Netz 2 / Lbb (bindend), Zuschreibung Netz 2 / Kern-Ridge (Form der Freigaberegel)."""
    sz, kern = NETZ + "szen", RIDGE + "kern"
    zl = ["", f"## Bindend (Vorab-Regel, KP {b:g} %)", "", "| Regel | Paar | SGM-Verhältnis | schneller / langsamer | "
          "größtes Einzelverhältnis | Ergebnis |", "|---|---|--:|--:|--:|---|"]
    if sz in arme and "lg" in arme:
        r = regel_g1([T[sz, n, b][0] for n in namen], [T["lg", n, b][0] for n in namen])
        zl.append(f"| G1 (≤ 0,75, ≥ 9/12 schneller, kein Einzel > 1,25) | {kurz(sz)} / Lbb | {r['v']:.3f} | "
                  f"{r['schneller']} / {r['langsamer']} | {r['max']:.2f} | **{'erfüllt' if r['ok'] else 'nicht erfüllt'}** |")
        zl.append(f"| Schaden (> 1,00) | {kurz(sz)} / Lbb | {r['v']:.3f} | – | – | "
                  f"**{'Schaden' if r['v'] > 1.0 else 'kein Schaden'}** |")
    if sz in arme and kern in arme:
        r = regel_g1([T[sz, n, b][0] for n in namen], [T[kern, n, b][0] for n in namen])
        ok = r["v"] <= FREIGABE_V and r["schneller"] >= FREIGABE_N
        zl.append(f"| Zuschreibung (≤ {FREIGABE_V:g}, ≥ {FREIGABE_N}/12 schneller) | {kurz(sz)} / {kurz(kern)} | "
                  f"{r['v']:.3f} | {r['schneller']} / {r['langsamer']} | {r['max']:.2f} | "
                  f"**{'Architektur trägt bei' if ok else 'kein Beitrag der Architektur nachgewiesen'}** |")
    zl += ["", "## Beschreibend: Verhältnisse je Paar (KP 0,5 %)", "", "| Paar | SGM-Verhältnis | schneller / langsamer |",
           "|---|--:|--:|"]
    for x, y in [(sz, RIDGE + "k37"), (kern, "lg"), (RIDGE + "k37", "lg"), (kern, RIDGE + "k37")]:
        if x in arme and y in arme:
            r = regel_g1([T[x, n, b][0] for n in namen], [T[y, n, b][0] for n in namen])
            zl.append(f"| {kurz(x)} / {kurz(y)} | {r['v']:.3f} | {r['schneller']} / {r['langsamer']} |")
    return zl


def bericht(lauf: Path, ziel: Path | None = None) -> str:
    st = json.loads((lauf / "meta.json").read_text(encoding="utf-8")).get("stufe")
    if st in (5, 6):
        return bericht5(lauf, ziel)
    if st in (2, 3, 4):
        return bericht2(lauf, ziel)
    d, meta = laden_lauf(lauf)
    arme, namen = meta["arme"], meta["instanzen"]
    limit, zeit = meta["bnc_limit"], meta["zeitlimit"]
    kappe = zeit + limit
    kurz = lambda a: NAMEN.get(a, a)
    gname = lambda g: "Ende" if g == "ende" else f"{g:g} %"
    T = {(a, n, g): gesamtzeit(d[a, n], g, kappe) for a in arme for n in namen for g in ZIELE}
    sgm = {(a, g): _sgm([T[a, n, g][0] for n in namen]) for a in arme for g in ZIELE}
    # beste Schwelle je Verfahren (eine für alle Instanzen); RLS wie veröffentlicht nur am eigenen Ende
    beste = {a: ("ende" if a == "cl" else min(ZIELE, key=lambda g: sgm[a, g])) for a in arme}
    zl = [f"# Gesamtzeit bis zum Optimum, Stufe 1: Ergebnis `{lauf.name}`", "",
          f"Lauf `{lauf.name}`, Rechner {meta['rechner']}, Gurobi {meta['gurobi']}, Wirt bis {zeit:.0f} s Wirtsuhr "
          f"(Orakelzeit nicht gezählt), B&C-Limit {limit:.0f} s, {len(namen)} Instanzen × {len(arme)} Arme. Gesamtzeit = "
          f"Wirtszeit bis zum Stand + B&C-Zeit (ohne Aufbau). Nicht gelöst, übersprungen oder fehlend: {kappe:.0f} s. "
          f"SGM mit Shift {SHIFT:g} s. Abbruchregel: erste Phase mit ΔLB < g (Phase = |S| bearbeitete Szenarien bzw. "
          f"eine RLS-Runde). Regeln: `reihung/PROTOKOLL.md`.", ""]
    zl += ["## Gesamtzeit je Schwelle (SGM, s; gelöst)", "",
           "| Arm | " + " | ".join(gname(g) for g in ZIELE) + " | beste Schwelle | Spanne max/min |",
           "|---|" + "--:|" * len(ZIELE) + "---|--:|"]
    for a in arme:
        gz = ["ende"] if a == "cl" else ZIELE
        w = [sgm[a, g] for g in gz]
        zl.append(f"| {kurz(a)} | " + " | ".join(
            f"{sgm[a, g]:.0f} ({sum(T[a, n, g][1] == 'ok' for n in namen)})" if g in gz else "–" for g in ZIELE)
            + f" | {gname(beste[a])} | {max(w) / min(w):.2f} |")
    zl += ["", "RLS (veröffentlicht) zählt nur am eigenen Ende (Frühabbruch nach C&L).", ""]
    # Vorab-Regeln
    zl += ["## Vorab-Regeln", "", "| Regel | Vergleich | Schwellen | SGM-Verhältnis | schneller / langsamer | "
           "schlechtestes Einzel | Urteil |", "|---|---|---|--:|--:|--:|---|"]

    def vergleich(titel, a, b, ga, gb, urteil=True):
        if a not in arme or b not in arme:
            return
        r = regel_g1([T[a, n, ga][0] for n in namen], [T[b, n, gb][0] for n in namen])
        u = ("erfüllt" if r["ok"] else "nicht erfüllt") if urteil else "–"
        zl.append(f"| {titel} | {kurz(a)} / {kurz(b)} | {gname(ga)} / {gname(gb)} | {r['v']:.3f} | "
                  f"{r['schneller']} / {r['langsamer']} | {r['max']:.2f} | {u} |")

    vergleich("G1 (beste Schwelle)", NLRB, "lg", beste.get(NLRB), beste.get("lg"))
    vergleich("G1 (Schwelle 1 %)", NLRB, "lg", 1.0, 1.0)
    vergleich("σ 0,3 gegen Lbb (beschreibend)", S03, "lg", beste.get(S03), beste.get("lg"), False)
    vergleich("σ 0,3 gegen NLrb (beschreibend)", S03, NLRB, beste.get(S03), beste.get(NLRB), False)
    vergleich("NRLS gegen RLS (beschreibend)", NRLS, "cl_regel", beste.get(NRLS), beste.get("cl_regel"), False)
    vergleich("NLrb gegen NRLS (beschreibend)", NLRB, NRLS, beste.get(NLRB), beste.get(NRLS), False)
    vergleich("NLrb gegen RLS veröff. (beschreibend)", NLRB, "cl", beste.get(NLRB), "ende", False)
    vergleich("RLS Regel gegen veröff. (beschreibend)", "cl_regel", "cl", beste.get("cl_regel"), "ende", False)
    vergleich("Lbb Regel gegen ohne (beschreibend)", "lg", "lg", beste.get("lg"), "ende", False)
    zl += ["", "G1: SGM-Verhältnis ≤ 0,75, auf mindestens 3/4 der Instanzen schneller, kein Einzel > 1,25. Stufe 1 "
           "wählt die Schwellen auf denselben Instanzen, auf denen sie misst; belastbar ist Stufe 2 (|S| = 50).", ""]
    # Lücke beim Abbruch, Wirt, B&C
    zl += ["## Stand je Schwelle (Median über Instanzen)", "",
           "| Arm | Schwelle | Phase | Lücke | Wirt (s) | B&C (s, gelöste) | Knoten | gelöst |",
           "|---|---|--:|--:|--:|--:|--:|--:|"]
    for a in arme:
        for g in ZIELE:
            st = [s for n in namen for s in d[a, n]["staende"] if g in s["ziele"]]
            if not st:
                continue
            ok = [s for s in st if s.get("optimal")]
            med = lambda v, f="{:.0f}": f.format(float(np.median(v))) if v else "–"
            ph = [s["phase"] for s in st if s.get("phase")]
            zl.append(f"| {kurz(a)} | {gname(g)} | {med(ph)} | {med([s['luecke'] for s in st], '{:.2f}')} | "
                      f"{med([s['zeit'] for s in st])} | {med([s['zeit_bnc'] for s in ok])} | "
                      f"{med([s['bnc_knoten'] for s in ok])} | {len(ok)}/{len(st)} |")
    # je Instanz an der besten Schwelle
    zl += ["", "## Gesamtzeit je Instanz an der besten Schwelle (s; * = nicht gelöst)", "",
           "| Arm (Schwelle) | " + " | ".join(namen) + " |", "|---|" + "--:|" * len(namen)]
    for a in arme:
        zl.append(f"| {kurz(a)} ({gname(beste[a])}) | " + " | ".join(
            f"{T[a, n, beste[a]][0]:.0f}" + ("" if T[a, n, beste[a]][1] == "ok" else "*") for n in namen) + " |")
    # Wirte
    zl += ["", "## Wirte", "", "| Arm | " + " | ".join(namen) + " |", "|---|" + "---|" * len(namen)]
    for a in arme:
        zellen = []
        for n in namen:
            e = d[a, n]["ergebnis"]
            zellen.append("–" if e is None else f"{e['runden']} / {e['abbruch']} / {e['zeit']:.0f}")
        zl.append(f"| {kurz(a)} | " + " | ".join(zellen) + " |")
    zl += ["", "Zelle: Iterationen bzw. Runden / Abbruch / Wirtszeit (s).", ""]
    # Prüfungen
    abw = [abs(s["optimum_abweichung"]) for e in d.values() for s in e["staende"]
           if s.get("optimal") and s.get("optimum_abweichung") is not None]
    lp = [abs(s["lp_abweichung"]) for e in d.values() for s in e["staende"] if "lp_abweichung" in s]
    zl += ["## Prüfungen und Orakel", "",
           f"- Optimum des B&C gegen z*: größte relative Abweichung {max(abw) if abw else float('nan'):.2e} über "
           f"{len(abw)} gelöste Stände.",
           f"- LP-Wert der Stände gegen die Schranke im Verlauf: größte relative Abweichung "
           f"{max(lp) if lp else float('nan'):.2e} über {len(lp)} Stände.",
           f"- Rückgaben: {sum(v == 0 for v in meta['rueckgaben'].values())} von {len(meta['rueckgaben'])} mit 0."]
    for a in arme:
        if not orakel_arm(a):
            continue
        zeilen, suchen, h = [], 0, 0.0
        for n in namen:
            log = lauf / a / n / "stdout.log"
            if log.exists():
                z = [x for x in log.read_text(encoding="utf-8").splitlines() if x.startswith("Orakel-Cache")]
                if z:
                    zeilen.append(z[-1])
            c = lauf / a / n / "orakel_cache.jsonl"
            if c.exists():
                for x in c.read_text(encoding="utf-8").splitlines():
                    if x.strip():
                        for r in json.loads(x)["ergebnisse"].values():
                            suchen += 1
                            h += r["zeit"] / 3600
        abw_c = [z for z in zeilen if " 0 Abweichungen" not in z]
        zl.append(f"- {kurz(a)}: {suchen} Orakelsuchen im Cache, {h:.0f} CPU-h; Cache-Abweichungen: "
                  + ("keine" if not abw_c else "; ".join(abw_c)) + ".")
    zl += ["", "## Für Stufe 2 (|S| = 50) gewählte Schwellen", ""]
    zl += [f"- {kurz(a)}: {gname(beste[a])}" for a in arme]
    text = "\n".join(zl) + "\n"
    (ziel or lauf / "ERGEBNIS.md").write_text(text, encoding="utf-8")
    return text


def main() -> None:
    sys.path.insert(0, str(SSLP))
    sys.stdout.reconfigure(encoding="utf-8")              # Windows-Pipe (cp1252) kennt „≤“ nicht
    ap = argparse.ArgumentParser()
    ap.add_argument("was", choices=["alle", "bericht", "wurzel", "bnc", "probe"])
    ap.add_argument("lauf", nargs="?", type=Path)
    ap.add_argument("--stufe", type=int, choices=[1, 2, 3, 4, 5, 6, 7, 8, 9, 10], default=1,
                    help="2: |S| = 50, Arme NLrb σ 0,1 / Lbb / RLS mit Regel, feste Schwellen, alle Jobs zugleich; "
                         "3: wie 2, aber NLrb-Ridge statt NLrb-Orakel; 4: Stufe 3b (NLrb-Modelle, K37 bindend, "
                         "B&C an allen Ständen, Diagnose Stütze am Optimum)")
    ap.add_argument("--zeit", type=float, default=None, help="Wirtslimit in s (Vorgabe 3.600, Stufe 10: 7.200)")
    ap.add_argument("--instanzen", default=None, help="s200 | s50 | a,b,…")
    ap.add_argument("--arme", default=None)
    ap.add_argument("--label", default=None)
    ap.add_argument("--pool-orakel", type=int, default=None, help="Orakel-Jobs gleichzeitig")
    ap.add_argument("--pool-wirt", type=int, default=None, help="Jobs ohne Orakel gleichzeitig")
    ap.add_argument("--orakel-pool", type=int, default=None, help="Suchprozesse je Orakel-Job")
    ap.add_argument("--bnc-limit", type=float, default=BNC_LIMIT)
    ap.add_argument("--quelle", type=Path, default=None)
    ap.add_argument("--fortsetzen", type=Path, default=None)
    ap.add_argument("--rauch-abbruch", type=int, default=0, help="nur Rauchtest: Orakel-Arme brechen nach n Aufrufen ab")
    ap.add_argument("--ridge", default=None, help="Stufe 3: kennung=pfad,… (Modelle, Arm reih_zent_b0.05_ridge_<kennung>, "
                                                   "der erste bindend); ohne: RLS-K7, RLS-K37")
    ap.add_argument("--modelle-datei", default=None, help="Stufe 7–9: Datei in <netz13>/online/ (Vorgabe modelle.json, "
                    "Stufe 9 modelle_schluss.json); Bauform-Lauf Stufe 3: modelle_t3.json")
    ap.add_argument("--netz13", type=Path, default=None, help="Stufe 5: Lauf von netz_sslp.netz13 (modelle.json)")
    ap.add_argument("--hinweis", default=None, help="Stufe 3: Zeile oben im Bericht (z. B. Ausweichlauf und Grund)")
    a = ap.parse_args()
    if a.was == "probe":
        return probe()
    if a.was == "wurzel":
        return wurzel(a.lauf)
    if a.was == "bnc":
        return bnc(a.lauf)
    if a.was == "bericht":
        print(bericht(a.lauf))
        return
    from reihung.lauf import S200
    stufe = a.stufe
    if a.fortsetzen is not None:
        stufe = json.loads((a.fortsetzen / "meta.json").read_text(encoding="utf-8")).get("stufe", 1)
    modelle = None
    if stufe == 5:
        if a.fortsetzen is not None:
            modelle = json.loads((a.fortsetzen / "meta.json").read_text(encoding="utf-8"))["ridge_modelle"]
        else:
            if a.netz13 is None:
                sys.exit("Stufe 5 braucht --netz13 <Lauf von netz_sslp.netz13>")
            wj = a.netz13 / "wahl.json"
            if not wj.exists() or not json.loads(wj.read_text(encoding="utf-8")).get("entschieden"):
                sys.exit("Stufe 5: Entscheid des Nutzers fehlt (python -m netz_sslp.netz13 waehlen …)")
            modelle = json.loads((a.netz13 / "modelle.json").read_text(encoding="utf-8"))
        for k, e in modelle.items():
            for f in (0, 1, 2):
                for sl in ("modell", "start_modell", "modell2"):
                    pf = e.get(sl)
                    if pf and not (SSLP / pf.replace("{f}", str(f))).exists():
                        sys.exit(f"Modell {k} fehlt: {pf} (Faltung {f})")
        arme5 = [NETZ + k for k in NETZ_ARTEN if k in modelle] + [RIDGE + "k37", NLRB, "lg"]   # Netze laut Entscheid
        std = dict(instanzen="gen12", arme=",".join(arme5), label="freigabe_netz13", pool_orakel=6, pool_wirt=48,
                   orakel_pool=1, quelle=None)          # 48 + 6 × 2 ≤ 64 physische Kerne der WS08
    elif stufe in (7, 8, 9, 10):
        datei = a.modelle_datei or {9: "modelle_schluss.json", 10: "modelle_s200.json"}.get(stufe, "modelle.json")
        if a.fortsetzen is not None:
            modelle = json.loads((a.fortsetzen / "meta.json").read_text(encoding="utf-8"))["ridge_modelle"]
        else:
            if a.netz13 is None or not (a.netz13 / "online" / datei).exists():
                sys.exit(f"Stufe {stufe} braucht --netz13 <Lauf> mit online/{datei}")
            modelle = json.loads((a.netz13 / "online" / datei).read_text(encoding="utf-8"))
        for k, e in modelle.items():
            for sl in ("modell", "modell2"):
                if e.get(sl) and not (SSLP / e[sl]).exists():
                    sys.exit(f"Modell {k} fehlt: {e[sl]}")
        arme7 = [(RIDGE if e.get("ridge") else NETZ) + k for k, e in modelle.items()] + (["cl", "lg"] if stufe != 8 else [])
        std = dict(instanzen={9: "frisch24", 10: "s200"}.get(stufe, "frisch12"), arme=",".join(arme7),
                   label={7: "nacht2_O", 8: "bauform_O", 9: "schluss_O", 10: "s200_ub"}[stufe],
                   pool_orakel=1, pool_wirt=60, orakel_pool=1, quelle=None)
    elif stufe == 6:
        if a.fortsetzen is not None:
            modelle = json.loads((a.fortsetzen / "meta.json").read_text(encoding="utf-8"))["ridge_modelle"]
        else:
            if a.netz13 is None or not (a.netz13 / "modelle_s200.json").exists():
                sys.exit("Stufe 6 braucht --netz13 <Lauf> mit modelle_s200.json (python -m netz_sslp.netz13 endmodelle …)")
            modelle = json.loads((a.netz13 / "modelle_s200.json").read_text(encoding="utf-8"))
        for k, e in modelle.items():
            if not (SSLP / e["modell"]).exists():
                sys.exit(f"Modell {k} fehlt: {e['modell']}")
        std = dict(instanzen="s200", arme=",".join(ARME6), label="s200_netz2", pool_orakel=1, pool_wirt=48,
                   orakel_pool=1, quelle=None)          # 4 Arme × 12 Instanzen zugleich
    elif stufe in (3, 4):
        if a.fortsetzen is not None:
            modelle = json.loads((a.fortsetzen / "meta.json").read_text(encoding="utf-8"))["ridge_modelle"]
        elif a.ridge:
            modelle = dict(kv.split("=", 1) for kv in a.ridge.split(","))
        else:
            modelle = dict(NLRB_MODELLE if stufe == 4 else RLS_MODELLE)
        for k, pfad in modelle.items():
            if not (SSLP / pfad).exists():
                sys.exit(f"Modell {k} fehlt: {pfad}")
        arme3 = [RIDGE + k for k in modelle] + list(STUFE3_REST)
        std = dict(instanzen="s50", arme=",".join(arme3), label="stufe3b" if stufe == 4 else "stufe3_ridge", pool_orakel=1, pool_wirt=len(arme3) * 12,
                   orakel_pool=1, quelle=None)
    elif stufe == 2:
        std = dict(instanzen="s50", arme=",".join(STUFE2), label="stufe2", pool_orakel=12, pool_wirt=24,
                   orakel_pool=ORAKEL_POOL_50, quelle=None)
    else:
        std = dict(instanzen="s200", arme=",".join(ARME), label="gesamtzeit", pool_orakel=6, pool_wirt=12,
                   orakel_pool=8, quelle=QUELLE)
    w = {k: (getattr(a, k) if getattr(a, k) is not None else v) for k, v in std.items()}
    inst = {"s200": S200, "s50": S50, "gen12": GEN12, "frisch12": FRISCH12, "frisch24": FRISCH24}.get(w["instanzen"]) or w["instanzen"].split(",")
    quelle = w["quelle"] if w["quelle"] and Path(w["quelle"]).exists() else None
    if a.zeit is None:
        a.zeit = 7200.0 if stufe == 10 else 3600.0
    lauf = alle(inst, w["arme"].split(","), a.zeit, w["label"], w["pool_orakel"], w["pool_wirt"], w["orakel_pool"],
                a.bnc_limit, quelle, a.fortsetzen, a.rauch_abbruch, stufe, modelle, a.hinweis)
    if stufe in (5, 6, 7, 8, 9, 10) and a.fortsetzen is None and a.netz13 is not None:
        m = json.loads((lauf / "meta.json").read_text(encoding="utf-8"))
        m["netz13"] = str(a.netz13.resolve().relative_to(SSLP))
        (lauf / "meta.json").write_text(json.dumps(m, indent=1), encoding="utf-8")
    print(f"Lauf fertig: {lauf}")


if __name__ == "__main__":
    main()
