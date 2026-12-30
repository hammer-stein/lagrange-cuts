"""Zweites Maß „Zeit bis 1 % Lücke“ (T1), nachträglich aus fertigen Aufträgen (30.12.2026).

Nutzerentscheid 30.12.2026: T1 wird ab jetzt in allen Läufen mitgeschrieben. Hauptmaß bleibt die Paper-Regel.

T1 (für RLS* und NLrb gleich):
- **Obere Schranke:** je Instanz EIN fester Bezug für alle Arme, U = kleinste exakt bewertete obere Schranke, die
  irgendein Arm der Suite auf dieser Instanz gefunden hat (B&C aller Stände, auch BDD3). Kein Arm benutzt seine eigene.
- **Uhr:** Wirtsuhr des Arms bis zum Stand der Paper-Regel, danach die Baumuhr seines B&C an diesem Stand.
- **T1** = erster Zeitpunkt mit U − LB ≤ 1 % · |U|. Wurzel: Phasenenden aus `wurzel.json` (alle Arme gleich fein,
  Phase = |S| bearbeitete Szenarien). Baum: `BestBd` aus dem Gurobi-Protokoll `baum_<stand>.log` (Sekundentakt).
- Nie erreicht: T1 = Zeitgrenze des Auftrags, `erreicht` = False. Fehlt das Protokoll, zählt das Ende des B&C
  (`grob` = True, T1 ist dann eine obere Grenze).
- `u_rest_pct`: Abstand von U zur besten unteren Schranke aller Arme. So weit kann U höchstens über dem Optimum liegen.
T1 ist KEINE Lösezeit: U kennt der Arm an der Wurzel nicht. Es misst, wie schnell die untere Schranke steigt.

Aufruf über das Problem, aus dessen Ordner (`cfls.paket_c`, `fmcnd.paket_c`, `snip_wirt.paket_c`, `smrcsp.teil1`):
  python -m <modul> eins_prozent <suite>        T1 der Aufträge in S3_E (S3, Hauptlauf und Probe schreiben es selbst)
Rechnet erst, wenn alle Aufträge einer Stufe fertig sind, nur aus deren Dateien: Verlauf und Zeiten der Läufe bleiben
unberührt. Die Wurzel endet weiter nach der Paper-Regel, nie bei 1 % (Nutzerentscheid 30.12.2026).
"""
from __future__ import annotations

import math
import re
from pathlib import Path

LUECKE = 0.01
_ZEILE = re.compile(r"\s(\S+)\s+(-?\d[\d.e+-]*)\s+(\d[\d.]*%|-)\s+(\S+)\s+(\d+)s\s*$")
_ENDE = re.compile(r"Explored .* in ([\d.]+) seconds")
_SCHRANKE = re.compile(r"best bound (-?[\d.e+-]+)")


def baum_spur(log: Path) -> list[tuple[float, float]]:
    """(Zeit, BestBd) aus einem Gurobi-Protokoll; bei angehängten Versuchen nur der letzte."""
    text = Path(log).read_text(encoding="utf-8", errors="replace")
    text = text[max(text.rfind("Optimize a model with"), 0):]
    spur, ende = [], None
    for zeile in text.splitlines():
        if m := _ZEILE.search(zeile):
            spur.append((float(m[5]), float(m[2])))
        elif m := _ENDE.search(zeile):
            ende = float(m[1])
        elif ende is not None and (m := _SCHRANKE.search(zeile)):
            spur.append((ende, float(m[1])))
    return spur


def _obere(k: dict) -> float | None:
    """Exakt bewertete obere Schranke eines B&C (`ub_exakt`, sonst `wert`), None wenn keine."""
    for u in (k.get("ub_exakt"), k.get("wert")):
        if u is not None and math.isfinite(u):
            return float(u)
    return None


def _lesen(o: Path) -> tuple[dict, dict | None]:
    from netz_sslp.paket_c import lesen
    e = lesen(o / "ergebnis.json")
    if (o / "orakel.json").exists():
        e["kandidaten"] = {**e["kandidaten"], **lesen(o / "orakel.json")["kandidaten"]}
    return e, lesen(o / "wurzel.json") if (o / "wurzel.json").exists() else None


def _baum(o: Path, i, k: dict, grenze: float) -> tuple[float | None, bool]:
    """Erster Zeitpunkt (Gesamtuhr) mit BestBd ≥ grenze im B&C an Stand i; (None, …) = nicht erreicht."""
    log = o / f"baum_{i}.log"
    if log.exists():
        for t, b in baum_spur(log):
            if b >= grenze:
                return k["wurzel"] + min(t, k["zeit"]), False
    if k["schranke"] is not None and k["schranke"] >= grenze:      # Protokoll fehlt oder endet knapp davor
        return k["gesamt"], not log.exists()
    return None, not log.exists()


