#!/usr/bin/env python3
# Linux Optimizer — interfaz PyQt6.
# monitor_view.py debe estar en la misma carpeta y exportar una clase Monitor.
# tux.png (opcional) se usa en la portada.
# Cada comando se muestra, con su explicación, antes de ejecutarse y requiere confirmación.

import os
import sys
import shutil
import platform
import subprocess
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path

from PyQt6.QtCore import Qt, QProcess, QTimer, QRectF, QUrl
from PyQt6.QtGui import QImage, QPixmap, QIcon, QPainter, QPen, QColor, QFont, QDesktopServices
from PyQt6.QtWidgets import (
    QApplication, QWidget, QMainWindow, QFrame, QLabel, QPushButton,
    QVBoxLayout, QHBoxLayout, QGridLayout, QStackedWidget, QScrollArea,
    QComboBox, QPlainTextEdit, QMessageBox, QProgressBar, QButtonGroup,
    QCheckBox, QDialog, QGraphicsDropShadowEffect
)

APP_NAME = "Linux Optimizer"
APP_VERSION = "2.0.4"
REPO_URL = "https://github.com/TuxMaker/OptimizerLinux"
PAGE_TITLES = {
    "Inicio": "Dashboard", "Optimizaciones": "Optimizaciones", "Pasos por Distro": "Pasos por Distro",
    "Modo Gaming": "Modo Gaming", "Monitor del Sistema": "Monitor del Sistema",
    "Herramientas": "Herramientas", "Acerca de": "Acerca de",
}
TUX_PATH = Path(__file__).resolve().parent / "tux.png"
SYSCTL_FILE = "/etc/sysctl.d/99-linux-optimizer.conf"

PROFILES = {
    "Seguro": {
        "swappiness": 30, "journal_days": 30, "deep": False,
        "desc": "Conservador: limpia cachés y registros antiguos sin quitar paquetes.",
    },
    "Recomendado": {
        "swappiness": 10, "journal_days": 7, "deep": True,
        "desc": "Equilibrado: además quita las dependencias que ya nadie usa.",
    },
    "Extremo": {
        "swappiness": 5, "journal_days": 3, "deep": True,
        "desc": "Máxima limpieza: en Arch también elimina paquetes huérfanos. Revisa la lista antes de aceptar.",
    },
}

DARK_QSS = """
* { color: #e7edf7; font-family: "Inter", "Noto Sans", "Segoe UI", sans-serif; font-size: 13px; }
QMainWindow, QWidget#root { background: #0b1020; }
QDialog { background: #0b1020; }
QWidget#sidebar { background: #0e1629; border-right: 1px solid #202c43; }
QWidget#content { background: #0b1020; }
QFrame#topbar { background: #0e1629; border: 1px solid #202c43; border-radius: 14px; }
QFrame#card { background: #111b2e; border: 1px solid #243049; border-radius: 16px; }
QFrame#card[accent="blue"] {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #10244a, stop:1 #101a2f); border: 1px solid #2f6bff; }
QFrame#card[accent="purple"] {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #241a4a, stop:1 #101a2f); border: 1px solid #8b5cf6; }
QFrame#card[accent="green"] {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #0c2f36, stop:1 #101a2f); border: 1px solid #14b8a6; }
QFrame#card[accent="subtle"] { border: 1px solid #243049; }
QFrame#header { background: #0b1324; border: none; border-bottom: 1px solid #1c2840; }
QFrame#footerbar { background: #0a1120; border: none; border-top: 1px solid #1c2840; }
QFrame#chip { background: #0d2830; border: 1px solid #1fb6a6; border-radius: 12px; }
QPushButton#toplink, QPushButton#toplink_heart {
    background: transparent; border: none; color: #cbd5e1; padding: 8px 12px; font-size: 14px; font-weight: 500; }
QPushButton#toplink:hover, QPushButton#toplink_heart:hover { color: #ffffff; background: #16233b; }
QPushButton#toplink_heart { color: #f9a8d4; }
QPushButton#footlink { background: transparent; border: none; color: #9aabc2; padding: 4px 10px; font-size: 12px; }
QPushButton#footlink:hover { color: #ffffff; }
QPushButton#teal { background: #15343a; border: 1px solid #1fb6a6; color: white; padding: 12px 16px; }
QPushButton#teal:hover { background: #1b4650; }
QLabel#small { color: #9aabc2; font-size: 11px; }
QLabel#pill { background: #17233a; border: 1px solid #2b3c59; border-radius: 10px; padding: 2px 14px; color: #9aabc2; font-size: 11px; }
QLabel#brand { font-size: 19px; font-weight: 800; color: #f8fafc; }
QLabel#tagline { color: #94a3b8; font-size: 11px; }
QLabel#h1 { font-size: 27px; font-weight: 800; color: #f8fafc; }
QLabel#h2 { font-size: 17px; font-weight: 700; color: #f1f5f9; }
QLabel#h3 { font-size: 14px; font-weight: 700; color: #e2e8f0; }
QLabel#muted { color: #9aabc2; }
QLabel#eyebrow { color: #60a5fa; font-size: 11px; font-weight: 800; letter-spacing: 1px; }
QLabel#metric { color: #f8fafc; font-size: 21px; font-weight: 800; }
QLabel#ok { color: #34d399; font-weight: 700; }
QLabel#bad { color: #f87171; font-weight: 700; }
QLabel#badge_root { background: #3b1d1d; color: #fca5a5; border-radius: 8px; padding: 2px 9px; font-size: 11px; font-weight: 700; }
QLabel#badge_user { background: #12352b; color: #6ee7b7; border-radius: 8px; padding: 2px 9px; font-size: 11px; font-weight: 700; }
QLabel#command {
    background: #080d18; border: 1px solid #1e2b42; border-radius: 9px;
    color: #c7dcff; padding: 9px 11px; font-family: "JetBrains Mono", "DejaVu Sans Mono", monospace;
    font-size: 12px;
}
QPushButton {
    background: #1b2941; border: 1px solid #2b3c59; border-radius: 9px;
    padding: 10px 13px; color: #e7edf7; font-weight: 600;
}
QPushButton:hover { background: #263956; border-color: #41618e; }
QPushButton:disabled { color: #65758e; background: #151f31; border-color: #202c40; }
QPushButton#nav {
    text-align: left; background: transparent; border: 1px solid transparent;
    padding: 12px 13px; color: #aab8cc; font-size: 13px;
}
QPushButton#nav:hover { background: #17243a; color: #f8fafc; }
QPushButton#nav:checked { background: #172f55; border: 1px solid #28559a; color: #dbeafe; }
QPushButton#primary { background: #2563eb; border: 1px solid #3b82f6; color: white; padding: 12px 16px; }
QPushButton#primary:hover { background: #3477f4; }
QPushButton#gaming { background: #6841bd; border: 1px solid #8b5cf6; color: white; padding: 12px 16px; }
QPushButton#gaming:hover { background: #7952d6; }
QPushButton#danger { background: #7f1d1d; border: 1px solid #b91c1c; color: white; }
QPushButton#danger:hover { background: #991b1b; }
QComboBox {
    background: #0b1425; border: 1px solid #334968; border-radius: 8px;
    padding: 8px 10px; min-width: 145px;
}
QComboBox QAbstractItemView { background: #121d32; selection-background-color: #244a7e; }
QPlainTextEdit {
    background: #080d18; border: 1px solid #263650; border-radius: 10px;
    padding: 9px; color: #c7dcff; font-family: "JetBrains Mono", "DejaVu Sans Mono", monospace;
    font-size: 11px;
}
QProgressBar { background: #1b2941; border: none; border-radius: 4px; min-height: 7px; max-height: 7px; }
QProgressBar::chunk { background: #22c58b; border-radius: 4px; }
QCheckBox { spacing: 9px; color: #d7e1ef; }
QCheckBox::indicator { width: 20px; height: 20px; border: 2px solid #64748b; border-radius: 6px; background: #0b1425; }
QCheckBox::indicator:checked { background: #2563eb; border-color: #60a5fa; }
QPushButton#cerrar { background: #3a1620; border: 1px solid #f43f5e; border-radius: 17px; color: #ffe4e6; padding: 8px 20px; font-weight: 700; }
QPushButton#cerrar:hover { background: #e11d48; color: white; }
QMessageBox QPushButton { border-radius: 17px; padding: 8px 24px; min-width: 70px; }
QScrollArea { border: none; background: transparent; }
QScrollBar:vertical { background: #0b1020; width: 9px; margin: 2px; }
QScrollBar::handle:vertical { background: #34445f; border-radius: 4px; min-height: 24px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
"""

# ---------------------------------------------------------------- utilidades del sistema

EXTRA_PATH = os.pathsep.join([os.environ.get("PATH", ""), "/usr/games", "/usr/local/games", "/usr/sbin", "/sbin"])


VISTA_PREVIA = False  # True mientras se muestran comandos de otra distro
OTRAS_DISTROS = {"Arch / CachyOS": "pacman", "Ubuntu / Debian / Mint": "apt",
                 "Fedora": "dnf", "openSUSE": "zypper"}


def have(cmd):
    """True si el programa existe (incluye /usr/games, donde Debian instala gamemode)."""
    if VISTA_PREVIA:  # no depende de lo instalado en este equipo
        return cmd == "journalctl"
    return shutil.which(cmd, path=EXTRA_PATH) is not None


def read_text(path):
    try:
        return Path(path).read_text(errors="replace")
    except OSError:
        return ""


def detect_distro():
    info = {}
    for line in read_text("/etc/os-release").splitlines():
        if "=" in line:
            key, value = line.split("=", 1)
            info[key] = value.strip().strip('"').strip("'")
    ids = [info.get("ID", "").lower()] + info.get("ID_LIKE", "").lower().split()
    if any(x in ("arch", "cachyos") for x in ids):
        manager = "pacman"
    elif any(x in ("debian", "ubuntu") for x in ids):
        manager = "apt"
    elif any(x in ("fedora", "rhel") for x in ids):
        manager = "dnf"
    elif any(x in ("suse", "opensuse") for x in ids):
        manager = "zypper"
    else:
        # Distro no listada: se usa el gestor de paquetes que esté instalado
        manager = next((g for g in ("pacman", "apt", "dnf", "zypper") if shutil.which(g)), None)
    return info.get("NAME", "Linux"), info.get("ID", "").lower(), manager


