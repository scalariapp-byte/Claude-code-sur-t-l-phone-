#!/usr/bin/env bash
# Installe l'environnement Claude Code sur ton téléphone (Termux), avec son interface.
#   bash install.sh             Claude Code + interface
#   bash install.sh --assistant ajoute aussi Assistant IA
#   bash install.sh --ubuntu    Claude Code dans un Ubuntu (proot), si la version directe ne marche pas
set -e
DEPOT="${CLAUDE_TEL_DEPOT:-https://github.com/scalariapp-byte/Claude-code-sur-t-l-phone-.git}"
BRANCHE="${CLAUDE_TEL_BRANCHE:-}"
DOSSIER="$HOME/claude-telephone"
bleu() { printf '\n\033[1;36m-> %s\033[0m\n' "$*"; }

if [ -z "$PREFIX" ] || [ ! -d "$PREFIX" ]; then
  echo "Ce script est fait pour Termux (application Android, à prendre sur F-Droid ou GitHub)." >&2; exit 1
fi

bleu "Mise à jour de Termux (tous les paquets : sinon git ou node ne trouvent pas leurs bibliothèques)"
export DEBIAN_FRONTEND=noninteractive
APT_OPTS=(-o Dpkg::Options::=--force-confdef -o Dpkg::Options::=--force-confnew)
pkg update -y
pkg upgrade -y "${APT_OPTS[@]}"
bleu "Logiciels de base (Node.js, Git, Python, GitHub CLI…)"
pkg install -y "${APT_OPTS[@]}" nodejs-lts git python gh openssh ripgrep proot termux-api curl

# Le code de l'interface : le dépôt actuel s'il est lancé depuis lui, sinon on le clone
ICI="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" 2>/dev/null && pwd || true)"
if [ -f "$ICI/interface/serveur.py" ]; then
  DOSSIER="$ICI"
elif [ -d "$DOSSIER/.git" ]; then
  bleu "Mise à jour de l'interface"; git -C "$DOSSIER" pull --ff-only || true
else
  bleu "Téléchargement de l'interface"
  git clone ${BRANCHE:+-b "$BRANCHE"} "$DEPOT" "$DOSSIER"
fi

bash "$DOSSIER/scripts/installer-claude.sh" "$@"

bleu "Commandes « claude-tel » et « assistant-ia »"
for c in claude-tel assistant-ia; do
  sed "s#@DOSSIER@#$DOSSIER#g" "$DOSSIER/bin/$c" > "$PREFIX/bin/$c"; chmod +x "$PREFIX/bin/$c"
done
# Raccourcis pour le widget Termux:Widget (écran d'accueil d'Android)
mkdir -p "$HOME/.shortcuts"
printf '#!/data/data/com.termux/files/usr/bin/bash\nclaude-tel\n' > "$HOME/.shortcuts/Claude Code"
printf '#!/data/data/com.termux/files/usr/bin/bash\nassistant-ia\n' > "$HOME/.shortcuts/Assistant IA"
chmod +x "$HOME/.shortcuts/"*
mkdir -p "$HOME/projets"

case " $* " in *" --assistant "*) bash "$DOSSIER/scripts/installer-assistant-ia.sh" ;; esac

printf '\n\033[1;32mC'"'"'est prêt !\033[0m\n'
echo "  1. Connecte ton compte une fois :  claude      (puis /exit)"
echo "  2. Ouvre l'interface :              claude-tel"
echo "Assistant IA s'installe depuis l'onglet « Assistant IA » de l'interface (ou : bash $DOSSIER/scripts/installer-assistant-ia.sh)."
