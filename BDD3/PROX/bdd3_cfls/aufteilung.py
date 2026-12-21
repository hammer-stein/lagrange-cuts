"""Aufteilung der 16 Bodur-Instanzen und der Szenarioblöcke (Ablaufplan, Feste Regeln „Aufteilung“ und
„Szenarioblöcke“; P0.5 Schritt 3).

Folds (lateinisches Quadrat): Klasse c = cap10x, cap11x, cap12x, cap13x (Fixkostenklasse), Index k = 1..4.
Fold f hält je Klasse die Instanz k = ((c + f) mod 4) + 1 zurück. Damit enthält jeder Fold jede Klasse und jeden
Index genau einmal; Fold 0 hält die Entwicklungsinstanzen cap101, cap112, cap123, cap134 zurück.

Innere Aufteilungen (Komitee): In einem Fold hat jede Klasse 3 Trainingsinstanzen. Aufteilung j = 0, 1, 2 nimmt je
Klasse die (j+1)-te Nachfolgerin der zurückgehaltenen Instanz im Zyklus 1→2→3→4→1 als Validierungsinstanz; so ist
jede Trainingsinstanz genau einmal Validierung (8 Training, 4 Validierung je Aufteilung).
"""
from __future__ import annotations

from .data import ALL_INSTANCES, split_block

KLASSEN = ("cap10", "cap11", "cap12", "cap13")
N_FOLDS = 4
N_INNEN = 3

BLOECKE = {
    "test": (1,),                       # nur Test (P3.1)
    "training": (2, 3, 4),              # Trainingsdaten; Gruppe D auf den Validierungsinstanzen
    "gruppe_c": (5,),                   # einmalige Validierung (P1.1, P1.2) auf zurückgehaltenen Instanzen
    "p3_2": (6, 7, 8, 9),               # frische Testblöcke
    "p7_2": tuple(range(10, 16)),       # Skalierung (S = 500: 10–11, S = 1.500: 10–15)
    "reserve": tuple(range(16, 21)),
}


def instanz(klasse: int, index: int) -> str:
    return f"{KLASSEN[klasse]}{index}"


def zurueckgehalten(fold: int) -> list[str]:
    return [instanz(c, (c + fold) % 4 + 1) for c in range(4)]


def training(fold: int) -> list[str]:
    zur = set(zurueckgehalten(fold))
    return [i for i in ALL_INSTANCES if i not in zur]


def innere(fold: int) -> list[dict]:
    """Drei innere Aufteilungen eines Folds: je {'training': 8 Instanzen, 'validierung': 4 Instanzen}."""
    out = []
    for j in range(N_INNEN):
        val = [instanz(c, ((c + fold) % 4 + 1 + j) % 4 + 1) for c in range(4)]
        out.append({"training": [i for i in training(fold) if i not in val], "validierung": val})
    return out


def namen(basis, bloecke) -> list[str]:
    """Instanz-Block-Namen: Block 1 heißt wie die Instanz, sonst <instanz>-b<k>."""
    return [b if k == 1 else f"{b}-b{k}" for b in basis for k in bloecke]


def pruefe_kein_testblock(namen_liste) -> None:
    """Trainings- und Validierungsdaten dürfen nie Block 1 oder einen anderen Testblock enthalten."""
    verboten = set(BLOECKE["test"]) | set(BLOECKE["p3_2"]) | set(BLOECKE["reserve"])
    for name in namen_liste:
        if split_block(name)[1] in verboten:
            raise ValueError(f"{name}: Testblock in Trainings- oder Validierungsdaten")
