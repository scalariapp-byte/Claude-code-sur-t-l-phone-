#!/usr/bin/env bash
# Installe ou met à jour Assistant IA (github.com/scalariapp-byte/assistant-ia) dans Termux.
set -e
DEPOT="${ASSISTANT_IA_DEPOT:-https://github.com/scalariapp-byte/assistant-ia.git}"
DOSSIER="${ASSISTANT_IA_DOSSIER_CODE:-$HOME/assistant-ia}"
if [ -d "$DOSSIER/.git" ]; then
  echo "-> Mise à jour d'Assistant IA"
  git -C "$DOSSIER" pull --ff-only
else
  echo "-> Téléchargement d'Assistant IA"
  git clone ${ASSISTANT_IA_BRANCHE:+-b "$ASSISTANT_IA_BRANCHE"} "$DEPOT" "$DOSSIER"
fi
if [ -n "$PREFIX" ] && command -v pkg >/dev/null; then
  echo "-> Modules Python (numpy de Termux : pas de compilation)"
  pkg install -y python python-numpy proot || true
fi
python -m pip install --quiet --disable-pip-version-check websocket-client certifi 2>&1 \
  || python -m pip install --quiet --break-system-packages websocket-client certifi
echo "Assistant IA est prêt : bouton « Démarrer et ouvrir » de l'interface, ou commande « assistant-ia »."
