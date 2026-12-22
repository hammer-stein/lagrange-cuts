# Vorab-Check G10 vs. G13 (20261222-112244_s1b_cfls)

Verschränkt bei gleicher Last (`P = 16`, 8 × G10 + 8 × G13 gleichzeitig, `BDD3 K3`, Seed 0, `paper_root` 1 h).

| Instanz | G10 LB % | G13 LB % | G10 UB % | G13 UB % | G10 Zeit | G13 Zeit | Sieger |
|---|---:|---:|---:|---:|---:|---:|---|
| cap101 | 0,86 | 0,93 | -0,00 | -0,00 | 2.139 s | 2.944 s | G10 |
| cap103 | 1,14 | 1,64 | 0,00 | 0,00 | 3.600 s | 3.600 s | G10 |
| cap112 | 1,38 | 1,50 | 0,00 | 0,00 | 3.600 s | 3.600 s | G10 |
| cap113 | 1,36 | 1,47 | 0,00 | 0,00 | 3.600 s | 3.600 s | G10 |
| cap122 | 2,53 | 2,43 | 13,74 | 15,44 | 3.600 s | 3.600 s | G13 |
| cap123 | 2,93 | 3,19 | 0,70 | 2,59 | 3.600 s | 3.600 s | G10 |
| cap132 | 2,92 | 3,21 | 0,30 | 0,01 | 3.600 s | 3.600 s | G10 |
| cap134 | 5,10 | 4,30 | 2,92 | 4,12 | 3.600 s | 3.600 s | G13 |
| **Mittel (8)** | **2,28** | **2,33** | **2,21** | **2,77** | – | – | G13 2/8, G10 6/8 |

- **Entscheidung für S1b:** **`G10`**
- **Begründung:** Standard G10: G13-Kriterien nicht alle erfüllt (Siege 2/8 [>= 6: False], ΔLB -0.06 pp [>= 0,25: False], UB 2.77% vs. 2.21% [ok: False])
