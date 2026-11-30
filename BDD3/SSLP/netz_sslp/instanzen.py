"""Instanzlisten des Nachtlaufs (PLAN.md); ohne torch und Gurobi importierbar."""
GROESSEN = [(20, 100), (30, 70), (40, 50), (50, 40)]
TEST = ["sslp1_20_100_50", "sslp2_30_70_50", "sslp3_40_50_50", "sslp1_50_40_50"]
CL_TRAIN = [[f"sslp{k}_{m}_{n}_50" for k in (1, 2, 3) if f"sslp{k}_{m}_{n}_50" not in TEST] for (m, n) in GROESSEN]
GEN = [f"gen{101 + 3 * g + j}_{m}_{n}_50" for g, (m, n) in enumerate(GROESSEN) for j in range(3)]
TRAINING = [x for c in CL_TRAIN for x in c] + GEN
VAL = [[c[0] for c in CL_TRAIN], [c[1] for c in CL_TRAIN]]          # Validierung Netz 0 / Netz 1
