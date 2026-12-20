"""S3-Training und Freigabe, S4-Freigabe und Hauptlauf für FMCND."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from .paket import E, P, T, ZEIT_RLS, ZEIT_TAB2, ZEIT_TAB2_WURZEL, _job, _sgm, _urteil, ausfuehren, fertig, lesen

SAATEN = ("1", "2", "3")


def _lesen(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _schreiben(path: Path, data) -> None:
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, allow_nan=False), encoding="utf-8")
    tmp.replace(path)


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _arm(arm, inst, config, zeit):
    base = dict(instanz=inst, seed=0, orakel_staende=config.get("orakel_staende", False))
    if arm == "bdd3":
        return dict(base, verfahren="bdd3", konfig=config["bdd3"], variante="BDD3",
                    zeit_wurzel=min(zeit / 2, ZEIT_TAB2_WURZEL), zeit_gesamt=zeit)
    if arm == "rls":
        return dict(base, verfahren="rls", konfig=config["rls"], zeit=zeit)
    saat = arm.removeprefix("nlrb")
    return dict(base, verfahren="nlrb", konfig=config["rls"], modell=config["modelle"][saat]["pfad"], zeit=zeit)


def _jobs(suite, block, namen, arme, config, zeit):
    return [_job(suite / block / f"{n}__{a}", _arm(a, n, config, zeit)) for n in namen for a in arme]


def _vergleich(suite, block, namen, arm, bezug, zeit):
    from netz_sslp.nacht2 import vorzeichen_p
    import numpy as np

    erg = {e["_job"]: e for e in lesen(suite / block)}
    paare = []
    for n in namen:
        werte = [erg[f"{n}__{a}"] for a in (arm, bezug)]
        paare.append([min(float(e["zeit"]), zeit) if e["geloest"] else zeit for e in werte])
    x, y = zip(*paare)
    a, b = _sgm(x), _sgm(y)
    return dict(sgm_nlrb=a, sgm_bezug=b, q=(a + 10) / (b + 10), siege=sum(i < j for i, j in paare),
                n=len(paare), p=float(vorzeichen_p(np.asarray(x) - np.asarray(y))))


def s3(a) -> None:
    from .training import trainieren

    suite = a.suite
    rls = _lesen(suite / "wahl_s2.json")["wahl"]
    if rls is None:
        raise RuntimeError("S2 hat keinen RLS-Arm freigegeben")
    manifest = suite / "S3_modelle.json"
    if manifest.exists():
        modelle = _lesen(manifest)
    else:
        modelle = {s: dict(pfad=p, sha256=_sha(Path(p))) for s, p in
                    trainieren(suite, a.torch_python, a.parallel).items()}
        _schreiben(manifest, modelle)
    _pruefe_modelle(modelle)
    arme = ["nlrb" + s for s in SAATEN]
    jobs = _jobs(suite, "S3", E, ["rls", *arme], dict(rls=rls, modelle=modelle), ZEIT_RLS)
    ausfuehren(jobs, a.parallel, suite / "lauf.log")
    if not all(map(fertig, jobs)):
        _urteil(suite, "URTEIL S3: halt unvollständiger Vergleich")
        return
    vergleiche = {arm: _vergleich(suite, "S3", E, arm, "rls", ZEIT_RLS) for arm in arme}
    frei = all(v["q"] <= 0.90 and v["siege"] >= 11 for v in vergleiche.values())
    _schreiben(suite / "s3.json", dict(frei=frei, modelle=modelle, vergleich=vergleiche))
    _urteil(suite, f"URTEIL S3: {'frei' if frei else 'halt'} {json.dumps(vergleiche)}")


def _pruefe_modelle(modelle):
    for saat in SAATEN:
        m = modelle[saat]
        if _sha(Path(m["pfad"])) != m["sha256"]:
            raise RuntimeError(f"Modell für Saat {saat} weicht vom SHA-256 ab")


def _orakel_jobs(suite, block, jobs, zeit):
    return [_job(suite / block / j.name, dict(verfahren="orakel_wechsel", quelle=str(j),
                                               instanz=_lesen(j / "auftrag.json")["instanz"], zeit=zeit))
            for j in jobs]


def s4(a) -> None:
    suite = a.suite
    s3j = _lesen(suite / "s3.json")
    if not s3j["frei"]:
        _urteil(suite, "URTEIL S4: halt S3 ohne Freigabe")
        return
    _pruefe_modelle(s3j["modelle"])
    config = dict(bdd3=_lesen(suite / "wahl_s1.json")["wahl"], rls=_lesen(suite / "wahl_s2.json")["wahl"],
                  modelle=s3j["modelle"], P=P, T=T, zeit=ZEIT_TAB2, orakel_staende=True, arme=["bdd3", "rls", *["nlrb" + s for s in SAATEN]],
                  merkmale_sha256=_sha(Path(__file__).with_name("merkmale.py")))
    jobs = _jobs(suite, "S4_rauch", E[:1], config["arme"], config, 600)
    ausfuehren(jobs, a.parallel, suite / "lauf.log")
    if not all(map(fertig, jobs)):
        _urteil(suite, "URTEIL S4: halt Fehler im Rauchtest")
        return
    wechsel = _orakel_jobs(suite, "S4_rauch_orakel", jobs, 600)
    ausfuehren(wechsel, a.parallel, suite / "lauf.log")
    if not all(map(fertig, wechsel)):
        _urteil(suite, "URTEIL S4: halt Fehler im Orakel-Rauchtest")
        return
    pfad = suite / "HAUPTLAUF_KONFIG.json"
    if pfad.exists() and _lesen(pfad) != config:
        raise RuntimeError("Die Hauptlaufkonfiguration ist bereits eingefroren")
    _schreiben(pfad, config)
    (suite / "HAUPTLAUF_KONFIG.sha256").write_text(_sha(pfad) + "\n", encoding="utf-8")
    _urteil(suite, f"URTEIL S4: bereit sha256={_sha(pfad)}")


def hauptlauf(a) -> None:
    from . import rls_wirt  # bindet den gemeinsamen SSLP-Kern ein

    suite = a.suite
    pfad = suite / "HAUPTLAUF_KONFIG.json"
    if _sha(pfad) != (suite / "HAUPTLAUF_KONFIG.sha256").read_text().strip():
        raise RuntimeError("Hauptlaufkonfiguration weicht vom SHA-256 ab")
    config = _lesen(pfad)
    _pruefe_modelle(config["modelle"])
    if config["merkmale_sha256"] != _sha(Path(__file__).with_name("merkmale.py")):
        raise RuntimeError("Das Merkmalsrezept weicht vom SHA-256 ab")
    namen = config["P"] + config["T"]
    jobs = _jobs(suite, "H", namen, config["arme"], config, config["zeit"])
    ausfuehren(jobs, a.parallel, suite / "lauf.log")
    if not all(map(fertig, jobs)):
        _urteil(suite, "URTEIL Hauptlauf: halt unvollständiger Vergleich")
        return
    def auswertung(block, datei):
        vergleiche = {
            menge: {arm: {ref: _vergleich(suite, block, config[menge], arm, ref, config["zeit"])
                           for ref in ("bdd3", "rls")}
                    for arm in config["arme"] if arm.startswith("nlrb")}
            for menge in ("P", "T")
        }
        _schreiben(suite / datei, vergleiche)

    auswertung("H", "hauptlauf_paper.json")
    wechsel = _orakel_jobs(suite, "H_orakel", jobs, config["zeit"])
    ausfuehren(wechsel, a.parallel, suite / "lauf.log")
    if not all(map(fertig, wechsel)):
        _urteil(suite, "URTEIL Hauptlauf: halt unvollständiger Orakel-Wechsel")
        return
    auswertung("H_orakel", "hauptlauf_orakel.json")
    _urteil(suite, "URTEIL Hauptlauf: Paper- und Orakel-Auswertung fertig")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="stufe", required=True)
    for name in ("s3", "s4", "hauptlauf"):
        p = sub.add_parser(name)
        p.add_argument("suite", type=lambda p: Path(p).resolve())
        p.add_argument("--parallel", type=int, required=True)
        if name == "s3":
            p.add_argument("--torch-python", required=True)
    a = parser.parse_args()
    {"s3": s3, "s4": s4, "hauptlauf": hauptlauf}[a.stufe](a)


if __name__ == "__main__":
    main()
