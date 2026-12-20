"""BDD3 für CFL-S: eigenständige Implementierung nach `bdd3-cfls-spezifikation.md`.

Modulübersicht (Spezifikation B2.4):
    data        Datenadapter, Instance, Manifest, Invarianten          (S1)
    models      Master, Kopie-LP, FEAS-LP, binäres Oracle              (S2, S3)
    oracles     Solves, geprüfte Resultate, Zertifikate, UB-Bewertung  (S3, S6)
    cuts        Cutdarstellung, Separation, Einfügen                   (S3, S6)
    lagrangian  eine lokale PROX-Multiplikatorsuche                    (S5)
    algorithm   Wurzelphasen LP -> SB -> LAGRANGE, Branch-and-Cut      (S4)
    extensions  E1 Fixierung, E2 Pool, E3 innerer Gap                  (S7)
    results     Konfiguration, Toleranzen, Deadline, Status, Ausgabe   (S6, S7)
    reference   Referenzintervalle und deren Nachprüfung               (B6.8)
    cli         Einzellauf, Suite, Datenprüfung, Umgebungstest         (S1, S4)
"""

__version__ = "1.0.0"
