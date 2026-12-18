"""Online-Stopp am Paper-Stand (|S|=200-Lauf, Nutzerentscheid 18.12.2026): beendet den Wirt am Ende der Phase, an der
`gesamtzeit.lauf.paper_index` wechseln würde. So kann ein höheres Wirtslimit die Läufe nur kürzer machen, nie länger.

Regel wie `paper_index` (Abbruchregel des C&L-Papers): Phase = |S| bearbeitete Szenarien (wie `gesamtzeit.lauf.phasen`),
t_0 = LP-Schranke, t_p = LB am Ende von Phase p; Stopp am Ende der ersten Phase p ≥ 5 mit t_p − t_{p−5} < 1 % von
(t_p − t_0). Der Verlauf bis zum Stopp bleibt bitgleich mit einem Lauf ohne Stopp (nur Lesen, kein Eingriff davor).
"""
from __future__ import annotations


class PaperStopp:
    def __init__(self, S: int, lp_schranke: float):
        self.S, self.summe, self.naechste, self.t = S, 0, S, [lp_schranke]

    def schritt(self, szenarien: int, lb: float) -> bool:
        """Nach jeder Verlaufszeile aufrufen; True = Paper-Regel feuert am Ende dieser Zeile."""
        self.summe += szenarien
        if self.summe < self.naechste:
            return False
        self.naechste = (self.summe // self.S + 1) * self.S
        self.t.append(lb)
        p, t = len(self.t) - 1, self.t
        return p >= 5 and t[p] - t[p - 5] < 0.01 * (t[p] - t[0])
