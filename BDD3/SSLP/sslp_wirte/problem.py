"""Problem-Adapter des Nachbau-Kerns (19.12.2026, CFL-S-Paket `BDD3/CFLS`): Der Kern (RLS, NLrb, Orakel, Netz-Vorschlag)
rechnet auch auf anderen Problemen, wenn deren Instanzobjekt diese Haken trägt:

- `zustand_bauen(cls, threads, f32)` → fertiger `benders.Zustand` mit den eigenen Modellen (nach `_startrunde`);
- `szenario(s, env, f32)` → Szenariomodell mit `lagrange`, `benders`, `rekurs_exakt` wie `modell.Szenario`;
- `merkmale_modul` → Modul mit `lp_bei`, `szenario_merkmale`, `merkmale` (Kern A–D, gleiche Spalten wie
  `netz_sslp.ridge_merkmale`).
SSLP-Instanzen (`daten.Instanz`) tragen keinen Haken; für sie ist alles wie bisher (bitgleich).

Namen: `cap…` (Bodur-Archiv, z. B. cap123 oder cap123-b4) laden den CFL-S-Wirt, `smrcsp_…` den SMRCSP-Wirt (22.12.),
`instance…`/`g…` SNIP, `r…-c…-s…` FMCND, alles andere wie bisher.
Optional `master_bauen(env)` → Master mit den Nebenbedingungen der ersten Stufe (sonst Kern-Master über [0,1]^m).
"""
from __future__ import annotations

import sys
from pathlib import Path

CFLS = Path(__file__).resolve().parents[2] / "CFLS"


def ist_cfls(name: str) -> bool:
    return name.startswith("cap") or name.startswith(("synthetic:", "synthetic_n"))


def laden(name: str):
    """Instanz nach Namen; SSLP wie `vorversuch_netz.erfassung.instanz`."""
    import re
    if re.fullmatch(r"(?:instance[0-4]|g[0-9]+|k[0-9]+)_[0-9]+", name):      # k…: SNIP-Kleinstinstanz (Rauchtest)
        snip = CFLS.parent / "SNIP"
        if str(snip) not in sys.path:
            sys.path.insert(0, str(snip))
        from snip_wirt.generator import ordner_von
        from snip_wirt.wirt import laden as snip_laden
        ordner = ordner_von(name)
        from dataclasses import replace
        return replace(snip_laden(name, psi="berechnet" if ordner else "datei", ordner=ordner), name=name)
    if ist_cfls(name):
        if str(CFLS) not in sys.path:
            sys.path.insert(0, str(CFLS))
        from cfls.wirt import InstanzCFLS
        return InstanzCFLS.laden(name)
    if name.startswith("smrcsp_"):
        smr = CFLS.parent / "SMRCSP"
        if str(smr) not in sys.path:
            sys.path.insert(0, str(smr))
        from smrcsp.wirt import InstanzSMR
        return InstanzSMR.laden(name)
    if name.startswith("r") and "-c" in name and "-s" in name:
        fmcnd = CFLS.parent / "FMCND"
        if str(fmcnd) not in sys.path:
            sys.path.insert(0, str(fmcnd))
        from fmcnd.rls_wirt import InstanzF
        return InstanzF.laden(name)
    from vorversuch_netz.erfassung import instanz
    return instanz(name)


def szenario(inst, s: int, env, f32: bool = False):
    if hasattr(inst, "szenario"):
        return inst.szenario(s, env, f32=f32)
    from sslp_wirte.modell import Szenario
    return Szenario(inst, s, env, f32=f32) if f32 else Szenario(inst, s, env)


def merkmale_modul(inst):
    if hasattr(inst, "merkmale_modul"):
        return inst.merkmale_modul
    from netz_sslp import ridge_merkmale
    return ridge_merkmale
