#!/usr/bin/env bash
# Instala o quita el acceso directo de Linux Optimizer en el menú de aplicaciones.
#   ./instalar.sh            -> instala
#   ./instalar.sh --quitar   -> elimina el acceso directo
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
DESKTOP="${XDG_DATA_HOME:-$HOME/.local/share}/applications/linux-optimizer.desktop"
VIEJO="${XDG_DATA_HOME:-$HOME/.local/share}/applications/optimizador-linux.desktop"

if [ "$1" = "--quitar" ]; then
    rm -f "$DESKTOP" "$VIEJO"
    echo "Acceso directo eliminado."
    exit 0
fi

# 1. Archivos del proyecto
for f in linux_optimizer_redesign.py monitor_view.py; do
    [ -f "$DIR/$f" ] || { echo "Falta el archivo: $f" >&2; exit 1; }
done
[ -f "$DIR/tux.png" ] || echo "Aviso: no está tux.png; la portada usará un emoji." >&2

# 2. Python 3 y PyQt6
command -v python3 >/dev/null || { echo "Falta python3." >&2; exit 1; }
if ! python3 -c 'import PyQt6.QtWidgets' 2>/dev/null; then
    if   command -v pacman >/dev/null; then CMD="sudo pacman -S python-pyqt6"
    elif command -v apt    >/dev/null; then CMD="sudo apt install python3-pyqt6"
    elif command -v dnf    >/dev/null; then CMD="sudo dnf install python3-pyqt6"
    elif command -v zypper >/dev/null; then CMD="sudo zypper install python3-qt6"
    else CMD="instala PyQt6 para Python 3 con el gestor de tu distro (o: pip install PyQt6)"; fi
    echo "Falta PyQt6. Ejecuta: $CMD" >&2
    exit 1
fi

# 3. pkexec es necesario para los pasos que piden root
command -v pkexec >/dev/null || \
    echo "Aviso: no está pkexec (paquete polkit). Los pasos con root no funcionarán." >&2

# 4. Acceso directo
chmod +x "$DIR/linux_optimizer_redesign.py"
mkdir -p "$(dirname "$DESKTOP")"
rm -f "$VIEJO"
if [ -f "$DIR/tux.png" ]; then ICONO="$DIR/tux.png"; else ICONO="utilities-system-monitor"; fi
cat > "$DESKTOP" <<DESK
[Desktop Entry]
Type=Application
Name=Linux Optimizer
Comment=Actualiza, limpia y optimiza tu sistema
Exec=python3 "$DIR/linux_optimizer_redesign.py"
Path=$DIR
Icon=$ICONO
Terminal=false
Categories=System;Settings;
DESK
chmod +x "$DESKTOP"
command -v update-desktop-database >/dev/null && \
    update-desktop-database "$(dirname "$DESKTOP")" 2>/dev/null || true

echo "Listo. Busca 'Linux Optimizer' en tu menú de aplicaciones."
echo "También puedes abrirlo con: python3 \"$DIR/linux_optimizer_redesign.py\""
