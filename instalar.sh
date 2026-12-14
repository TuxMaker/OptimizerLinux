#!/usr/bin/env bash
# Instala o quita el acceso directo de Linux Optimizer en el menú de aplicaciones.
# Si faltan PyQt6 o polkit, ofrece instalarlos (pide permiso antes).
#   ./instalar.sh            -> instala (pregunta antes de instalar dependencias)
#   ./instalar.sh --si       -> instala y acepta instalar las dependencias sin preguntar
#   ./instalar.sh --quitar   -> elimina el acceso directo
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
DESKTOP="${XDG_DATA_HOME:-$HOME/.local/share}/applications/linux-optimizer.desktop"
VIEJO="${XDG_DATA_HOME:-$HOME/.local/share}/applications/optimizador-linux.desktop"

SI=0
for arg in "$@"; do
    case "$arg" in
        --si) SI=1 ;;
        --quitar)
            rm -f "$DESKTOP" "$VIEJO"
            echo "Acceso directo eliminado."
            exit 0 ;;
    esac
done

# 1. Archivos del proyecto
for f in linux_optimizer_redesign.py monitor_view.py; do
    [ -f "$DIR/$f" ] || { echo "Falta el archivo: $f" >&2; exit 1; }
done
[ -f "$DIR/tux.png" ] || echo "Aviso: no está tux.png; la portada usará un emoji." >&2

# 2. Python 3
command -v python3 >/dev/null || { echo "Falta python3. Instálalo con el gestor de tu distro." >&2; exit 1; }

# 3. Dependencias: PyQt6 y polkit (pkexec, para los pasos con root)
FALTA_QT=0; FALTA_PK=0
python3 -c 'import PyQt6.QtWidgets' 2>/dev/null || FALTA_QT=1
command -v pkexec >/dev/null || FALTA_PK=1

if [ "$FALTA_QT" = 1 ] || [ "$FALTA_PK" = 1 ]; then
    PAQS=""
    if command -v pacman >/dev/null; then
        [ "$FALTA_QT" = 1 ] && PAQS="$PAQS python-pyqt6"
        [ "$FALTA_PK" = 1 ] && PAQS="$PAQS polkit"
        CMD="pacman -S --needed --noconfirm$PAQS"
    elif command -v apt >/dev/null; then
        [ "$FALTA_QT" = 1 ] && PAQS="$PAQS python3-pyqt6"
        if [ "$FALTA_PK" = 1 ]; then
            if apt-cache show pkexec >/dev/null 2>&1; then PAQS="$PAQS pkexec"; else PAQS="$PAQS policykit-1"; fi
        fi
        CMD="apt update && apt install -y$PAQS"
    elif command -v dnf >/dev/null; then
        [ "$FALTA_QT" = 1 ] && PAQS="$PAQS python3-pyqt6"
        [ "$FALTA_PK" = 1 ] && PAQS="$PAQS polkit"
        CMD="dnf install -y$PAQS"
    elif command -v zypper >/dev/null; then
        [ "$FALTA_QT" = 1 ] && PAQS="$PAQS python3-qt6"
        [ "$FALTA_PK" = 1 ] && PAQS="$PAQS polkit"
        CMD="zypper --non-interactive install$PAQS"
    else
        echo "No reconozco tu gestor de paquetes. Instala PyQt6 para Python 3 y polkit (pkexec) a mano." >&2
        exit 1
    fi

    if [ "$(id -u)" -eq 0 ]; then SUDO=""; else SUDO="sudo "; fi
    echo "Faltan dependencias:$PAQS"
    echo "Comando que se ejecutaría:  ${SUDO}${CMD}"

    RESP="s"
    if [ "$SI" = 0 ]; then
        if [ -t 0 ]; then
            read -r -p "¿Instalarlas ahora? [S/n] " RESP
        else
            echo "No hay terminal para preguntar. Ejecuta ese comando tú o vuelve a lanzar con: ./instalar.sh --si" >&2
            exit 1
        fi
    fi
    case "$RESP" in
        n|N|no|NO) echo "De acuerdo, no se instaló nada. Instálalas y vuelve a ejecutar este script." >&2; exit 1 ;;
    esac
    if [ -n "$SUDO" ] && ! command -v sudo >/dev/null; then
        echo "No hay sudo. Ejecuta como root el comando de arriba y vuelve a lanzar el script." >&2
        exit 1
    fi
    # shellcheck disable=SC2086
    if [ -n "$SUDO" ]; then sudo bash -c "$CMD"; else bash -c "$CMD"; fi

    python3 -c 'import PyQt6.QtWidgets' 2>/dev/null || {
        echo "PyQt6 sigue sin estar disponible para python3. Revisa los mensajes anteriores." >&2; exit 1; }
    command -v pkexec >/dev/null || \
        echo "Aviso: pkexec sigue sin estar. Los pasos con root no funcionarán." >&2
fi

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
