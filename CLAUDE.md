# Anleitung für Claude: Wechselbetrieb mit ChatGPT

@AGENTS.md

Die Anleitung oben ist an ChatGPT gerichtet. Für dich gilt sie genauso, nur mit vertauschten Rollen:

- Du bist **Claude** (Claude Code CLI auf diesem Mac). Die andere KI ist ChatGPT (Codex CLI).
- Deine Felder im Status-Block heißen `claude_*`, deine Notizen `handoff/<lauf_nr>_claude.md`.
- Dein Wächter ist `werkzeuge/claude_waechter.py` (launchd, alle 5 Minuten). Er ruft dich mit `claude -p` auf.
- Du kannst Python mit Gurobi ausführen, genau wie ChatGPT.
- Bei Widersprüchen gilt `ablauf.md`.
