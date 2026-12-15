"""Nachtlauf Block Q (15.12.2026, `netz_sslp/NACHTLAUF_PLAN.md`, concept.md §3, Bauform a): Bringen Randwerte Δ_j als
Eingabe etwas, und ist Q_s lernbar (Q̂), auch in Differenzen? Läuft im Ordner des T-Laufs (Punkte, Cache, Stichprobe,
Leitmaß aus Block M).

**Q1 (Tor):** exaktes Δ_j = Q_s(ȳ mit Anlage j umgekippt) − Q_s(ȳ) am gerundeten Anker ȳ = round(ŷ) (die Anker sind
fast immer fraktional, dort ist Δ_j nicht definiert; ȳ ist der nächste ganzzahlige Punkt), dazu die Lücke Q_s(ȳ) − θ̂.
Zustände: alle (ein Rekurs-MILP dauert etwa 5 ms, zusammen rund 820.000 MILPs).
Test: Ridge Kern + E7 (wie Kern-Ridge) gegen dieselbe Ridge plus slog(Δ_j·sk) und slog(Lücke·sk), beide auf denselben
Zuständen je Faltung trainiert, exakt bewertet auf der Stichprobe. **Regel Q:** Q2 nur, wenn Δ_j das Leitmaß um ≥ 5 %
verbessert (spät, gegen Kern-Ridge derselben Zustände).

**Q2:** Q̂_i(s, y) je Instanz (MLP, Eingabe y und Szenario als one-hot, `nacht_q_torch.py`) auf den Paaren (s, z, Q) des
Caches (MILP-Lösungen der Bahn und der Nachschärfung aus T; obere Schranken, je (s, z) die kleinste). Gemessen:
- Fehler von Q̂ auf den exakten Paaren aus Q1 (Q_s und Δ_j; relativ zur Streuung);
- Ridge Kern + Δ̂_j(ŷ) und Lücke aus Q̂ am fraktionalen Anker (Ersatz für E3, concept.md §3);
- Typ 7: Steigung ∇Q̂_s(ŷ) einmal als Merkmal (Ridge Kern + ∇), einmal als Startrichtung λ = ∇Q̂_s(ŷ) (Arm „grad“).
Alle Ridges auf allen Lernzuständen je Faltung, Bezug Kern-Ridge derselben Daten.

Aufruf (aus BDD3/SSLP, .venv-g10; Q̂ in .venv-torch):
  python -m netz_sslp.nacht_q q1 <T-lauf> [--prozesse 16]
  python -m netz_sslp.nacht_q q2 <T-lauf> --torch-python <py> [--erzwingen]
  python -m netz_sslp.nacht_q bericht <T-lauf>
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np

SSLP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SSLP))

from netz_sslp import hoehe as H  # noqa: E402
from netz_sslp import nacht_t as NT  # noqa: E402

N_JE_INST = int(os.environ.get("NACHT_Q_N", "0"))              # 0 = alle Zustände; Umgebungsvariablen nur für Rauchtests
MAX_BEW = int(os.environ.get("NACHT_Q_MAX_BEW", "0"))
KERN = None          # Spalten Kern A–D + E7 (ohne E3), wie Netz 2 und Kern-Ridge


def _stichprobe(d: dict) -> np.ndarray:
    k = NT.stichprobe(d)
    if MAX_BEW:
        k = np.sort(np.random.default_rng(3).choice(k, min(MAX_BEW, len(k)), replace=False))
    return k


def _kern():
    from netz_sslp.netz13_np import spalten
    return spalten(False, 31)


def slog(v):
    return np.sign(v) * np.log1p(np.abs(v))


# ---------------------------------------------------------------- Q1
def _q1_job(job):
    name, ks, idx, ms = job
    b = H.zustaende(name)
    Q0, D = np.full(len(ks), np.nan), np.full((len(ks), 50), np.nan)
    for a, (i, m) in enumerate(zip(idx, ms)):
        s = int(b["s"][i])
        sz = H.szenario(name, s)
        y = np.rint(np.asarray(b["x"][i], float)[:m])
        q0 = sz.rekurs_exakt(y, H.MILP_LIMIT)
        Q0[a] = q0
        for j in range(m):
            y2 = y.copy()
            y2[j] = 1 - y2[j]
            D[a, j] = sz.rekurs_exakt(y2, H.MILP_LIMIT) - q0
    return ks, Q0, D


def q1(lauf: Path, prozesse: int) -> None:
    d = NT._daten(lauf)
    namen = [str(n) for n in d["namen"]]
    rng = np.random.default_rng(11)
    k_bew = set(_stichprobe(d).tolist())
    wahl = []
    for ii in range(len(namen)):
        k = np.flatnonzero(d["inst"] == ii)
        w = np.where(d["runde"][k] >= 4, 2.0, 1.0)
        wahl += list(rng.choice(k, min(N_JE_INST, len(k)), replace=False, p=w / w.sum())) if N_JE_INST else list(k)
    k = np.asarray(sorted(set(wahl) | k_bew))
    jobs = []
    for ii, n in enumerate(namen):
        kk = k[d["inst"][k] == ii]
        for teil in np.array_split(kk, max(1, len(kk) // 25)):
            jobs.append((n, teil, d["idx"][teil], d["m"][teil].astype(int)))
    t0 = time.time()
    Q0, D = np.full(len(d["inst"]), np.nan), np.full((len(d["inst"]), d["U"].shape[1]), np.nan)
    with ProcessPoolExecutor(prozesse) as ex:
        for ks, q, dd in ex.map(_q1_job, jobs):
            Q0[ks], D[ks] = q, dd[:, :D.shape[1]]
    np.savez(lauf / "q1.npz", k=k, Q0=Q0, D=D)
    print(f"Q1: {len(k)} Zustände, {int(np.isfinite(D).sum()) + len(k)} MILPs, {time.time() - t0:.0f} s", flush=True)


# ---------------------------------------------------------------- Ridge mit Zusatzspalten
def _ridge_falten(F: np.ndarray, U: np.ndarray, m: np.ndarray, inst: np.ndarray, fal: np.ndarray,
                  lern: np.ndarray) -> dict:
    """Quadratische Ridge je Faltung auf den Zuständen `lern` (Indizes), α per Kreuzvalidierung über die Lernfaltungen.
    Rückgabe {f: dict(a, b, u_max)}."""
    from netz_sslp.ridge import ALPHAS, Ridge, Summen, form
    S, umax = {}, {}
    for k in lern:
        ii = int(inst[k])
        X = form(F[k, :m[k]].astype(float), "quad")
        if ii not in S:
            S[ii], umax[ii] = Summen(X.shape[1]), 0.0
        S[ii].dazu(X, U[k, :m[k]])
        umax[ii] = max(umax[ii], float(np.abs(U[k, :m[k]]).max()))
    summe = lambda ns: sum((S[n] for n in ns[1:]), S[ns[0]])
    aus = {}
    for f in NT.FALTEN:
        ler = [ii for ii in S if fal[ii] != f]
        gs = sorted({int(fal[ii]) for ii in ler})
        se = [sum(Ridge(summe([n for n in ler if fal[n] != g]), a).sse(summe([n for n in ler if fal[n] == g]))
                  for g in gs) for a in ALPHAS]
        r = Ridge(summe(ler), ALPHAS[int(np.argmin(se))])
        aus[f] = dict(a=r.a, b=r.b, u_max=max(umax[n] for n in ler))
    return aus


def _vorhersage(R: dict, F, m, fal_k, k) -> np.ndarray:
    from netz_sslp.ridge import form
    P = np.full((len(k), F.shape[1]), np.nan)
    for a, kk in enumerate(k):
        w = R[int(fal_k[a])]
        P[a, :m[kk]] = np.clip(form(F[kk, :m[kk]].astype(float), "quad") @ w["a"] + w["b"], -w["u_max"], w["u_max"])
    return P


def _exakt(lauf: Path, k: np.ndarray, arme: dict, prozesse: int, datei: str) -> None:
    d, pk = NT._daten(lauf), NT._pk(lauf)
    namen = [str(n) for n in d["namen"]]
    an = list(arme)
    jobs = []
    for a, kk in enumerate(k):
        m = int(d["m"][kk])
        L = np.stack([NT._lam(np.nan_to_num(arme[n][a]), d["sk"][kk], m) for n in an])
        jobs.append((namen[d["inst"][kk]], int(d["idx"][kk]), L, True, False, dict(P=pk["P"][kk, :, :m], T=pk["T"][kk])))
    with ProcessPoolExecutor(prozesse) as ex:
        res = list(ex.map(H.bewerte_job, jobs, chunksize=2))
    A = len(an)
    Hm, G, TR = np.full((len(k), A, H.N_PKT), np.nan), np.full((len(k), A), np.nan), np.full((len(k), A, 2), np.nan)
    for a, r in enumerate(res):
        Hm[a], G[a] = r["H"], r["G"]
        t = H.treffer(r["name"], r["i"], r["H"][:, 0])
        if t is not None:
            TR[a] = t
    np.savez(lauf / "bewertung" / datei, k=k, arme=np.array(an), H=Hm, G=G, TR=TR, D=pk["D"][k], V=pk["V"][k],
             runde=d["runde"][k], inst=d["inst"][k], streu=np.full(len(k), np.nan))


def _merkmale_basis(lauf: Path):
    with np.load(Path(NT._meta(lauf)["daten"]) / "daten.npz") as z:
        return z["F"][:, :, _kern()].astype(np.float32), z["U"], z["m"], z["inst"], z["faltung"]


def q1_bewerten(lauf: Path, prozesse: int) -> None:
    d = NT._daten(lauf)
    F, U, m, inst, fal = _merkmale_basis(lauf)
    q = np.load(lauf / "q1.npz")
    kq = q["k"]
    sk, th = d["sk"], d["theta"]
    extra = np.zeros((F.shape[0], F.shape[1], 2), np.float32)
    extra[kq, :, 0] = slog(np.nan_to_num(q["D"][kq]) * sk[kq, None])
    extra[kq, :, 1] = slog((q["Q0"][kq] - th[kq]) * sk[kq])[:, None]
    Fd = np.concatenate([F, extra], 2)
    kb = _stichprobe(d)
    lern = kq[~np.isin(kq, kb)]                       # Lernzustände ohne Bewertungsstichprobe
    R0, R1 = _ridge_falten(F, U, m, inst, fal, lern), _ridge_falten(Fd, U, m, inst, fal, lern)
    fa = fal[inst[kb]]
    arme = {"kern_q1": _vorhersage(R0, F, m, fa, kb), "kern_delta_q1": _vorhersage(R1, Fd, m, fa, kb),
            "lam_stern": d["U"][kb]}
    _exakt(lauf, kb, arme, prozesse, "exakt_q1.npz")
    print("Q1 bewertet", flush=True)


# ---------------------------------------------------------------- Q2
def q2(lauf: Path, py: str, prozesse: int, threads: int, erzwingen: bool) -> None:
    rq = regel_q(lauf)
    if not rq["q2"] and not erzwingen:
        print(f"Regel Q: Q2 entfällt ({rq['grund']})", flush=True)
        _json(lauf / "regel_q.json", rq)
        return
    rc = subprocess.call([py, "-m", "netz_sslp.nacht_q_torch", str(lauf), "--threads", str(threads)], cwd=SSLP)
    if rc:
        raise RuntimeError(f"Q̂-Training: Rückgabe {rc}")
    d = NT._daten(lauf)
    F, U, m, inst, fal = _merkmale_basis(lauf)
    z = np.load(lauf / "qhat.npz")                    # je Zustand: Qd (Q̂ am Anker), Dd (Δ̂_j), Gd (∇Q̂)
    sk, th = d["sk"], d["theta"]
    ed = np.concatenate([slog(z["Dd"] * sk[:, None])[..., None],
                         np.repeat(slog((z["Qd"] - th) * sk)[:, None, None], F.shape[1], 1)], 2).astype(np.float32)
    eg = slog(z["Gd"] * sk[:, None])[..., None].astype(np.float32)
    kb = _stichprobe(d)
    lern = np.setdiff1d(np.arange(len(inst)), kb)
    fa = fal[inst[kb]]
    Fd, Fg = np.concatenate([F, ed], 2), np.concatenate([F, eg], 2)
    arme = {"kern_alle": _vorhersage(_ridge_falten(F, U, m, inst, fal, lern), F, m, fa, kb),
            "kern_qhat_delta": _vorhersage(_ridge_falten(Fd, U, m, inst, fal, lern), Fd, m, fa, kb),
            "kern_qhat_grad": _vorhersage(_ridge_falten(Fg, U, m, inst, fal, lern), Fg, m, fa, kb),
            "grad": slog(z["Gd"][kb] * sk[kb, None]), "lam_stern": d["U"][kb]}
    _exakt(lauf, kb, arme, prozesse, "exakt_q2.npz")
    print("Q2 bewertet", flush=True)


def _json(p: Path, d) -> None:
    p.write_text(json.dumps(d, indent=1, default=float, ensure_ascii=False), encoding="utf-8")


def _leit(lauf: Path) -> str:
    e = lauf / "entscheid.json"
    return json.loads(e.read_text(encoding="utf-8"))["regel_m"]["leitmass"] if e.exists() else "ersatz"


def _werte(lauf: Path, datei: str) -> tuple[list, np.ndarray, dict]:
    with np.load(lauf / "bewertung" / datei) as z:
        e = {k: z[k] for k in z.files}
    arme = [str(a) for a in e["arme"]]
    R = np.clip(H.relativ(e["H"], e["D"][:, None, :], e["V"][:, None, :]), -3, 1)
    i_l = arme.index("lam_stern")
    with np.errstate(all="ignore"):
        Grel = np.clip(np.where(e["G"][:, i_l:i_l + 1] > 1e-9, e["G"] / e["G"][:, i_l:i_l + 1], np.nan), -3, 3)
    M = {"h_anker": R[:, :, 0], "h_ystern": R[:, :, 1], "h_naechster": R[:, :, 2], "softmin": H.softmin(R, NT.TAU),
         "G_rel": Grel, "treffer_1": e["TR"][:, :, 1], "treffer_0": e["TR"][:, :, 0]}
    L = NT.leit_je_zustand(M, _leit(lauf))
    return arme, L, dict(e=e, M=M)


def regel_q(lauf: Path) -> dict:
    arme, L, x = _werte(lauf, "exakt_q1.npz")
    sp = x["e"]["runde"] >= 4
    a, b = NT._mittel(L[:, arme.index("kern_delta_q1")], sp), NT._mittel(L[:, arme.index("kern_q1")], sp)
    rel = (a - b) / max(abs(b), 1e-9)
    return dict(leitmass=_leit(lauf), kern_delta=a, kern=b, relativ=rel, q2=bool(rel >= 0.05),
                grund=f"Δ_j exakt {rel:+.1%} gegen Kern-Ridge (Schwelle +5 %)")


def bericht(lauf: Path) -> str:
    zl = [f"# Nachtlauf Block Q: `{lauf.name}`", "", "Verfahren im Kopf von `netz_sslp/nacht_q.py`. Leitmaß aus Block M: "
          f"**{_leit(lauf)}**. Maße größer = besser, „spät“ = Runde ≥ 4.", ""]
    for datei, titel in (("exakt_q1.npz", "Q1: exaktes Δ_j am gerundeten Anker"), ("exakt_q2.npz", "Q2: Q̂")):
        if not (lauf / "bewertung" / datei).exists():
            continue
        arme, L, x = _werte(lauf, datei)
        sp = x["e"]["runde"] >= 4
        zl += [f"## {titel}", "", "| Arm | Leitmaß spät | h Anker spät | G/G(λ*) spät | Treffer 1 % spät |", "|---|--:|--:|--:|--:|"]
        for j, a in enumerate(arme):
            zl.append(f"| {a} | {NT._mittel(L[:, j], sp):.3f} | {NT._mittel(x['M']['h_anker'][:, j], sp):.3f} | "
                      f"{NT._mittel(x['M']['G_rel'][:, j], sp):.3f} | {NT._mittel(x['M']['treffer_1'][:, j], sp):.3f} |")
        zl.append("")
    rq = regel_q(lauf) if (lauf / "bewertung" / "exakt_q1.npz").exists() else None
    if rq:
        zl += [f"**Regel Q:** {rq['grund']} → Q2 {'läuft' if rq['q2'] else 'entfällt'}.", ""]
    fq = lauf / "qhat_fehler.json"
    f = json.loads(fq.read_text(encoding="utf-8")) if fq.exists() else {}
    if "q_rel" in f:
        zl += ["## Q̂-Fehler auf zurückgehaltenen exakten Q1-Paaren (20 % der Zustände je Instanz)", "",
               f"- Q_s: mittlerer relativer Fehler {f['q_rel']:.3%}, Korrelation {f['q_korr']:.3f}.",
               f"- Δ_j: Korrelation {f['d_korr']:.3f}, Vorzeichen richtig {f['d_vorzeichen']:.1%}, "
               f"Fehler / Streuung {f['d_rel_streu']:.2f}.", ""]
    text = "\n".join(zl) + "\n"
    (lauf / "ERGEBNIS_Q.md").write_text(text, encoding="utf-8")
    if rq:
        _json(lauf / "regel_q.json", rq)
    return text


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("was", choices=["q1", "q2", "bericht"])
    ap.add_argument("lauf", type=Path)
    ap.add_argument("--prozesse", type=int, default=16)
    ap.add_argument("--threads", type=int, default=8)
    ap.add_argument("--torch-python", default=None)
    ap.add_argument("--erzwingen", action="store_true", help="Q2 auch, wenn Regel Q es nicht verlangt")
    a = ap.parse_args()
    lauf = a.lauf.resolve()
    if a.was == "q1":
        if not (lauf / "q1.npz").exists():
            q1(lauf, a.prozesse)
        return q1_bewerten(lauf, a.prozesse)
    if a.was == "q2":
        return q2(lauf, os.path.abspath(a.torch_python), a.prozesse, a.threads, a.erzwingen)
    print(bericht(lauf))


if __name__ == "__main__":
    main()
