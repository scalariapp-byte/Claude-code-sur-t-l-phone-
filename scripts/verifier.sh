#!/usr/bin/env bash
# Petit bilan de l'installation.
ok() { printf '  \033[32m✔\033[0m %s\n' "$*"; }
ko() { printf '  \033[31m✖\033[0m %s\n' "$*"; }
for c in node npm git gh python claude rg termux-open-url; do
  if command -v "$c" >/dev/null; then ok "$c : $("$c" --version 2>/dev/null | head -1)"; else ko "$c absent"; fi
done
[ -f "$HOME/.claude/.credentials.json" ] && ok "compte Claude connecté" || ko "compte Claude pas connecté (tape « claude » dans Termux), ou clé API dans Réglages"
[ -f "$HOME/assistant-ia/lancer.py" ] && ok "Assistant IA installé" || ko "Assistant IA pas installé"
gh auth status >/dev/null 2>&1 && ok "GitHub connecté" || ko "GitHub pas connecté (gh auth login)"
