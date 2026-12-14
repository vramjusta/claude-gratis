#!/usr/bin/env bash
# Instalador de claude-gratis para Mac y Linux: Claude Code con modelos gratis de NVIDIA.
#   curl -fsSL https://raw.githubusercontent.com/vramjusta/claude-gratis/main/instalar.sh | bash
# Instala lo que falte (uv, Claude Code y claude-gratis) y te pide la clave de NVIDIA. No necesita sudo.
set -euo pipefail

ORIGEN="${CLAUDE_GRATIS_ORIGEN:-git+https://github.com/vramjusta/claude-gratis}"
BIN="$HOME/.local/bin"
export PATH="$BIN:$PATH"
paso() { printf '\n\033[32m◆ %s\033[0m\n' "$1"; }
fallo() { printf '\n\033[31m✗ %s\033[0m\n' "$1" >&2; exit 1; }
hay() { command -v "$1" >/dev/null 2>&1; }

paso "claude-gratis: Claude Code con modelos gratis de NVIDIA"

# 1) uv: instala Python y las dependencias sin tocar nada más del sistema
if hay uv; then echo "  uv ya está instalado."
else
  paso "Instalando uv (gestor de Python)..."
  curl -LsSf https://astral.sh/uv/install.sh | sh
  hay uv || fallo "no se pudo instalar uv"
fi

# 2) Claude Code (el instalador oficial de Anthropic); si ya lo tienes, no se toca
if hay claude; then echo "  Claude Code ya está instalado."
else
  paso "Instalando Claude Code (instalador oficial)..."
  curl -fsSL https://claude.ai/install.sh | bash
  hay claude || fallo "no se pudo instalar Claude Code; prueba a mano: https://code.claude.com/docs"
fi

# 3) claude-gratis y su traductor (LiteLLM), en su propio entorno
paso "Instalando claude-gratis y el traductor (puede tardar un par de minutos)..."
uv tool install --python 3.12 --force --quiet "$ORIGEN" || fallo "falló la instalación de claude-gratis"
uv tool update-shell >/dev/null 2>&1 || true

# 4) La clave de NVIDIA (si no está ya). </dev/tty porque con «curl | bash» la entrada es el propio script
if [ -z "${NVIDIA_API_KEY:-}" ] && [ ! -f "$HOME/.claude-gratis/clave" ]; then
  paso "Falta tu clave de NVIDIA"
  if [ -r /dev/tty ]; then claude-gratis clave </dev/tty || true
  else echo "  Cuando acabe, ejecuta:  claude-gratis clave"; fi
fi

paso "¡Listo!"
echo "  Abre una terminal NUEVA, entra en la carpeta de tu proyecto y escribe:  claude-gratis"
