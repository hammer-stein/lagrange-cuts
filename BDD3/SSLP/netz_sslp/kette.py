"""Problemneutrale Trainingskette für NLrb Bauform C (22.12.2026).

Eine Fassung der SSLP-Kette für alle Probleme hinter dem Problem-Adapter `sslp_wirte.problem` (SSLP, CFL-S, SNIP,
FMCND, SMRCSP). Bisher hatte jedes Problempaket eine eigene Kopie; die Kopien wichen in Startmodell, Nachschärfen,
Modellwahl und Zwillingsprüfung voneinander und von SSLP ab. Hier gelten durchgehend die Regeln des SSLP-Bauform-Laufs
(`bauform.py`, Lauf `nacht/20261217-182012_BF`), nichts davon wird je Problem getunt:

1. `erfassen`: je Lerninstanz ein NLrb-Pfad mit Mitschreiben (`nlrb_daten job`, Arm `reih_zent_b0.05_s0.1`, Wirt bis
   zum eigenen Ende, Standard 3.600 s Wirtsuhr wie SSLP), λ* und h* aus dem Orakel je Zustand.
2. `bezugspunkt`: Bezugspunkt y* mit exaktem Rekurs h je Szenario für `hoehe` (Quelle von y* je Problem: EF, B&C).
3. `packen`: `daten.npz` im SSLP-Format: F = 26 Merkmale + 2 Nullspalten (E3, seit 14.12. verworfen) + E7 (3);
   U = slog(λ*·sk); Zustände ohne endliches Label fallen weg (wie `fehler` in den SSLP-Labels).
4. `trainieren`: `nacht_t.vorbereiten` (Punkte, Cache), u-Kappe min(8, max|U|) je Durchgang (SSLP: min(8, u_max des
   überwachten Modells); dessen u_max ist max|U| der Lernmenge), Nachschärfen 913 je Training (Wert des Bauform-Laufs),
   `daten_h`, Zwilling (hart), Köpfe Bauform C (`U-B05`, `szen0`) mit Saaten 1–3, Prüfung T1–T7 und Modellwahl wie
   `bauform.modelle`: Durchgang 2 (alle Lerninstanzen), wenn T2 und T7 halten, sonst Durchgang 1.

Ergebnis `modelle.json` im Suite-Ordner: {"1": {"modell": …, "netz_art": "szen0", "durchgang": 2}, …}.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

SSLP = Path(__file__).resolve().parents[1]
if str(SSLP) not in sys.path:
    sys.path.insert(0, str(SSLP))

ZEIT_PFAD = 3600.0          # Wirtsuhr je Lernpfad (nlrb_daten, SSLP-Standard)
NACHSCHAERFEN = 913         # je Training und Runde (Bauform-Lauf, aus dem T-Lauf übernommen)
SAATEN = (1, 2, 3)
VARIANTE = "C"              # Bauform C: U-B05, szen0 (ohne Attention, ohne Verlauf)


def _json(pfad: Path, obj) -> None:
    tmp = pfad.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, indent=1, ensure_ascii=False, default=float), encoding="utf-8")
    os.replace(tmp, pfad)


def umgebung_setzen(quelle: Path, optima: Path, valid: tuple[str, ...]) -> None:
    """Datenorte für `hoehe`/`hoehe_torch` (auch in deren Unterprozessen)."""
    os.environ.update(NLRB_TRAIN_DATA=str(Path(quelle).resolve()), NLRB_TRAIN_OPT=str(Path(optima).resolve()),
                      NLRB_TRAIN_VALID=",".join(valid), PYTHONUTF8="1")


# ---------------------------------------------------------------- 1. Lernpfade
def erfassen(quelle: Path, namen: list[str], parallel: int, zeit: float = ZEIT_PFAD, python: str | None = None,
             env: dict | None = None, konfig: dict | None = None, leer_ok: bool = False,
             orakel_ersatz: bool = False, orakel_pool: int = 1) -> list[str]:
    """Je Instanz `quelle/<name>/zustaende.npz` (fertig.json als Marke; vorhandene werden übersprungen).
    `leer_ok` (Paket C ab 26.12.2026): Ein Lernpfad, der auch im zweiten Versuch keinen Zustand liefert (FMCND: das
    innere Modell braucht mehr als die Wirtsuhr), wird mit `leer.json` markiert und übersprungen statt die Kette
    anzuhalten. Rückgabe: die leeren Lernpfade.
    Pause (27.12.2026): Steht in `NLRB_DATEN_PAUSE` ein Pfad und existiert die Datei, startet kein neuer Lernpfad, ein
    abgebrochener bekommt weder einen zweiten Versuch noch `leer.json`; Teil 2 setzt die Aufnahme später fort.
    `konfig`: Wirtsparameter des Lernpfads, die vom Standard abweichen (K, δ von RLS* des Problems); der Lernpfad
    läuft mit denselben K und δ wie NLrb online (FMCND, CFL-S: RLS* = R2 mit K = 20; 24.12.2026).
    `orakel_ersatz` (30.12.2026, CFL-S und FMCND): Lernpfad mit dem Orakel des Orakel-Arms (skalenfreie Suche, Ersatzweg);
    steht dann als `orakel_ersatz: true` im Auftrag. Ein fertiger Lernpfad ohne diesen Eintrag passt nicht mehr und hält
    die Kette an (alte Lerndaten nicht mischen).
    `orakel_pool`: Orakel-Prozesse je Lernpfad, nur Ausführung: Die λ* bleiben gleich, der Pfad kommt in derselben
    Wandzeit weiter (30.12.2026, CFL-S: dort endet er sonst früh an der Wandgrenze)."""
    def einzeln(name: str) -> None:
        job = quelle / name
        job.mkdir(parents=True, exist_ok=True)
        auftrag = dict(instanz=name, zeit=zeit, orakel_pool=orakel_pool, **({"konfig": konfig} if konfig else {}),
                       **({"orakel_ersatz": True} if orakel_ersatz else {}))
        fertig = (job / "fertig.json").exists() and (job / "zustaende.npz").exists()
        if fertig or (leer_ok and (job / "leer.json").exists()):
            alt = json.loads((job / "auftrag.json").read_text(encoding="utf-8"))
            if alt != json.loads(json.dumps(auftrag)):
                raise RuntimeError(f"{name}: fertiger Lernpfad mit anderem Auftrag ({alt})")
            return
        if pausiert():
            return
        _json(job / "auftrag.json", auftrag)
        for versuch in (1, 2):                   # ein zweiter Versuch bei Absturz (Orakel-Cache: setzt fort)
            with (job / "stdout.log").open("a", encoding="utf-8") as log:
                if versuch == 2:
                    log.write("\n=== zweiter Versuch nach Absturz ===\n")
                    log.flush()
                r = subprocess.run([python or sys.executable, "-m", "netz_sslp.nlrb_daten", "job", str(job)],
                                   cwd=SSLP, stdout=log, stderr=subprocess.STDOUT,
                                   env=dict(env or os.environ, PYTHONUNBUFFERED="1"))
            if r.returncode == 0 or pausiert():
                break
        if pausiert():                           # angehalten (Teil 1 zu Ende): kein leer.json, Teil 2 setzt fort
            return
        if r.returncode or not (job / "zustaende.npz").is_file():
            if leer_ok:
                _json(job / "leer.json", dict(rueckgabe=r.returncode, log=str(job / "stdout.log")))
                return
            raise RuntimeError(f"{name}: Lernpfad ohne Zustände (Rückgabe {r.returncode}, {job / 'stdout.log'})")

    quelle.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max(1, parallel)) as pool:
        list(pool.map(einzeln, namen))
    if pausiert():
        raise RuntimeError("Lerndatenaufnahme angehalten (Pausenmarke, Teil 1 zu Ende)")
    return [n for n in namen if (quelle / n / "leer.json").exists() and not (quelle / n / "zustaende.npz").exists()]


def pausiert() -> bool:
    """Pausenmarke der Lerndatenaufnahme (Teil 1 von Paket C, `netz_sslp.paket_c.teil1`)."""
    marke = os.environ.get("NLRB_DATEN_PAUSE")
    return bool(marke) and Path(marke).exists()


# ---------------------------------------------------------------- 2. Bezugspunkt
def bezugspunkt(pfad: Path, inst, y) -> np.ndarray:
    """y* und exakter Rekurs h_s(y*) über den Problem-Adapter; schreibt `pfad` (x, idx, h) für `hoehe.ystern`."""
    import gurobipy as gp
    from sslp_wirte.modell import umgebung
    from sslp_wirte.problem import szenario
    y = np.rint(np.asarray(y, float))
    env = umgebung(1)
    h = []
    try:
        for s in range(inst.S):
            sz = szenario(inst, s, env)
            h.append(float(sz.rekurs_exakt(y)))
            for md in vars(sz).values():
                if isinstance(md, gp.Model):
                    md.dispose()
    finally:
        env.dispose()
    h = np.asarray(h)
    if not np.isfinite(h).all():
        raise RuntimeError(f"{inst.name}: Bezugspunkt ohne endlichen Rekurs")
    pfad.parent.mkdir(parents=True, exist_ok=True)
    tmp = pfad.with_name(pfad.stem + ".tmp.npz")
    np.savez(tmp, x=y[None, :], idx=np.arange(inst.S), h=h)
    os.replace(tmp, pfad)
    return h


# ---------------------------------------------------------------- 3. Lerndaten
def packen(quelle: Path, namen: list[str], ziel: Path) -> dict:
    """`ziel/daten.npz` aus den Lernpfaden; gibt Kennzahlen je Instanz zurück (Zustände, verworfen, |U|)."""
    from netz_sslp.ridge_merkmale import skala, slog
    from netz_sslp.ridge_online import e7
    teile, info = [], {}
    roh = {}
    for name in namen:
        with np.load(quelle / name / "zustaende.npz") as b:
            if not bool(b["fertig"]):
                raise RuntimeError(f"{name}: unvollständiger Lernpfad")
            roh[name] = {k: b[k] for k in ("x", "s", "runde", "n_master", "theta", "master_wert", "X", "lam_stern",
                                           "h_stern", "m", "S")}
    M = max(int(r["m"]) for r in roh.values())
    for ii, name in enumerate(namen):
        b = roh[name]
        m, S = int(b["m"]), int(b["S"])
        lb: dict[int, float] = {}
        for r, w in zip(b["runde"], b["master_wert"]):
            lb.setdefault(int(r), float(w))
        ok = np.flatnonzero(np.isfinite(b["lam_stern"]).all(axis=1) & np.isfinite(b["h_stern"])
                            & np.isfinite(b["X"]).all(axis=(1, 2)))
        info[name] = dict(zustaende=int(len(b["s"])), verworfen=int(len(b["s"]) - len(ok)), m=m, S=S)
        if not len(ok):
            raise RuntimeError(f"{name}: keine Zustände mit endlichem Label")
        sk = np.array([skala(m, float(b["theta"][i])) for i in ok])
        F = np.zeros((len(ok), M, 31), np.float32)
        F[:, :m, :26] = b["X"][ok]
        F[:, :m, 28:31] = [e7(lb, int(b["runde"][i]), int(b["n_master"][i]), S, m) for i in ok]
        pad = lambda v: np.pad(np.asarray(v, float), ((0, 0), (0, M - m)))
        U = slog(b["lam_stern"][ok] * sk[:, None])
        info[name].update(u_absmax=float(np.abs(U).max()), u_null=float(np.mean(np.abs(U) < 1e-9)))
        teile.append(dict(F=F, U=pad(U), x=pad(b["x"][ok]), m=np.full(len(ok), m), inst=np.full(len(ok), ii),
                          s=b["s"][ok], runde=b["runde"][ok], n_master=b["n_master"][ok], theta=b["theta"][ok],
                          sk=sk, idx=ok))
    A = {k: np.concatenate([t[k] for t in teile]) for k in teile[0]}
    for k in ("F", "U", "x", "sk"):
        if not np.isfinite(A[k]).all():
            raise RuntimeError(f"Lerndaten: nicht endliche Werte in {k}")
    _, grp = np.unique(np.column_stack([A["inst"], A["runde"], A["n_master"]]), axis=0, return_inverse=True)
    ziel.mkdir(parents=True, exist_ok=True)
    n = len(namen)
    # Der gemeinsame Loader erwartet die Graphfelder des GNN; Bauform C (szen0) nutzt sie nicht.
    tmp = ziel / "daten.tmp.npz"
    np.savez(tmp, **A, grp=grp.reshape(-1), namen=np.asarray(namen), faltung=np.arange(n) % 3,
             E=np.zeros((n, 0, M, 2), np.float32), C=np.zeros((n, 0, 0, 3), np.float32), n_kunden=np.zeros(n, int))
    os.replace(tmp, ziel / "daten.npz")
    info["_gesamt"] = dict(zustaende=int(len(A["U"])), instanzen=n, M=M)
    _json(ziel / "packen.json", info)
    return info


# ---------------------------------------------------------------- 4. Training
def trainieren(suite: Path, daten: Path, valid: tuple[str, ...], label: str, torch_python: str, parallel: int,
               threads: int = 1, rauch: bool = False) -> dict:
    """Bauform C mit Saaten 1–3 (Rauch: eine Runde, eine Epoche, Saat 1). Läuft im Ordner `suite/training_<label>`;
    ein Wiederanlauf setzt den dort vermerkten Lauf fort. Gibt die Modelle je Saat zurück (auch `suite/modelle.json`)."""
    from netz_sslp import bauform as bf
    from netz_sslp import nacht_t as nt
    subprocess.run([torch_python, "-c", "import torch, numpy"], check=True)
    marke = suite / "training_lauf.json"
    if marke.exists():
        lauf = Path(json.loads(marke.read_text(encoding="utf-8"))["pfad"])
    else:
        nt.NACHT = suite
        lauf = nt.vorbereiten(daten, f"{label}_C", parallel)
        (lauf / "online").mkdir(exist_ok=True)
        meta = nt._meta(lauf)
        namen = [str(n) for n in np.load(daten / "daten.npz")["namen"]]
        with np.load(daten / "daten.npz") as d:
            lern = ~np.isin(d["inst"], [namen.index(n) for n in valid])
            kappen = {"-1": min(8.0, float(np.abs(d["U"][lern]).max())), "-2": min(8.0, float(np.abs(d["U"]).max()))}
        start = {}
        for f, kappe in kappen.items():
            np.savez(lauf / f"kappe_F{f}.npz", meta_umax=np.float64(kappe))
            start[f] = str(lauf / f"kappe_F{f}.npz")
        meta.update(start=start, nachschaerfen=NACHSCHAERFEN, variante=VARIANTE, saaten=list(SAATEN),
                    valid=list(valid), kette="netz_sslp/kette.py")
        nt._json(lauf / "meta.json", meta)
        _json(marke, dict(pfad=str(lauf)))
    nt.daten_h(lauf)
    if not bf.zwilling(lauf)["ok"]:
        raise RuntimeError("Zwilling: Online-Eingaben weichen von den Lerndaten ab")
    kurz = dict(r_min=1, r_max=1, r_verl=1, epochen=1, scharf=8) if rauch else {}
    saaten = (1,) if rauch else SAATEN
    bf.koepfe(lauf, torch_python, parallel, threads, varianten=[VARIANTE], saaten=saaten, **kurz)
    pruefung = bf.pruefe_koepfe(lauf)
    modelle = {}
    for saat in saaten:
        k = pruefung[f"{VARIANTE}{saat}"]
        if not k["T7"]:
            raise RuntimeError(f"Saat {saat}: T7 (numpy = torch) verfehlt")
        f = -2 if k["hart_ok"] else -1
        modelle[str(saat)] = dict(modell=str(lauf / "modelle" / f"{bf._kopf(VARIANTE, saat, f)}.npz"),
                                  netz_art=bf.VARIANTEN[VARIANTE][1], durchgang=2 if f == -2 else 1,
                                  T1=k["T1"], T2=k["T2"], T3=k["T3"], T7=k["T7"])
    _json(suite / "modelle.json", modelle)
    return modelle


def kette(suite: Path, namen: list[str], valid: tuple[str, ...], optimum, label: str, torch_python: str,
          parallel: int, threads: int = 1, zeit: float = ZEIT_PFAD, rauch: bool = False, konfig: dict | None = None,
          vor_training=None, nur_daten: bool = False, leer_ok: bool = False, orakel_ersatz: bool = False,
          orakel_pool: int = 1) -> dict:
    """Alles in einem: `optimum(name) -> (inst, y*)` liefert den Bezugspunkt je Lerninstanz (problemeigen).
    `konfig` geht an `erfassen`; `vor_training()` läuft nach `packen` und vor dem Training (z. B. ein Tor, das mit
    einer Ausnahme anhält). Paket C ab 26.12.2026 zweigeteilt: `nur_daten` endet nach dem Packen (Teil 1) und gibt
    dict(daten, namen, leer) zurück; `leer_ok` siehe `erfassen` (leere Lernpfade fallen aus der Lernmenge, Prüfinstanzen
    dürfen nicht leer sein)."""
    suite = Path(suite).resolve()
    quelle, optima, daten = suite / "L_pfade", suite / "L_optima", suite / "L_daten"
    if not set(valid) <= set(namen):
        raise ValueError(f"Prüfinstanzen {sorted(set(valid) - set(namen))} nicht in der Lernmenge")
    umgebung_setzen(quelle, optima, valid)
    leer = erfassen(quelle, namen, parallel, zeit, konfig=konfig, leer_ok=leer_ok, orakel_ersatz=orakel_ersatz,
                    orakel_pool=orakel_pool)
    if set(leer) & set(valid):
        raise RuntimeError(f"Prüfinstanzen ohne Lernpfad: {sorted(set(leer) & set(valid))}")
    namen = [n for n in namen if n not in leer]
    for name in namen:
        if not (optima / f"{name}.npz").exists():
            inst, y = optimum(name)
            bezugspunkt(optima / f"{name}.npz", inst, y)
    packen(quelle, namen, daten)
    if nur_daten:
        return dict(daten=str(daten), namen=namen, leer=leer)
    if vor_training is not None:
        vor_training()
    return trainieren(suite, daten, valid, label, torch_python, parallel, threads, rauch)
