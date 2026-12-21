"""Datensatz für das Netz aus den Ankerdateien eines Laufs (P0.5 Schritt 3; Ablaufplan, Datenregel).

Ein Beispiel ist (Lagrange-Anker, Szenario) zum Vorhersagezeitpunkt (merkmale.py). Je Lauf (= Instanz-Block und
Wirt) eine Datei mit
    Beispiele:  xs (E x n x D, alle Gruppen), xg (E x G), lam_ref, lam_hat, label (Steigung des vom Wirt gewählten
                Cuts, Ziel a), q_lp, s, k, ord, y, hoehe_wirt (Höhe des gewählten Cuts am Anker), hoehe_sb
    Anker:      ord, n_cuts und Zielwert des erzeugenden Masters, theta, y_master
    Cuts:       alle Mastercuts des Laufs in Einfügereihenfolge (für den festen Master in Ziel c)
Datenregel: nur Anker, an denen mindestens ein Cut eingefügt wurde. Gewichte: jede Instanz zusammen 1, ihre
Blöcke zu gleichen Teilen (`gewichte`).
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from .cuts import Cut
from .data import split_block
from .erfassung import lade_anker
from .merkmale import eingaben, kopplung_fuer, spalten, zustaende_aus_lauf

VERSION = 1


def _anker_infos(run_dir: Path) -> tuple[dict, dict]:
    """Je Lagrange-Anker die Größen für Labels und Datenregel; dazu alle Cuts des Laufs."""
    infos, cuts = {}, {}
    for path in sorted((Path(run_dir) / "anker").glob("*.npz")):
        meta, a = lade_anker(path)
        if meta["phase"] == "LAGRANGE":
            szen = a["or_szenario"]
            h0 = np.full(len(a["sz_done"]), np.nan)
            for s in range(len(h0)):
                r = np.flatnonzero((szen == s) & (a["or_t"] == 0))
                if len(r) == 1:
                    h0[s] = a["or_hoehe"][r[0]]
            ma = meta.get("master") or {}
            obj = float(a["master_scalars"][1]) if "master_scalars" in a else np.nan
            infos[meta["anchor_id"]] = dict(
                ord=meta["ord"], eingefuegt="neu_cut_id" in a and len(a["neu_cut_id"]) > 0, cut_slope=a["cut_slope"],
                cut_value=a["cut_value"], hoehe_sb=h0, n_cuts=int(ma.get("n_cuts", -1)), master_obj=obj,
                theta=a["theta"], y_master=a["y_master"])
        if "neu_cut_id" in a:
            for i, cid in enumerate(a["neu_cut_id"]):
                cuts[int(cid)] = (int(a["neu_cut_szenario"][i]), str(a["neu_cut_kind"][i]),
                                  float(a["neu_cut_intercept"][i]), a["neu_cut_slope"][i])
    return infos, cuts


def beispiele_aus_lauf(run_dir: Path | str, inst, start: str | None = None) -> dict:
    """Alle Beispiele eines vollen Laufs (Datenregel angewandt) als Arrays plus `meta`."""
    run_dir = Path(run_dir)
    infos, cuts = _anker_infos(run_dir)
    kp = kopplung_fuer(inst)
    rows = [(aid, s, z) for aid, s, z in zustaende_aus_lauf(run_dir, inst, start) if infos[aid]["eingefuegt"]]
    n = inst.n
    E = len(rows)
    ts, gs = spalten()
    xs = np.zeros((E, n, len(ts)), np.float32)
    xg = np.zeros((E, len(gs)), np.float32)
    f = {k: np.zeros((E, n)) for k in ("lam_ref", "lam_hat", "label", "y")}
    g = {k: np.zeros(E) for k in ("q_lp", "hoehe_wirt", "hoehe_sb")}
    ints = {k: np.zeros(E, np.int32) for k in ("s", "k", "ord")}
    for e, (aid, s, z) in enumerate(rows):
        xs[e], xg[e] = eingaben(inst, z, kp)
        info = infos[aid]
        f["lam_ref"][e], f["lam_hat"][e], f["label"][e], f["y"][e] = z.lam_ref, z.lam_hat, info["cut_slope"][s], z.y
        g["q_lp"][e], g["hoehe_wirt"][e], g["hoehe_sb"][e] = z.q_lp, info["cut_value"][s], info["hoehe_sb"][s]
        ints["s"][e], ints["k"][e], ints["ord"][e] = s, z.k, info["ord"]
    anker = sorted(infos.values(), key=lambda i: i["ord"])
    C = (max(cuts) + 1) if cuts else 0
    assert sorted(cuts) == list(range(C)), "Cut-IDs nicht lückenlos"
    out = dict(xs=xs, xg=xg, **f, **g, **ints,
               anker_ord=np.array([i["ord"] for i in anker], np.int32),
               anker_n_cuts=np.array([i["n_cuts"] for i in anker], np.int32),
               anker_master_obj=np.array([i["master_obj"] for i in anker]),
               anker_eingefuegt=np.array([i["eingefuegt"] for i in anker]),
               anker_theta=np.array([i["theta"] for i in anker]).reshape(len(anker), inst.S),
               anker_y_master=np.array([i["y_master"] for i in anker]).reshape(len(anker), n),
               cut_szenario=np.array([cuts[c][0] for c in range(C)], np.int32),
               cut_art=np.array([cuts[c][1] for c in range(C)], dtype=str),
               cut_intercept=np.array([cuts[c][2] for c in range(C)]),
               cut_slope=np.array([cuts[c][3] for c in range(C)]).reshape(C, n))
    manifest = json.loads((run_dir / "manifest.json").read_text())
    out["meta"] = dict(version=VERSION, instanz=inst.instance_id, lauf=str(run_dir), start=start,
                       n=n, m=inst.m, S=inst.S, spalten_token=ts, spalten_global=gs,
                       model_sha256=manifest["data"].get("model_sha256") if manifest.get("data") else None)
    return out


def speichern(beispiele: dict, path: Path | str) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    arrays = {k: v for k, v in beispiele.items() if k != "meta"}
    arrays["meta"] = np.array(json.dumps(beispiele["meta"]))
    tmp = path.with_suffix(".tmp.npz")
    np.savez_compressed(tmp, **arrays)
    tmp.replace(path)
    return path


def laden(path: Path | str) -> dict:
    with np.load(path, allow_pickle=False) as f:
        out = {k: f[k] for k in f.files if k != "meta"}
        out["meta"] = json.loads(str(f["meta"]))
    return out


def auswahl_spalten(meta: dict, auswahl) -> tuple[np.ndarray, np.ndarray]:
    """Indizes der Token- und globalen Spalten für F plus die gewählten Spalten („Q:kosten2_mittel“)."""
    auswahl = set(auswahl)
    fehlt = auswahl - set(meta["spalten_token"]) - set(meta["spalten_global"])
    if fehlt:
        raise ValueError(f"unbekannte Spalten: {sorted(fehlt)}")
    rein = lambda c: c.startswith("F:") or c in auswahl                          # noqa: E731
    tok = [i for i, c in enumerate(meta["spalten_token"]) if rein(c)]
    glob = [i for i, c in enumerate(meta["spalten_global"]) if rein(c)]
    return np.array(tok, int), np.array(glob, int)


def gewichte(instanzen_je_datei: list[str], beispiele_je_datei: list[int]) -> list[float]:
    """Gewicht je Beispiel für jede Datei (Instanz-Block): jede Grundinstanz zusammen 1, ihre Blöcke zu gleichen
    Teilen, innerhalb eines Blocks gleich."""
    basis = [split_block(i)[0] for i in instanzen_je_datei]
    bloecke = {b: basis.count(b) for b in set(basis)}
    return [1.0 / (bloecke[b] * n) if n > 0 else 0.0 for b, n in zip(basis, beispiele_je_datei)]


def master_cuts(beispiele: dict, n_cuts: int) -> list[Cut]:
    """Die ersten n_cuts Mastercuts des Laufs als Cut-Objekte (fester Master für Ziel c)."""
    n = beispiele["cut_slope"].shape[1]
    return [Cut(scenario=int(beispiele["cut_szenario"][c]), kind=str(beispiele["cut_art"][c]),
                intercept=float(beispiele["cut_intercept"][c]), slope=beispiele["cut_slope"][c], anchor=np.zeros(n))
            for c in range(n_cuts)]


def master_zielwert(inst, beispiele: dict, i: int, cfg=None) -> float:
    """Zielwert des erzeugenden Masters von Anker i, neu aufgebaut aus den gespeicherten Cuts (Prüfung und Ziel c)."""
    from .models import Master, make_env
    from .results import Config

    cfg = cfg or Config()
    env, ma = make_env(cfg), None
    try:
        ma = Master(inst, env, cfg, binary=False, cuts=master_cuts(beispiele, int(beispiele["anker_n_cuts"][i])))
        ma.model.optimize()
        return float(ma.model.ObjVal)
    finally:
        if ma is not None:
            ma.dispose()
        env.dispose()


__all__ = ["beispiele_aus_lauf", "speichern", "laden", "auswahl_spalten", "gewichte", "master_cuts", "master_zielwert"]
