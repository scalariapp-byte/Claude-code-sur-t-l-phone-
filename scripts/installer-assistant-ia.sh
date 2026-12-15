#!/usr/bin/env bash
# Installe ou met à jour Assistant IA (github.com/scalariapp-byte/assistant-ia) dans Termux.
set -e
DEPOT="${ASSISTANT_IA_DEPOT:-https://github.com/scalariapp-byte/assistant-ia.git}"
DOSSIER="${ASSISTANT_IA_DOSSIER_CODE:-$HOME/assistant-ia}"
BRANCHE="${ASSISTANT_IA_BRANCHE:-main}"
if [ -d "$DOSSIER/.git" ]; then
  echo "-> Mise à jour d'Assistant IA (branche $BRANCHE)"
  cd "$DOSSIER"
  git fetch origin "$BRANCHE"
  if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
    # un fichier d'Assistant IA a été modifié sur le téléphone : on le met de côté (git stash list pour le retrouver)
    echo "   Fichiers modifiés sur le téléphone, mis de côté : $(git status --porcelain --untracked-files=no | awk '{print $2}' | tr '\n' ' ')"
    git stash push -q -m "mis de côté par la mise à jour $(date '+%F %T')"
  fi
  git checkout -q -B "$BRANCHE" "origin/$BRANCHE"      # toujours la version de GitHub, même depuis une ancienne branche
  git branch -q --set-upstream-to="origin/$BRANCHE" "$BRANCHE"
  echo "   Version : $(git log -1 --format='%h %s')"
else
  echo "-> Téléchargement d'Assistant IA"
  git clone -b "$BRANCHE" "$DEPOT" "$DOSSIER"
fi
if [ -n "$PREFIX" ] && command -v pkg >/dev/null; then
  if python -c "import numpy" 2>/dev/null; then
    echo "-> numpy déjà installé"
  else
    echo "-> Modules Python (numpy de Termux : pas de compilation)"
    pkg install -y python python-numpy proot || echo "   (numpy n'a pas pu s'installer : seules l'analyse 3D et l'entraînement en ont besoin)"
  fi
fi
echo "-> Modules Python"
python -m pip install --quiet --disable-pip-version-check websocket-client certifi \
  || python -m pip install --quiet --disable-pip-version-check --break-system-packages websocket-client certifi
echo "Assistant IA est à jour."