DISTRO_NAME, DISTRO_ID, PACKAGE_MANAGER = detect_distro()
ROLLING_SUSE = ("opensuse-tumbleweed", "opensuse-slowroll")


def distro_label():
    if DISTRO_ID == "opensuse-tumbleweed":
        return "openSUSE Tumbleweed"
    if DISTRO_ID in ("opensuse-leap", "opensuse-leap-micro"):
        return "openSUSE Leap"
    return DISTRO_NAME


def is_zram_active():
    return "zram" in read_text("/proc/swaps").lower()


def mem_info():
    """Memoria en GB, leída de /proc/meminfo."""
    mem = {}
    for line in read_text("/proc/meminfo").splitlines():
        parts = line.split()
        if len(parts) >= 2:
            try:
                mem[parts[0].rstrip(":")] = int(parts[1]) / 1048576
            except ValueError:
                pass
    return mem


def has_ssd():
    for dev in Path("/sys/block").glob("*"):
        if dev.name.startswith(("loop", "ram", "zram", "sr", "fd")):
            continue
        if read_text(dev / "queue" / "rotational").strip() == "0":
            return True
    return False


def power_profiles():
    """Perfiles que ofrece power-profiles-daemon (vacío si no está disponible)."""
    try:
        out = subprocess.run(["powerprofilesctl", "list"], capture_output=True,
                             text=True, timeout=3).stdout
    except (OSError, subprocess.SubprocessError):
        return set()
    names = set()
    for line in out.splitlines():
        text = line.strip().lstrip("*").strip()
        if text.endswith(":") and " " not in text:
            names.add(text[:-1])
    return names


def cpu_mode_now():
    if have("powerprofilesctl"):
        try:
            out = subprocess.run(["powerprofilesctl", "get"], capture_output=True,
                                 text=True, timeout=2).stdout.strip()
            if out:
                return f"Perfil de energía: {out}"
        except (OSError, subprocess.SubprocessError):
            pass
    governor = read_text("/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor").strip()
    return f"Gobernador: {governor}" if governor else "No disponible"


def uptime_text():
    try:
        seconds = int(float(read_text("/proc/uptime").split()[0]))
    except (IndexError, ValueError):
        return "No disponible"
    days, rest = divmod(seconds, 86400)
    hours, rest = divmod(rest, 3600)
    minutes = rest // 60
    return (f"{days} d " if days else "") + f"{hours} h {minutes} min"


def disk_free_bytes():
    try:
        return shutil.disk_usage("/").free
    except OSError:
        return None


def usage_percent():
    mem = mem_info()
    total = mem.get("MemTotal", 0)
    ram = 100 * (total - mem.get("MemAvailable", 0)) / total if total else 0
    try:
        du = shutil.disk_usage("/")
        disk = 100 * du.used / du.total
    except OSError:
        disk = 0
    return ram, disk


def system_summary():
    mem = mem_info()
    free = disk_free_bytes()
    swappiness = read_text("/proc/sys/vm/swappiness").strip() or "No disponible"
    governor = read_text("/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor").strip() or "No disponible"
    return [
        ("RAM disponible", f"{mem.get('MemAvailable', 0):.1f} / {mem.get('MemTotal', 0):.1f} GB"),
        ("Disco libre", f"{free / 1024 ** 3:.1f} GB" if free is not None else "No disponible"),
        ("Tiempo activo", uptime_text()),
        ("Kernel", platform.release()),
        ("Sesión", os.environ.get("XDG_SESSION_TYPE", "Desconocida")),
        ("Swappiness actual", swappiness),
        ("Modo CPU", governor),
        ("ZRAM", "Activo" if is_zram_active() else "No detectado"),
    ]


# ---------------------------------------------------------------- pasos y comandos

def disk_usage_info():
    try:
        du = shutil.disk_usage("/")
        return du.free, du.total
    except OSError:
        return None


def failed_services():
    """Cantidad de servicios de systemd con fallos (None si no se puede consultar)."""
    if not have("systemctl"):
        return None
    try:
        out = subprocess.run(["systemctl", "--failed", "--no-legend", "--plain"],
                             capture_output=True, text=True, timeout=3).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    return len([line for line in out.splitlines() if line.strip()])


def health_report(ram, disk, mem, failed):
    """Puntaje 0-100 calculado solo con datos reales: RAM, disco, swap y servicios con fallos."""
    score, issues = 100, []
    if ram > 90:
        score -= 25
        issues.append(f"RAM al {ram:.0f}%")
    elif ram > 80:
        score -= 12
        issues.append(f"RAM al {ram:.0f}%")
    if disk > 90:
        score -= 25
        issues.append(f"Disco al {disk:.0f}%")
    elif disk > 80:
        score -= 10
        issues.append(f"Disco al {disk:.0f}%")
    swap_total = mem.get("SwapTotal", 0)
    if swap_total:
        swap_pct = 100 * (swap_total - mem.get("SwapFree", 0)) / swap_total
        if swap_pct > 50:
            score -= 10
            issues.append(f"Swap al {swap_pct:.0f}%")
    if failed:
        score -= min(5 * failed, 20)
        issues.append(f"{failed} servicio(s) con fallos")
    return max(score, 0), issues


def ago_text(ts):
    if ts is None:
        return "Sin ejecuciones"
    secs = int(time.time() - ts)
    clock = time.strftime("%H:%M", time.localtime(ts))
    if secs < 60:
        return f"Hace unos segundos ({clock})"
    if secs < 3600:
        return f"Hace {secs // 60} min ({clock})"
    return f"Hace {secs // 3600} h ({clock})"


def tux_pixmap(height):
    pix = QPixmap(str(TUX_PATH))
    if pix.isNull():
        return None
    img = pix.scaledToHeight(height, Qt.TransformationMode.SmoothTransformation).toImage()
    img = img.convertToFormat(QImage.Format.Format_ARGB32)
    quitar_fondo(img)
    return QPixmap.fromImage(img)


def quitar_fondo(img, tolerancia=40):
    """Vuelve transparente el fondo liso, avanzando desde los bordes (no toca el interior de Tux)."""
    w, h = img.width(), img.height()
    fondo = img.pixel(0, 0)
    if fondo >> 24 & 255 < 255:  # ya es transparente
        return

    def parecido(p):
        return all(abs((p >> d & 255) - (fondo >> d & 255)) <= tolerancia for d in (0, 8, 16))

    pila = [(x, y) for x in range(w) for y in (0, h - 1)] + [(x, y) for y in range(h) for x in (0, w - 1)]
    vistos = set()
    while pila:
        x, y = pila.pop()
        if (x, y) in vistos or not (0 <= x < w and 0 <= y < h):
            continue
        vistos.add((x, y))
        if parecido(img.pixel(x, y)):
            img.setPixel(x, y, 0)
            pila += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]


@dataclass
class Step:
    """Un paso: varios comandos, cada uno con su explicación."""
    key: str
    title: str
    root: bool
    summary: str
    items: list = field(default_factory=list)  # [(comando, explicación)]

    @property
    def command(self):
        return "\n".join(cmd for cmd, _ in self.items)


RESUMEN_FACIL = {
    "update": "Pone al día tus programas y el sistema, como las actualizaciones del celular. Puede tardar; no apagues la PC.",
    "flatpak_up": "Pone al día las aplicaciones instaladas con Flatpak.",
    "tools": "Instala dos ayudas para jugar: GameMode (más rendimiento) y MangoHud (muestra los FPS y la temperatura).",
    "gamemode": "Enciende GameMode, el ayudante que da prioridad a tu juego.",
    "swap": "Decide cuánto usa tu PC el disco cuando se llena la memoria. Un número bajo significa usarlo menos.",
    "clean": "Borra instaladores viejos que ya no necesitas para liberar espacio.",
    "logs": "Borra el historial antiguo de avisos y errores del sistema.",
    "thumbs": "Borra las vistas previas de tus fotos y videos. Tus archivos no se tocan y se vuelven a crear solas.",
    "flatpak_clean": "Quita piezas de Flatpak que ya ningún programa usa.",
    "trim": "Ayuda a que tu disco SSD siga rápido. No borra tus archivos.",
    "swap_revert": "Quita el cambio de memoria que hizo esta aplicación.",
}

# (parte del comando, explicación sencilla); gana la primera coincidencia
COMANDO_FACIL = (
    ("pacman -Syu", "Descarga e instala las novedades sin volver a preguntarte."),
    ("apt update", "Pregunta qué versiones nuevas existen."),
    ("apt upgrade", "Instala esas versiones nuevas."),
    ("dnf upgrade", "Descarga e instala las versiones nuevas."),
    ("zypper refresh", "Pregunta qué versiones nuevas existen."),
    ("dup", "Instala las versiones nuevas de todo el sistema."),
    ("non-interactive update", "Instala las versiones nuevas."),
    (" install ", "Instala los programas que te faltan."),
    ("pacman -S --needed", "Instala los programas que te faltan."),
    ("flatpak update", "Actualiza esas aplicaciones."),
    ("flatpak uninstall", "Quita lo que ya nadie usa."),
    ("start gamemoded", "Enciende GameMode. Si no puede, se encenderá al abrir un juego con gamemoderun."),
    ("pacman -Qdtq", "Busca programas sobrantes que se instalaron como ayuda de otros."),
    ("pacman -Rns", "Desinstala esos sobrantes, si hay alguno."),
    ("autoremove", "Desinstala piezas que ya ningún programa usa."),
    ("pacman -Sc", "Borra instaladores guardados que ya no sirven."),
    ("apt clean", "Borra los instaladores guardados."),
    ("dnf clean", "Borra los archivos temporales de las descargas."),
    ("zypper clean", "Borra los archivos temporales de las descargas."),
    ("journalctl", "Conserva los avisos recientes y borra los antiguos."),
    ("rm -rf", "Borra solo la carpeta de vistas previas."),
    ("fstrim", "Le indica al disco qué espacio está libre."),
    ("rm -f", "Borra el archivo que creó esta aplicación."),
    ("sysctl --system", "Recupera los ajustes propios de tu sistema."),
    ("sysctl -w", "Vuelve al valor normal."),
    ("sysctl -p", "Hace que el cambio funcione desde ahora."),
    ("echo ", "Guarda el nuevo número para que no se pierda al reiniciar."),
    ("f=", "Anota dónde se guardará el ajuste."),
)


