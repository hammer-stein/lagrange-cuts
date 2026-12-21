"""Zuordnung der Verfahren aus Chen & Luedtke (2022) zu Aufrufen von `runTest.RunSnip` (SNIP, snipno 3).

Die Parameter sind die aus den Kopfzeilen der C&L-Ergebnisdateien (`daten/chen_luedtke/Results_in_the_paper/`)
und aus §5.1/§5.3 des Papers: Benders-Phase mit Schnittebenen (`cutpl`), α = 0,1 (`pi0Coefficient`),
δ = 50 % (`gapTolCoef`), Level-Parameter 0,01, tol 1e-6. `datei` ist der Name, den der C&L-Code schreibt;
damit lassen sich eigene und Paperdateien paaren.
"""

BUDGETS = (30, 50, 70, 90)
INSTANZEN = [f"instance{i}_{b}" for b in BUDGETS for i in range(5)]   # 20 Fokusinstanzen, Name ohne snipno
SNIPNO = 3

_GEMEINSAM = dict(BendersMethod="cutpl", pi0Coefficient=0.1, tolerance=1e-6, LevelParam=0.01)
_RSTR = dict(method=4, gapTolCoef=0.5, newn=True, mip=True)

# Kurzname -> (Beschreibung, kwargs für RunSnip, Zeitparameter, Dateiendung(en))
VERFAHREN = {
    "bbc": ("BBC: Benders-Cuts im Branch-and-Cut, Presolve/Cuts an (Tab. 4)",
            dict(method=1, ifBnC=True, doubleRun=False), ("tTotalLimit", 7200),
            ["BendersBnC.txt", "BendersBnC.log"]),
    "bbc5": ("BBC wie C&L mit zweitem Lauf ohne Presolve/Cuts (Tab. 4 und Tab. 5, bis zu 2 × 7200 s)",
             dict(method=1, ifBnC=True, doubleRun=True), ("tTotalLimit", 7200),
             ["BendersBnC.txt", "BendersBnC.log", "BendersBnC_basic.log"]),
    "lbc": ("LBC: RstrMIP (δ=0,5, K=10) mit Frühabbruch, dann B&C; zweiter B&C ohne Presolve/Cuts (Tab. 4, Tab. 5)",
            dict(_RSTR, maxNum=10, ifBnC=True, earlyTmn=True, doubleRun=True), ("tTotalLimit", 7200),
            ["BnC.txt", "BnC.log", "BnC_basic.log"]),
    "rstrmip20": ("RstrMIP an der Wurzel, 60 min, δ=0,5, K=20 (Tab. 1)",
                  dict(_RSTR, maxNum=20), ("tTotalLimit", 3600),
                  ["IterRstrLag_{d}_{K}_True_0.1_0.01_True.txt"]),
    "rstrmip": ("RstrMIP an der Wurzel, 60 min, δ=0,5, K=10 (Abb. 5, 6)",
                dict(_RSTR, maxNum=10), ("tTotalLimit", 3600),
                ["IterRstrLag_{d}_{K}_True_0.1_0.01_True.txt"]),
    "strbenders": ("StrBenders: verstärkte Benders-Cuts (Abb. 6)",
                   dict(method=2), ("tLimit", 3600), ["StrBenders.txt"]),
}

GRUPPEN = {
    "kern": ["bbc", "rstrmip20", "lbc"],   # Tab. 1 (rstrmip20 + LP-Schranke aus bbc), Tab. 4 und 5 (lbc, bbc)
}


def aufruf(verfahren: str, zeit: float | None = None, delta: float | None = None,
           K: int | None = None) -> tuple[dict, list[str]]:
    """kwargs für RunSnip und erwartete Ergebnisdateien (Endungen) für ein Verfahren."""
    _, kw, zeitpar, dateien = VERFAHREN[verfahren]
    kw = dict(_GEMEINSAM, **kw)
    if delta is not None:
        if "gapTolCoef" not in kw:
            raise ValueError(f"{verfahren} hat kein δ")
        kw["gapTolCoef"] = delta
    if K is not None:
        if "maxNum" not in kw:
            raise ValueError(f"{verfahren} hat kein K")
        kw["maxNum"] = K
    z = zeitpar[1] if zeit is None else float(zeit)
    kw[zeitpar[0]] = int(z) if float(z).is_integer() else z   # wie C&L: timeLimit=3600, nicht 3600.0
    d, k = kw.get("gapTolCoef"), kw.get("maxNum")
    return kw, [x.format(d=d, K=k) for x in dateien]
