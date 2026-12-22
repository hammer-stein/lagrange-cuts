"""Ridge-Pipeline, Schritt 5: Online-Modell und Ridge-Vorschlag für NLrb (RIDGE_PLAN.md; SSLP, Gurobi 10, 10.12.2026).

Modell (Abschnitt 3c): Kern A–D + E3 + E7 (31 Merkmale), Ziel λ_c, Ridge quadratisch. **Einmal auf allen 12 gen-
Instanzen angepasst**, α per 3-fold über alle 12 (Faltungen wie im Plan), danach wird nichts mehr gewählt.

Ridge-Vorschlag (`RidgeVorschlag`): ersetzt in NLrb (`reihung.wirt.reihung_lag`) das Orakel mit derselben Schnittstelle
([(s, x̂, θ̂_s, inneres Modell, Start)] → {s: dict(pi, pi_exakt, h, milps, zeit, grund)}). Merkmale wie beim
Mitschreiben der NLrb-Daten (`nlrb_daten.Mitschreiber`): Durchlauf `runde` (Zahl der Erneuerungen aller Vorschläge),
Familie D aus den Zeilen des Masters (letzter Lagrange-Cut von s, Mittel der Lagrange-Cuts anderer Szenarien seit dem
Anker), Rekurs-LP bei x̂ auf eigenen Kopien der Szenariomodelle (der Wirt bleibt unberührt); E3 und E7 mit denselben
Formeln wie `ridge_merkmale_e.e_merkmale` (geprüft mit `pruefen`). Die Zeit des Vorschlags zählt auf der Wirtsuhr
(`KonfigR.vorschlag_uhr`). Code-Vorzeichen: Modell liefert λ̂ (λ = −π/π0), der Wirt bekommt π = −λ̂.

Aufruf (aus BDD3/SSLP, .venv-g10):
  python -m netz_sslp.ridge_online anpassen [--familien 37|7]   # RLS-Daten → netz_sslp/ridge_online/<zeit>_k<fam>/
  python -m netz_sslp.ridge_online anpassen --quelle nlrb --lauf netz_sslp/nlrb_labels/<o> --familien 7 [--aus O]
  python -m netz_sslp.ridge_online pruefen      # E3/E7 online gegen die gespeicherten A.F2-Merkmale
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import platform
import time
from pathlib import Path

import numpy as np

SSLP = Path(__file__).resolve().parents[1]
AUS = SSLP / "netz_sslp" / "ridge_online"
LAUF1 = "netz_sslp/ridge_daten/20261209-222232"
LAUF_AF2 = "netz_sslp/ridge_af2/20261210-135330"
E3N, E7N = ["e3_ab", "e3_auf"], ["e7_anstieg", "e7_gesamt", "e7_ncuts"]


def e_spalten(familien: str = "37") -> np.ndarray:
    from netz_sslp.ridge_merkmale_e import E_FAMILIE
    return np.flatnonzero(np.isin(E_FAMILIE, list(familien)))


# ---------------------------------------------------------------- E3 und E7 online
def e3(sz, x: np.ndarray, q0: float, sk: float) -> np.ndarray:
    """E3 Empfindlichkeit (m × 2): Q_LP(x̂ mit x_j = 0 bzw. 1) − Q_LP(x̂), slog(· sk); 0, wenn x_j schon dort liegt."""
    from netz_sslp.ridge_merkmale import slog
    m = len(x)
    ab, auf = np.zeros(m), np.zeros(m)
    for j in range(m):
        for wert, ziel in ((0.0, ab), (1.0, auf)):
            if abs(x[j] - wert) < 1e-9:
                continue
            x2 = x.copy()
            x2[j] = wert
            ziel[j] = sz.benders(x2)[0] - q0
    return np.column_stack([slog(ab * sk), slog(auf * sk)])


def e7(lb: dict[int, float], r: int, n_master: int, S: int, m: int) -> np.ndarray:
    """E7 Lage des Laufs (global, m × 3): LB-Anstieg der letzten Runde und seit Runde 1 relativ, Zeilen je Szenario.
    lb = {Runde: Masterwert am ersten Zustand der Runde}."""
    from netz_sslp.ridge_merkmale import slog
    lbr = lb[r]
    g = [slog((lbr - lb[r - 1]) / max(abs(lbr), 1.0)) if r - 1 in lb else 0.0,
         slog((lbr - lb[min(lb)]) / max(abs(lbr), 1.0)), np.log1p(n_master / S)]
    return np.tile(np.asarray(g, float), (m, 1))


def pruefen(n: int = 60) -> None:
    """E3/E7 mit `e3`/`e7` aus den Rohdaten von daten_v2 gegen die in A.F2 gespeicherten Spalten (gleiche Eingaben)."""
    from sslp_wirte.modell import Szenario, umgebung
    from vorversuch_netz.erfassung import instanz
    from netz_sslp.ridge_af2 import _e_laden
    from netz_sslp.ridge_daten import zustaende
    from netz_sslp.ridge_merkmale import skala
    from netz_sslp.ridge_merkmale_e import Verlauf
    E = _e_laden(SSLP / LAUF_AF2)
    sp = e_spalten("37")
    rng = np.random.default_rng(20261210)
    namen = sorted({k[0] for k in E})
    env, gr = umgebung(1), 0.0
    for name in namen:
        b, idx, _, _ = zustaende(name, None)
        inst, v = instanz(name), None
        v = Verlauf(inst, b)
        lb_alle = {t: float(b["master_wert"][v.erst[t]]) for t in v.erst}
        for i in rng.choice(idx, size=max(1, n // len(namen)), replace=False):
            i = int(i)
            s, r = int(b["s"][i]), int(b["runde"][i])
            x, th = np.asarray(b["x"][i], float), float(b["theta"][i])
            sz = Szenario(inst, s, env)
            q0 = sz.benders(x)[0]
            X = np.column_stack([e3(sz, x, q0, skala(inst.m, th)),
                                 e7({t: w for t, w in lb_alle.items() if t <= r}, r, int(b["n_master"][i]), inst.S,
                                    inst.m)])
            gr = max(gr, float(np.max(np.abs(X - E[(name, i)][:, sp]))))
    print(f"E3/E7 online gegen gespeichert: größte Abweichung {gr:.2e} ({n} Zustände, {len(namen)} Instanzen)")


# ---------------------------------------------------------------- Endmodell
def _zeilen_rls(familien: str):
    """(name, X Kern + E, u_c) je Zustand aus den RLS-Daten (daten_v2, Schritt 1 + A.F2)."""
    from netz_sslp.ridge_af2 import _e_laden
    from netz_sslp.ridge_merkmale_e import E_NAMEN
    from netz_sslp.ridge_zv import daten
    m1 = json.loads((SSLP / LAUF1 / "meta.json").read_text(encoding="utf-8"))
    zl = daten(dict(lauf1=LAUF1, instanzen=m1["instanzen"], je=None))
    E, sp = _e_laden(SSLP / LAUF_AF2), e_spalten(familien)
    assert [E_NAMEN[j] for j in sp] == _e_namen(familien)
    for z in zl:
        yield z["name"], np.column_stack([z["X"], E[(z["name"], z["i"])][:, sp]]), z["c"]


def _zeilen_nlrb(familien: str, lauf: Path):
    """Dasselbe aus den NLrb-Zuständen (`nlrb_daten`) mit Labels und E3/E7 aus `nlrb_labels`."""
    from netz_sslp.nlrb_labels import E_NAMEN, laden
    from netz_sslp.ridge_merkmale import skala, slog
    meta = json.loads((lauf / "meta.json").read_text(encoding="utf-8"))
    sp = [E_NAMEN.index(n) for n in _e_namen(familien)]
    for name in meta["instanzen"]:
        b = np.load(SSLP / meta["daten"] / name / "zustaende.npz")
        T = laden(lauf, name)
        for a, i in enumerate(T["idx"]):
            if T["fehler"][a]:
                continue
            i = int(i)
            sk = skala(len(T["lam_c"][a]), float(b["theta"][i]))
            yield name, np.column_stack([np.asarray(b["X"][i], float), T["E"][a][:, sp].astype(float)]), \
                slog(T["lam_c"][a] * sk)


def _e_namen(familien: str) -> list[str]:
    return (E3N if "3" in familien else []) + (E7N if "7" in familien else [])


def anpassen(familien: str = "37", quelle: str = "rls", lauf: Path | None = None, aus: Path | None = None) -> Path:
    """Endmodell Kern A–D + E-Familien, Ziel λ_c, quadratisch, α per 3-fold über die Instanzen (Faltungen des Plans).
    quelle "rls": Schritt 1 (daten_v2); "nlrb": `nlrb_labels`-Lauf `lauf` (nur NLrb-Daten, kein Mischen)."""
    from netz_sslp.ridge import ALPHAS, FALTEN, Ridge, Summen, faltung, form
    from netz_sslp.ridge_merkmale import NAMEN
    en = _e_namen(familien)
    zeilen = _zeilen_rls(familien) if quelle == "rls" else _zeilen_nlrb(familien, SSLP / lauf)
    S: dict[str, Summen] = {}
    u_max = 0.0
    for name, X, u in zeilen:
        assert X.shape[1] == len(NAMEN) + len(en) and np.all(np.isfinite(X)) and np.all(np.isfinite(u))
        X = form(X, "quad")
        S.setdefault(name, Summen(X.shape[1])).dazu(X, u)
        u_max = max(u_max, float(np.max(np.abs(u))))
    namen = sorted(S)
    falten = [f for f in FALTEN if any(faltung(n) == f for n in namen)]
    assert len(falten) >= 2, f"zu wenige Faltungen: {namen}"
    summe = lambda ns: sum((S[n] for n in ns[1:]), S[ns[0]])
    fehler = []
    for a in ALPHAS:
        se = 0.0
        for f in falten:
            r = Ridge(summe([n for n in namen if faltung(n) != f]), a)
            se += r.sse(summe([n for n in namen if faltung(n) == f]))
        fehler.append(se)
    k = int(np.argmin(fehler))
    alle = summe(namen)
    r = Ridge(alle, ALPHAS[k])
    assert np.all(np.isfinite(r.a)) and np.isfinite(r.b)
    ordner = SSLP / aus if aus else AUS / f"{dt.datetime.now():%Y%m%d-%H%M%S}_{quelle}_k{familien}"
    ordner.mkdir(parents=True, exist_ok=bool(aus))
    np.savez(ordner / "modell.npz", a=r.a, b=r.b, alpha=ALPHAS[k], u_max=u_max,
             namen=np.array(list(NAMEN) + en))
    info = dict(start=dt.datetime.now().isoformat(timespec="seconds"), quelle=quelle,
                daten=(dict(lauf1=LAUF1, lauf_af2=LAUF_AF2) if quelle == "rls" else dict(nlrb_labels=str(lauf))),
                instanzen=namen, falten=len(falten), merkmale=list(NAMEN) + en, modell="quad", ziel="lambda_c",
                alpha=ALPHAS[k], cv_sse={str(a): v for a, v in zip(ALPHAS, fehler)},
                cv_sigma=float(np.sqrt(fehler[k] / alle.n)), zeilen=int(alle.n), u_max=u_max,
                rechner=f"{platform.node()} ({platform.platform()})")
    (ordner / "meta.json").write_text(json.dumps(info, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"Endmodell {quelle} K{familien}: α {ALPHAS[k]} ({len(falten)}-fold über {len(namen)} Instanzen, "
          f"σ {info['cv_sigma']:.3f}), {alle.n} Zeilen, {len(r.a)} Spalten → {ordner}", flush=True)
    return ordner


# ---------------------------------------------------------------- Ridge-Vorschlag in NLrb
class RidgeVorschlag:
    """Aufrufbar wie `reihung.orakel_r.OrakelR`. `einhaengen()` vor `reihung_lag` aufrufen (Haken an
    Zustand.aufbauen und Master.werte, wie `nlrb_daten`)."""

    def __init__(self, inst, modell: Path):
        from sslp_wirte.modell import umgebung
        M = np.load(modell)
        self.a, self.b, self.u_max = np.asarray(M["a"], float), float(M["b"]), float(M["u_max"])
        from netz_sslp.ridge_merkmale import NAMEN
        nm = list(M["namen"])
        self.mit_e3, self.mit_e7 = "e3_ab" in nm, "e7_anstieg" in nm
        assert nm == list(NAMEN) + (E3N if self.mit_e3 else []) + (E7N if self.mit_e7 else [])
        self.inst, self.env = inst, umgebung(1)
        self.szen, self.szm = {}, {}
        self.z = None
        self.n_anker, self.master_wert = 0, float("nan")
        self.runde, self.lb = 0, {}
        self.aufrufe = self.vorschlaege = self.gekappt = 0
        self.zeit = 0.0

    def einhaengen(self) -> None:
        from sslp_wirte import benders
        alt = benders.Zustand.aufbauen.__func__
        selbst = self

        def aufbauen(cls, *ar, **kw):
            z = alt(cls, *ar, **kw)
            selbst.z = z
            werte = z.master.werte

            def werte_mit_anker():
                selbst.n_anker, selbst.master_wert = len(z.master.cuts), float(z.master.md.ObjVal)
                return werte()
            z.master.werte = werte_mit_anker
            return z

        benders.Zustand.aufbauen = classmethod(aufbauen)

    def merkmale(self, s: int, x: np.ndarray, th: float, lag: list) -> np.ndarray:
        from sslp_wirte.problem import merkmale_modul, szenario
        from netz_sslp.ridge_merkmale import skala
        mm = merkmale_modul(self.inst)                # SSLP: ridge_merkmale; CFL-S: cfls.merkmale (19.12.)
        lp_bei, merkmale, szenario_merkmale = mm.lp_bei, mm.merkmale, mm.szenario_merkmale
        prev = None
        for _, c in reversed(lag):
            if c[0] == s:
                prev = -np.asarray(c[3], float) / c[2]
                break
        andere = [-np.asarray(c[3], float) / c[2] for k, c in lag if k >= self.n_anker and c[0] != s]
        mit = np.mean(andere, 0) if andere else None
        sz = self.szen.get(s)
        if sz is None:
            sz = self.szen[s] = szenario(self.inst, s, self.env)
            self.szm[s] = szenario_merkmale(self.inst, s)
        lp = lp_bei(sz, x)
        X = [merkmale(self.inst, s, x, th, self.runde, lp, prev, mit, len(andere), self.szm[s])]
        if self.mit_e3:
            X.append(e3(sz, x, lp.wert, skala(self.inst.m, th)))
        if self.mit_e7:
            X.append(e7(self.lb, self.runde, self.n_anker, self.inst.S, self.inst.m))
        return np.column_stack(X)

    def __call__(self, aufgaben: list) -> dict:
        from netz_sslp.ridge import form
        from netz_sslp.ridge_merkmale import islog, skala
        t0 = time.time()
        self.aufrufe += 1
        if len(aufgaben) == self.inst.S:              # Erneuerung aller Vorschläge = neuer Durchlauf (wie Mitschreiber)
            self.runde += 1
            self.lb[self.runde] = self.master_wert
        if self.runde == 0:                            # vor der ersten Erneuerung (kommt im Wirt nicht vor)
            self.runde, self.lb[1] = 1, self.master_wert
        lag = [(k, c) for k, c in enumerate(self.z.master.cuts) if c[1] == 1]
        aus = {}
        for s, x, th, _hist, _start in aufgaben:
            ts = time.time()
            x = np.asarray(x, float)
            u = form(self.merkmale(s, x, float(th), lag), "quad") @ self.a + self.b
            self.gekappt += int(np.any(np.abs(u) > self.u_max))
            u = np.clip(u, -self.u_max, self.u_max)
            lam = islog(u) / skala(self.inst.m, float(th))
            pi = -lam
            self.vorschlaege += 1
            aus[s] = dict(s=s, pi=pi, pi_exakt=pi, h=None, milps=0, zeit=time.time() - ts, grund="ridge")
        self.zeit += time.time() - t0
        return aus

    def schliessen(self) -> None:
        pass


def lauf_nlrb(ordner: Path, a: dict) -> dict:
    """Ein NLrb-Lauf mit Ridge-Vorschlag (für `gesamtzeit.lauf`, Arm `reih_zent_b0.05_ridge`)."""
    from reihung.wirt import KonfigR, reihung_lag
    from sslp_wirte.daten import laden
    inst = laden(a["instanz"])
    k = KonfigR(**a["konfig"])
    assert k.vorschlag_uhr and k.orakel_sigma == 0.0
    v = RidgeVorschlag(inst, SSLP / a["modell"])
    v.einhaengen()
    t0 = time.time()
    erg = reihung_lag(inst, k, v, ausgabe=ordner / "ergebnis")
    info = dict(aufrufe=v.aufrufe, vorschlaege=v.vorschlaege, gekappt=v.gekappt, zeit_vorschlag=v.zeit,
                durchlaeufe=v.runde)
    (ordner / "vorschlag.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    print(f"Ridge-Vorschlag: {v.vorschlaege} Vorschläge in {v.aufrufe} Aufrufen, {v.zeit:.1f} s (auf der Wirtsuhr), "
          f"gekappt {v.gekappt}", flush=True)
    print(f"fertig: LB {erg['lb']}, Iterationen {erg['runden']}, Abbruch {erg['abbruch']}, Zeit {erg['zeit']:.0f} s, "
          f"Wandzeit {time.time() - t0:.0f} s", flush=True)
    return erg


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("modus", choices=["anpassen", "pruefen"])
    ap.add_argument("--familien", default="37", help="neue Familien zum Kern A–D, z. B. 37 oder 7")
    ap.add_argument("--quelle", choices=["rls", "nlrb"], default="rls")
    ap.add_argument("--lauf", type=Path, default=None, help="quelle nlrb: netz_sslp/nlrb_labels/<ordner>")
    ap.add_argument("--aus", type=Path, default=None, help="Zielordner relativ zu BDD3/SSLP")
    a = ap.parse_args()
    if a.modus == "anpassen":
        anpassen(a.familien, a.quelle, a.lauf, a.aus)
    else:
        pruefen()


if __name__ == "__main__":
    main()
