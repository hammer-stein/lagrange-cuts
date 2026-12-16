"""Nachtlauf 2 (16.12.2026, `netz_sslp/PLAN_NACHT2.md`, Abschnitt 4): überwachtes Training (Ziel λ*, MSE in slog) mit
Schutz gegen zu kurzes Training. Läuft in der torch-Umgebung; Netze, Daten und Prüfmaß aus `netz13_torch`.

Befund vorher: Das Netz-2-Endmodell wählte E* = 3, weil das Prüfmaß auf 3 Instanzen (in der Stichprobe) von Epoche zu
Epoche um ±15 % springt und Geduld 8 das Rauschminimum nahm. Neu:
- Prüfmenge PRUEF4 = je Größe eine Instanz (gen101, gen105, gen109, gen110), außerhalb der Lernmenge (8 Instanzen).
- Abbruch über das geglättete Prüfmaß (gleitendes Mittel über GLATT Epochen): frühestens nach MIN_EP Epochen, wenn das
  geglättete Maß GEDULD Epochen nicht gefallen ist; höchstens `--max` Epochen. E* = Epoche mit dem kleinsten
  geglätteten Maß.
- Lernrate fest (1e-3), keine Halbierung: weniger Parameter, und der Zwilling „alle“ kann gleichzeitig laufen.

Rollen (je Netz und Saat):
- pruef: lernt auf 8, prüft je Epoche auf PRUEF4; schreibt Verlauf (Trainingsverlust, Prüfmaß), das Modell bei E*
  (`<netz>_8_s<saat>.npz`, Start der λ-Köpfe in Durchgang 1) und die Stoppdatei `<netz>_s<saat>_stopp.json`.
- alle: lernt gleichzeitig auf allen 12 mit derselben Saat, hält jede Epoche fest und speichert, sobald die Stoppdatei
  da ist, den Stand nach E* Epochen (`<netz>_12_s<saat>.npz`, Endmodell).
- alt: die bisherige Regel (`netz13_torch`: 60 Epochen, Geduld 8, Prüfen auf 2 der 8 Lerninstanzen, neu lernen auf 8
  mit E*) auf derselben Lernmenge; Prüfmaß auf PRUEF4 = Bezug für Schranke T6.

Aufruf: python -m netz_sslp.nacht2_torch <lauf> <netz> <rolle> --saat s --daten <ordner mit daten.npz> [--threads 4]
        [--max 100]
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
import torch

from netz_sslp import netz13_torch as T
from netz_sslp.netz13_np import spalten

PRUEF4 = ("gen101", "gen105", "gen109", "gen110")
MIN_EP, GEDULD, GLATT, MAX_EP = 30, 25, 5, 100


def _mengen(D_):
    pruef_inst = [i for i, n in enumerate(D_.namen) if str(n).split("_")[0] in PRUEF4]
    assert len(pruef_inst) == len(PRUEF4), D_.namen
    alle = np.arange(len(D_.U))
    pruef = alle[np.isin(D_.inst, pruef_inst)]
    return alle[~np.isin(D_.inst, pruef_inst)], pruef, alle, pruef_inst


def _epoche(net, opt, D_, nm, E, netz, rng) -> float:
    """Eine Epoche; Rückgabe: mittlerer Trainingsverlust (gewichtet mit der Zahl der Anlagen)."""
    net.train()
    perm = rng.permutation(len(E))
    s, n = 0.0, 0.0
    for a in range(0, len(E), T.BATCH[netz]):
        teil = [E[j] for j in perm[a:a + T.BATCH[netz]]]
        p, fm = T._vorhersage(net, D_, nm, teil, netz)
        k = np.concatenate(teil) if netz in ("szen", "szen0") else np.asarray(teil)
        if netz in ("szen", "szen0"):
            p, fm = p[fm.sum(-1) > 0], fm[fm.sum(-1) > 0]
        loss = (((p - torch.from_numpy(D_.U[k])) ** 2) * fm).sum() / fm.sum()
        opt.zero_grad()
        loss.backward()
        opt.step()
        s += float(loss) * float(fm.sum())
        n += float(fm.sum())
    net.eval()
    return s / max(n, 1.0)


def _speichern(net, nm, D_, lern, pfad: Path) -> None:
    W = {k: v.detach().numpy().astype(np.float64) for k, v in net.state_dict().items()}
    W.update({k: np.asarray(v, np.float64) for k, v in nm.items()})
    W["meta_spalten"] = spalten(False, 31)
    W["meta_umax"] = np.float64(np.max(np.abs(D_.U[lern]) * D_.fm[lern]))
    tmp = pfad.with_suffix(".tmp.npz")
    np.savez(tmp, **W)
    tmp.replace(pfad)


def _vorhersagen(net, D_, nm, netz, pfad: Path) -> None:
    """Vorhersage aller Zustände (Gruppen = Aufrufe) für die Prüfung numpy gegen torch (T7)."""
    P = np.zeros_like(D_.U)
    with torch.no_grad():
        E = T.einheiten(D_, np.arange(len(D_.U)), netz)
        for a in range(0, len(E), 64):
            teil = E[a:a + 64]
            p, _ = T._vorhersage(net, D_, nm, teil, netz)
            for g, pg in zip(teil, p.numpy()):
                P[g] = pg[:len(g)]
    np.savez(pfad, P=P)


def glatt(v: list[float], w: int = GLATT) -> list[float]:
    return [float(np.mean(v[max(0, i - w + 1):i + 1])) for i in range(len(v))]


def pruef(lauf: Path, D_, netz: str, saat: int, max_ep: int) -> None:
    lern, pr, _, _ = _mengen(D_)
    nf = D_.F.shape[2]
    torch.manual_seed(saat)
    rng = np.random.default_rng(saat)
    net = T._modell(netz, nf)
    opt = torch.optim.Adam(net.parameters(), lr=T.LR, weight_decay=T.WD)
    nm = D_.normierung(lern)
    E = T.einheiten(D_, lern, netz)
    v0 = T._pruefmass(net, D_, nm, pr, netz)
    zug, val, bester, beste_ep, zustand, grund = [], [], np.inf, 0, None, "max"
    log = lauf / "modelle" / f"{netz}_s{saat}_pruef.jsonl"
    for ep in range(1, max_ep + 1):
        t0 = time.time()
        zug.append(_epoche(net, opt, D_, nm, E, netz, rng))
        val.append(T._pruefmass(net, D_, nm, pr, netz))
        g = glatt(val)[-1]
        if g < bester - 1e-6:
            bester, beste_ep, zustand = g, ep, {k: v.clone() for k, v in net.state_dict().items()}
        with open(log, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(dict(ep=ep, zug=zug[-1], val=val[-1], glatt=g, s=round(time.time() - t0, 1))) + "\n")
        if ep >= MIN_EP and ep - beste_ep >= GEDULD:
            grund = "geduld"
            break
    net.load_state_dict(zustand)
    net.eval()
    _speichern(net, nm, D_, lern, lauf / "modelle" / f"{netz}_8_s{saat}.npz")
    info = dict(netz=netz, saat=saat, rolle="pruef", e_stern=beste_ep, epochen=len(val), grund=grund, max=max_ep,
                val0=v0, val=val, zug=zug, glatt=glatt(val), val_e_stern=val[beste_ep - 1],
                glatt_e_stern=bester, pruef=list(PRUEF4))
    T_ = lauf / "modelle" / f"{netz}_s{saat}_stopp.json"
    tmp = T_.with_suffix(".tmp")
    tmp.write_text(json.dumps(info, indent=1), encoding="utf-8")
    tmp.replace(T_)
    print(f"{netz} s{saat} pruef: E* {beste_ep} von {len(val)} ({grund}), geglättet {bester:.4f}", flush=True)


def alle(lauf: Path, D_, netz: str, saat: int, max_ep: int) -> None:
    _, _, alle_k, _ = _mengen(D_)
    nf = D_.F.shape[2]
    torch.manual_seed(saat)
    rng = np.random.default_rng(saat)
    net = T._modell(netz, nf)
    opt = torch.optim.Adam(net.parameters(), lr=T.LR, weight_decay=T.WD)
    nm = D_.normierung(alle_k)
    E = T.einheiten(D_, alle_k, netz)
    stopp = lauf / "modelle" / f"{netz}_s{saat}_stopp.json"
    log = lauf / "modelle" / f"{netz}_s{saat}_alle.jsonl"
    staende, zug, ep, gewartet = {}, [], 0, 0.0
    while True:
        e_stern = json.loads(stopp.read_text(encoding="utf-8"))["e_stern"] if stopp.exists() else None
        if e_stern is not None and ep >= e_stern:
            break
        if ep >= 2 * max_ep:                         # Sicherung: der Prüfzwilling ist ausgefallen
            raise RuntimeError(f"{netz} s{saat}: keine Stoppdatei nach {ep} Epochen")
        if e_stern is None and ep >= max_ep:          # Höchstzahl erreicht: auf die Stoppdatei warten
            if gewartet > 7200:
                raise RuntimeError(f"{netz} s{saat}: keine Stoppdatei 2 h nach Epoche {ep}")
            time.sleep(10)
            gewartet += 10
            continue
        ep += 1
        zug.append(_epoche(net, opt, D_, nm, E, netz, rng))
        staende[ep] = {k: v.clone() for k, v in net.state_dict().items()}
        with open(log, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(dict(ep=ep, zug=zug[-1])) + "\n")
    net.load_state_dict(staende[e_stern])
    net.eval()
    _speichern(net, nm, D_, alle_k, lauf / "modelle" / f"{netz}_12_s{saat}.npz")
    (lauf / "vorhersagen").mkdir(exist_ok=True)
    _vorhersagen(net, D_, nm, netz, lauf / "vorhersagen" / f"{netz}_12_s{saat}.npz")
    info = dict(netz=netz, saat=saat, rolle="alle", e_stern=e_stern, epochen_gelaufen=ep, zug=zug)
    (lauf / "modelle" / f"{netz}_12_s{saat}.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    print(f"{netz} s{saat} alle: Stand nach {e_stern} Epochen gespeichert ({ep} gelaufen)", flush=True)


def alt(lauf: Path, D_, netz: str, saat: int) -> None:
    """Bisherige Regel auf den 8 Lerninstanzen; Prüfmaß auf PRUEF4."""
    lern, pr, _, _ = _mengen(D_)
    nf = D_.F.shape[2]
    li = sorted(set(D_.inst[lern].tolist()), key=lambda i: D_.namen[i])
    innen = [i for k, i in enumerate(li) if k % 4 == 0]
    lern6, pruef2 = lern[~np.isin(D_.inst[lern], innen)], lern[np.isin(D_.inst[lern], innen)]
    _, e_stern, verlauf = T._lernen(D_, netz, nf, D_.normierung(lern6), lern6, pruef2, T.EPOCHEN, saat)
    nm = D_.normierung(lern)
    net, _, _ = T._lernen(D_, netz, nf, nm, lern, None, max(e_stern, 1), saat)
    v = T._pruefmass(net, D_, nm, pr, netz)
    _speichern(net, nm, D_, lern, lauf / "modelle" / f"{netz}_alt8.npz")
    info = dict(netz=netz, saat=saat, rolle="alt", e_stern=e_stern, verlauf_innen=verlauf, val_pruef4=v)
    (lauf / "modelle" / f"{netz}_alt8.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    print(f"{netz} alt: E* {e_stern}, Prüfmaß auf PRUEF4 {v:.4f}", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lauf", type=Path)
    ap.add_argument("netz", choices=["gnn", "szen", "szen0"])
    ap.add_argument("rolle", choices=["pruef", "alle", "alt"])
    ap.add_argument("--saat", type=int, default=1)
    ap.add_argument("--daten", type=Path, required=True)
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--max", type=int, default=MAX_EP)
    ap.add_argument("--rauch", type=int, default=0, help="nur Rauchtest: MIN_EP, GEDULD und Altregel-Epochen kürzen")
    a = ap.parse_args()
    global MIN_EP, GEDULD
    if a.rauch:
        MIN_EP, GEDULD, T.EPOCHEN = a.rauch, a.rauch, a.rauch
    torch.set_num_threads(a.threads)
    lauf = a.lauf.resolve()
    (lauf / "modelle").mkdir(exist_ok=True)
    D_ = T.Daten(a.daten.resolve(), a.netz, 0, False)
    {"pruef": lambda: pruef(lauf, D_, a.netz, a.saat, a.max), "alle": lambda: alle(lauf, D_, a.netz, a.saat, a.max),
     "alt": lambda: alt(lauf, D_, a.netz, a.saat)}[a.rolle]()


if __name__ == "__main__":
    main()
