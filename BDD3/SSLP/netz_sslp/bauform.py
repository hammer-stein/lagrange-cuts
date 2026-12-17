"""Bauform-Lauf U-B (17.12.2026, `netz_sslp/PLAN_BAUFORM.md`). Stufe 1+2: Attention ja/nein × Verlauf (Typ 4a) ja/nein,
je 2 Trainingssaaten online auf gen201–212, Entscheid nach der Paper-Regel. Schlusslauf: die gewählte Bauform mit 3
Saaten gegen RLS und Lbb auf gen301–324, Paper-Regel und Orakel-Wechsel (frisch, mit Nachmessung). Dazwischen Stufe 3:
T3 auf dem Sieger (Paper-Regel). Alle Entscheide trifft das Paket selbst nach den vorab festgelegten Regeln. Treiber in .venv-g10
(Gurobi), torch als Unterprozesse. Trainiert werden alle Varianten mit 3 Saaten im selben Lauf (gleicher Cache); online
in Stufe 1+2 laufen die Saaten 1 und 2, die Saat 3 der gewählten Bauform kommt im Schlusslauf dazu.

Varianten (Ziel U-B: soft-min τ 0,05, Zufallsstart, Training wie in Nachtlauf 2):
  A mit Attention, ohne Verlauf (heutiges U-B)   B mit Attention, mit Verlauf
  C ohne Attention (szen0), ohne Verlauf         D ohne Attention, mit Verlauf
Dazu der Wiederholungsarm A_alt = U-B aus Nachtlauf 2 (`online/U-B.npz`) zur Eichung des Rauschens.

Schritte (aus BDD3/SSLP):
1. `vorbereiten [--daten <ordner mit daten.npz>]`: Laufordner `netz_sslp/nacht/<zeit>_BF` wie `nacht2.vorbereiten`
   (Cache, Punkte, Skalen aus dem T-Lauf), Startmodelle (nur u-Kappe) wie Nachtlauf 2, Verlaufsdaten `daten_h`.
2. `zwilling <L>`: Online-Eingaben gegen die Lerndaten. Aus den gespeicherten Zuständen werden die Online-Eingaben
   (Lagrange-Cuts im Master, LB je Runde, Runde) nachgebaut; damit rechnet `netz13_online.h_spalten` die Verlaufsspalten
   und der Online-Code die schon geprüften Spalten d_prev, c_runde und E7. Alles muss mit `daten_h` übereinstimmen
   (|Δ| < 1e-4), sonst Abbruch. Ergebnis `zwilling.json`.
3. `koepfe <L> --torch-python <py>`: 12 Köpfe (4 Varianten × Saaten 1–3), je Durchgang 1 (Faltung −1: Lernen auf 8,
   Prüfen auf PRUEF4) und Durchgang 2 (Faltung −2: alle 12) in denselben Runden, alle Köpfe gemeinsam (ein Cache).
   Runden je Kopf wie in Nachtlauf 2: mindestens 6, Ende sobald das Rundenmittel über 2 Runden um weniger als 1 %
   steigt, höchstens 14 (ohne Plateau einmal verlängert bis 20). Ergebnis `koepfe.json`, `runden_bf.jsonl`.
4. `modelle <L>`: Schranken T2 (Prüfziel +5 %) und T7 (numpy = torch) hart, sonst Modell aus Durchgang 1;
   `TRAINING_BF.md`, `online/modelle.json` (9 Arme: Saaten 1, 2 und A_alt), `online/befehl.txt` (Stufe 8).
5. `bericht <O>`: Eichung, Entscheid Attention, dann Verlauf auf dem Sieger (Paper-Regel); `<O>/ERGEBNIS_BAUFORM.md`,
   `<O>/ergebnis_bauform.json`.
6. `t3 <O8> --torch-python <py>` (Stufe 3): der Sieger mit T3 (Kopie des Endmodells, dann 2 Epochen mit exaktem MILP
   an allen Lernzuständen vor jeder Epoche, wie `nacht_t.zusatz` T3) für die Saaten 1–3; `online/modelle_t3.json`
   (Sieger mit und ohne T3, Saaten 1, 2) und `online/befehl_t3.txt` (Stufe 8 mit `--modelle-datei modelle_t3.json`).
7. `bericht_t3 <O_T3> --o8 <O8>`: T3 / ohne T3 ≤ 1 − g und ≥ 7/12 schneller → T3 bleibt (g aus der Eichung von
   Stufe 1+2); `<O_T3>/ERGEBNIS_T3.md`, `<O_T3>/ergebnis_t3.json`.
8. `schluss <O8> --t3 <O_T3>`: `online/modelle_schluss.json` (gewählte Bauform, mit T3 falls es bleibt, Saaten 1–3) und
   `online/befehl_schluss.txt` (Stufe 9: dazu RLS und Lbb, gen301–324).
9. `schluss_bericht <O9> --orakel <Orakel-Lauf>`: je Saat und gemittelt gegen RLS und Lbb, Paper-Regel und Orakel;
   `<O9>/ERGEBNIS_SCHLUSS.md`, `<O9>/ergebnis_schluss.json`.

Entscheid (vorab festgelegt, Plan Abschnitt 3): SGM (Shift 10 s) über 12 Instanzen × 2 Saaten; je Instanz das
geometrische Mittel der Saaten. Grenze g = max(3 %, r), r = |A_alt / U-B aus Nachtlauf 2 − 1| (Paper-Regel, gleiche
Instanzen). 1. C/A ≤ 1 + g → Attention fällt weg. 2. Auf dem Sieger: D/C bzw. B/A ≤ 1 − g und mindestens 7/12
schneller → Verlauf bleibt. Das andere Paar nur als Kontrolle. Keine p-Werte (Statistik im Schlusslauf).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import sys
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np

SSLP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SSLP))

from netz_sslp import nacht2 as N2  # noqa: E402
from netz_sslp import nacht_t as NT  # noqa: E402

N2_LAUF = NT.NACHT / "20261216-225824_N2"
N2_O = SSLP / "gesamtzeit/laeufe/20261217-000211_nacht2_O"
N2_UB_ARM = "reih_zent_b0.05_netz_szen_U-B"
A_ALT = "netz_sslp/nacht/20261216-225824_N2/online/U-B.npz"
VARIANTEN = {"A": ("U-B05", "szen"), "B": ("U-B05h", "szen"), "C": ("U-B05", "szen0"), "D": ("U-B05h", "szen0")}
NAMEN = {"A": "A: mit Attention, ohne Verlauf", "B": "B: mit Attention, mit Verlauf",
         "C": "C: ohne Attention, ohne Verlauf", "D": "D: ohne Attention, mit Verlauf",
         "Aalt": "A_alt: U-B aus Nachtlauf 2"}
SAATEN = (1, 2)                 # online in Stufe 1+2
SAATEN_TRAIN = (1, 2, 3)        # trainiert (Saat 3 für den Schlusslauf)
G_MIN, N_VERL, SHIFT, KAPPE = 0.03, 7, 10.0, 7200.0
PREFIX = "reih_zent_b0.05_netz_UB_"
ARM = re.compile(r"^UB_([A-D])(\d)(T3)?$")


def _kopf(v: str, s: int, f: int) -> str:
    zelle, netz = VARIANTEN[v]
    return NT._kenn(zelle, netz, f, s)


# ---------------------------------------------------------------- 1. vorbereiten
def vorbereiten(daten: Path | None, label: str) -> Path:
    lauf = N2.vorbereiten(daten, label)
    m = NT._meta(lauf)
    m2 = NT._meta(N2_LAUF)
    m.update(start=m2["start"], varianten={v: list(z) for v, z in VARIANTEN.items()}, saaten=list(SAATEN_TRAIN),
             netze=None, koepfe=None, plan="netz_sslp/PLAN_BAUFORM.md")
    NT._json(lauf / "meta.json", m)
    NT.daten_h(lauf)
    return lauf


# ---------------------------------------------------------------- 2. Zwilling
def zwilling(lauf: Path, n: int = 4000, grenze: float = 1e-4) -> dict:
    from netz_sslp import hoehe as H
    from netz_sslp.netz13_online import H_AB, h_spalten
    from netz_sslp.ridge_merkmale import NAMEN as SP, slog
    from netz_sslp.ridge_online import e7
    with np.load(lauf / "daten_h" / "daten.npz") as z:
        F, inst, idx, mm, sk, namen = z["F"], z["inst"], z["idx"], z["m"], z["sk"], [str(x) for x in z["namen"]]
    if F.shape[2] != H_AB + 4:
        sys.exit(f"daten_h: F hat {F.shape[2]} Spalten, erwartet {H_AB + 4}")
    i_prev, i_runde = SP.index("d_prev"), SP.index("c_runde")
    rng = np.random.default_rng(20261217)
    ks = np.sort(rng.choice(len(F), size=min(n, len(F)), replace=False))
    abw = dict(d_prev=0.0, c_runde=0.0, e7=0.0, h=0.0, h_lam=0.0, h_da=0.0, h_lb1=0.0, h_lb2=0.0)
    da = lb1 = lb2 = 0
    for ii, name in enumerate(namen):
        kk = ks[inst[ks] == ii]
        if not len(kk):
            continue
        b = H.zustaende(name)
        lbd: dict[int, float] = {}
        for r, w in zip(b["runde"], b["master_wert"]):
            lbd.setdefault(int(r), float(w))
        S = int(b["s"].max()) + 1
        for k in kk:
            i, m = int(idx[k]), int(mm[k])
            nm, s, r = int(b["n_master"][i]), int(b["s"][i]), int(b["runde"][i])
            # Online-Eingaben: Lagrange-Cuts im Master (Cut = (s, Art, a, b)), LB je Runde bis zur laufenden Runde
            lag = [(c, (int(b["cut_s"][c]), 1, float(b["cut_a"][c]), np.asarray(b["cut_b"][c], float)[:m]))
                   for c in range(nm) if int(b["cut_art"][c]) == 1]
            lb = {q: w for q, w in lbd.items() if q <= r}
            prev = None
            for _, c in reversed(lag):                       # wie ridge_online.RidgeVorschlag.merkmale
                if c[0] == s:
                    prev = -np.asarray(c[3], float) / c[2]
                    break
            dp = slog(prev * sk[k]) if prev is not None else np.zeros(m)
            abw["d_prev"] = max(abw["d_prev"], float(np.abs(dp - F[k, :m, i_prev]).max()))
            abw["c_runde"] = max(abw["c_runde"], abs(float(np.log1p(r)) - float(F[k, 0, i_runde])))
            g = e7(lb, r, 0, S, m)
            abw["e7"] = max(abw["e7"], float(np.abs(g[:, :2] - F[k, :m, 28:30]).max()))
            h = h_spalten(lag, s, lb, r, float(sk[k]), m)
            d = np.abs(h - F[k, :m, H_AB:H_AB + 4])
            abw["h"] = max(abw["h"], float(d.max()))
            for j, key in enumerate(("h_lam", "h_da", "h_lb1", "h_lb2")):
                abw[key] = max(abw[key], float(d[:, j].max()))
            da += int(h[0, 1] > 0)
            lb1 += int(h[0, 2] != 0)
            lb2 += int(h[0, 3] != 0)
    ok = all(v < grenze for v in abw.values())
    aus = dict(zustaende=int(len(ks)), grenze=grenze, abweichung=abw, ok=ok,
               anteil_vorletzter_cut=da / len(ks), anteil_lb_vorletzte=lb1 / len(ks), anteil_lb_drittletzte=lb2 / len(ks))
    NT._json(lauf / "zwilling.json", aus)
    print(f"Zwilling: {len(ks)} Zustände, größte Abweichung " + ", ".join(f"{k} {v:.1e}" for k, v in abw.items())
          + f" → {'ok' if ok else 'NICHT ok'}; Anteile vorletzter Cut {aus['anteil_vorletzter_cut']:.2f}, "
            f"LB vorletzte {aus['anteil_lb_vorletzte']:.2f}, drittletzte {aus['anteil_lb_drittletzte']:.2f}", flush=True)
    if not ok:
        sys.exit("Zwilling: Online-Eingaben weichen von den Lerndaten ab")
    return aus


# ---------------------------------------------------------------- 3. Köpfe
def _rundenmittel(lauf: Path, v: str, s: int, f: int) -> list[float]:
    p = lauf / "modelle" / f"{_kopf(v, s, f)}.jsonl"
    if not p.exists():
        return []
    return [float(np.mean(d["pruef_verlauf"][1:])) for d in map(json.loads, p.read_text(encoding="utf-8").splitlines())]


def koepfe(lauf: Path, py: str, prozesse: int, threads: int, r_min: int = N2.RUNDEN_MIN, r_max: int = N2.RUNDEN_MAX,
           r_verl: int = N2.RUNDEN_VERL, epochen: int | None = None, scharf: int | None = None,
           varianten: list[str] | None = None, saaten: tuple | None = None) -> dict:
    meta = NT._meta(lauf)
    if not meta.get("start"):
        sys.exit("erst `vorbereiten`")
    if not (lauf / "zwilling.json").exists() or not json.loads((lauf / "zwilling.json").read_text(encoding="utf-8"))["ok"]:
        sys.exit("erst `zwilling` (bestanden)")
    NT.EPOCHEN.update(N2.EPOCHEN_KOPF)
    nsch = meta["nachschaerfen"] if scharf is None else scharf
    stand = lauf / "koepfe.json"
    st = json.loads(stand.read_text(encoding="utf-8")) if stand.exists() else {}
    keys = [(v, s) for v in (varianten or VARIANTEN) for s in (saaten or SAATEN_TRAIN)]
    for v, s in keys:
        st.setdefault(f"{v}{s}", dict(variante=v, saat=s, zelle=VARIANTEN[v][0], netz=VARIANTEN[v][1], fertig=False,
                                      grund=None, r_stern=None))
    r = 0
    while True:
        offen = [(v, s) for v, s in keys if not st[f"{v}{s}"]["fertig"]]
        if not offen:
            break
        r += 1
        aufg = [(VARIANTEN[v][0], f, VARIANTEN[v][1], s) for v, s in offen for f in (-1, -2)]
        NT.runden(lauf, py, aufg, [(epochen, nsch)] * r, prozesse, threads, "runden_bf.jsonl")
        for v, s in offen:
            e = st[f"{v}{s}"]
            m = _rundenmittel(lauf, v, s, -1)
            grenze = r_verl if e.get("verlaengert") else r_max
            if N2.plateau(m, r_min):
                e.update(fertig=True, grund="plateau", r_stern=len(m))
            elif len(m) >= grenze:
                if not e.get("verlaengert") and r_verl > r_max:
                    e["verlaengert"] = True
                else:
                    e.update(fertig=True, grund="max", r_stern=len(m))
            e["mittel"], e["mittel_alle"] = m, _rundenmittel(lauf, v, s, -2)
        NT._json(stand, st)
        print(f"Köpfe Runde {r}: " + ", ".join(f"{k} {e['mittel'][-1]:.4f}" + (" fertig" if e["fertig"] else "")
                                               for k, e in st.items() if e.get("mittel")), flush=True)
    return st


def pruefe_koepfe(lauf: Path) -> dict:
    from netz_sslp import netz13_np as N
    daten_ordner = lambda lauf, zelle: (lauf / "daten_h" if "h" in NT._teile(zelle)[3]        # wie hoehe_torch
                                        else Path(NT._meta(lauf)["daten"]))
    st = json.loads((lauf / "koepfe.json").read_text(encoding="utf-8"))
    aus = {}
    for key, e in st.items():
        v, s = e["variante"], e["saat"]
        with np.load(daten_ordner(lauf, e["zelle"]) / "daten.npz") as z:
            F, grp, mm = z["F"], z["grp"], z["m"]
        erste = json.loads((lauf / "modelle" / f"{_kopf(v, s, -1)}.jsonl").read_text(encoding="utf-8").splitlines()[0])
        v0, m = float(erste["pruef_verlauf"][0]), e["mittel"]
        kenn = _kopf(v, s, -2)
        dateien = sorted((lauf / "scharf").glob(f"{kenn}_r*.npz"), key=lambda p: int(p.stem.rsplit("_r", 1)[1]))
        W = N.laden(lauf / "modelle" / f"{kenn}.npz")
        sp, umax = np.asarray(W["meta_spalten"], int), float(W["meta_umax"])
        d, n = 0.0, 0
        if dateien:
            S_ = np.load(dateien[-1])
            k, u = S_["k"], S_["u"]
            pos = {int(kk): a for a, kk in enumerate(k)}
            for g in np.unique(grp[k]):
                ks = k[grp[k] == g]
                mz = int(mm[ks[0]])
                un = np.clip(N.szen(W, F[ks][:, :mz][:, :, sp].astype(float), attention=e["netz"] == "szen"), -umax, umax)
                for kk, row in zip(ks, un):
                    d = max(d, float(np.abs(row - u[pos[int(kk)], :mz]).max()))
                    n += 1
        aus[key] = dict(variante=v, saat=s, zelle=e["zelle"], netz=e["netz"], spalten=int(len(sp)), r_stern=e["r_stern"],
                        grund=e["grund"], verlaengert=bool(e.get("verlaengert")), v0=v0, m1=m[0], m_stern=m[-1],
                        mittel=m, mittel_alle=e.get("mittel_alle"), T1=e["r_stern"] >= N2.RUNDEN_MIN,
                        T2=m[-1] >= v0 + N2.T2_KOPF["U"] * abs(v0), T3=e["grund"] == "plateau",
                        T7_abw=d, T7_n=n, T7=n > 0 and d < 1e-4)
        aus[key]["hart_ok"] = bool(aus[key]["T2"] and aus[key]["T7"])
    NT._json(lauf / "koepfe_pruefung.json", aus)
    return aus


# ---------------------------------------------------------------- 4. Endmodelle, Arme
def modelle(lauf: Path) -> Path:
    K = pruefe_koepfe(lauf)
    z = json.loads((lauf / "zwilling.json").read_text(encoding="utf-8"))
    o = lauf / "online"
    arme, notizen = {}, []
    for key, k in K.items():
        f = -2 if k["hart_ok"] else -1
        if f == -1:
            notizen.append(f"{key}: harte Schranke verfehlt → Modell aus Durchgang 1")
        ziel = o / f"UB_{key}.npz"
        shutil.copyfile(lauf / "modelle" / f"{_kopf(k['variante'], k['saat'], f)}.npz", ziel)
        k["durchgang"] = 2 if f == -2 else 1
        if k["saat"] in SAATEN:
            arme[f"UB_{key}"] = dict(modell=N2._rel(ziel), netz_art=k["netz"])
    arme["UB_Aalt"] = dict(modell=A_ALT, netz_art="szen")
    # verschränkt: Saat 1 aller Varianten, dann Saat 2, dann A_alt
    arme = {a: arme[a] for a in sorted(arme, key=lambda a: (a[-1] if a[-1].isdigit() else "9", a))}
    NT._json(o / "modelle.json", arme)
    befehl = f"python -m gesamtzeit.lauf alle --stufe 8 --netz13 {N2._rel(lauf)} --pool-wirt 60"
    (o / "befehl.txt").write_text(befehl + "\n", encoding="utf-8")
    ja = lambda b: "ja" if b else "**nein**"
    zl = ["# Bauform-Lauf U-B: Training und Schranken", "",
          f"Lauf `{lauf.name}`, {dt.datetime.now():%Y-%m-%d %H:%M}. Plan `netz_sslp/PLAN_BAUFORM.md`. Prüfmenge PRUEF4 "
          "(gen101, gen105, gen109, gen110), Durchgang 1 lernt auf den übrigen 8, Durchgang 2 auf allen 12 (Endmodell).",
          "", "Hart (sonst Modell aus Durchgang 1): T2 Prüfziel +5 %, T7 numpy = torch. Berichtet: T1 R* ≥ 6, T3 Plateau.",
          "", "## Zwilling (Online-Eingaben gegen Lerndaten)", "",
          f"{z['zustaende']} Zustände, Grenze {z['grenze']:g}: " + ", ".join(f"{k} {v:.1e}" for k, v in z["abweichung"].items())
          + f" → {'bestanden' if z['ok'] else 'nicht bestanden'}. Anteil mit vorletztem Cut {z['anteil_vorletzter_cut']:.2f}, "
            f"mit LB-Anstieg vorletzte Runde {z['anteil_lb_vorletzte']:.2f}, drittletzte {z['anteil_lb_drittletzte']:.2f}.",
          "", "## Köpfe (Prüfziel = Höhe auf PRUEF4, größer ist besser; Rundenmittel über die Epochen)", "",
          "| Kopf | Variante | Saat | Eingaben | R* | Abbruch | vor Training | Runde 1 | Runde R* | T1 | T2 | T3 | T7 | "
          "Endmodell |", "|---|---|--:|--:|--:|---|--:|--:|--:|---|---|---|--:|---|"]
    for key, k in K.items():
        zl.append(f"| {key} | {NAMEN[k['variante']]} | {k['saat']} | {k['spalten']} | {k['r_stern']} | {k['grund']}"
                  f"{' (verlängert)' if k['verlaengert'] else ''} | {k['v0']:.4f} | {k['m1']:.4f} | {k['m_stern']:.4f} | "
                  f"{ja(k['T1'])} | {ja(k['T2'])} | {ja(k['T3'])} | {k['T7_abw']:.1e} (n {k['T7_n']}) | Durchgang {k['durchgang']} |")
    zl += ["", "Rundenmittel je Kopf (Durchgang 1 / Durchgang 2):", ""]
    for key, k in K.items():
        zl.append(f"- {key}: " + " ".join(f"{v:.3f}" for v in k["mittel"]) + " / "
                  + " ".join(f"{v:.3f}" for v in (k["mittel_alle"] or [])))
        N2._svg({"Durchgang 1": k["mittel"], "Durchgang 2": k["mittel_alle"] or []}, f"{key}: Prüfziel je Runde",
                lauf / "training" / f"{key}.svg", k["r_stern"])
    zl += ["", "## Arme für Block O (Stufe 8, B&C nur am Paper-Stand)", "", "| Arm | Modell | Netzart |", "|---|---|---|"]
    for a, e in arme.items():
        zl.append(f"| {a} | `{e['modell']}` | {e['netz_art']} |")
    zl += [""] + ((["## Vermerke", ""] + [f"- {x}" for x in notizen] + [""]) if notizen else [])
    (lauf / "TRAINING_BF.md").write_text("\n".join(zl) + "\n", encoding="utf-8")
    NT._json(lauf / "koepfe_pruefung.json", K)
    print(befehl, flush=True)
    return o


# ---------------------------------------------------------------- 5. Bericht
def _paper(o: Path) -> tuple[float, bool, dict | None]:
    p = o / "bnc.jsonl"
    rows = [json.loads(z) for z in p.read_text(encoding="utf-8").splitlines() if z.strip()] if p.exists() else []
    r = next((r for r in rows if "paper" in r["ziele"]), None)
    if r is None:
        return KAPPE, True, None
    return (r["zeit"] + r["zeit_bnc"], False, r) if r.get("optimal") else (KAPPE, True, r)


def _sgm(x) -> float:
    x = np.asarray(x, float)
    return float(np.exp(np.mean(np.log(x + SHIFT))) - SHIFT)


def bericht(o_lauf: Path) -> str:
    meta = json.loads((o_lauf / "meta.json").read_text(encoding="utf-8"))
    inst = meta["instanzen"]
    T, Z, P = {}, {}, {}
    for arm in meta["arme"]:
        key = arm[len(PREFIX):]
        for n in inst:
            t, zens, r = _paper(o_lauf / arm / n)
            T[key, n], Z[key, n], P[key, n] = t, zens, (r or {}).get("phase")
    vt = {v: {n: _sgm([T[f"{v}{s}", n] for s in SAATEN]) for n in inst} for v in VARIANTEN}   # je Instanz: Saatenmittel
    sg = {v: _sgm([T[f"{v}{s}", n] for s in SAATEN for n in inst]) for v in VARIANTEN}
    sg_saat = {f"{v}{s}": _sgm([T[f"{v}{s}", n] for n in inst]) for v in VARIANTEN for s in SAATEN}
    # Eichung: A_alt gegen U-B aus Nachtlauf 2 (gleiches Modell, gleiche Instanzen)
    alt = {n: _paper(N2_O / N2_UB_ARM / n)[0] for n in inst} if (N2_O / N2_UB_ARM).exists() else {}
    sg_alt_neu = _sgm([T["Aalt", n] for n in inst])
    q_eich = sg_alt_neu / _sgm(list(alt.values())) if alt else float("nan")
    r_eich = abs(q_eich - 1) if alt else 0.0
    g = max(G_MIN, r_eich)

    def paar(a: str, b: str) -> dict:
        q = sg[a] / sg[b]
        sch = sum(vt[a][n] < vt[b][n] for n in inst)
        je_saat = {s: sg_saat[f"{a}{s}"] / sg_saat[f"{b}{s}"] for s in SAATEN}
        return dict(a=a, b=b, q=q, schneller=int(sch), je_saat=je_saat)

    att = paar("C", "A")
    att_weg = att["q"] <= 1 + g
    sieger = "C" if att_weg else "A"
    verl = paar("D", "C") if att_weg else paar("B", "A")
    verl_bleibt = verl["q"] <= 1 - g and verl["schneller"] >= N_VERL
    kontrolle = paar("B", "A") if att_weg else paar("D", "C")
    wahl = ("D" if att_weg else "B") if verl_bleibt else sieger
    zens = sum(Z.values())
    f3 = lambda x: f"{x:.3f}"
    js = lambda d: " / ".join(f3(d["je_saat"][s]) for s in SAATEN)
    zl = [f"# Bauform-Lauf U-B: `{o_lauf.name}`", "",
          f"Stufe 8 (`gesamtzeit.lauf`), Modelle `{meta.get('netz13', '?')}`, Rechner {meta.get('rechner', '?')}, "
          f"Gurobi {meta.get('gurobi', '?')}. Paper-Regel für alle Arme, B&C nur am Paper-Stand, Limit "
          f"{meta['bnc_limit']:.0f} s (nicht gelöst = {KAPPE:.0f} s, zensiert). SGM mit Shift {SHIFT:g} s; Variante = "
          "12 Instanzen × 2 Saaten, je Instanz das geometrische Mittel der Saaten. Regeln vorab in "
          "`netz_sslp/PLAN_BAUFORM.md`.", "",
          f"Rückgaben ≠ 0: {sum(1 for v in meta.get('rueckgaben', {}).values() if v)} von {len(meta.get('rueckgaben', {}))}; "
          f"zensierte Zeiten: {zens}.", "",
          "## Eichung", "",
          f"A_alt (U-B aus Nachtlauf 2, gleiches Modell) jetzt {sg_alt_neu:.0f} s, in Nachtlauf 2 "
          f"{_sgm(list(alt.values())) if alt else float('nan'):.0f} s → Verhältnis {q_eich:.3f}, r = {100 * r_eich:.1f} %. "
          f"Grenze g = max(3 %, r) = **{100 * g:.1f} %**.", "",
          "## Varianten", "",
          "| Variante | SGM (s) | " + " | ".join(f"Saat {s}" for s in SAATEN) + " | größte / kleinste Saat | Phase Paper (Median) |",
          "|---|--:|" + "--:|" * len(SAATEN) + "--:|--:|"]
    for v in VARIANTEN:
        ph = sorted(P[f"{v}{s}", n] or 0 for s in SAATEN for n in inst)
        ws = [sg_saat[f"{v}{s}"] for s in SAATEN]
        zl.append(f"| {NAMEN[v]} | {sg[v]:.0f} | " + " | ".join(f"{w:.0f}" for w in ws) + f" | {f3(max(ws) / min(ws))} | "
                  f"{ph[len(ph) // 2]} |")
    zl.append(f"| {NAMEN['Aalt']} | {sg_alt_neu:.0f} | " + " | ".join("–" for _ in SAATEN) + " | – | "
              f"{sorted(P['Aalt', n] or 0 for n in inst)[len(inst) // 2]} |")
    zl += ["", "## Entscheid", "",
           "| Schritt | Vergleich | Verhältnis | schneller | je Saat | Grenze | Ergebnis |", "|---|---|--:|--:|---|---|---|",
           f"| 1 Attention | C / A | {f3(att['q'])} | {att['schneller']}/{len(inst)} | {js(att)} | "
           f"≤ {f3(1 + g)} | {'Attention fällt weg' if att_weg else 'Attention bleibt'} |",
           f"| 2 Verlauf | {verl['a']} / {verl['b']} | {f3(verl['q'])} | {verl['schneller']}/{len(inst)} | "
           f"{js(verl)} | ≤ {f3(1 - g)} und ≥ {N_VERL}/12 | "
           f"{'Verlauf bleibt' if verl_bleibt else 'Verlauf fällt weg'} |",
           f"| Kontrolle | {kontrolle['a']} / {kontrolle['b']} | {f3(kontrolle['q'])} | {kontrolle['schneller']}/{len(inst)} | "
           f"{js(kontrolle)} | – | nur berichtet |", "",
           f"**Gewählte Bauform: {NAMEN[wahl]}.**", "",
           "## Je Instanz (Gesamtzeit Paper-Regel in s, Saatenmittel; A_alt mit Nachtlauf 2)", "",
           "| Instanz | A | B | C | D | A_alt | A_alt Nachtlauf 2 |", "|---|--:|--:|--:|--:|--:|--:|"]
    for n in inst:
        zl.append(f"| {n} | " + " | ".join(f"{vt[v][n]:.0f}" for v in VARIANTEN) + f" | {T['Aalt', n]:.0f} | "
                  + (f"{alt[n]:.0f}" if alt else "–") + " |")
    text = "\n".join(zl) + "\n"
    (o_lauf / "ERGEBNIS_BAUFORM.md").write_text(text, encoding="utf-8")
    NT._json(o_lauf / "ergebnis_bauform.json", dict(
        sgm=sg, sgm_saat=sg_saat, eichung=dict(a_alt_neu=sg_alt_neu, q=q_eich, r=r_eich, g=g), attention=att,
        attention_weg=att_weg, verlauf=verl, verlauf_bleibt=verl_bleibt, kontrolle=kontrolle, wahl=wahl,
        zensiert=zens, je_instanz={v: vt[v] for v in VARIANTEN},
        roh={f"{k}|{n}": dict(t=T[k, n], zensiert=Z[k, n], phase=P[k, n]) for k, n in T}))
    return text


# ---------------------------------------------------------------- 6. Stufe 3 (T3)
def t3(o8: Path, py: str, prozesse: int, threads: int, scharf: int | None = None) -> Path:
    e = json.loads((o8 / "ergebnis_bauform.json").read_text(encoding="utf-8"))
    lauf = SSLP / json.loads((o8 / "meta.json").read_text(encoding="utf-8"))["netz13"]
    K = json.loads((lauf / "koepfe_pruefung.json").read_text(encoding="utf-8"))
    w = e["wahl"]
    zelle, netz = VARIANTEN[w]
    aufg = []
    for s in SAATEN_TRAIN:
        f = -2 if K[f"{w}{s}"]["durchgang"] == 2 else -1          # Endmodell (Rückfall: Durchgang 1)
        q = lauf / "modelle" / f"{NT._kenn(zelle + 'm', netz, f, s)}.npz"
        if not q.exists():
            shutil.copyfile(lauf / "modelle" / f"{NT._kenn(zelle, netz, f, s)}.npz", q)
        aufg.append((zelle + "m", f, netz, s))
    alle = 10 ** 6 if scharf is None else scharf                 # alle gültigen Lernzustände
    NT.runden(lauf, py, aufg, [(0, alle), (1, alle), (1, 0)], prozesse, threads, "t3_bf.jsonl")
    arme, info = {}, {}
    for (z, f, n, s) in aufg:
        kenn = NT._kenn(z, n, f, s)
        ziel = lauf / "online" / f"UB_{w}{s}T3.npz"
        shutil.copyfile(lauf / "modelle" / f"{kenn}.npz", ziel)
        info[f"{w}{s}T3"] = [json.loads(x)["pruef_verlauf"] for x in
                             (lauf / "modelle" / f"{kenn}.jsonl").read_text(encoding="utf-8").splitlines()]
        if s in SAATEN:
            arme[f"UB_{w}{s}T3"] = dict(modell=N2._rel(ziel), netz_art=netz)
    for s in SAATEN:
        arme[f"UB_{w}{s}"] = dict(modell=N2._rel(lauf / "online" / f"UB_{w}{s}.npz"), netz_art=netz)
    arme = {a: arme[a] for a in sorted(arme, key=lambda a: (ARM.match(a).group(2), a))}
    NT._json(lauf / "online" / "modelle_t3.json", arme)
    NT._json(lauf / "t3_pruefziel.json", info)
    befehl = (f"python -m gesamtzeit.lauf alle --stufe 8 --netz13 {N2._rel(lauf)} --modelle-datei modelle_t3.json "
              f"--pool-wirt 60 --label bauform_T3")
    (lauf / "online" / "befehl_t3.txt").write_text(befehl + "\n", encoding="utf-8")
    print(f"T3 für {NAMEN[w]}: " + "; ".join(f"{k} Prüfziel " + " → ".join(f"{v[-1]:.4f}" for v in vv)
                                            for k, vv in info.items()) + f"\n{befehl}", flush=True)
    return lauf


def bericht_t3(o_t3: Path, o8: Path) -> str:
    e8 = json.loads((o8 / "ergebnis_bauform.json").read_text(encoding="utf-8"))
    meta = json.loads((o_t3 / "meta.json").read_text(encoding="utf-8"))
    inst, g, w = meta["instanzen"], e8["eichung"]["g"], e8["wahl"]
    T = {}
    for arm in meta["arme"]:
        for n in inst:
            T[arm[len(PREFIX):], n] = _paper(o_t3 / arm / n)[0]
    mit = {n: _sgm([T[f"{w}{s}T3", n] for s in SAATEN]) for n in inst}
    ohne = {n: _sgm([T[f"{w}{s}", n] for s in SAATEN]) for n in inst}
    q = _sgm([T[f"{w}{s}T3", n] for s in SAATEN for n in inst]) / _sgm([T[f"{w}{s}", n] for s in SAATEN for n in inst])
    sch = int(sum(mit[n] < ohne[n] for n in inst))
    je = {s: _sgm([T[f"{w}{s}T3", n] for n in inst]) / _sgm([T[f"{w}{s}", n] for n in inst]) for s in SAATEN}
    bleibt = q <= 1 - g and sch >= N_VERL
    zens = sum(_paper(o_t3 / a / n)[1] for a in meta["arme"] for n in inst)
    zl = [f"# Bauform-Lauf U-B, Stufe 3 (T3): `{o_t3.name}`", "",
          f"Sieger aus Stufe 1+2: {NAMEN[w]}. Paper-Regel, B&C am Paper-Stand; Saaten {', '.join(map(str, SAATEN))}, je "
          f"Instanz geometrisches Mittel der Saaten; SGM mit Shift {SHIFT:g} s. Grenze g = {100 * g:.1f} % aus der "
          f"Eichung von Stufe 1+2. Rückgaben ≠ 0: {sum(1 for v in meta.get('rueckgaben', {}).values() if v)} von "
          f"{len(meta.get('rueckgaben', {}))}; zensierte Zeiten: {zens}.", "",
          "| Vergleich | Verhältnis | schneller | je Saat | Grenze | Ergebnis |", "|---|--:|--:|---|---|---|",
          f"| mit T3 / ohne T3 | {q:.3f} | {sch}/{len(inst)} | " + " / ".join(f"{je[s]:.3f}" for s in SAATEN)
          + f" | ≤ {1 - g:.3f} und ≥ {N_VERL}/12 | {'**T3 bleibt**' if bleibt else '**T3 fällt weg**'} |", "",
          "| Instanz | mit T3 | ohne T3 |", "|---|--:|--:|"]
    zl += [f"| {n} | {mit[n]:.0f} | {ohne[n]:.0f} |" for n in inst]
    text = "\n".join(zl) + "\n"
    (o_t3 / "ERGEBNIS_T3.md").write_text(text, encoding="utf-8")
    NT._json(o_t3 / "ergebnis_t3.json", dict(wahl=w, g=g, q=q, schneller=sch, je_saat=je, t3_bleibt=bleibt,
                                             zensiert=int(zens), mit=mit, ohne=ohne))
    return text


# ---------------------------------------------------------------- 7. Schlusslauf
def schluss(o_lauf: Path, o_t3: Path | None) -> Path:
    e = json.loads((o_lauf / "ergebnis_bauform.json").read_text(encoding="utf-8"))
    meta = json.loads((o_lauf / "meta.json").read_text(encoding="utf-8"))
    lauf = SSLP / meta["netz13"]
    w = e["wahl"]
    netz = VARIANTEN[w][1]
    mit_t3 = False
    if o_t3 is not None:
        e3 = json.loads((o_t3 / "ergebnis_t3.json").read_text(encoding="utf-8"))
        if e3["wahl"] != w:
            sys.exit(f"Stufe 3 gehört zu {e3['wahl']}, Stufe 1+2 wählte {w}")
        mit_t3 = bool(e3["t3_bleibt"])
    arme = {}
    for s in SAATEN_TRAIN:
        k = f"UB_{w}{s}" + ("T3" if mit_t3 else "")
        p = lauf / "online" / f"{k}.npz"
        if not p.exists():
            sys.exit(f"Modell fehlt: {p}")
        arme[k] = dict(modell=N2._rel(p), netz_art=netz)
    NT._json(lauf / "online" / "modelle_schluss.json", arme)
    befehl = f"python -m gesamtzeit.lauf alle --stufe 9 --netz13 {N2._rel(lauf)} --pool-wirt 60"
    (lauf / "online" / "befehl_schluss.txt").write_text(befehl + "\n", encoding="utf-8")
    print(f"Gewählt: {NAMEN[w]}{' mit T3' if mit_t3 else ''}; Arme {list(arme)} + RLS, Lbb\n{befehl}", flush=True)
    return lauf


def schluss_bericht(o9: Path, orakel: Path | None) -> str:
    from gesamtzeit.orakel_staende import ergebnisse as or_ergebnisse
    meta = json.loads((o9 / "meta.json").read_text(encoding="utf-8"))
    inst = meta["instanzen"]
    ub = [a for a in meta["arme"] if a.startswith(PREFIX)]
    kappe = meta["zeitlimit"] + meta["bnc_limit"]
    regeln = {"Paper-Regel": {}}
    zens = {"Paper-Regel": 0}
    for arm in meta["arme"]:
        for n in inst:
            t, z, _ = _paper(o9 / arm / n)
            regeln["Paper-Regel"][arm, n] = kappe if z else t
            zens["Paper-Regel"] += int(z)
    if orakel is not None:
        E, om = or_ergebnisse(orakel)
        regeln["Orakel (Nachmessung)"] = {k: v["T2"] for k, v in E.items()}
        zens["Orakel (Nachmessung)"] = sum(int(v.get("zensiert2", False)) for v in E.values())
    aus, zl = {}, [f"# Schlusslauf U-B: `{o9.name}`", "",
                   f"Bauform `{ub[0][len(PREFIX):] if ub else '?'}` (Varianten {', '.join(a[len(PREFIX):] for a in ub)}), Modelle "
                   f"`{meta.get('netz13', '?')}`; {len(inst)} Instanzen ({inst[0]} … {inst[-1]}). Paper-Regel aus dem "
                   f"Lauf (RLS mit eigenem Frühabbruch); Orakel-Wechsel aus `{orakel.name if orakel else '–'}` "
                   "(alle Phasenenden, erste Messungen frisch im selben Lauf, berichtet die Nachmessung). SGM mit Shift "
                   f"{SHIFT:g} s; „Mittel“ = je Instanz geometrisches Mittel der Saaten; p = exakter Wilcoxon zweiseitig "
                   "auf log(t + 10). Aussage nur, wenn auch die schlechteste Saat vorn liegt (Plan).", "",
                   f"Rückgaben ≠ 0 im Wirtslauf: {sum(1 for v in meta.get('rueckgaben', {}).values() if v)} von "
                   f"{len(meta.get('rueckgaben', {}))}; zensierte Zeiten: " + ", ".join(f"{r} {z}" for r, z in zens.items()), ""]
    for regel, T in regeln.items():
        def reihe(arm):
            return np.array([T[arm, n] for n in inst], float)
        mittel = np.exp(np.mean([np.log(reihe(a) + SHIFT) for a in ub], 0)) - SHIFT
        kand = {f"Saat {ARM.match(a[len(PREFIX) - 3:]).group(2)}": reihe(a) for a in ub}
        kand["Mittel"] = mittel
        zl += [f"## {regel}", "", "| U-B | SGM (s) | / RLS | schneller | p | / Lbb | schneller | p |",
               "|---|--:|--:|--:|--:|--:|--:|--:|"]
        r_aus = {}
        for name, x in kand.items():
            zeile, d = f"| {name} | {N2.sgm(x):.0f} |", {}
            for ref in ("cl", "lg"):
                y = reihe(ref)
                q = N2.sgm(x) / N2.sgm(y)
                sch = int((x < y).sum())
                p = N2.wilcoxon_p(np.log(x + SHIFT) - np.log(y + SHIFT))
                zeile += f" {q:.3f} | {sch}/{len(inst)} | {p:.3f} |"
                d[ref] = dict(q=q, schneller=sch, p=p)
            zl.append(zeile)
            r_aus[name] = d
        zl += [f"| RLS | {N2.sgm(reihe('cl')):.0f} | | | | {N2.sgm(reihe('cl')) / N2.sgm(reihe('lg')):.3f} | | |",
               f"| Lbb | {N2.sgm(reihe('lg')):.0f} | | | | | | |", ""]
        for ref, nm in (("cl", "RLS"), ("lg", "Lbb")):
            schlecht = max((k for k in r_aus if k.startswith("Saat")), key=lambda k: r_aus[k][ref]["q"])
            w = r_aus[schlecht][ref]
            zl.append(f"- Gegen {nm}: schlechteste Saat {schlecht} mit {w['q']:.3f} ({w['schneller']}/{len(inst)}, "
                      f"p {w['p']:.3f}) → {'vorn' if w['q'] < 1 else '**nicht vorn**'}"
                      f"{', signifikant' if w['q'] < 1 and w['p'] < 0.05 else ''}.")
            r_aus[f"schlechteste_{ref}"] = dict(saat=schlecht, **w)
        zl.append("")
        aus[regel] = r_aus
    zl += ["## Je Instanz (Gesamtzeit in s)", "",
           "| Instanz | " + " | ".join(f"{r[:6]} U-B Mittel | {r[:6]} RLS | {r[:6]} Lbb" for r in regeln) + " |",
           "|---|" + "--:|" * (3 * len(regeln))]
    for j, n in enumerate(inst):
        werte = []
        for regel, T in regeln.items():
            um = float(np.exp(np.mean([np.log(T[a, n] + SHIFT) for a in ub])) - SHIFT)
            werte += [f"{um:.0f}", f"{T['cl', n]:.0f}", f"{T['lg', n]:.0f}"]
        zl.append(f"| {n} | " + " | ".join(werte) + " |")
    text = "\n".join(zl) + "\n"
    (o9 / "ERGEBNIS_SCHLUSS.md").write_text(text, encoding="utf-8")
    NT._json(o9 / "ergebnis_schluss.json", dict(regeln=aus, zensiert=zens, orakel=orakel.name if orakel else None,
                                                roh={r: {f"{a}|{n}": v for (a, n), v in T.items()} for r, T in regeln.items()}))
    return text


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("was", choices=["vorbereiten", "zwilling", "koepfe", "modelle", "bericht", "t3", "bericht_t3", "schluss",
                                    "schluss_bericht"])
    ap.add_argument("lauf", nargs="?", type=Path)
    ap.add_argument("--daten", type=Path, default=None)
    ap.add_argument("--label", default="BF")
    ap.add_argument("--torch-python", default=None)
    ap.add_argument("--threads", type=int, default=3)
    ap.add_argument("--prozesse", type=int, default=60)
    ap.add_argument("--n", type=int, default=100000, help="Zwilling: Zahl der Zustände (höchstens alle)")
    ap.add_argument("--rauch", type=int, default=0, help="nur Rauchtest: kurze Epochen/Runden")
    ap.add_argument("--varianten", default=None, help="nur Rauchtest: z. B. A,D")
    ap.add_argument("--saaten", default=None, help="nur Rauchtest: z. B. 1")
    ap.add_argument("--orakel", type=Path, default=None, help="schluss_bericht: Orakel-Lauf")
    ap.add_argument("--o8", type=Path, default=None, help="bericht_t3: Lauf von Stufe 1+2")
    ap.add_argument("--t3", type=Path, default=None, help="schluss: Lauf von Stufe 3")
    a = ap.parse_args()
    if a.was == "vorbereiten":
        return vorbereiten(a.daten, a.label)
    lauf = a.lauf.resolve()
    if a.was == "zwilling":
        return zwilling(lauf, a.n)
    if a.was == "koepfe":
        py = os.path.abspath(a.torch_python)
        var = a.varianten.split(",") if a.varianten else None
        saa = tuple(int(s) for s in a.saaten.split(",")) if a.saaten else None
        if a.rauch:
            return koepfe(lauf, py, a.prozesse, a.threads, r_min=2, r_max=2, r_verl=2, epochen=1, scharf=20, varianten=var,
                          saaten=saa)
        return koepfe(lauf, py, a.prozesse, a.threads, varianten=var, saaten=saa)
    if a.was == "modelle":
        return modelle(lauf)
    if a.was == "bericht":
        print(bericht(lauf))
    if a.was == "t3":
        if a.rauch:
            return t3(lauf, os.path.abspath(a.torch_python), a.prozesse, a.threads, scharf=20)
        return t3(lauf, os.path.abspath(a.torch_python), a.prozesse, a.threads)
    if a.was == "bericht_t3":
        print(bericht_t3(lauf, a.o8.resolve()))
    if a.was == "schluss":
        return schluss(lauf, a.t3.resolve() if a.t3 else None)
    if a.was == "schluss_bericht":
        print(schluss_bericht(lauf, a.orakel.resolve() if a.orakel else None))


if __name__ == "__main__":
    main()
