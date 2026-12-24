"""Diagnose Block 4.1 (nur lesend, kein Code im Repo geändert): NLrb-Wurzel wie paket_c.einzel nachrechnen und je
zentrierter Separation ‖λ'‖₁ des Vorschlags mitschreiben. Aufruf aus BDD3/SMRCSP:
  python diag_null.py <S3_E-Auftragsordner> <ausgabeordner>
"""
import json, sys, time
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path.cwd()))
from smrcsp import paket_c  # noqa: setzt sys.path auf SSLP
import reihung.wirt as rw
from reihung.wirt import KonfigR, reihung_lag
from sslp_wirte.problem import laden
from netz_sslp.netz13_online import NetzVorschlag
from sslp_wirte.benders import Zustand

ordner, aus = Path(sys.argv[1]), Path(sys.argv[2])
aus.mkdir(parents=True, exist_ok=True)
job = json.loads((ordner / "auftrag.json").read_text(encoding="utf-8"))
ic = laden(job["instanz"])

normen = []
orig_sep = rw.zentrierte_separation


def zaehl(z, s, basis, vorschlag, *a, **kw):
    t = time.time()
    erg = orig_sep(z, s, basis, vorschlag, *a, **kw)
    normen.append(dict(s=int(s), norm=float(np.abs(vorschlag).sum()), cut=bool(erg["cut"]),
                       basis=[float(np.abs(d).sum()) for d in basis][:3], dauer=time.time() - t,
                       h_start=erg.get("h_start")))
    return erg


rw.zentrierte_separation = zaehl
vorschlag = NetzVorschlag(ic, "szen0", Path(job["modell"]), None, None, None)
original = Zustand.__dict__["aufbauen"]
vorschlag.einhaengen()
t0 = time.time()
try:
    w = reihung_lag(ic, KonfigR(**job["konfig"]), vorschlag, ausgabe=aus)
finally:
    Zustand.aufbauen = original
    if hasattr(vorschlag, "ex"):
        vorschlag.ex.shutdown()
n = np.array([r["norm"] for r in normen])
c = np.array([r["cut"] for r in normen])
zus = dict(instanz=ic.name, wand=time.time() - t0, runden=len(w["verlauf"]), abbruch=w["abbruch"],
           lb=w["verlauf"][-1]["lb"], n_sep=len(n), null_exakt=int((n <= 1e-12).sum()),
           unter_1e6=int((n <= 1e-6).sum()), unter_1e3=int((n <= 1e-3).sum()),
           cut_anteil=float(c.mean()) if len(c) else None,
           cut_anteil_null=float(c[n <= 1e-12].mean()) if (n <= 1e-12).any() else None,
           cut_anteil_nicht_null=float(c[n > 1e-12].mean()) if (n > 1e-12).any() else None,
           letzte=w["verlauf"][-1])
(aus / "normen.json").write_text(json.dumps(normen), encoding="utf-8")
(aus / "zusammenfassung.json").write_text(json.dumps(zus, indent=1, default=str), encoding="utf-8")
print(json.dumps(zus, default=str))
