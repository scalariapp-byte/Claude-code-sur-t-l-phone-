#!/usr/bin/env bash
# (Ré)installe les commandes claude-tel, assistant-ia et ouvrir dans Termux, et les raccourcis Termux:Widget.
set -e
DOSSIER="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
for c in claude-tel assistant-ia ouvrir; do
  sed "s#@DOSSIER@#$DOSSIER#g" "$DOSSIER/bin/$c" > "$PREFIX/bin/$c"; chmod +x "$PREFIX/bin/$c"
done
mkdir -p "$HOME/.shortcuts"
printf '#!/data/data/com.termux/files/usr/bin/bash\nclaude-tel\n' > "$HOME/.shortcuts/Claude Code"
printf '#!/data/data/com.termux/files/usr/bin/bash\nassistant-ia\n' > "$HOME/.shortcuts/Assistant IA"
chmod +x "$HOME/.shortcuts/"*
echo "Commandes installées : claude-tel, assistant-ia, ouvrir"
