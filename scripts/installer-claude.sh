#!/usr/bin/env bash
# Installe ou met à jour Claude Code dans Termux.  --ubuntu : dans un Ubuntu proot à la place.
set -e
export USE_BUILTIN_RIPGREP=0
ubuntu() {
  echo "-> Claude Code dans Ubuntu (proot-distro), c'est plus long la première fois"
  pkg install -y proot-distro
  proot-distro list 2>/dev/null | grep -q "ubuntu.*installed" || proot-distro install ubuntu || true
  proot-distro login ubuntu -- bash -c 'set -e; command -v node >/dev/null || { apt-get update && apt-get install -y curl ca-certificates git ripgrep && curl -fsSL https://deb.nodesource.com/setup_lts.x | bash - && apt-get install -y nodejs; }; npm install -g @anthropic-ai/claude-code@latest'
  cat > "$PREFIX/bin/claude" <<'W'
#!/data/data/com.termux/files/usr/bin/bash
# Claude Code dans Ubuntu : ton dossier Termux (~) y est /root
d="$PWD"; case "$d" in "$HOME"*) d="/root${d#"$HOME"}";; *) d=/root;; esac
exec proot-distro login ubuntu --termux-home --shared-tmp -- env -C "$d" USE_BUILTIN_RIPGREP=0 ${ANTHROPIC_API_KEY:+ANTHROPIC_API_KEY="$ANTHROPIC_API_KEY"} claude "$@"
W
  chmod +x "$PREFIX/bin/claude"
  mkdir -p "$HOME/.claude-telephone"; echo ubuntu > "$HOME/.claude-telephone/mode-claude"
}
if [ "$1" = "--ubuntu" ] || [ "$(cat "$HOME/.claude-telephone/mode-claude" 2>/dev/null)" = ubuntu ]; then
  ubuntu
else
  echo "-> Claude Code (npm)"
  npm install -g @anthropic-ai/claude-code@latest
fi
if claude --version; then
  echo "Claude Code est installé."
else
  echo "Claude Code ne démarre pas directement sur ce téléphone." >&2
  echo "Relance avec :  bash install.sh --ubuntu   (il tournera dans un petit Ubuntu)" >&2
  exit 1
fi
