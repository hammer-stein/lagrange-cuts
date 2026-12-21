"""R1: LP-Lücke (ohne starke Ungl.) gegen EF-Optimum, je Instanz ein Prozess. Aufruf: python r1_lauf.py r05 1 0 16 300"""
import json, sys
from fmcnd.daten import laden
from fmcnd.ef import loese_ef
netz, v, c, s, zeit = sys.argv[1], int(sys.argv[2]), sys.argv[3], int(sys.argv[4]), float(sys.argv[5])
I = laden(netz, v, c, s)
e = loese_ef(I, zeit=zeit, stark=True)
lp = loese_ef(I, relax=True, stark=False)["ObjVal"]
z = dict(inst=I.name, opt=e.get("ObjVal"), bnd=e["ObjBnd"], status=e["status"], t=round(e["zeit"], 1),
         knoten=e["Nodes"], lp_schwach=lp)
json.dump(z, open(f"ergebnisse/r1/{I.name}.json", "w"))
