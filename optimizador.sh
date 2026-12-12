#!/usr/bin/env bash
# ==========================================
#  Optimizador Linux - MOTOR (backend)
#  Funciona en: CachyOS/Arch, Ubuntu/Debian/Mint, Fedora, openSUSE
#
#  Uso:  ./optimizador.sh              -> menú en la terminal
#        ./optimizador.sh limpiar      -> hace una sola acción
#  Acciones: actualizar | limpiar | rendimiento | normal | info
#  (--gui al final = sin colores; lo usa la ventana gráfica)
# ==========================================

ACCION=""
GUI=0
for a in "$@"; do
    if [ "$a" = "--gui" ]; then GUI=1; elif [ -z "$ACCION" ]; then ACCION="$a"; fi
done

# --- Colores (la ventana no los entiende, así que se apagan) ---
if [ "$GUI" -eq 1 ]; then
    VERDE=""; AZUL=""; AMARILLO=""; ROJO=""; NORMAL=""
else
    VERDE="\e[32m"; AZUL="\e[34m"; AMARILLO="\e[33m"; ROJO="\e[31m"; NORMAL="\e[0m"
fi

# --- ¿Ya somos root? (la ventana nos lanza con pkexec) ---
if [ "$EUID" -eq 0 ]; then SUDO=""; else SUDO="sudo"; fi

# --- Carpeta personal REAL del usuario (aunque corramos como root) ---
if [ -n "$PKEXEC_UID" ]; then
    USER_HOME=$(getent passwd "$PKEXEC_UID" | cut -d: -f6)
elif [ -n "$SUDO_USER" ]; then
    USER_HOME=$(getent passwd "$SUDO_USER" | cut -d: -f6)
else
    USER_HOME="$HOME"
fi

# --- 1. Detectar distro y gestor de paquetes ---
source /etc/os-release
DISTRO="$NAME"

if   command -v pacman &>/dev/null; then GESTOR="pacman"
elif command -v apt    &>/dev/null; then GESTOR="apt"
elif command -v dnf    &>/dev/null; then GESTOR="dnf"
elif command -v zypper &>/dev/null; then GESTOR="zypper"
else
    echo -e "${ROJO}No reconozco tu gestor de paquetes :(${NORMAL}"; exit 1
fi

# --- 2. Actualizar ---
actualizar() {
    local fallo=0
    echo -e "${AZUL}Actualizando el sistema ($DISTRO)...${NORMAL}"
    case $GESTOR in
        pacman)
            if   [ "$EUID" -eq 0 ];           then pacman -Syu --noconfirm
            elif command -v paru &>/dev/null; then paru -Syu
            elif command -v yay  &>/dev/null; then yay -Syu
            else sudo pacman -Syu; fi ;;
        apt)    $SUDO apt update && $SUDO apt upgrade -y ;;
        dnf)    $SUDO dnf upgrade -y ;;
        zypper) # Tumbleweed se actualiza con "dup"; Leap con "update"
                if [ "$ID" = "opensuse-tumbleweed" ]; then ORDEN=dup; else ORDEN=update; fi
                $SUDO zypper refresh && $SUDO zypper "$ORDEN" -y ;;
    esac || fallo=1
    if command -v flatpak &>/dev/null; then $SUDO flatpak update -y || fallo=1; fi
    if [ "$fallo" -eq 0 ]; then
        echo -e "${VERDE}¡Sistema actualizado!${NORMAL}"
    else
        echo -e "${ROJO}La actualización tuvo errores (mira los mensajes de arriba).${NORMAL}"
        return 1
    fi
}