def en_sencillo(step):
    texto = RESUMEN_FACIL.get(step.key, step.summary)
    if step.key == "tools" and not step.items:
        texto = "Ya tienes GameMode y MangoHud: no hay que hacer nada."
    if step.key == "swap":
        if is_zram_active():
            texto += " Tu PC usa zram: es mejor no aplicar este paso."
        elif step.items and 0 < mem_info().get("MemTotal", 0) < 8 and "=5\"" in step.command:
            texto += " Tienes poca memoria: mejor usa el perfil Seguro."
    step.summary = texto
    step.items = [(c, next((t for parte, t in COMANDO_FACIL if parte in c), d)) for c, d in step.items]
    return step


def get_steps(profile):
    if not PACKAGE_MANAGER:
        return []
    m = PACKAGE_MANAGER
    cfg = PROFILES[profile]
    steps = []

    # 1. Actualizar el sistema
    if m == "pacman":
        up = [("pacman -Syu --noconfirm",
               "Sincroniza las bases de datos (-y) y actualiza todos los paquetes (-u). --noconfirm acepta las preguntas.")]
    elif m == "apt":
        up = [("apt update", "Descarga la lista actualizada de paquetes disponibles."),
              ("apt upgrade -y", "Instala las versiones nuevas de los paquetes ya instalados; -y responde «sí» a la confirmación.")]
    elif m == "dnf":
        up = [("dnf upgrade -y", "Actualiza todos los paquetes a su última versión; -y acepta la confirmación.")]
    else:
        order = "dup" if DISTRO_ID in ROLLING_SUSE else "update"
        why = ("Actualiza toda la distribución (Tumbleweed/Slowroll se actualizan con «dup»)."
               if order == "dup" else "Instala las actualizaciones disponibles de los paquetes.")
        up = [("zypper refresh", "Actualiza la información de los repositorios."),
              (f"zypper --non-interactive {order}", why + " --non-interactive evita preguntas.")]
    steps.append(Step("update", "Actualizar el sistema", True,
                      "Instala las últimas versiones de todo tu software. Puede tardar y conviene hacerlo antes de limpiar.", up))

    # 2. Flatpak (solo si está instalado)
    if have("flatpak"):
        steps.append(Step("flatpak_up", "Actualizar aplicaciones Flatpak", False,
                          "Flatpak pedirá autorización por su cuenta si hay apps instaladas para todo el sistema.",
                          [("flatpak update -y", "Actualiza las aplicaciones y runtimes Flatpak; -y acepta la confirmación.")]))

    # 3. Herramientas de juego
    missing = [pkg for pkg, exe in (("gamemode", "gamemoded"), ("mangohud", "mangohud")) if not have(exe)]
    pk = " ".join(missing)
    tools_items = []
    if missing:
        if m == "pacman":
            tools_items = [(f"pacman -S --needed --noconfirm {pk}",
                            f"Instala {pk}. --needed omite lo que ya esté instalado; --noconfirm no pide confirmación.")]
        elif m == "apt":
            tools_items = [("apt update", "Refresca la lista de paquetes para poder encontrar los programas."),
                           (f"apt install -y {pk}", f"Instala {pk}; -y acepta la confirmación.")]
        elif m == "dnf":
            tools_items = [(f"dnf install -y {pk}", f"Instala {pk}; -y acepta la confirmación.")]
        else:
            tools_items = [(f"zypper --non-interactive install {pk}", f"Instala {pk} sin hacer preguntas.")]
    steps.append(Step("tools", "Instalar herramientas de juego", True,
                      "GameMode ajusta el rendimiento mientras juegas; MangoHud muestra FPS y temperaturas. "
                      + (f"Solo se instalará lo que falta: {pk}." if missing else "Ya están instaladas: no hay nada que ejecutar."),
                      tools_items))

    # 4. Iniciar GameMode
    steps.append(Step("gamemode", "Iniciar GameMode", False,
                      "Inicia GameMode en tu sesión; no necesita root.",
                      [('systemctl --user start gamemoded || echo "GameMode se activará solo al lanzar un juego con gamemoderun."',
                        "Arranca el servicio de GameMode para tu usuario. Si tu distro no lo trae como servicio, "
                        "avisa y continúa: GameMode también se activa al lanzar un juego con gamemoderun.")]))

    # 5. Swappiness
    value = cfg["swappiness"]
    note = "Un valor bajo mantiene más datos en RAM y usa menos el disco como memoria."
    if is_zram_active():
        note += " Se detectó zram: con zram suele convenir dejar el valor de tu distro."
    total_ram = mem_info().get("MemTotal", 0)
    if value < 10 and 0 < total_ram < 8:
        note += f" Ojo: tienes {total_ram:.1f} GB de RAM; con poca memoria un valor tan bajo puede causar lentitud. Considera el perfil Seguro."
    steps.append(Step("swap", f"Ajustar swappiness a {value}", True, note, [
        (f"f={SYSCTL_FILE}", "Guarda en una variable la ruta del archivo de configuración."),
        (f'echo "vm.swappiness={value}" > "$f"', "Escribe el valor para que se conserve después de reiniciar."),
        ('sysctl -p "$f"', "Aplica el valor ahora mismo, sin reiniciar."),
    ]))

    # 6. Limpiar caché / paquetes
    if m == "pacman":
        clean = []
        if profile == "Extremo":
            clean += [("orphans=$(pacman -Qdtq || true)",
                       "Busca paquetes huérfanos: instalados como dependencia y que ya nadie necesita."),
                      ('if [ -n "$orphans" ]; then pacman -Rns --noconfirm $orphans; fi',
                       "Si hay huérfanos, los desinstala junto con sus archivos de configuración (-Rns).")]
        clean.append(("pacman -Sc --noconfirm",
                      "Borra de la caché los paquetes descargados que ya no están instalados; conserva las versiones actuales."))
    elif m == "apt":
        clean = []
        if cfg["deep"]:
            clean.append(("apt autoremove -y", "Desinstala las dependencias que quedaron sin uso."))
        clean.append(("apt clean", "Vacía la caché de paquetes descargados (.deb) en /var/cache/apt."))
    elif m == "dnf":
        clean = []
        if cfg["deep"]:
            clean.append(("dnf autoremove -y", "Desinstala las dependencias que quedaron sin uso."))
        clean.append(("dnf clean all", "Borra la caché de metadatos y paquetes descargados."))
    else:
        clean = [("zypper clean --all", "Borra la caché de repositorios y paquetes descargados.")]
    steps.append(Step("clean", "Limpiar caché de paquetes", True,
                      "Libera espacio eliminando archivos de paquetes que ya no hacen falta.", clean))

    # 7. Registros del sistema
    if have("journalctl"):
        days = cfg["journal_days"]
        steps.append(Step("logs", f"Reducir registros del sistema ({days} días)", True,
                          "El diario del sistema puede ocupar cientos de MB. Se conservan solo los registros recientes.",
                          [(f"journalctl --vacuum-time={days}d",
                            f"Elimina del diario de systemd las entradas con más de {days} días.")]))

    # 8. Miniaturas
    steps.append(Step("thumbs", "Borrar miniaturas", False,
                      "Las miniaturas se regeneran solas cuando abres una carpeta con imágenes o vídeos.",
                      [('rm -rf -- "$HOME"/.cache/thumbnails/*',
                        "Borra las miniaturas guardadas en tu carpeta personal. Solo toca ~/.cache/thumbnails.")]))

    # 9. Flatpak sin uso
    if have("flatpak"):
        steps.append(Step("flatpak_clean", "Quitar runtimes Flatpak sin uso", False,
                          "Elimina runtimes que ya no necesita ninguna aplicación instalada.",
                          [("flatpak uninstall --unused -y", "Desinstala los runtimes que nadie usa; -y acepta la confirmación.")]))

    # 10. TRIM del SSD
    if have("fstrim") and has_ssd():
        steps.append(Step("trim", "Optimizar SSD (TRIM)", True,
                          "Se detectó al menos un SSD. TRIM le avisa qué bloques están libres y ayuda a mantener su velocidad.",
                          [("fstrim -av", "Ejecuta TRIM en todos los sistemas de archivos compatibles (-a) y muestra cuánto procesó (-v).")]))
    return [en_sencillo(x) for x in steps]


def steps_for(gestor, profile):
    """Pasos de otra distro, solo para verlos o copiarlos."""
    global PACKAGE_MANAGER, DISTRO_ID, VISTA_PREVIA
    antes = PACKAGE_MANAGER, DISTRO_ID, VISTA_PREVIA
    PACKAGE_MANAGER, DISTRO_ID, VISTA_PREVIA = gestor, "", True
    try:
        return get_steps(profile)
    finally:
        PACKAGE_MANAGER, DISTRO_ID, VISTA_PREVIA = antes


def steps_by_key(profile):
    return {s.key: s for s in get_steps(profile)}


