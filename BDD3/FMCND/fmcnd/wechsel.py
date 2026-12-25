"""Wurzelstände für einen späteren Orakel-Wechsel (BDD3 und RLS aus `fmcnd.auftrag`). Den Wechsel selbst rechnet
seit 24.12.2026 `netz_sslp.paket_c` (Aufruf `fmcnd.paket_c orakel`); BDD3-Stände sind dafür nur abgelegt."""
from __future__ import annotations

import json
import math
from pathlib import Path


def speichere_staende(job: Path, verlauf, offset=0.0, aus_bdd3=False) -> None:
    staende = {}
    for e in verlauf:
        if e["n_cuts"] > 0 and math.isfinite(e["zeit"]):
            staende.setdefault(e["n_cuts"], dict(n=e["n_cuts"], zeit=e["zeit"] + offset,
                                                lb=e["LB" if aus_bdd3 else "lb"]))
    (job / "staende.json").write_text(json.dumps(list(staende.values())), encoding="utf-8")
