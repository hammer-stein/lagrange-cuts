"""Erzeugt PNGs und BERICHT.md aus den Analyseergebnissen, ohne Solverzugriff."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from netz_sslp.analyse_funktion import STANDARD_AUS, npz, rundengruppe

RUNDEN = ("Runde 1", "Runde 2–3", "Runde ≥ 4")
BEZEICHNUNG = {
    "k37": "K37", "gnn": "GNN + E3", "gnn_ohne_e3": "GNN ohne E3",
    "szen": "Netz 2 + E3", "szen_ohne_e3": "Netz 2 ohne E3", "szen0": "Kontrolle",
    "unroll": "Unrolling", "kern": "Kern-Ridge",
    "reih_zent_b0.05_ridge_k37": "K37", "reih_zent_b0.05_ridge_kern": "Kern-Ridge",
    "reih_zent_b0.05_netz_szen": "Netz 2 ohne E3", "reih_zent_b0.05_netz_gnn": "GNN + E3",
    "reih_zent_b0.05_netz_unroll": "Unrolling", "reih_zent_b0.05_s0.1": "Orakel σ 0,1", "lg": "Lbb",
}
ONLINE_MODELL = {
    "reih_zent_b0.05_ridge_k37": "k37", "reih_zent_b0.05_ridge_kern": "kern",
    "reih_zent_b0.05_netz_szen": "szen_ohne_e3", "reih_zent_b0.05_netz_gnn": "gnn",
    "reih_zent_b0.05_netz_unroll": "unroll",
}


def daten(aus, modus, teile=False):
    pfade = aus.glob(f"{modus}/teile/*/*.npz" if teile else f"{modus}/*.npz")
    return [(pfad, npz(pfad)) for pfad in sorted(pfade) if not pfad.name.endswith(".tmp.npz")]


def name(n):
    return BEZEICHNUNG.get(str(n), str(n))


def bild(aus, datei, fig):
    import matplotlib.pyplot as plt
    pfad = aus / datei
    tmp = pfad.with_suffix(".tmp.png")
    fig.savefig(tmp, dpi=145, bbox_inches="tight")
    tmp.replace(pfad)
    plt.close(fig)
    return f"![{datei.replace('.png', '').replace('_', ' ')}]({datei})"


def fehlend(lauf):
    return f"Daten fehlen (Lauf {lauf})."


def unterstuetzung(aus):
    modelle = {p.stem: m for p, m in daten(aus, "modelle")}
    gruppen = {}
    for p, b in daten(aus, "boxen_oben"):
        if p.stem not in modelle:
            continue
        m = modelle[p.stem]
        _, l, r = np.intersect1d(b["idx"], m["idx"], return_indices=True)
        for k in ("x", "runde", "box_u"):
            gruppen.setdefault(k, []).append(b[k][l])
        for k in ("P", "U", "delta_lp"):
            gruppen.setdefault(k, []).append(m[k][r])
    return gruppen, np.asarray(next(iter(modelle.values()))["modelle"]) if modelle else []


def zeilenbild(aus, z, modelle, meta):
    import matplotlib.pyplot as plt
    from sslp_wirte.daten import laden

    fig, axs = plt.subplots(3, 3, figsize=(15, 10), squeeze=False)
    kosten = {inst: laden(inst).c for inst in meta.get("instanzen", [])}
    ids = {p.stem: b for p, b in daten(aus, "boxen_oben")}
    vorhandene = {p.stem: b for p, b in daten(aus, "modelle")}
    c = []
    for inst in sorted(ids.keys() & vorhandene.keys()):
        n = len(np.intersect1d(ids[inst]["idx"], vorhandene[inst]["idx"]))
        c.append(np.tile(kosten[inst], n))
    geom = (np.concatenate([v.ravel() for v in z["delta_lp"]]),
            np.concatenate([v.ravel() for v in z["x"]]), np.concatenate(c))
    box = np.concatenate([v[:, 2].reshape(-1, 2) for v in z["box_u"]])
    u = np.concatenate([v.ravel() for v in z["U"]])
    vor = np.concatenate([v.transpose(0, 2, 1).reshape(-1, len(modelle)) for v in z["P"]])
    rg = np.concatenate([np.repeat(rundengruppe(r), x.shape[1]) for r, x in zip(z["runde"], z["x"])])
    rng = np.random.default_rng(14012)
    fuer_skala = np.r_[u, vor.ravel(), box[np.isfinite(box)]]
    ymin, ymax = np.quantile(fuer_skala, [0.01, 0.99])
    rand = max(0.25, 0.12 * (ymax - ymin))
    ymin, ymax = ymin - rand, ymax + rand
    for i, axs_i in enumerate(axs):
        ind = np.flatnonzero(rg == i)
        ind = rng.choice(ind, min(50, len(ind)), replace=False)
        for j, ax in enumerate(axs_i):
            if not len(ind):
                ax.set_axis_off()
                if j == 1:
                    ax.text(0.5, 0.5, f"{RUNDEN[i]} · Keine Zustände in der Auswahl",
                            transform=ax.transAxes, ha="center", va="center")
                continue
            x = geom[j][ind]
            lo, hi = box[ind].T
            ax.vlines(x, np.clip(lo, ymin, ymax), np.clip(hi, ymin, ymax), color="#718096", alpha=0.4)
            ax.scatter(x[np.isneginf(lo)], np.full(np.isneginf(lo).sum(), ymin), marker="v", color="#718096", s=18)
            ax.scatter(x[np.isposinf(hi)], np.full(np.isposinf(hi).sum(), ymax), marker="^", color="#718096", s=18)
            ax.scatter(x, u[ind], color="black", s=15, label="Cache-Label", zorder=4)
            for k, netz in enumerate(modelle):
                ax.scatter(x, vor[ind, k], s=10, alpha=0.55, label=name(netz))
            ax.set_ylim(ymin - 0.05, ymax + 0.05)
            ax.grid(alpha=0.15)
            if j == 0:
                ax.set_ylabel(f"{RUNDEN[i]}\nu")
            if i == int(rg.min()):
                ax.set_title(("LP-Randwert Δ", "Ankerwert ŷ", "Fixkosten")[j])
    h, l = axs[int(rg.min()), 0].get_legend_handles_labels()
    fig.legend(h, l, loc="outside upper center", ncols=5)
    return bild(aus, "01_merkmale_und_boxen.png", fig)


def fehlerwerte(z, modelle):
    result = {}
    for e, eps in ((0, 0), (2, 0.01)):
        for r in range(3):
            totals = np.zeros(len(modelle))
            innen = np.zeros(len(modelle))
            abstand = np.zeros(len(modelle))
            n = 0
            for b, p, u, rd in zip(z["box_u"], z["P"], z["U"], z["runde"]):
                sel = rundengruppe(rd) == r
                lo, hi = b[sel, e, None, :, 0], b[sel, e, None, :, 1]
                label, vor = u[sel, None, :], p[sel]
                label_in = np.clip(label, lo, hi)
                vor_in = np.clip(vor, lo, hi)
                laenge = np.abs(vor - label)
                innen += np.sum(laenge * np.abs(vor_in - label_in), axis=(0, 2))
                abstand += np.sum((vor - vor_in) ** 2, axis=(0, 2))
                totals += np.sum(laenge ** 2, axis=(0, 2))
                n += u[sel].size
            if n:
                result[eps, r] = totals / n, np.minimum(innen, totals) / n, abstand / n
    return result


def fehlerbild(aus, werte, modelle, exakt):
    import matplotlib.pyplot as plt

    fig, axs = plt.subplots(2, 3, figsize=(14, 8), squeeze=False, sharex=True, layout="constrained")
    tab = ["| Modell | ε | Runde | σ zum Cache | Fehleranteil in der Box | RMS-Abstand zur Box |",
           "|---|---:|---|---:|---:|---:|"]
    for row, eps in enumerate((0, 0.01)):
        for r in range(3):
            ax = axs[row, r]
            if (eps, r) in werte:
                gesamt, innen, abstand = werte[eps, r]
                aussen = gesamt - innen
                y = np.arange(len(modelle))
                ax.barh(y, innen, label="innerhalb", color="#56899b")
                ax.barh(y, aussen, left=innen, label="außerhalb", color="#c25c3f")
                for n, g, b, d in zip(modelle, gesamt, innen, abstand):
                    anteil = f"{b / g:.1%}" if g > 0 else "–"
                    tab.append(f"| {name(n)} | {eps:g} | {RUNDEN[r]} | {np.sqrt(g):.4f} | {anteil} | {np.sqrt(d):.4f} |")
            else:
                ax.text(0.5, 0.5, "Keine Zustände in der Auswahl", transform=ax.transAxes, ha="center", va="center")
            ax.set_yticks(range(len(modelle)), [name(n) for n in modelle] if r == 0 else [])
            ax.set_title(f"{RUNDEN[r]}, ε = {eps:g}")
            if row == 1:
                ax.set_xlabel("MSE in u")
    legend = next((ax.get_legend_handles_labels() for ax in axs.flat if ax.get_legend_handles_labels()[0]), None)
    if legend:
        fig.legend(*legend, loc="outside lower center", ncols=2)
    result = [bild(aus, "02_fehler_je_runde.png", fig), "",
              "Je Anlage wird der quadrierte Labelfehler nach dem Längenanteil der Strecke vom Cache-Label zum "
              "Vorschlag innerhalb und außerhalb der L2-Box aufgeteilt. Die beiden Anteile addieren sich zur MSE. "
              "Der Abstand vom Vorschlag zur L2-Box steht separat als untere Schranke für den Abstand zur exakten Menge.",
              "", *tab]
    if not exakt:
        return result + ["", fehlend("L3")]
    result.extend(["", "Direkte Prüfung der Modellvorschläge auf der geschichteten L3-Stichprobe. "
                   "Grenzfälle bleiben separat, falls die Höhenschranken keine eindeutige Entscheidung liefern.", "",
                   "| Modell | Runde | n | Treffer ε=0 | Treffer ε=1 % | Offen (0 / 1 %) | "
                   "In Box, Höhe unterschritten (0 / 1 %) | Median Höhenverlust (Schranken) |",
                   "|---|---|---:|---:|---:|---:|---:|---:|"])
    rg = np.concatenate([rundengruppe(b["runde"]) for _, b in exakt])
    getroffen = np.concatenate([b["treffer"] for _, b in exakt])
    in_box = np.concatenate([b["in_box"] for _, b in exakt])
    lo = np.concatenate([b["verlust_lo"] for _, b in exakt])
    hi = np.concatenate([b["verlust_hi"] for _, b in exakt])
    for r in range(3):
        sel = rg == r
        for j, netz in enumerate(modelle):
            if np.any(sel):
                t = getroffen[sel, :, j]
                off = (t == -1).sum(axis=0)
                quote = 100 * (t == 1).mean(axis=0)
                falsch = np.count_nonzero(in_box[sel, :, j] & (t == 0), axis=0)
                result.append(f"| {name(netz)} | {RUNDEN[r]} | {len(t)} | {quote[0]:.1f} % | {quote[1]:.1f} % | "
                              f"{off[0]} / {off[1]} | {falsch[0]} / {falsch[1]} | "
                              f"{np.median(lo[sel, j]):.4g}–{np.median(hi[sel, j]):.4g} |")
    return result


def struktur(aus, oben, exakt):
    import matplotlib.pyplot as plt

    x = np.concatenate([b["x"].ravel() for _, b in oben])
    box = np.concatenate([b["box_u"][:, 2].reshape(-1, 2) for _, b in oben])
    anker = (x <= 1e-9, (x > 1e-9) & (x < 1 - 1e-9), x >= 1 - 1e-9)
    fig, ax = plt.subplots(figsize=(7, 4))
    for j, label in enumerate(("−∞ links", "+∞ rechts")):
        rate = [(~np.isfinite(box[sel, j])).mean() if sel.any() else np.nan for sel in anker]
        ax.bar(np.arange(3) + (j - 0.5) * 0.32, rate, width=0.32, label=label)
    ax.set_xticks(range(3), ["ŷ = 0", "0 < ŷ < 1", "ŷ = 1"])
    ax.set_ylabel("Anteil unbeschränkter Koordinaten")
    ax.legend()
    tab = ["| Anlagen | Runde | n Koordinaten | Anteil endlich | Mittlere endliche Breite in u (ε=1 %) |",
           "|---:|---|---:|---:|---:|"]
    for m in sorted({b["x"].shape[1] for _, b in oben}):
        instanzen = [b for _, b in oben if b["x"].shape[1] == m]
        for r in range(3):
            seiten = np.concatenate([b["box_u"][rundengruppe(b["runde"]) == r, 2].reshape(-1, 2) for b in instanzen])
            if not len(seiten):
                continue
            endlich = np.isfinite(seiten).all(axis=1)
            breite = seiten[endlich, 1] - seiten[endlich, 0]
            text = f"{breite.mean():.4g}" if len(breite) else "–"
            tab.append(f"| {m} | {RUNDEN[r]} | {len(seiten)} | {endlich.mean():.1%} | {text} |")
    unten = [bild(aus, "03_boxstruktur.png", fig), "", *tab]
    if exakt:
        for i, eps in enumerate((0, 0.01)):
            v = np.concatenate([b["outer"][:, i].reshape(-1, 2) for _, b in exakt])
            w = np.concatenate([b["box"][:, i].reshape(-1, 2) for _, b in exakt])
            endlich = np.isfinite(v).all(axis=1) & np.isfinite(w).all(axis=1)
            positiv = endlich & ((w[:, 1] - w[:, 0]) > 1e-6)
            extra_inf = (~np.isfinite(v) & np.isfinite(w)).any(axis=1).sum()
            ratio = np.median((v[positiv, 1] - v[positiv, 0]) / (w[positiv, 1] - w[positiv, 0])) if positiv.any() else np.nan
            text = f"{ratio:.3g}" if np.isfinite(ratio) else "nicht bestimmbar"
            unten.extend(["", f"ε={eps:g} · Median L2-/L3-Breite in λ bei {positiv.sum()} endlichen Paaren "
                          f"mit positiver L3-Breite {text}. L2 zusätzlich unbeschränkt in {extra_inf} Koordinaten."])
    else:
        unten += ["", fehlend("L3")]
    bnc = daten(aus, "ystern")
    if bnc:
        luecke = max(float(np.max(v["mip_luecke"])) for _, v in bnc)
        unten += ["", f"L5 enthält {sum(len(v['idx']) for _, v in bnc)} Szenarien an gespeicherten B&C-Punkten. "
                  f"Größte absolute B&C-Lücke der ausgewählten Referenzläufe {luecke:.4g}."]
    else:
        unten += ["", fehlend("L5")]
    return unten


def rauschbild(aus, modelle):
    import matplotlib.pyplot as plt

    d = daten(aus, "rauschen")
    if not d:
        return [fehlend("L6")]
    fig, ax = plt.subplots(figsize=(8, 4))
    for k, label in [(1, "Kaltstart LP"), (2, "Nullstart")]:
        xy = []
        for r in range(3):
            u = [b["u"][rundengruppe(b["runde"]) == r] for _, b in d]
            u = [v[:, k] - v[:, 0] for v in u]
            u = np.concatenate([v.ravel() for v in u])
            u = u[np.isfinite(u)]
            xy.append(np.sqrt(np.mean(u ** 2)) if len(u) else np.nan)
        ax.plot(range(3), xy, "o-", label=label)
    modelldaten = {p.stem: m for p, m in daten(aus, "modelle")}
    for n in ("k37", "gnn", "szen_ohne_e3"):
        if n not in modelle:
            continue
        j = list(modelle).index(n)
        xy = []
        for r in range(3):
            d_zu_label = []
            for pfad, b in d:
                if pfad.stem not in modelldaten:
                    continue
                md = modelldaten[pfad.stem]
                ids = b["idx"][rundengruppe(b["runde"]) == r]
                _, _, idx = np.intersect1d(ids, md["idx"], return_indices=True)
                d_zu_label.extend((md["P"][idx, j] - md["U"][idx]).ravel())
            xy.append(np.sqrt(np.mean(np.square(d_zu_label))) if d_zu_label else np.nan)
        ax.plot(range(3), xy, "x--", label=name(n))
    ax.set_xticks(range(3), RUNDEN)
    ax.set_ylabel("RMS-Abstand zum Cache in u")
    ax.legend()
    return [bild(aus, "04_labelrauschen.png", fig),
            "Die beiden Wiederholungen verwenden das historische normierte Orakel. Ihre Werte allein "
            "geben noch keinen Aufschluss über die Mitgliedschaft in der unnormierten Optimalmenge. "
            "Die Modellfehler verwenden dieselben Zustände aus L6."]


def beispiele(aus):
    import matplotlib.pyplot as plt

    zeilen = []
    for pfad, d in daten(aus, "schnitt2d", teile=True):
        fig, axs = plt.subplots(1, len(d["paare"]), figsize=(5 * len(d["paare"]), 4), squeeze=False)
        for k, (ax, (i, j)) in enumerate(zip(axs[0], d["paare"])):
            for e in reversed(range(len(d["eps"]))):
                eps = d["eps"][e]
                poly = d[f"polygon_{k}_{e}"]
                if len(poly):
                    ax.fill(*poly.T, alpha=0.19, label=f"ε={eps:g}")
                    ax.plot(*np.vstack((poly, poly[0])).T, linewidth=1)
            for label, p in zip(d["modelle"], d["punkte"]):
                ax.scatter(p[i], p[j], s=20, label=name(label), marker="x" if label == "Cache" else "o")
            lo, hi = d[f"fenster_{k}"].min(axis=0), d[f"fenster_{k}"].max(axis=0)
            ax.set(xlabel=f"λ Anlage {i+1}", ylabel=f"λ Anlage {j+1}", xlim=(lo[0], hi[0]), ylim=(lo[1], hi[1]))
        handles, labels = axs[0, 0].get_legend_handles_labels()
        fig.legend(handles, labels, loc="outside upper center", ncols=5, fontsize=8)
        zeilen.append(bild(aus, f"05a_schnitt_{pfad.parent.name}_{pfad.stem}.png", fig))
    if not zeilen:
        zeilen.append(fehlend("L7"))
    else:
        zeilen.extend(["", "Die Polygone zeigen Schnitte im dargestellten Rechteck. Die übrigen Koordinaten "
                       "sind beim ermittelten unnormierten Optimum fixiert. Marker sind Projektionen der Vorschläge "
                       "auf die beiden Achsen."])
    treppen = daten(aus, "treppe", teile=True)
    for pfad, d in treppen:
        fig, axs = plt.subplots(1, len(d["j"]), figsize=(3 * len(d["j"]) + 2, 3.8), squeeze=False)
        for ax, j, box in zip(axs[0], d["j"], d["box"]):
            werte = box[np.isfinite(box)]
            ymin, ymax = (werte.min(), werte.max()) if len(werte) else (-1, 1)
            rand = max(0.1, 0.12 * (ymax - ymin))
            ymin, ymax = ymin - rand, ymax + rand
            x = d["punkte"]
            ax.vlines(x, np.clip(box[:, 0], ymin, ymax), np.clip(box[:, 1], ymin, ymax), color="#2a7379")
            ax.scatter(x[np.isneginf(box[:, 0])], np.full(np.isneginf(box[:, 0]).sum(), ymin), marker="v")
            ax.scatter(x[np.isposinf(box[:, 1])], np.full(np.isposinf(box[:, 1]).sum(), ymax), marker="^")
            ax.scatter(np.tile(x, 2), np.r_[np.clip(box[:, 0], ymin, ymax), np.clip(box[:, 1], ymin, ymax)], s=8)
            ax.set(xlabel=f"ŷ Anlage {j+1}", ylabel="λ", ylim=(ymin, ymax))
        zeilen.append(bild(aus, f"05b_treppe_{pfad.parent.name}_{pfad.stem}.png", fig))
    if not treppen:
        zeilen += ["", fehlend("L8")]
    return zeilen


def glattheit(aus):
    import matplotlib.pyplot as plt

    d = daten(aus, "glatt", teile=True)
    if not d:
        return [fehlend("L9")]
    fig, ax = plt.subplots(figsize=(8, 4))
    tab = ["| Zustand | Änderung | Median Verschiebung endlicher Boxgrenzen in u | Geänderter Endlichkeitsstatus |",
           "|---|---|---:|---:|"]
    k = 0
    for p, b in d:
        basis = b["basis_u"]
        for art in ("q", "c"):
            v = b["box_u"][b["varianten"] == art]
            end = np.isfinite(v) & np.isfinite(basis)
            delta = np.full(v.shape, np.nan)
            np.subtract(v, basis, out=delta, where=end)
            werte = np.nanmedian(np.abs(delta).reshape(len(v), -1), axis=1)
            ax.scatter(np.repeat(k, len(werte)), werte, color="#377c74" if art == "q" else "#aa604b")
            tab.append(f"| {p.parent.name}/{p.stem} | {art} | {np.nanmedian(werte):.4g} | "
                       f"{np.count_nonzero(np.isfinite(v) != np.isfinite(basis))} |")
            k += 1
    ax.set_xticks(np.arange(k), ["q" if i % 2 == 0 else "c" for i in range(k)])
    ax.set_ylabel("Medianverschiebung je Störung in u")
    return [bild(aus, "06_glattheit.png", fig), "", *tab]


def online(aus, werte, modelle):
    import matplotlib.pyplot as plt

    d = daten(aus, "online")
    if not d:
        return [fehlend("L10")], [fehlend("L10")]
    arme = sorted({str(v["arm"]) for _, v in d})
    fig, ax = plt.subplots(figsize=(10, 4.5))
    tab = ["| Verfahren | Instanzen mit KP | Cuts bis KP | Median rel. Höhenverlust | "
           "Median RMS-Abstand zur Box in u | Median B&C-Zeit gelöster KP (s) |",
           "|---|---:|---:|---:|---:|---:|"]
    kosten = {}
    for k, arm in enumerate(arme):
        werte_arm = [v for _, v in d if str(v["arm"]) == arm]
        v = [v for v in werte_arm if v["kp_n"] > 0]
        gap = np.concatenate([v0["rel_gap"][v0["am_kp"]] for v0 in v]) if v else np.array([])
        dist = np.concatenate([v0["abstand_box_u"][v0["am_kp"]] for v0 in v]) if v else np.array([])
        bnc = [float(v0["zeit_bnc"]) for v0 in v if bool(v0["optimal_bnc"]) and np.isfinite(v0["zeit_bnc"])]
        if len(gap):
            p10, median, p90 = np.quantile(gap, [0.1, 0.5, 0.9])
            ax.errorbar(k, median, yerr=[[median - p10], [p90 - median]], fmt="o", capsize=3)
            btext = f"{np.median(bnc):.1f}" if len(bnc) else "–"
            tab.append(f"| {name(arm)} | {len(v)} | {len(gap)} | {median:.3%} | {np.median(dist):.4g} | {btext} |")
        else:
            tab.append(f"| {name(arm)} | 0 | – | – | – | – |")
        secs = [float(v0["sek_vorschlag"]) for v0 in werte_arm if np.isfinite(v0["sek_vorschlag"])]
        if secs and arm in ONLINE_MODELL:
            kosten[ONLINE_MODELL[arm]] = float(np.median(secs))
    ax.set_xticks(range(len(arme)), [name(a) for a in arme], rotation=15, ha="right")
    ax.set_ylabel("Relativer Höhenverlust an y* (P10, Median, P90)")
    zeilen = [bild(aus, "07_online_an_ystern.png", fig), "", *tab, "",
              "Gezeigt sind gültige Zeilen mit positivem θ-Faktor bis zum gespeicherten KP-Stand 0,5 %. "
              "Die Normierung für die Online-Höhe ist max(|Qₛ(y*)|, 1), für u gilt θ=0, da kein Anker gespeichert ist. "
              "B&C-Zeiten verwenden gelöste Stände. Rohdaten enthalten auch die spätere Bahn."]
    punkte = [(n, sek, np.sqrt(werte[0.01, 2][2][list(modelle).index(n)])) for n, sek in kosten.items()
              if (0.01, 2) in werte and n in modelle]
    if not punkte:
        return zeilen, [fehlend("L2/L4/L10")]
    fig, ax = plt.subplots(figsize=(7.5, 4))
    for n, x, y in punkte:
        ax.scatter(x, y)
        ax.annotate(name(n), (x, y), xytext=(5, 4), textcoords="offset points")
    ax.set(xscale="log", xlabel="Online-Zeit je Szenariovorschlag (s, Median je Instanz)",
           ylabel="RMS-Abstand zur L2-Box in u, Runde ≥4, ε=1 %")
    return zeilen, [bild(aus, "08_guete_und_kosten.png", fig),
                    "Die Zeit je Vorschlag stammt aus dem Vorschlagsprotokoll des gesamten Laufs. Modelle ohne "
                    "passenden Online-Arm haben keinen Messpunkt."]


def bericht(aus):
    import matplotlib
    matplotlib.use("Agg")

    aus = Path(aus)
    aus.mkdir(parents=True, exist_ok=True)
    pfad = aus / "meta.json"
    meta = json.loads(pfad.read_text(encoding="utf-8")) if pfad.is_file() else {}
    oben, exakt = daten(aus, "boxen_oben"), daten(aus, "boxen_exakt")
    z, modelle = unterstuetzung(aus)
    werte = fehlerwerte(z, modelle) if z else {}
    zz = ["# SSLP · Detailanalyse der Lagrange-Multiplikatoren", "",
          "Die Hauptfrage ist, wie oft Vorschläge ab Runde 4 innerhalb der unnormierten Optimalmenge Λ* oder "
          "der 1-%-Nahoptimalmenge liegen.", "",
          "Historische Labels stammen aus dem normierten Produktionsorakel. Die geometrische Auswertung verwendet "
          "das separat zertifizierte Maximum der unnormierten Cuthöhe minus der gespeicherten θ-Schätzung. "
          "Für Box-LPs liegt das Niveau um die numerische Höhentoleranz max(10⁻⁶, 10⁻⁸·|h|) tiefer.", ""]
    if meta:
        zz += [f"Auswahl mit {meta['zustaende']} Zuständen aus {len(meta['instanzen'])} Instanzen."
               + (" Rauchtest mit reduziertem Umfang." if meta.get("rauch") else ""), ""]
    if oben:
        cache_gap = np.concatenate([b["h_lo"] - b["cache_hi"] for _, b in oben])
        tol = np.maximum(1e-6, 1e-8 * np.abs(np.concatenate([b["h_hi"] for _, b in oben])))
        replay = np.concatenate([b["replay_abstand_u"] for _, b in oben])
        h_diff = np.concatenate([np.abs(b["replay_h"] - b["cache_h"]) for _, b in oben])
        gueltig = np.isfinite(h_diff)
        h_text = f"{np.median(h_diff[gueltig]):.4g}" if gueltig.any() else "–"
        r_text = f"{np.nanmedian(replay):.4g}" if np.isfinite(replay).any() else "–"
        zz += [f"L1 · Bei {np.count_nonzero(cache_gap > tol)} von {len(cache_gap)} Zuständen ist das Cache-Label "
               f"nachweisbar unter dem unnormierten Maximum. Median der Replay-Abweichung in h {h_text}, "
               f"Median des RMS-Abstands in u {r_text}.", ""]
    else:
        zz += [fehlend("L1/L2"), ""]
    l4 = aus / "modelle" / "fertig.json"
    if l4.is_file():
        refs = json.loads(l4.read_text(encoding="utf-8"))["referenz"]
        fehlt = [n for n, wert in refs.items() if wert is None]
        zz += [f"L4 · Ungerundete Referenzen für {len(refs) - len(fehlt)} von {len(refs)} "
               "Modell-Faltungs-Kombinationen geprüft.", ""]
        if fehlt:
            zz += ["Fehlende Referenzen für " + ", ".join(fehlt) + ".", ""]
    online_zeilen, kosten_zeilen = online(aus, werte, modelle)
    abschnitte = [
        ("1 · Merkmale und Koordinatenboxen", [zeilenbild(aus, z, modelle, meta), "",
         "Die Balken verwenden ε=1 %. Die Randwertachse nutzt die vorhandene LP-Rekursdifferenz beim Setzen der "
         "Koordinate auf das gegenüberliegende gerundete Ende. Dreiecke markieren unbeschränkte Grenzen."]
         if z and meta else [fehlend("L2/L4")]),
        ("2 · Fehlerzerlegung und direkte Mitgliedschaft", fehlerbild(aus, werte, modelle, exakt) if werte else [fehlend("L2/L3/L4")]),
        ("3 · Struktur der Boxen", struktur(aus, oben, exakt) if oben else [fehlend("L2/L3/L5")]),
        ("4 · Label-Rauschen", rauschbild(aus, modelle)),
        ("5 · Zweidimensionale Schnitte und Ankervariation", beispiele(aus)),
        ("6 · Änderungen der Daten", glattheit(aus)),
        ("7 · Online-Cuts am B&C-Punkt", online_zeilen),
        ("8 · Güte und Kosten", kosten_zeilen),
        ("Learnings", ["Die Folgerungen für das nächste Netzkonzept werden nach der Auswertung des vollständigen Laufs ergänzt."]),
    ]
    for titel, teil in abschnitte:
        zz += [f"## {titel}", "", *teil, ""]
    ziel = aus / "BERICHT.md"
    tmp = ziel.with_suffix(".tmp.md")
    tmp.write_text("\n".join(zz), encoding="utf-8")
    tmp.replace(ziel)
    print(ziel, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--aus", type=Path, default=STANDARD_AUS)
    bericht(parser.parse_args().aus)