def cpu_action(performance):
    key = "cpu_perf" if performance else "cpu_normal"
    wanted = "performance" if performance else "balanced"
    if have("powerprofilesctl") and wanted in power_profiles():
        return Step(key, f"CPU: perfil {wanted}", False,
                    "Cambia el perfil de energía con power-profiles-daemon; no necesita root.",
                    [(f"powerprofilesctl set {wanted}",
                      f"Activa el perfil «{wanted}». "
                      + ("Prioriza la velocidad sobre el consumo." if performance else "Vuelve al equilibrio entre rendimiento y consumo."))])
    governors = read_text("/sys/devices/system/cpu/cpu0/cpufreq/scaling_available_governors")
    if not governors.strip():
        return Step(key, "Modo del CPU", True,
                    "Tu sistema no expone el control de frecuencia del CPU (ni powerprofilesctl ni cpufreq), "
                    "así que no hay nada que cambiar desde aquí.", [])
    if performance:
        governor = "performance"
    else:
        governor = "schedutil" if "schedutil" in governors else "powersave"
    return Step(key, f"Gobernador CPU: {governor}", True,
                "Alternativa cuando powerprofilesctl no está disponible. Requiere root y el cambio dura hasta reiniciar.",
                [(f'for f in /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor; do echo {governor} > "$f"; done',
                  f"Escribe el gobernador «{governor}» en cada núcleo del CPU. Es temporal: se pierde al reiniciar.")])


def for_terminal(step):
    """Texto listo para pegar en la terminal; los pasos root llevan sudo."""
    if not step.root:
        return step.command
    return f"sudo bash <<'EOF'\nset -e\n{step.command}\nEOF"


def revert_swap_step():
    return en_sencillo(Step("swap_revert", "Revertir swappiness", True,
                "Deshace el ajuste de swappiness hecho por esta aplicación.",
                [(f'f={SYSCTL_FILE}', "Ruta del archivo que creó el optimizador."),
                 ('rm -f "$f" "$f.bak"', "Borra el archivo del optimizador y su copia antigua."),
                 ('sysctl -w vm.swappiness=60', "Pone el valor por defecto del kernel."),
                 ('sysctl --system >/dev/null', "Vuelve a aplicar los ajustes de tu distro, si tiene los suyos.")]))


def readonly_tools():
    """(título, comando, programa necesario, explicación). Ninguna consulta modifica el sistema."""
    orphan = {
        "pacman": "pacman -Qdtq || echo 'No hay paquetes huérfanos.'",
        "apt": "apt-get -s autoremove",
        "dnf": "dnf repoquery --unneeded",
        "zypper": "zypper packages --unneeded",
    }.get(PACKAGE_MANAGER)
    return [
        ("Paquetes sobrantes", orphan, PACKAGE_MANAGER,
         "Lista los paquetes que ya nadie necesita. Solo muestra, no borra nada."),
        ("Servicios con fallos", "systemctl --failed --no-pager", "systemctl",
         "Muestra los servicios de systemd que fallaron en este arranque."),
        ("Tiempo de arranque", "systemd-analyze time; systemd-analyze blame --no-pager | sed -n '1,15p'", "systemd-analyze",
         "Cuánto tardó en arrancar el sistema y los 15 servicios más lentos."),
        ("Errores de este arranque", "journalctl -p 3 -b --no-pager | tail -n 30", "journalctl",
         "Las últimas 30 líneas de error (prioridad 3 o peor) desde que encendiste el equipo."),
        ("Procesos que más CPU usan", "ps -eo pid,comm,%cpu,%mem --sort=-%cpu | sed -n '1,11p'", "ps",
         "Los 10 procesos que más procesador consumen ahora mismo."),
        ("Espacio en disco", "df -h -x tmpfs -x devtmpfs", "df",
         "Uso de cada partición, sin contar sistemas temporales."),
        ("Carpetas más pesadas en tu home", '{ du -xh --max-depth=1 "$HOME" 2>/dev/null || true; } | sort -hr | sed -n \'1,12p\'', "du",
         "Qué carpetas de tu carpeta personal ocupan más espacio."),
        ("Discos: SSD o HDD", "lsblk -d -o NAME,ROTA,SIZE,MODEL", "lsblk",
         "ROTA = 0 indica SSD/NVMe; 1 indica disco mecánico."),
        ("Temperaturas", "sensors", "sensors",
         "Lee los sensores de temperatura (paquete lm_sensors)."),
    ]


# ---------------------------------------------------------------- widgets auxiliares

def card(title=None, accent="subtle"):
    frame = QFrame()
    frame.setObjectName("card")
    frame.setProperty("accent", accent)
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(18, 17, 18, 17)
    layout.setSpacing(11)
    if title:
        lbl = QLabel(title)
        lbl.setObjectName("h2")
        layout.addWidget(lbl)
    return frame, layout


def label(text, style=None, wrap=True):
    widget = QLabel(text)
    widget.setWordWrap(wrap)
    if style:
        widget.setObjectName(style)
    return widget


def badge(root):
    return label("ROOT · pkexec" if root else "USUARIO · sin root",
                 "badge_root" if root else "badge_user", False)


def clear_layout(layout):
    while layout.count():
        item = layout.takeAt(0)
        if item.widget():
            item.widget().hide()
            item.widget().deleteLater()
        elif item.layout():
            clear_layout(item.layout())
            item.layout().deleteLater()


def command_list(step):
    """Cada comando con su explicación debajo."""
    box = QWidget()
    v = QVBoxLayout(box)
    v.setContentsMargins(0, 8, 0, 8)
    v.setSpacing(8)
    if not step.items:
        v.addWidget(label("No hay comandos que ejecutar.", "muted"))
        return box
    for n, (cmd, desc) in enumerate(step.items, 1):
        if n > 1:
            v.addSpacing(18)
        v.addWidget(label(f"{n}. {desc}", "h3"))
        c = QLabel(cmd)
        c.setObjectName("command")
        c.setWordWrap(True)
        c.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        v.addWidget(c)
    return box


def command_block(command):
    """Un solo comando (solo lectura) como bloque monoespaciado."""
    c = QLabel(command)
    c.setObjectName("command")
    c.setWordWrap(True)
    c.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    return c


def glow(widget, rgba):
    fx = QGraphicsDropShadowEffect(widget)
    fx.setBlurRadius(32)
    fx.setOffset(0, 0)
    fx.setColor(QColor(*rgba))
    widget.setGraphicsEffect(fx)