# --- 3. Limpiar basura ---
limpiar() {
    local fallo=0 antes despues liberado
    local huerfanos=()
    antes=$(df -k --output=avail / | tail -1)
    echo -e "${AZUL}Limpiando...${NORMAL}"
    case $GESTOR in
        pacman)
            $SUDO pacman -Sc --noconfirm || fallo=1
            mapfile -t huerfanos < <(pacman -Qdtq)
            if [ "${#huerfanos[@]}" -gt 0 ]; then
                $SUDO pacman -Rns --noconfirm "${huerfanos[@]}" || fallo=1
            fi ;;
        apt)    $SUDO apt autoremove -y && $SUDO apt clean || fallo=1 ;;
        dnf)    $SUDO dnf autoremove -y && $SUDO dnf clean all || fallo=1 ;;
        zypper) $SUDO zypper clean --all || fallo=1 ;;
    esac
    if command -v journalctl &>/dev/null; then
        $SUDO journalctl --vacuum-time=7d || fallo=1
    fi
    if [ -n "$USER_HOME" ]; then
        rm -rf -- "$USER_HOME"/.cache/thumbnails/* || fallo=1
    fi
    if command -v flatpak &>/dev/null; then $SUDO flatpak uninstall --unused -y || fallo=1; fi
    despues=$(df -k --output=avail / | tail -1)
    liberado=$(( (despues - antes) / 1024 ))
    (( liberado < 0 )) && liberado=0
    if [ "$fallo" -eq 0 ]; then
        echo -e "${VERDE}¡Listo! Espacio liberado: ~${liberado} MB${NORMAL}"
    else
        echo -e "${ROJO}Limpieza incompleta, hubo errores. Espacio liberado: ~${liberado} MB${NORMAL}"
        return 1
    fi
}

# --- 4. Modo del CPU ---
modo_cpu() {
    PERFIL=$1   # performance | balanced
    if command -v powerprofilesctl &>/dev/null; then
        if powerprofilesctl set "$PERFIL"; then
            echo -e "${VERDE}CPU en modo: $PERFIL${NORMAL}"
        else
            echo -e "${ROJO}No se pudo activar el modo $PERFIL.${NORMAL}"
            return 1
        fi
        return 0
    fi
    RUTA=/sys/devices/system/cpu/cpu0/cpufreq
    if [ ! -e "$RUTA/scaling_governor" ]; then
        echo -e "${ROJO}Tu sistema no permite cambiar el modo del CPU desde aquí.${NORMAL}"; return 1
    fi
    if [ "$PERFIL" = "performance" ]; then
        GOV="performance"
    elif grep -q schedutil "$RUTA/scaling_available_governors"; then
        GOV="schedutil"
    else
        GOV="powersave"
    fi
    if echo "$GOV" | $SUDO tee /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor >/dev/null; then
        echo -e "${VERDE}CPU en modo: $GOV${NORMAL}"
    else
        echo -e "${ROJO}No se pudo cambiar el modo del CPU.${NORMAL}"
        return 1
    fi
}

# --- 5. Info del sistema ---
info() {
    echo -e "${AMARILLO}Distro:${NORMAL} $DISTRO"
    echo -e "${AMARILLO}Kernel:${NORMAL} $(uname -r)"
    echo -e "${AMARILLO}CPU:${NORMAL}   $(grep -m1 'model name' /proc/cpuinfo | cut -d: -f2)"
    GOVACT=$(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor 2>/dev/null)
    [ -n "$GOVACT" ] && echo -e "${AMARILLO}Modo CPU:${NORMAL} $GOVACT"
    echo -e "${AMARILLO}RAM:${NORMAL}"; free -h | head -2
    echo -e "${AMARILLO}Disco:${NORMAL}"; df -h / | tail -1
    if command -v sensors &>/dev/null; then
        echo -e "${AMARILLO}Temperatura:${NORMAL}"; sensors | grep -E 'Tctl|Package|temp1'
    fi
}

# --- 6. Menú de terminal ---
menu() {
    while true; do
        echo
        echo -e "${AZUL}=== OPTIMIZADOR LINUX ===${NORMAL} ($DISTRO)"
        echo "1) Actualizar   2) Limpiar   3) Modo gaming"
        echo "4) Modo normal  5) Info      6) Salir"
        read -rp "Elige: " OP || { echo; exit 0; }
        case $OP in
            1) actualizar ;; 2) limpiar ;; 3) modo_cpu performance ;;
            4) modo_cpu balanced ;; 5) info ;; 6) exit 0 ;;
            *) echo -e "${ROJO}Opción no válida${NORMAL}" ;;
        esac
    done
}

case "$ACCION" in
    actualizar)  actualizar ;;
    limpiar)     limpiar ;;
    rendimiento) modo_cpu performance ;;
    normal)      modo_cpu balanced ;;
    info)        info ;;
    "")          menu ;;
    *) echo "Acción desconocida: $ACCION"; exit 1 ;;
esac