def t1(o: Path, u: float) -> dict:
    """T1 eines Auftrags entlang der Paper-Regel gegen den festen Bezug u."""
    e, w = _lesen(o)
    grenze = u - LUECKE * abs(u)
    limit = float(e["zeitlimit"])
    if w is None:                                                   # Arm ohne Stände (BDD3): kein Verlauf
        return dict(t1=None, erreicht=None, grob=None, wo=None)
    for i, s in sorted(((int(i), s) for i, s in w["staende"].items())):
        if i <= e["paper"] and s["lb"] >= grenze:
            return dict(t1=min(s["zeit"], limit), erreicht=s["zeit"] <= limit, grob=False, wo="wurzel", stand=i)
    k = e["kandidaten"].get(str(e["paper"]))
    t, grob = _baum(o, e["paper"], k, grenze) if k else (None, False)
    if t is None or t > limit:
        return dict(t1=limit, erreicht=False, grob=grob, wo=None)
    return dict(t1=t, erreicht=True, grob=grob, wo="baum")


def bezug(ordner: list[Path]) -> dict:
    """U und sein möglicher Abstand zum Optimum aus allen Aufträgen einer Instanz."""
    us, lbs = [], []
    for o in ordner:
        e, w = _lesen(o)
        for k in e["kandidaten"].values():
            us += [_obere(k)]
            lbs += [k["schranke"]]
        lbs += [s["lb"] for s in w["staende"].values()] if w else []
    us, lbs = [x for x in us if x is not None], [x for x in lbs if x is not None and math.isfinite(x)]
    if not us:
        return dict(u=None, u_rest_pct=None)
    u = min(us)
    return dict(u=u, u_rest_pct=100 * max(u - max(lbs), 0.0) / max(abs(u), 1e-10) if lbs else None)


def _statistik(zeit: dict, inst: list[str], arm: str, ref: str) -> dict:
    """SGM-Faktor, Siege und Vorzeichentest wie `paket_c.vergleich`."""
    from netz_sslp.paket_c import vergleich
    erg = {(n, a): dict(paper="x", zeitlimit=zeit[n, a], kandidaten={}) for n in inst for a in (arm, ref)}
    s = vergleich(erg, inst, arm, ref, "paper")
    return {k: s[k] for k in ("sgm", "sgm_bezug", "faktor", "siege", "niederlagen", "n", "p")}


def auswerten(ordner: dict[tuple[str, str], Path], ref: str = "rls") -> dict:
    """`ordner`: (Instanz, Arm) → Auftragsordner. T1 je Auftrag und jeder Arm mit Verlauf gegen `ref`."""
    inst = list(dict.fromkeys(n for n, _ in ordner))
    arme = list(dict.fromkeys(a for _, a in ordner))
    aus = dict(luecke=LUECKE, bezug="kleinste exakt bewertete obere Schranke aller Arme der Instanz, für alle Arme gleich",
               instanzen={}, vergleiche={})
    zeit = {}
    for n in inst:
        b = bezug([ordner[n, a] for a in arme])
        werte = {a: t1(ordner[n, a], b["u"]) if b["u"] is not None else dict(t1=None, erreicht=None) for a in arme}
        zeit.update({(n, a): v["t1"] for a, v in werte.items()})
        aus["instanzen"][n] = dict(b, **werte)
    for a in arme:
        gemeinsam = [n for n in inst if zeit[n, a] is not None and zeit[n, ref] is not None]
        if a != ref and gemeinsam:
            aus["vergleiche"][f"{a}/{ref}"] = dict(
                _statistik(zeit, gemeinsam, a, ref),
                nicht_erreicht=sum(not aus["instanzen"][n][a]["erreicht"] for n in gemeinsam),
                nicht_erreicht_bezug=sum(not aus["instanzen"][n][ref]["erreicht"] for n in gemeinsam),
                grob=sum(bool(aus["instanzen"][n][x]["grob"]) for n in gemeinsam for x in (a, ref)))
    return aus


def mitschreiben(ordner: dict, ziel: Path, ref: str = "rls") -> dict | None:
    """Aus S3, Hauptlauf und Probe aufgerufen. Nur Auskunft: ein Fehler hier hält keinen Lauf an."""
    from netz_sslp.paket_c import schreiben
    try:
        aus = auswerten(ordner, ref)
        schreiben(ziel, aus)
        print("ZEIT BIS 1 % " + "; ".join(
            f"{v}: faktor={s['faktor']:.3f} siege={s['siege']}/{s['n']} p={s['p']:.3f} nicht erreicht "
            f"{s['nicht_erreicht']}/{s['nicht_erreicht_bezug']}" for v, s in aus["vergleiche"].items()), flush=True)
        return aus
    except Exception as f:                                          # noqa: BLE001 (nur Auskunft)
        print(f"ZEIT BIS 1 % nicht berechnet: {type(f).__name__}: {f}", flush=True)
        return None


def ordner_finden(wurzel: Path) -> dict[tuple[str, str], Path]:
    """Fertige Aufträge `<instanz>__<arm>`; nur Instanzen, auf denen jeder vorkommende Arm fertig ist."""
    alle = {}
    for o in sorted(Path(wurzel).iterdir()):
        if (o / "ergebnis.json").exists() and "__" in o.name:
            n, a = o.name.rsplit("__", 1)
            alle[n, a] = o
    arme = {a for _, a in alle}
    voll = {n for n, _ in alle if all((n, a) in alle for a in arme)}
    return {k: o for k, o in alle.items() if k[0] in voll}
