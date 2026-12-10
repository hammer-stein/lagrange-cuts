"""Nachtkette Gesamtzeit Stufe 3 auf der WS08 (Online-Test Ridge, Nutzerentscheide vom 10.12.2026; Protokoll
`reihung/PROTOKOLL.md`, Abschnitt „Lauf Gesamtzeit, Stufe 3“; Auftrag `gesamtzeit/AUFTRAG_STUFE3.md`).

Startet einmal und läuft ohne Nutzer. **Nur Standardbibliothek**: Das Skript läuft zunächst aus einer Kopie außerhalb
des Repos, solange der NLrb-Datenlauf (`netz_sslp.nlrb_daten`) noch rechnet; alles Weitere ruft es nach dem
`git pull` als eigene Prozesse im Repo auf.

1. Warten (alle 5 min), bis der NLrb-Datenlauf fertig ist: `fertig.json` für alle Instanzen und `ERGEBNIS.md` des
   Treibers jünger als alle `fertig.json` (der Treiber schreibt ihn als Letztes). Um 08:00 nicht fertig → Ausweichlauf.
2. Erst dann `git pull` (der laufende Datenlauf bekommt keinen neuen Code ab).
3. Labels λ_c und Merkmale E3/E7 auf allen NLrb-Zuständen (`netz_sslp.nlrb_labels`).
4. Zwei Modelle nur auf NLrb-Daten (`netz_sslp.ridge_online anpassen --quelle nlrb`): NLrb-K7 (Kern + E7), NLrb-K37
   (Kern + E3 + E7).
5. Stufe 3 (`gesamtzeit.lauf alle --stufe 3`), alle Jobs zugleich: NLrb-Ridge NLrb-K7 (bindend), NLrb-K37 und RLS-K7
   (beschreibend), Lbb, RLS. Bricht Stufe 3 ab oder hat ein Job Rückgabe ≠ 0: einmal `--fortsetzen`.
6. Bericht `ERGEBNIS.md`, lokaler Commit, **kein Push**.

**Ausweichlauf** (scheitert Schritt 3 oder 4, auch nur teilweise, oder ist der Datenlauf um 08:00 nicht fertig):
Stufe 3 ohne NLrb-Arme mit RLS-K7 (bindend), RLS-K37 (beschreibend), Lbb, RLS; Bericht oben „Ausweichlauf ohne
NLrb-Trainingsdaten“ und Grund; Laufordner `…_stufe3_ridge_rls`. Keine Mischformen.

Stand laufend in `gesamtzeit/laeufe/STAND_STUFE3.md`, Ausgaben der Schritte in `gesamtzeit/laeufe/kette_<zeit>/`.

Aufruf (WS08, PowerShell, aus einem Ordner außerhalb des Repos):
  python kette_stufe3.py --sslp <Pfad zu BDD3\\SSLP>
Probe (Mac): --kein-pull --kein-commit --bis <Zeit> --labels-je N --s3-instanzen a --s3-zeit 60 --s3-bnc 60 …
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import time
import traceback
from pathlib import Path

RLS_K7 = "netz_sslp/ridge_online/20261210-163613_k7/modell.npz"
RLS_K37 = "netz_sslp/ridge_online/20261210-163108_k37/modell.npz"
HINWEIS = "Ausweichlauf ohne NLrb-Trainingsdaten"


class Kette:
    def __init__(self, a):
        self.a = a
        self.sslp = Path(a.sslp).resolve()
        self.repo = self.sslp.parents[1]
        self.py = a.python or str(self.sslp / ".venv-g10" / ("Scripts/python.exe" if os.name == "nt" else "bin/python"))
        self.start = dt.datetime.now().astimezone()
        self.ts = f"{self.start:%Y%m%d-%H%M%S}"
        self.ordner = self.sslp / "gesamtzeit" / "laeufe" / f"kette_{self.ts}{a.kennung}"
        self.ordner.mkdir(parents=True, exist_ok=True)
        self.stand = self.sslp / "gesamtzeit" / "laeufe" / f"STAND_STUFE3{a.kennung}.md"
        self.bis = self._frist(a.bis)
        self.env = dict(os.environ, PYTHONUNBUFFERED="1")
        self.zum_commit: list[Path] = [self.ordner, self.stand]

    # ------------------------------------------------------------ Hilfen
    def _frist(self, s: str) -> dt.datetime:
        if "T" in s or "-" in s:
            return dt.datetime.fromisoformat(s).astimezone()
        h, m = (int(v) for v in s.split(":"))
        f = self.start.replace(hour=h, minute=m, second=0, microsecond=0)
        return f if f > self.start else f + dt.timedelta(days=1)

    def notiz(self, text: str) -> None:
        jetzt = dt.datetime.now().astimezone().isoformat(timespec="seconds")
        neu = not self.stand.exists()
        with open(self.stand, "a", encoding="utf-8") as fh:
            if neu:
                fh.write("# Stand Gesamtzeit Stufe 3 (Nachtkette `gesamtzeit/kette_stufe3.py`)\n")
            fh.write(f"\n- {jetzt}: {text}\n")
        print(f"[{jetzt}] {text}", flush=True)

    def rufen(self, name: str, args: list[str], cwd: Path | None = None) -> tuple[int, Path]:
        log = self.ordner / f"{name}.log"
        t0 = time.time()
        with open(log, "a", encoding="utf-8") as fh:
            fh.write(f"=== {dt.datetime.now().astimezone().isoformat(timespec='seconds')}: {' '.join(args)}\n")
            fh.flush()
            rc = subprocess.call(args, cwd=cwd or self.sslp, stdout=fh, stderr=subprocess.STDOUT, env=self.env)
        print(f"{name}: Rückgabe {rc} nach {time.time() - t0:.0f} s", flush=True)
        return rc, log

    def py_m(self, name: str, modul: str, *args: str) -> tuple[int, Path]:
        return self.rufen(name, [self.py, "-m", modul, *args])

    @staticmethod
    def ende_log(log: Path, n: int = 40) -> str:
        z = log.read_text(encoding="utf-8", errors="replace").splitlines() if log.exists() else []
        return "\n".join(z[-n:])

    def fehler(self, titel: str, log: Path | None = None, text: str | None = None) -> str:
        aus = text or (self.ende_log(log) if log else "")
        self.notiz(f"**{titel}**" + (f" (Ausgabe `{log.relative_to(self.sslp)}`)" if log else "")
                   + (f"\n\n```\n{aus}\n```" if aus else ""))
        return titel

    # ------------------------------------------------------------ 1. Warten
    def datenlauf(self) -> Path | None:
        if self.a.daten:
            return (self.sslp / self.a.daten).resolve()
        kand = [p for p in (self.sslp / "netz_sslp" / "nlrb_daten").glob("2*") if p.is_dir()
                and (p / "meta.json").exists() and not re.search(r"_(probe|rauch)", p.name)]
        return max(kand, key=lambda p: p.name) if kand else None

    def datenlauf_fertig(self, d: Path | None) -> tuple[bool, str]:
        if d is None or not (d / "meta.json").exists():
            return False, "kein Laufordner gefunden"
        meta = json.loads((d / "meta.json").read_text(encoding="utf-8"))
        inst = meta["instanzen"]
        fertig = [n for n in inst if (d / n / "fertig.json").exists()]
        if len(fertig) < len(inst):
            return False, f"{len(fertig)}/{len(inst)} Instanzen fertig"
        letzte = max((d / n / "fertig.json").stat().st_mtime for n in inst)
        erg = d / "ERGEBNIS.md"
        if not erg.exists() or erg.stat().st_mtime < letzte:
            return False, f"{len(inst)}/{len(inst)} Instanzen fertig, Treiber schreibt noch den Bericht"
        return True, f"{len(inst)}/{len(inst)} Instanzen fertig, Bericht geschrieben"

    def warten(self) -> tuple[Path | None, str | None]:
        """Gibt (Datenlauf, Grund für den Ausweichlauf oder None) zurück."""
        alt = None
        while True:
            d = self.datenlauf()
            ok, text = self.datenlauf_fertig(d)
            if text != alt:
                self.notiz(f"Datenlauf `{d.relative_to(self.sslp) if d else '–'}`: {text}")
                alt = text
            if ok:
                return d, None
            if dt.datetime.now().astimezone() >= self.bis:
                return d, (f"NLrb-Datenlauf um {self.bis:%H:%M} nicht fertig ({text}); läuft er weiter, rechnet "
                           "Stufe 3 unter Zusatzlast")
            time.sleep(self.a.takt)

    # ------------------------------------------------------------ 2. Pull
    def pull(self) -> bool:
        if self.a.kein_pull:
            self.notiz("git pull übersprungen (Probe)")
            return True
        rc, log = self.rufen("git_pull", ["git", "pull", "--no-rebase", "--no-edit"], cwd=self.repo)
        if rc != 0:
            self.fehler("git pull gescheitert; Kette angehalten", log)
            return False
        rc, log = self.py_m("pruefen_code", "gesamtzeit.lauf", "--help")
        if rc != 0 or "--ridge" not in log.read_text(encoding="utf-8", errors="replace"):
            self.fehler("Neuer Code fehlt nach dem Pull (gesamtzeit.lauf ohne --ridge); Kette angehalten", log)
            return False
        self.notiz("git pull fertig, neuer Code da")
        return True

    # ------------------------------------------------------------ 3. + 4. Labels und Modelle
    def labels_und_modelle(self, d: Path) -> tuple[dict | None, str | None]:
        a = self.a
        lab = f"netz_sslp/nlrb_labels/{self.ts}{a.kennung}"
        self.notiz(f"Schritt 3: Labels und E3/E7 auf `{d.relative_to(self.sslp)}` → `{lab}`")
        args = ["alle", str(d), "--parallel", str(a.labels_parallel), "--teile", str(a.labels_teile), "--aus", lab]
        if a.labels_je:
            args += ["--je", str(a.labels_je)]
        if a.test_fehler == "labels":
            args = ["alle", str(d / "gibt_es_nicht")] + args[2:]
        rc, log = self.py_m("labels", "netz_sslp.nlrb_labels", *args)
        if (self.sslp / lab).exists():
            self.zum_commit.append(self.sslp / lab)
        if rc != 0:
            return None, self.fehler("Schritt 3 (Labels) gescheitert", log)
        self.notiz(f"Schritt 3 fertig: {self.ende_log(log, 1)}")
        modelle = {}
        for fam in ("7", "37"):
            aus = f"netz_sslp/ridge_online/{self.ts}{a.kennung}_nlrb_k{fam}"
            args = ["anpassen", "--quelle", "nlrb", "--lauf", lab, "--familien", fam, "--aus", aus]
            if a.test_fehler == f"modell{fam}":
                args[args.index("--lauf") + 1] = lab + "_fehlt"
            rc, log = self.py_m(f"modell_k{fam}", "netz_sslp.ridge_online", *args)
            if rc != 0 or not (self.sslp / aus / "modell.npz").exists():
                return None, self.fehler(f"Schritt 4 (Modell NLrb-K{fam}) gescheitert", log)
            self.zum_commit.append(self.sslp / aus)
            modelle[f"nlrb_k{fam}"] = f"{aus}/modell.npz"
            self.notiz(f"Schritt 4: {self.ende_log(log, 1)}")
        return modelle, None

    # ------------------------------------------------------------ 5. + 6. Stufe 3
    def lauf_ok(self, lauf: Path | None) -> tuple[bool, str]:
        if lauf is None or not (lauf / "meta.json").exists():
            return False, "kein Laufordner"
        meta = json.loads((lauf / "meta.json").read_text(encoding="utf-8"))
        soll = len(meta["arme"]) * len(meta["instanzen"])
        rg = meta.get("rueckgaben", {})
        schlecht = [k for k, v in rg.items() if v != 0]
        if len(rg) < soll or schlecht:
            return False, f"{sum(v == 0 for v in rg.values())}/{soll} Jobs mit Rückgabe 0, fehlerhaft: {schlecht}"
        return True, f"{soll}/{soll} Jobs mit Rückgabe 0"

    def stufe3(self, modelle: dict, label: str, hinweis: str | None) -> Path | None:
        a = self.a
        ridge = ",".join(f"{k}={v}" for k, v in modelle.items())
        args = ["alle", "--stufe", "3", "--ridge", ridge, "--label", label + a.kennung]
        if hinweis:
            args += ["--hinweis", hinweis]
        for opt, wert in (("--instanzen", a.s3_instanzen), ("--zeit", a.s3_zeit), ("--bnc-limit", a.s3_bnc),
                          ("--pool-wirt", a.s3_pool)):
            if wert:
                args += [opt, str(wert)]
        self.notiz(f"Schritt 5: Stufe 3 startet, Arme {', '.join(modelle)} + Lbb + RLS")
        rc, log = self.py_m("stufe3", "gesamtzeit.lauf", *args)
        m = re.findall(r"laeufe[\\/](\d{8}-\d{6}_" + re.escape(label + a.kennung) + r")\b", log.read_text(
            encoding="utf-8", errors="replace"))
        lauf = self.sslp / "gesamtzeit" / "laeufe" / m[0] if m else None
        ok, text = self.lauf_ok(lauf)
        if rc != 0 or not ok:
            self.fehler(f"Stufe 3 nicht vollständig (Rückgabe {rc}, {text}); einmal --fortsetzen", log)
            if lauf is None:
                return None
            rc, log = self.py_m("stufe3_fortsetzen", "gesamtzeit.lauf", "alle", "--fortsetzen", str(lauf))
            ok, text = self.lauf_ok(lauf)
            if rc != 0 or not ok:
                self.fehler(f"Stufe 3 auch nach --fortsetzen nicht vollständig ({text})", log)
        self.zum_commit.append(lauf)
        self.notiz(f"Stufe 3 `{lauf.relative_to(self.sslp)}`: {text}")
        return lauf

    def abschluss(self, lauf: Path | None) -> None:
        if lauf is not None:
            rc, log = self.py_m("bericht", "gesamtzeit.lauf", "bericht", str(lauf))
            if rc == 0:
                urteile = [z for z in self.ende_log(log, 400).splitlines() if "(bindend)" in z]
                self.notiz("Schritt 6: Bericht `ERGEBNIS.md` geschrieben\n\n" + "\n".join(urteile))
            else:
                self.fehler("Bericht gescheitert", log)
        if self.a.kein_commit:
            self.notiz("Commit übersprungen (Probe). Kette fertig.")
            return
        pfade = [str(p.relative_to(self.repo)) for p in self.zum_commit if p is not None and p.exists()]
        self.notiz("Kette fertig; lokaler Commit (kein Push)")
        rc, log = self.rufen("git_add", ["git", "add", "--", *pfade], cwd=self.repo)
        if rc == 0:
            rc, log = self.rufen("git_commit", ["git", "commit", "-m",
                                                f"WS08: Gesamtzeit Stufe 3 (Nachtkette {self.ts})"], cwd=self.repo)
        if rc != 0:
            print(f"Commit gescheitert, siehe {log}", flush=True)

    # ------------------------------------------------------------ Ablauf
    def los(self) -> None:
        a = self.a
        self.notiz(f"Kette gestartet (Frist Datenlauf {self.bis:%Y-%m-%d %H:%M}, Ausgaben "
                   f"`{self.ordner.relative_to(self.sslp)}`)")
        d, grund = self.warten()
        if not self.pull():
            return
        modelle = None
        if grund is None:
            self.zum_commit.append(d)                   # Datenlauf mit committen (falls nicht schon geschehen)
            modelle, grund = self.labels_und_modelle(d)
        if modelle is not None:
            modelle = {**modelle, "rls_k7": RLS_K7}
            lauf = self.stufe3(modelle, "stufe3_ridge", None)
        else:
            self.notiz(f"**Ausweichlauf** ohne NLrb-Trainingsdaten. Grund: {grund}")
            lauf = self.stufe3({"rls_k7": RLS_K7, "rls_k37": RLS_K37}, "stufe3_ridge_rls", f"{HINWEIS}. Grund: {grund}")
        self.abschluss(lauf)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sslp", required=True, help="Pfad zu BDD3/SSLP im Repo")
    ap.add_argument("--python", default=None, help="Python der Umgebung (Standard .venv-g10)")
    ap.add_argument("--daten", default=None, help="NLrb-Datenlauf relativ zu BDD3/SSLP (Standard: neuester)")
    ap.add_argument("--bis", default="08:00", help="Frist für den Datenlauf (HH:MM oder ISO)")
    ap.add_argument("--takt", type=float, default=300.0)
    ap.add_argument("--labels-parallel", type=int, default=60)
    ap.add_argument("--labels-teile", type=int, default=15)
    ap.add_argument("--labels-je", type=int, default=None, help="nur Probe")
    ap.add_argument("--s3-instanzen", default=None, help="nur Probe")
    ap.add_argument("--s3-zeit", type=float, default=None, help="nur Probe")
    ap.add_argument("--s3-bnc", type=float, default=None, help="nur Probe")
    ap.add_argument("--s3-pool", type=int, default=None, help="nur Probe")
    ap.add_argument("--kein-pull", action="store_true", help="nur Probe")
    ap.add_argument("--kein-commit", action="store_true", help="nur Probe")
    ap.add_argument("--kennung", default="", help="Zusatz an Ordnernamen (Probe: _probe)")
    ap.add_argument("--test-fehler", choices=["labels", "modell7", "modell37"], default=None, help="nur Probe")
    k = Kette(ap.parse_args())
    try:
        k.los()
    except Exception:
        k.fehler("Kette mit Ausnahme abgebrochen", text=traceback.format_exc())
        sys.exit(1)


if __name__ == "__main__":
    main()
