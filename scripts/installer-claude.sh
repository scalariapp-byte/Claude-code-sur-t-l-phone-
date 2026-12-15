#!/usr/bin/env bash
# Installe ou met à jour Claude Code.
# Sur Termux (Android), Claude Code n'existe pas en version Android : il tourne dans un petit Ubuntu (proot-distro),
# et la commande « claude » de Termux l'y lance. Ton dossier Termux (~) y est /root : tes projets et ta connexion sont partagés.
set -e
export USE_BUILTIN_RIPGREP=0
MARQUE="$HOME/.claude-telephone/mode-claude"
mkdir -p "$HOME/.claude-telephone"

ubuntu() {
  echo "-> Claude Code dans Ubuntu (proot-distro) : la première fois, compte 5 à 10 minutes"
  pkg install -y proot-distro
  # l'ancienne installation npm de Termux ne peut pas marcher : on la retire (sinon elle cache la bonne commande)
  npm uninstall -g @anthropic-ai/claude-code >/dev/null 2>&1 || true
  # Ubuntu déjà là ? (proot-distro 5 : containers/ubuntu ; avant : installed-rootfs/ubuntu)
  if [ ! -d "$PREFIX/var/lib/proot-distro/containers/ubuntu" ] && [ ! -d "$PREFIX/var/lib/proot-distro/installed-rootfs/ubuntu" ]; then
    proot-distro install ubuntu || proot-distro login ubuntu -- /bin/true   # « already exists » n'est pas une erreur
  fi
  # PATH d'Ubuntu seulement : sinon proot-distro y ajoute les programmes de Termux (node, claude) et on reprend ceux d'Android
  proot-distro login ubuntu -- /usr/bin/env -i HOME=/root TERM="${TERM:-xterm}" LANG=C.UTF-8 \
      PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin /bin/bash -c '
    set -e
    export DEBIAN_FRONTEND=noninteractive
    if ! command -v node >/dev/null; then
      apt-get update
      apt-get install -y curl ca-certificates git ripgrep
      curl -fsSL https://deb.nodesource.com/setup_lts.x | bash -
      apt-get install -y nodejs
    fi
    npm install -g @anthropic-ai/claude-code@latest --allow-scripts=@anthropic-ai/claude-code 2>/dev/null \
      || npm install -g @anthropic-ai/claude-code@latest
    node "$(npm root -g)/@anthropic-ai/claude-code/install.cjs"   # met en place le vrai programme, même si npm a sauté cette étape
    claude --version
  '
  npm uninstall -g @anthropic-ai/claude-code >/dev/null 2>&1 || true
  rm -f "$PREFIX/bin/claude"       # jamais écrire à travers un ancien lien npm
  cat > "$PREFIX/bin/claude" <<'W'
#!/data/data/com.termux/files/usr/bin/bash
# Claude Code dans Ubuntu (proot-distro) : ton dossier Termux (~) y est /root
d="$PWD"; case "$d" in "$HOME"*) d="/root${d#"$HOME"}";; *) d=/root;; esac
exec proot-distro login ubuntu --termux-home --shared-tmp -- \
  env -C "$d" PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin USE_BUILTIN_RIPGREP=0 ${ANTHROPIC_API_KEY:+ANTHROPIC_API_KEY="$ANTHROPIC_API_KEY"} claude "$@"
W
  chmod +x "$PREFIX/bin/claude"
  echo ubuntu > "$MARQUE"
}

if [ -n "$PREFIX" ] && command -v pkg >/dev/null; then
  ubuntu                           # Termux : toujours par Ubuntu
else
  echo "-> Claude Code (npm)"
  npm install -g @anthropic-ai/claude-code@latest --allow-scripts=@anthropic-ai/claude-code 2>/dev/null \
    || npm install -g @anthropic-ai/claude-code@latest
  node "$(npm root -g)/@anthropic-ai/claude-code/install.cjs" || true
fi

if claude --version; then
  echo "Claude Code est installé."
else
  echo "Claude Code ne démarre pas. Envoie une capture de ce qui est au-dessus." >&2
  exit 1
fi
