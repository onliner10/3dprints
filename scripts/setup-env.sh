#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV_DIR="${CAD_VENV_DIR:-$HOME/.venv-cad}"

APT_PACKAGES=(
  calculix-ccx
  openscad
  prusa-slicer
  libosmesa6
  librsvg2-bin
  libglu1-mesa
  xvfb
  libgl1
  mesa-utils
  fonts-dejavu-core
)

missing_apt=()
for pkg in "${APT_PACKAGES[@]}"; do
  if ! dpkg-query -W -f='${Status}' "$pkg" 2>/dev/null | grep -q "install ok installed"; then
    missing_apt+=("$pkg")
  fi
done

if (( ${#missing_apt[@]} > 0 )); then
  echo "[setup-env] Installing system CAD/FEA/slicer packages: ${missing_apt[*]}"
  sudo apt-get update
  sudo DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends "${missing_apt[@]}"
else
  echo "[setup-env] All required system CAD/FEA/slicer packages are already installed."
fi

if ! command -v uv >/dev/null 2>&1; then
  echo "[setup-env] Installing uv..."
  curl -LsSf https://astral.sh/uv/install.sh | sh
  export PATH="$HOME/.local/bin:$PATH"
fi

if [[ ! -x "$VENV_DIR/bin/python" ]]; then
  echo "[setup-env] Creating Python 3.12 virtualenv at $VENV_DIR"
  uv venv --python 3.12 "$VENV_DIR" --seed
fi

echo "[setup-env] Syncing Python CAD, FEA, physics, and rendering packages..."
uv pip install --python "$VENV_DIR/bin/python" -e "$REPO_ROOT"

# Ensure non-interactive bash shells (including BASH_ENV) inherit PATH and headless settings
if [[ -f "$HOME/.bashrc" ]]; then
  sed -i '/case \$- in/,/esac/d' "$HOME/.bashrc" 2>/dev/null || true
else
  touch "$HOME/.bashrc"
fi

ensure_line() {
  local line="$1"
  grep -qxF "$line" "$HOME/.bashrc" || echo "$line" >> "$HOME/.bashrc"
}

ensure_line "export PATH=\"$VENV_DIR/bin:\$PATH\""
ensure_line 'export MPLBACKEND="Agg"'
ensure_line 'export PYVISTA_OFF_SCREEN="true"'

echo "[setup-env] Done. Python: $("$VENV_DIR/bin/python" --version), ccx: $(command -v ccx), prusa-slicer: $(command -v prusa-slicer), openscad: $(command -v openscad)"