class Ring(QWidget):
    """Anillo grande de progreso con porcentaje y etiqueta al centro."""
    def __init__(self, size=150, thickness=13):
        super().__init__()
        self.thickness, self.value, self.color, self.caption = thickness, 0, "#2dd4bf", ""
        self.setFixedSize(size, size)

    def set_state(self, value, color, caption):
        self.value, self.color, self.caption = value, color, caption
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        m = self.thickness / 2 + 2
        rect = QRectF(m, m, self.width() - 2 * m, self.height() - 2 * m)
        p.setPen(QPen(QColor("#1e2b44"), self.thickness))
        p.drawEllipse(rect)
        p.setPen(QPen(QColor(self.color), self.thickness, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawArc(rect, 90 * 16, int(-self.value * 3.6 * 16))
        f = QFont(self.font())
        f.setPixelSize(int(self.height() * 0.2))
        f.setBold(True)
        p.setFont(f)
        p.setPen(QColor("#f8fafc"))
        p.drawText(QRectF(0, self.height() * 0.27, self.width(), self.height() * 0.28),
                   Qt.AlignmentFlag.AlignCenter, f"{self.value:.0f}%")
        f.setPixelSize(int(self.height() * 0.085))
        f.setBold(False)
        p.setFont(f)
        p.setPen(QColor("#9aabc2"))
        p.drawText(QRectF(0, self.height() * 0.56, self.width(), self.height() * 0.16),
                   Qt.AlignmentFlag.AlignCenter, self.caption)
        p.end()


class MiniRing(QWidget):
    """Anillo pequeño con un símbolo al centro."""
    def __init__(self, color, glyph):
        super().__init__()
        self.color, self.glyph, self.value = color, glyph, 0
        self.setFixedSize(42, 42)

    def set_value(self, value):
        self.value = value
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(4, 4, self.width() - 8, self.height() - 8)
        p.setPen(QPen(QColor("#1e2b44"), 4))
        p.drawEllipse(rect)
        p.setPen(QPen(QColor(self.color), 4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawArc(rect, 90 * 16, int(-self.value * 3.6 * 16))
        f = QFont(self.font())
        f.setPixelSize(14)
        p.setFont(f)
        p.setPen(QColor(self.color))
        p.drawText(rect, Qt.AlignmentFlag.AlignCenter, self.glyph)
        p.end()


class ConfirmDialog(QDialog):
    def __init__(self, parent, steps, warnings):
        super().__init__(parent)
        self.setWindowTitle("Revisar y confirmar")
        self.resize(800, 620)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 18, 20, 16)
        lay.setSpacing(12)
        lay.addWidget(label("Revisa antes de ejecutar", "h2"))
        extra = " Los pasos con root pedirán tu contraseña mediante pkexec." if any(s.root for s in steps) else ""
        lay.addWidget(label("Estos son los comandos y lo que hace cada uno." + extra, "muted"))
        for w in warnings:
            lay.addWidget(label("⚠  " + w, "muted"))
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        inner = QWidget()
        inner.setObjectName("content")
        iv = QVBoxLayout(inner)
        iv.setSpacing(12)
        for i, s in enumerate(steps, 1):
            panel, box = card(None, "subtle")
            head = QHBoxLayout()
            head.addWidget(label(f"{i:02d}  ·  {s.title}", "h3"), 1)
            head.addWidget(badge(s.root))
            box.addLayout(head)
            box.addWidget(label(s.summary, "muted"))
            box.addWidget(command_list(s))
            iv.addWidget(panel)
        iv.addStretch()
        scroll.setWidget(inner)
        lay.addWidget(scroll, 1)
        row = QHBoxLayout()
        row.addStretch()
        no = QPushButton("✕  Cancelar")
        no.setObjectName("cerrar")
        no.clicked.connect(self.reject)
        no.setDefault(True)
        yes = QPushButton("▶  Ejecutar")
        yes.setObjectName("primary")
        yes.clicked.connect(self.accept)
        row.addWidget(no)
        row.addWidget(yes)
        lay.addLayout(row)


class MissingMonitor(QWidget):
    """Fallback visual si monitor_view.py no está junto al programa."""
    def __init__(self):
        super().__init__()
        outer = QVBoxLayout(self)
        outer.setContentsMargins(28, 28, 28, 28)
        panel, box = card("Monitor del Sistema", "blue")
        box.addWidget(label("No se pudo cargar monitor_view.py.", "h2"))
        box.addWidget(label(
            "Coloca monitor_view.py en la misma carpeta que este archivo y asegúrate de que "
            "exporte una clase llamada Monitor. Después reinicia Linux Optimizer.", "muted"
        ))
        self.detail_box = box
        outer.addWidget(panel)
        outer.addStretch()

    def set_detail(self, text):
        self.detail_box.addWidget(label(f"Detalle: {text}", "muted"))


# ---------------------------------------------------------------- ventana principal

class LinuxOptimizer(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} | Rendimiento máximo, sin complicaciones")
        self.resize(1420, 900)
        self.setMinimumSize(980, 640)
        self.process = None
        self.queue = []
        self.total_actions = 0
        self.done_actions = 0
        self.free_before = None
        self.current_profile = "Recomendado"
        self.profile_notes = []
        self.nav_group = QButtonGroup(self)
        self.nav_group.setExclusive(True)
        self.last_status = "Listo"
        self.last_run = "Sin ejecuciones"
        self.last_run_ts = None
        self.refresh_tick = 0
        self.failed_cache = None

        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        main = QHBoxLayout(root)
        main.setContentsMargins(0, 0, 0, 0)
        main.setSpacing(0)

        self.sidebar = self.build_sidebar()
        main.addWidget(self.sidebar)

        right = QWidget()
        right.setObjectName("content")
        rl = QVBoxLayout(right)
        rl.setContentsMargins(0, 0, 0, 0)
        rl.setSpacing(0)
        main.addWidget(right, 1)

        # Cabecera: título de la página y accesos de la derecha
        header = QFrame()
        header.setObjectName("header")
        hl = QHBoxLayout(header)
        hl.setContentsMargins(28, 14, 22, 12)
        self.page_title = label("Dashboard", "h1", False)
        hl.addWidget(self.page_title)
        hl.addStretch()
        for text, handler, name in (
            ("ⓘ  Acerca de", lambda: self.navigate("Acerca de"), "toplink"),
            ("⚙  Ajustes / Ayuda", self.show_help, "toplink"),
            ("♥  Comunidad", self.open_community, "toplink_heart"),
        ):
            b = QPushButton(text)
            b.setObjectName(name)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(handler)
            hl.addWidget(b)
        salir = QPushButton("✕  Cerrar")
        salir.setObjectName("cerrar")
        salir.setCursor(Qt.CursorShape.PointingHandCursor)
        salir.clicked.connect(self.close)
        hl.addWidget(salir)
        rl.addWidget(header)

        body = QWidget()
        body.setObjectName("content")
        bl = QVBoxLayout(body)
        bl.setContentsMargins(26, 18, 26, 10)
        bl.setSpacing(10)
        rl.addWidget(body, 1)

        self.pages = QStackedWidget()
        bl.addWidget(self.pages, 1)

        # Registro de ejecución: oculto hasta que se ejecuta algo (o se abre desde el pie)
        self.log_box = QWidget()
        lb = QVBoxLayout(self.log_box)
        lb.setContentsMargins(0, 0, 0, 0)
        lb.setSpacing(8)
        log_row = QHBoxLayout()
        log_row.addWidget(label("Registro de ejecución", "h3", False))
        log_row.addStretch()
        copy_log = QPushButton("Copiar registro")
        copy_log.clicked.connect(lambda: QApplication.clipboard().setText(self.log.toPlainText()))
        clear_log = QPushButton("Limpiar")
        clear_log.clicked.connect(lambda: self.log.clear())
        hide_log = QPushButton("✕  Ocultar")
        hide_log.setObjectName("cerrar")
        hide_log.clicked.connect(lambda: self.set_log_visible(False))
        for b in (copy_log, clear_log, hide_log):
            log_row.addWidget(b)
        lb.addLayout(log_row)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setPlaceholderText("La salida de los comandos aparecerá aquí.")
        self.log.setMaximumHeight(170)
        lb.addWidget(self.log)
        self.progress = QProgressBar()
        self.progress.setTextVisible(False)
        lb.addWidget(self.progress)
        self.log_box.setVisible(False)
        bl.addWidget(self.log_box)

        # Pie: estado, perfil y botón del registro
        foot = QFrame()
        foot.setObjectName("footerbar")
        fl = QHBoxLayout(foot)
        fl.setContentsMargins(24, 7, 16, 7)
        self.footer = label("", "small", False)
        fl.addWidget(self.footer)
        fl.addStretch()
        self.log_toggle = QPushButton("Registro ▲")
        self.log_toggle.setObjectName("footlink")
        self.log_toggle.setCursor(Qt.CursorShape.PointingHandCursor)
        self.log_toggle.clicked.connect(lambda: self.set_log_visible(not self.log_box.isVisible()))
        fl.addWidget(self.log_toggle)
        rl.addWidget(foot)

        self.home_page = self.build_home()
        self.quick_page = self.build_quick_page()
        self.steps_page = self.build_steps_page()
        self.gaming_page = self.build_gaming_page()
        self.monitor_page = self.build_monitor_page()
        self.tools_page = self.build_tools_page()
        self.about_page = self.build_about_page()

        for page in (self.home_page, self.quick_page, self.steps_page,
                     self.gaming_page, self.monitor_page, self.tools_page, self.about_page):
            self.pages.addWidget(page)

        self.quick_profile.currentTextChanged.connect(self.set_profile)
        self.steps_profile.currentTextChanged.connect(self.set_profile)

        self.nav_map = {
            "Inicio": 0, "Optimizaciones": 1, "Pasos por Distro": 2,
            "Modo Gaming": 3, "Monitor del Sistema": 4, "Herramientas": 5, "Acerca de": 6
        }
        for button, name in self.nav_buttons:
            button.clicked.connect(lambda checked=False, n=name: self.navigate(n))
        self.navigate("Inicio")

        self.refresh_timer = QTimer(self)
        self.refresh_timer.timeout.connect(self.refresh_home)
        self.refresh_timer.start(5000)
        self.refresh_home()
        self.refresh_gaming_status()
        self.refresh_revert_state()
        self.update_footer()

    # ---- estructura

    def build_sidebar(self):
        side = QWidget()
        side.setObjectName("sidebar")
        side.setFixedWidth(242)
        layout = QVBoxLayout(side)
        layout.setContentsMargins(16, 20, 16, 16)
        layout.setSpacing(7)
        brand = QHBoxLayout()
        logo = QLabel()
        pix = tux_pixmap(42)
        if pix is None:
            logo.setText("🐧")
            logo.setObjectName("h1")
        else:
            logo.setPixmap(pix)
        brand.addWidget(logo)
        brand_text = QVBoxLayout()
        brand_text.setSpacing(0)
        brand_text.addWidget(label("Linux Optimizer", "brand"))
        brand_text.addWidget(label(f"v{APP_VERSION}", "tagline"))
        brand.addLayout(brand_text, 1)
        layout.addLayout(brand)
        layout.addSpacing(22)
        self.nav_buttons = []
        names = [
            ("⌂", "Inicio"), ("⚙", "Optimizaciones"), ("▤", "Pasos por Distro"),
            ("🎮", "Modo Gaming"), ("▥", "Monitor del Sistema"), ("⌘", "Herramientas"),
        ]
        for symbol, name in names:
            button = QPushButton(f"{symbol}    {name}")
            button.setObjectName("nav")
            button.setCheckable(True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            self.nav_group.addButton(button)
            self.nav_buttons.append((button, name))
            layout.addWidget(button)
        layout.addStretch()
        motto, m = card(None, "blue")
        pix = tux_pixmap(78)
        if pix is not None:
            img = QLabel()
            img.setPixmap(pix)
            img.setAlignment(Qt.AlignmentFlag.AlignCenter)
            img.setStyleSheet("background:transparent;")
            m.addWidget(img)
        for text, style in ((f"Linux Optimizer v{APP_VERSION}", "h3"),
                            ("Tu Linux, más rápido y liviano", "muted")):
            lbl = label(text, style)
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            m.addWidget(lbl)
        pill = label(f"v{APP_VERSION}", "pill", False)
        m.addWidget(pill, alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(motto)
        return side

    def scroll_page(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        page = QWidget()
        page.setObjectName("content")
        vbox = QVBoxLayout(page)
        vbox.setContentsMargins(2, 3, 10, 8)
        vbox.setSpacing(17)
        scroll.setWidget(page)
        return scroll, page, vbox

    def profile_selector(self):
        """Combo de perfil + descripción. Devuelve (layout, combo)."""
        box = QVBoxLayout()
        row = QHBoxLayout()
        row.addWidget(label("Perfil", "h3", False))
        combo = QComboBox()
        combo.addItems(PROFILES.keys())
        combo.setCurrentText(self.current_profile)
        row.addWidget(combo)
        row.addStretch()
        box.addLayout(row)
        note = label(PROFILES[self.current_profile]["desc"], "muted")
        self.profile_notes.append(note)
        box.addWidget(note)
        return box, combo

    # ---- inicio

    def build_home(self):
        scroll, page, layout = self.scroll_page()

        # Bienvenida
        hero, h = card(None, "blue")
        row = QHBoxLayout()
        row.setSpacing(24)
        text = QVBoxLayout()
        text.setSpacing(8)
        text.addWidget(label("¡Gracias por instalar Linux Optimizer!", "h1"))
        if PACKAGE_MANAGER:
            text.addWidget(label("Tu sistema está listo para ser optimizado al máximo.", "muted"))
        else:
            text.addWidget(label("Tu distribución no está soportada: solo estarán disponibles el monitor y los diagnósticos.", "muted"))
        family = {"pacman": "Arch", "apt": "Debian/Ubuntu", "dnf": "Fedora", "zypper": "openSUSE"}.get(PACKAGE_MANAGER)
        name = distro_label()
        if family and family.split("/")[0].lower() not in name.lower():
            name += f" ({family})"
        session = os.environ.get("XDG_SESSION_TYPE", "Desconocida")
        session = session.upper() if session.lower() == "x11" else session.capitalize()
        chip = QFrame()
        chip.setObjectName("chip")
        cl = QHBoxLayout(chip)
        cl.setContentsMargins(14, 9, 16, 9)
        cl.setSpacing(12)
        cl.addWidget(label("◈", "h2", False))
        ct = QVBoxLayout()
        ct.setSpacing(1)
        ct.addWidget(label(f"Distro Detectada: {name}", "h3", False))
        ct.addWidget(label(f"Escritorio: {os.environ.get('XDG_CURRENT_DESKTOP', 'No detectado')}  |  "
                           f"Kernel: {platform.release()}  |  Sesión: {session}", "small", False))
        cl.addLayout(ct)
        text.addWidget(chip, alignment=Qt.AlignmentFlag.AlignLeft)
        row.addLayout(text, 1)
        pix = tux_pixmap(150)
        tux = QLabel()
        if pix is None:
            tux.setText("🐧")
            tux.setStyleSheet("font-size:90px; background:transparent;")
        else:
            tux.setPixmap(pix)
            tux.setStyleSheet("background:transparent;")
        row.addWidget(tux)
        h.addLayout(row)
        layout.addWidget(hero)

        # Salud, recursos y última ejecución
        grid = QGridLayout()
        grid.setSpacing(16)
        health, hv = card(None, "subtle")
        hv.addWidget(label("♡  Estado de Salud", "h3"))
        self.health_ring = Ring()
        self.health_ring.setToolTip("Puntaje calculado con el uso de RAM, disco, swap y los servicios con fallos.")
        hv.addWidget(self.health_ring, alignment=Qt.AlignmentFlag.AlignCenter)
        self.health_text = label("", "muted")
        self.health_text.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hv.addWidget(self.health_text)
        hv.addWidget(label("Basado en RAM, disco, swap y servicios.", "small"))
        grid.addWidget(health, 0, 0)

        res, rv = card(None, "subtle")
        rv.addWidget(label("▣  Recursos Clave", "h3"))
        self.res = {}
        for key, title, color, glyph in (("ram", "RAM", "#60a5fa", "▤"),
                                         ("disk", "Disco", "#a78bfa", "◉"),
                                         ("cpu", "Gobernador de CPU", "#34d399", "⚙")):
            r = QHBoxLayout()
            ring = MiniRing(color, glyph)
            r.addWidget(ring)
            t = QVBoxLayout()
            t.setSpacing(0)
            t.addWidget(label(title, "h3", False))
            detail = label("…", "muted", False)
            t.addWidget(detail)
            r.addLayout(t, 1)
            rv.addLayout(r)
            self.res[key] = (ring, detail)
        rv.addStretch()
        grid.addWidget(res, 0, 1)

        last, lv = card(None, "subtle")
        lv.addWidget(label("◷  Última Ejecución", "h3"))
        lv.addWidget(label("Última ejecución", "muted"))
        self.last_label = label("", "h3")
        lv.addWidget(self.last_label)
        lv.addWidget(label("Perfil activo", "muted"))
        self.profile_label = label("", "h3")
        lv.addWidget(self.profile_label)
        lv.addStretch()
        grid.addWidget(last, 0, 2)
        for c in range(3):
            grid.setColumnStretch(c, 1)
        layout.addLayout(grid)

        # Accesos rápidos
        layout.addWidget(label("Accesos rápidos", "h2"))
        feats = QGridLayout()
        feats.setSpacing(16)

        def feature(col, title, desc, btn_text, btn_style, accent, rgba, handler):
            frame, f = card(None, accent)
            f.addWidget(label(title, "h3"))
            f.addWidget(label(desc, "muted"))
            f.addStretch()
            b = QPushButton(btn_text)
            if btn_style:
                b.setObjectName(btn_style)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(handler)
            f.addWidget(b)
            glow(frame, rgba)
            feats.addWidget(frame, 0, col)

        feature(0, "Optimización Inteligente",
                "Limpia cachés, registros y miniaturas, ajusta swappiness y optimiza el SSD. "
                "Ves cada comando antes de ejecutarlo.",
                "Iniciar Optimización", "primary", "blue", (37, 99, 235, 70),
                lambda: self.navigate("Optimizaciones"))
        feature(1, "Modo Gaming de Alto Rendimiento",
                "Instala GameMode y MangoHud si faltan y pone el CPU en modo rendimiento.",
                "Activar Modo Gaming", "gaming", "purple", (139, 92, 246, 70), self.run_gaming)
        feature(2, "Ajustes por Distribución",
                f"Comandos y explicaciones adaptados a {name}.",
                "Ver Pasos por Distro", "teal", "green", (20, 184, 166, 60),
                lambda: self.navigate("Pasos por Distro"))
        for c in range(3):
            feats.setColumnStretch(c, 1)
        layout.addLayout(feats)
        layout.addStretch()
        return scroll

    # ---- optimizaciones rápidas

    def build_quick_page(self):
        scroll, page, layout = self.scroll_page()
        layout.addWidget(label("Optimización Rápida", "h1"))
        layout.addWidget(label("Marca lo que quieras hacer. Antes de ejecutar verás cada comando y qué hace.", "muted"))
        sel, self.quick_profile = self.profile_selector()
        layout.addLayout(sel)

        panel, box = card("Acciones disponibles en tu sistema", "blue")
        defaults = {"update": False, "clean": True, "logs": True, "thumbs": True,
                    "flatpak_clean": True, "trim": True, "swap": not is_zram_active(),
                    "gamemode": False}
        self.quick_checks = []
        available = steps_by_key("Recomendado")
        for key, checked in defaults.items():
            step = available.get(key)
            if not step:
                continue
            cb = QCheckBox(step.title.split(" (")[0] if key == "logs" else step.title)
            cb.setChecked(checked)
            box.addWidget(cb)
            hint = label(step.summary, "muted")
            hint.setContentsMargins(25, 0, 0, 4)
            box.addWidget(hint)
            self.quick_checks.append((cb, key))
        execute = QPushButton("▶  Revisar y ejecutar")
        execute.setProperty("accion", True)
        execute.setObjectName("primary")
        execute.clicked.connect(self.run_quick)
        box.addWidget(execute)
        layout.addWidget(panel)
        caution, c = card("Antes de continuar", "subtle")
        c.addWidget(label("Los pasos marcados como root piden tu contraseña mediante pkexec. "
                          "Los cambios de swappiness se pueden deshacer desde Herramientas.", "muted"))
        layout.addWidget(caution)
        layout.addStretch()
        return scroll

    # ---- pasos por distro

    def build_steps_page(self):
        scroll, page, layout = self.scroll_page()
        heading = QHBoxLayout()
        heading.addWidget(label("Pasos por Distro", "h1"))
        heading.addStretch()
        copy_all = QPushButton("Copiar todos los comandos")
        copy_all.clicked.connect(self.copy_all_commands)
        heading.addWidget(copy_all)
        layout.addLayout(heading)
        layout.addWidget(label(
            f"Comandos adaptados para: {distro_label()}. Cada uno trae su explicación. "
            "Los pasos root solicitan autorización mediante pkexec.", "muted"))
        sel, self.steps_profile = self.profile_selector()
        layout.addLayout(sel)
        fila = QHBoxLayout()
        fila.addWidget(label("Ver comandos de", "h3", False))
        self.distro_combo = QComboBox()
        self.distro_combo.addItem(f"Mi distro ({distro_label()})", None)
        for nombre, gestor in OTRAS_DISTROS.items():
            self.distro_combo.addItem(nombre, gestor)
        self.distro_combo.currentIndexChanged.connect(lambda _: self.populate_steps())
        fila.addWidget(self.distro_combo)
        fila.addStretch()
        layout.addLayout(fila)
        self.steps_container = QVBoxLayout()
        self.steps_container.setSpacing(13)
        layout.addLayout(self.steps_container)
        self.populate_steps()
        return scroll

    def pasos_mostrados(self):
        gestor = self.distro_combo.currentData()
        if gestor:
            return steps_for(gestor, self.current_profile), True
        return get_steps(self.current_profile), False

    def copy_all_commands(self):
        text = "\n\n".join(f"# {s.title}\n{for_terminal(s)}" for s in self.pasos_mostrados()[0] if s.items)
        QApplication.clipboard().setText(text)
        self.set_log_visible(True)
        self.log.appendPlainText("\nComandos copiados al portapapeles (los pasos root ya incluyen sudo).")

    def populate_steps(self):
        clear_layout(self.steps_container)
        pasos, solo_ver = self.pasos_mostrados()
        if not PACKAGE_MANAGER and not solo_ver:
            self.steps_container.addWidget(label("Distro no compatible. No se ejecutará ningún comando de paquetes.", "muted"))
            return
        if solo_ver:
            self.steps_container.addWidget(label(
                "Vista de otra distro: puedes leer y copiar los comandos, pero no ejecutarlos aquí.", "h3"))
        for index, step in enumerate(pasos, 1):
            panel, box = card()
            head = QHBoxLayout()
            head.addWidget(label(f"{index:02d}", "eyebrow", False))
            head.addWidget(label(step.title, "h2"), 1)
            head.addWidget(badge(step.root))
            box.addLayout(head)
            box.addWidget(label(step.summary, "muted"))
            box.addWidget(command_list(step))
            actions = QHBoxLayout()
            copy = QPushButton("Copiar comandos")
            copy.setEnabled(bool(step.items))
            copy.clicked.connect(lambda checked=False, t=for_terminal(step): QApplication.clipboard().setText(t))
            actions.addWidget(copy)
            actions.addStretch()
            run = QPushButton("Aplicar paso")
            run.setObjectName("primary")
            if step.items and not solo_ver:
                run.setProperty("accion", True)
            run.setEnabled(bool(step.items) and not solo_ver and not self.process)
            run.clicked.connect(lambda checked=False, st=step: self.confirm_actions([st]))
            actions.addWidget(run)
            box.addLayout(actions)
            self.steps_container.addWidget(panel)
        self.steps_container.addStretch()

    # ---- gaming

    def build_gaming_page(self):
        scroll, page, layout = self.scroll_page()
        layout.addWidget(label("Modo Gaming", "h1"))
        layout.addWidget(label("Prepara herramientas de juego y el perfil de energía del procesador.", "muted"))

        status, st = card("Estado actual", "green")
        self.gaming_status = {}
        for key, name in (("gamemode", "GameMode"), ("mangohud", "MangoHud"),
                          ("cpu", "Modo del CPU"), ("swap", "Swappiness")):
            row = QHBoxLayout()
            row.addWidget(label(name, "muted", False))
            row.addStretch()
            val = label("…", "h3", False)
            row.addWidget(val)
            st.addLayout(row)
            self.gaming_status[key] = val
        layout.addWidget(status)

        install, a = card("Herramientas de juego", "purple")
        a.addWidget(label("GameMode ajusta el rendimiento al jugar. MangoHud permite consultar FPS y temperaturas.", "muted"))
        a.addWidget(label("Solo se instalan las herramientas que falten; después se inicia GameMode y el CPU pasa a rendimiento.", "muted"))
        activate = QPushButton("🎮  Activar Modo Gaming")
        activate.setProperty("accion", True)
        activate.setObjectName("gaming")
        activate.clicked.connect(self.run_gaming)
        a.addWidget(activate)
        layout.addWidget(install)

        cpu_panel, c = card("Rendimiento de CPU", "purple")
        c.addWidget(label("Usa powerprofilesctl cuando esté disponible. Si no, se ofrece cambiar el gobernador con permisos root "
                          "(dura hasta reiniciar).", "muted"))
        buttons = QHBoxLayout()
        perf = QPushButton("CPU en rendimiento")
        perf.setProperty("accion", True)
        perf.setObjectName("gaming")
        perf.clicked.connect(lambda: self.confirm_actions([cpu_action(True)]))
        normal = QPushButton("Volver a modo normal")
        normal.setProperty("accion", True)
        normal.clicked.connect(lambda: self.confirm_actions([cpu_action(False)]))
        buttons.addWidget(perf)
        buttons.addWidget(normal)
        c.addLayout(buttons)
        layout.addWidget(cpu_panel)

        steam, s = card("Parámetros de lanzamiento de Steam", "subtle")
        s.addWidget(label("Copia una línea en Propiedades → General → Parámetros de lanzamiento:", "muted"))
        for title, cmd in (("GameMode + MangoHud", "gamemoderun mangohud %command%"),
                           ("Solo GameMode", "gamemoderun %command%"),
                           ("Solo MangoHud", "mangohud %command%")):
            row = QHBoxLayout()
            row.addWidget(label(title, "h3", False))
            row.addStretch()
            copy = QPushButton("Copiar")
            copy.clicked.connect(lambda checked=False, t=cmd: QApplication.clipboard().setText(t))
            row.addWidget(copy)
            s.addLayout(row)
            s.addWidget(command_block(cmd))
        s.addWidget(label("Proton se elige en Steam, dentro de Propiedades → Compatibilidad.", "muted"))
        layout.addWidget(steam)
        layout.addStretch()
        return scroll

    def refresh_gaming_status(self):
        def mark(widget, ok, yes, no):
            widget.setText(("✔  " + yes) if ok else ("✖  " + no))
            widget.setObjectName("ok" if ok else "bad")
            widget.style().unpolish(widget)
            widget.style().polish(widget)
        mark(self.gaming_status["gamemode"], have("gamemoded"), "Instalado", "No instalado")
        mark(self.gaming_status["mangohud"], have("mangohud"), "Instalado", "No instalado")
        self.gaming_status["cpu"].setText(cpu_mode_now())
        self.gaming_status["swap"].setText(read_text("/proc/sys/vm/swappiness").strip() or "No disponible")

    # ---- monitor

    def build_monitor_page(self):
        try:
            from monitor_view import Monitor
            return Monitor(DISTRO_NAME)
        except Exception as exc:
            fallback = MissingMonitor()
            fallback.set_detail(str(exc))
            return fallback

    # ---- herramientas

    def build_tools_page(self):
        scroll, page, layout = self.scroll_page()
        layout.addWidget(label("Herramientas", "h1"))
        layout.addWidget(label("Consultas de diagnóstico: no modifican el sistema. El resultado sale en el registro de abajo.", "muted"))
        for title, command, needs, desc in readonly_tools():
            panel, box = card(title, "green")
            if command and needs and have(needs):
                box.addWidget(label(desc, "muted"))
                box.addWidget(command_block(command))
                step = Step("ro", title, False, desc, [(command, desc)])
                run = QPushButton("Ejecutar consulta")
                run.setProperty("accion", True)
                run.clicked.connect(lambda checked=False, st=step: self.start_actions([st]))
                box.addWidget(run, alignment=Qt.AlignmentFlag.AlignRight)
            else:
                box.addWidget(label(desc, "muted"))
                box.addWidget(label("No disponible en este sistema (falta el programa necesario).", "muted"))
            layout.addWidget(panel)

        revert, r = card("Revertir cambios", "purple")
        self.revert_note = label("", "muted")
        r.addWidget(self.revert_note)
        self.revert_button = QPushButton("Revertir swappiness")
        self.revert_button.setProperty("accion", True)
        self.revert_button.clicked.connect(lambda: self.confirm_actions([revert_swap_step()]))
        r.addWidget(self.revert_button, alignment=Qt.AlignmentFlag.AlignRight)
        layout.addWidget(revert)
        layout.addStretch()
        return scroll

    def refresh_revert_state(self):
        exists = Path(SYSCTL_FILE).exists()
        self.revert_note.setText(
            "Se detectó el ajuste de swappiness hecho por esta aplicación. Puedes deshacerlo."
            if exists else "No hay ningún ajuste de swappiness hecho por esta aplicación que revertir.")
        self.revert_button.setEnabled(exists and not self.process)

    def build_about_page(self):
        scroll, page, layout = self.scroll_page()
        layout.addWidget(label("Acerca de", "h1"))

        panel, box = card("Linux Optimizer", "blue")
        box.addWidget(label("Rendimiento máximo, sin complicaciones.", "h2"))
        box.addWidget(label(
            "Linux Optimizer es una herramienta gráfica que reúne en un solo lugar las tareas de "
            "mantenimiento más comunes de Linux: actualizar, limpiar, ajustar el rendimiento y "
            "preparar el equipo para jugar. Adapta los comandos a tu distribución y te explica "
            "qué hace cada uno antes de ejecutarlo.", "muted"))
        layout.addWidget(panel)

        what, w = card("¿Qué puedes hacer con ella?", "green")
        for title, text in (
            ("Optimización rápida", "Actualiza, limpia cachés y registros, borra miniaturas, optimiza SSD (TRIM) y ajusta swappiness."),
            ("Pasos por distro", "Los comandos exactos para pacman, apt, dnf o zypper, con la explicación de cada opción."),
            ("Modo Gaming", "Instala GameMode y MangoHud si faltan y cambia el perfil de energía del CPU."),
            ("Monitor del sistema", "CPU, RAM, GPU, temperaturas, disco, red y procesos en tiempo real."),
            ("Herramientas", "Diagnósticos de solo lectura: arranque lento, errores, espacio en disco y más."),
        ):
            w.addWidget(label(title, "h3"))
            w.addWidget(label(text, "muted"))
        layout.addWidget(what)

        trust, t = card("Tú tienes el control", "purple")
        t.addWidget(label("• Cada comando se muestra, con su explicación, antes de ejecutarse.", "muted"))
        t.addWidget(label("• Nada corre sin tu confirmación; los pasos con root piden tu contraseña mediante pkexec.", "muted"))
        t.addWidget(label("• Los ajustes de swappiness se pueden revertir desde Herramientas.", "muted"))
        t.addWidget(label("• Solo usa datos reales de tu sistema; lo que no está disponible se indica como tal.", "muted"))
        layout.addWidget(trust)

        sys_card, sc = card("Tu sistema", "subtle")
        sc.addWidget(label(f"Distribución: {distro_label()}", "muted"))
        sc.addWidget(label(f"Gestor de paquetes: {PACKAGE_MANAGER or 'No reconocido'}", "muted"))
        for name, value in system_summary():
            sc.addWidget(label(f"{name}: {value}", "muted"))
        sc.addWidget(label("Compatible con Arch/CachyOS, Ubuntu/Debian/Mint, Fedora y openSUSE.", "muted"))
        layout.addWidget(sys_card)

        credits, c = card("Créditos", "subtle")
        c.addWidget(label("Hecho con Python y PyQt6.", "muted"))
        c.addWidget(label("Tux, la mascota de Linux, fue creada por Larry Ewing con The GIMP.", "muted"))
        layout.addWidget(credits)
        layout.addStretch()
        return scroll

    # ---- navegación y estado

    def navigate(self, name):
        self.pages.setCurrentIndex(self.nav_map[name])
        self.page_title.setText(PAGE_TITLES.get(name, name))
        match = [b for b, n in self.nav_buttons if n == name]
        if match:
            match[0].setChecked(True)
        else:  # página fuera del menú lateral (p. ej. Acerca de)
            self.nav_group.setExclusive(False)
            for b, _ in self.nav_buttons:
                b.setChecked(False)
            self.nav_group.setExclusive(True)
        self.update_footer()

    def show_help(self):
        QMessageBox.information(
            self, "Ayuda",
            "Cómo usar Linux Optimizer\n\n"
            "1. Elige un perfil (Seguro, Recomendado o Extremo) en Optimizaciones o Pasos por Distro.\n"
            "2. Marca lo que quieras y pulsa «Revisar y ejecutar»: verás cada comando y qué hace.\n"
            "3. Los pasos con root piden tu contraseña mediante pkexec.\n"
            "4. La salida aparece en el registro (botón «Registro» del pie).\n"
            "5. El ajuste de swappiness se puede deshacer en Herramientas.\n\n"
            f"¿Un error o una idea? Cuéntanos en {REPO_URL}/issues")

    def open_community(self):
        QDesktopServices.openUrl(QUrl(REPO_URL))

    def set_log_visible(self, visible):
        self.log_box.setVisible(visible)
        self.log_toggle.setText("Registro ▼" if visible else "Registro ▲")

    def refresh_home(self):
        self.refresh_tick += 1
        if self.refresh_tick % 6 == 1:  # los servicios con fallos se consultan cada ~30 s
            self.failed_cache = failed_services()
        mem = mem_info()
        ram, disk = usage_percent()
        score, issues = health_report(ram, disk, mem, self.failed_cache)
        if score >= 85:
            color, caption = "#2dd4bf", "Salud óptima"
        elif score >= 65:
            color, caption = "#f59e0b", "Salud aceptable"
        else:
            color, caption = "#ef4444", "Requiere atención"
        self.health_ring.set_state(score, color, caption)
        self.health_text.setText("; ".join(issues) if issues else "Sistema estable y listo para optimizar")

        total = mem.get("MemTotal", 0)
        used = total - mem.get("MemAvailable", 0)
        ring, detail = self.res["ram"]
        ring.set_value(ram)
        detail.setText(f"{used:.1f} / {total:.1f} GB - {ram:.0f}%")
        ring, detail = self.res["disk"]
        info = disk_usage_info()
        ring.set_value(disk)
        detail.setText(f"{info[0] / 1024 ** 3:.0f} GB libres de {info[1] / 1024 ** 3:.0f} GB" if info else "No disponible")
        ring, detail = self.res["cpu"]
        governor = read_text("/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor").strip()
        ring.set_value(100 if governor else 0)
        detail.setText(governor.capitalize() if governor else "No disponible")

        self.last_label.setText(ago_text(self.last_run_ts))
        self.profile_label.setText(self.current_profile)

    def update_footer(self):
        status = "Listo para optimizar" if self.last_status == "Listo" else self.last_status
        if self.last_status.startswith("Ejecutando"):
            dot = "#f59e0b"
        elif self.last_status.startswith("Error"):
            dot = "#ef4444"
        else:
            dot = "#22c55e"
        self.footer.setText(
            f"<span style='color:{dot}'>●</span>&nbsp; Estado: {status} &nbsp;|&nbsp; "
            f"Perfil: {self.current_profile} &nbsp;|&nbsp; "
            f"Hecho con <span style='color:#f472b6'>♥</span> para la comunidad Linux")

    def set_profile(self, profile):
        if profile not in PROFILES:
            return
        self.current_profile = profile
        for combo in (self.quick_profile, self.steps_profile):
            combo.blockSignals(True)
            combo.setCurrentText(profile)
            combo.blockSignals(False)
        for note in self.profile_notes:
            note.setText(PROFILES[profile]["desc"])
        self.populate_steps()
        self.profile_label.setText(profile)
        self.update_footer()

    # ---- confirmación y ejecución

    def confirm_actions(self, steps):
        original = steps
        steps = [s for s in steps if s.items]
        if not steps:
            why = next((s.summary for s in original), "No hay acciones pendientes para ejecutar.")
            QMessageBox.information(self, "Sin cambios", why)
            return
        warnings = []
        if self.current_profile == "Extremo" and any(s.key == "clean" for s in steps) and PACKAGE_MANAGER == "pacman":
            warnings.append("Perfil Extremo: se desinstalarán paquetes huérfanos. Revisa que ninguno te haga falta.")
        if any(s.root for s in steps) and os.geteuid() != 0 and not have("pkexec"):
            warnings.append("No se encontró pkexec (paquete polkit): los pasos root no podrán ejecutarse.")
        if ConfirmDialog(self, steps, warnings).exec() == QDialog.DialogCode.Accepted:
            self.start_actions(steps)

    def run_quick(self):
        if not PACKAGE_MANAGER:
            QMessageBox.warning(self, "Distro no compatible", "No se ejecutarán comandos de optimización.")
            return
        selected = {key for cb, key in self.quick_checks if cb.isChecked()}
        if "gamemode" in selected:
            selected.add("tools")  # GameMode primero debe estar instalado
        chosen = [s for s in get_steps(self.current_profile) if s.key in selected]
        if not chosen:
            QMessageBox.information(self, "Sin cambios", "No marcaste ninguna acción.")
            return
        self.confirm_actions(chosen)

    def run_gaming(self):
        if not PACKAGE_MANAGER:
            QMessageBox.warning(self, "Distro no compatible", "No se puede instalar automáticamente GameMode/MangoHud.")
            return
        available = steps_by_key(self.current_profile)
        self.confirm_actions([available["tools"], available["gamemode"], cpu_action(True)])

    def start_actions(self, steps):
        if self.process:
            return
        steps = [s for s in steps if s.items]
        if not steps:
            return
        # Agrupar pasos root consecutivos para pedir la contraseña una sola vez.
        self.queue = []
        for s in steps:
            if self.queue and s.root and self.queue[-1][1]:
                self.queue[-1][0] += "\n" + s.command
                self.queue[-1][2] += ", " + s.title
            else:
                self.queue.append([s.command, s.root, s.title])
        self.total_actions = len(self.queue)
        self.done_actions = 0
        self.free_before = disk_free_bytes()
        self.lock_buttons(False)
        self.progress.setRange(0, 0)
        self.last_status = f"Ejecutando (0/{self.total_actions})"
        self.set_log_visible(True)
        self.update_footer()
        self.run_next()

    def lock_buttons(self, enabled):
        for button in self.findChildren(QPushButton):
            if button.property("accion"):
                button.setEnabled(enabled)

    def run_next(self):
        if not self.queue:
            self.finish_actions(True)
            return
        command, needs_root, title = self.queue.pop(0)
        self.log.appendPlainText(f"\n$ {title}")
        process = QProcess(self)
        self.process = process
        process.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        process.readyReadStandardOutput.connect(
            lambda p=process: self.log.appendPlainText(bytes(p.readAllStandardOutput()).decode(errors="replace").rstrip())
        )
        process.finished.connect(self.process_finished)
        process.errorOccurred.connect(self.process_error)
        script = "set -eo pipefail\nexport DEBIAN_FRONTEND=noninteractive\n" + command
        if needs_root and os.geteuid() != 0:
            if not have("pkexec"):
                self.finish_actions(False, "No se encontró pkexec. Instala polkit para poder ejecutar pasos con root.")
                return
            process.start("pkexec", ["/bin/bash", "-c", script])
        else:
            process.start("/bin/bash", ["-c", script])
        process.closeWriteChannel()  # sin teclado: si un programa pregunta algo, recibe fin de entrada

    def process_finished(self, exit_code, exit_status):
        if self.process:
            rest = bytes(self.process.readAllStandardOutput()).decode(errors="replace").rstrip()
            if rest:
                self.log.appendPlainText(rest)
        if exit_code == 0 and exit_status == QProcess.ExitStatus.NormalExit:
            if self.process:
                self.process.deleteLater()
            self.process = None
            self.done_actions += 1
            self.last_status = f"Ejecutando ({self.done_actions}/{self.total_actions})"
            self.update_footer()
            self.run_next()
        else:
            if exit_code in (126, 127):
                reason = f"El comando terminó con código {exit_code} (autorización cancelada o programa no encontrado)."
            else:
                reason = f"El comando terminó con código {exit_code}."
            self.finish_actions(False, reason)

    def process_error(self, error):
        if error == QProcess.ProcessError.FailedToStart:
            self.finish_actions(False, "No se pudo iniciar el proceso. Comprueba que bash y pkexec estén instalados.")

    def finish_actions(self, success, reason=""):
        if self.process:
            self.process.deleteLater()
        self.process = None
        self.queue = []
        self.progress.setRange(0, 1)
        self.progress.setValue(1 if success else 0)
        if success:
            self.log.appendPlainText("\n✓ Proceso finalizado.")
            self.last_status = "Completado"
        else:
            self.log.appendPlainText("\n✕ " + reason)
            self.last_status = "Error / cancelado"
        after = disk_free_bytes()
        if self.free_before is not None and after is not None:
            delta = (after - self.free_before) / 1048576
            if abs(delta) >= 1:
                self.log.appendPlainText(f"Cambio en el espacio libre de /: {delta:+.0f} MB")
        self.free_before = None
        self.last_run = time.strftime("%H:%M")
        self.last_run_ts = time.time()
        self.refresh_tick = 0
        self.lock_buttons(True)
        self.populate_steps()
        self.refresh_home()
        self.refresh_gaming_status()
        self.refresh_revert_state()
        self.update_footer()

    def closeEvent(self, event):
        if self.process and self.process.state() != QProcess.ProcessState.NotRunning:
            QMessageBox.warning(self, "Proceso en curso", "Espera a que termine el comando antes de cerrar.")
            event.ignore()
            return
        event.accept()


def estilo_paloma():
    """Dibuja la paloma de las casillas y devuelve el estilo que la usa."""
    pix = QPixmap(20, 20)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(QPen(QColor("white"), 3))
    p.drawLine(4, 10, 8, 15)
    p.drawLine(8, 15, 16, 5)
    p.end()
    ruta = Path(tempfile.mkdtemp()) / "paloma.png"
    pix.save(str(ruta))
    return f'QCheckBox::indicator:checked {{ image: url("{ruta.as_posix()}"); }}'


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setStyle("Fusion")
    app.setStyleSheet(DARK_QSS + estilo_paloma())
    if TUX_PATH.exists():
        app.setWindowIcon(QIcon(str(TUX_PATH)))
    window = LinuxOptimizer()
    window.showMaximized()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
