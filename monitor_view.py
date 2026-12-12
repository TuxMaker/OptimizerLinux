"""Monitor del Sistema: datos leídos de /proc y /sys. Lo que no exista se muestra como N/D."""
import glob, os, platform, shutil, time
from collections import deque
from PyQt6.QtCore import Qt, QTimer, QRectF, QPointF
from PyQt6.QtGui import QPainter, QPen, QColor, QPolygonF
from PyQt6.QtWidgets import *

AZUL, MORADO, VERDE, NARANJA = "#2563eb", "#7c3aed", "#10b981", "#f59e0b"
ND = "N/D"

def leer(ruta):
    try:
        with open(ruta) as f:
            return f.read().strip()
    except OSError:
        return ""

def numero(ruta, divisor=1):
    try:
        return int(leer(ruta)) / divisor
    except ValueError:
        return None

def temperaturas():
    t = dict.fromkeys(("CPU", "GPU", "Placa base", "Disco"))
    for h in glob.glob("/sys/class/hwmon/hwmon*"):
        chip = leer(h + "/name")
        for ruta in sorted(glob.glob(h + "/temp*_input")):
            etiq = leer(ruta.replace("_input", "_label")).lower()
            if chip in ("k10temp", "coretemp", "zenpower"):
                clave = "CPU"
            elif chip in ("amdgpu", "nouveau"):
                clave = "GPU"
            elif chip in ("nvme", "drivetemp"):
                clave = "Disco"
            elif etiq in ("systin", "motherboard", "system"):
                clave = "Placa base"
            else:
                continue
            valor = numero(ruta, 1000)
            if t[clave] is None:
                t[clave] = valor
    return t

class Lector:
    def __init__(self):
        self.cpu = self.red = None
        self.procs = {}

    def leer(self):
        d = {}
        v = [int(x) for x in leer("/proc/stat").split("\n")[0].split()[1:9]]
        total, libre = sum(v), v[3] + v[4]
        dt = total - self.cpu[0] if self.cpu else 0
        d["cpu"] = 100 * (1 - (libre - self.cpu[1]) / dt) if dt > 0 else None
        self.cpu = (total, libre)
        mhz = [numero(r, 1000) for r in glob.glob("/sys/devices/system/cpu/cpu*/cpufreq/scaling_cur_freq")]
        mhz = [m for m in mhz if m]
        d["ghz"] = sum(mhz) / len(mhz) / 1000 if mhz else None

        m = {l.split(":")[0]: int(l.split()[1]) for l in leer("/proc/meminfo").splitlines()}
        usada = m["MemTotal"] - m["MemAvailable"]
        d["ram"] = 100 * usada / m["MemTotal"]
        d["ram_txt"] = f"{usada / 1048576:.1f} / {m['MemTotal'] / 1048576:.1f} GB"
        d["swap"] = 100 * (m["SwapTotal"] - m["SwapFree"]) / m["SwapTotal"] if m.get("SwapTotal") else None

        usos = [numero(r) for r in glob.glob("/sys/class/drm/card*/device/gpu_busy_percent")]
        d["gpu"] = next((u for u in usos if u is not None), None)
        d["temps"] = temperaturas()
        d["disco"] = shutil.disk_usage("/")

        rx = tx = 0
        activa = False
        for linea in leer("/proc/net/dev").splitlines()[2:]:
            nombre, datos = linea.split(":", 1)
            base = "/sys/class/net/" + nombre.strip()
            if os.path.exists(base + "/device"):  # solo tarjetas físicas
                campos = datos.split()
                rx += int(campos[0])
                tx += int(campos[8])
                activa = activa or leer(base + "/operstate") == "up"
        ahora = time.monotonic()
        if self.red:
            seg = ahora - self.red[0]
            d["baja"] = max(0, rx - self.red[1]) / seg / 1024
            d["sube"] = max(0, tx - self.red[2]) / seg / 1024
        else:
            d["baja"] = d["sube"] = None
        self.red = (ahora, rx, tx)
        d["activa"] = activa

        nuevos, lista = {}, []
        pagina = os.sysconf("SC_PAGE_SIZE")
        for pid in filter(str.isdigit, os.listdir("/proc")):
            stat, statm = leer(f"/proc/{pid}/stat"), leer(f"/proc/{pid}/statm")
            if not stat or not statm:
                continue
            resto = stat.rsplit(")", 1)[1].split()
            ticks = int(resto[11]) + int(resto[12])
            nuevos[pid] = ticks
            uso = 100 * max(0, ticks - self.procs.get(pid, ticks)) / dt if dt > 0 else 0
            lista.append((uso, int(statm.split()[1]) * pagina / 2**20,
                          stat[stat.index("(") + 1:stat.rindex(")")]))
        self.procs = nuevos
        d["procs"] = sorted(lista, reverse=True)[:5]
        return d

class Anillo(QWidget):
    def __init__(self, color):
        super().__init__()
        self.color, self.valor = color, None
        self.setMinimumSize(120, 120)

    def poner(self, valor):
        self.valor = valor
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        lado = min(self.width(), self.height()) - 16
        r = QRectF((self.width() - lado) / 2, (self.height() - lado) / 2, lado, lado)
        p.setPen(QPen(QColor("#334155"), 11))
        p.drawEllipse(r)
        if self.valor is not None:
            p.setPen(QPen(QColor(self.color), 11, cap=Qt.PenCapStyle.RoundCap))
            p.drawArc(r, 90 * 16, int(-self.valor * 3.6 * 16))
        f = p.font(); f.setPixelSize(24); f.setBold(True); p.setFont(f)
        p.setPen(QColor("white"))
        p.drawText(r, Qt.AlignmentFlag.AlignCenter, ND if self.valor is None else f"{self.valor:.0f}%")

class Grafica(QWidget):
    """Últimos 60 s. Con techo=None la escala se ajusta sola."""
    def __init__(self, colores, techo=100, alto=45):
        super().__init__()
        self.series = [(c, deque(maxlen=31)) for c in colores]
        self.techo = techo
        self.setMinimumHeight(alto)

    def agregar(self, *valores):
        for (_, datos), v in zip(self.series, valores):
            datos.append(v)
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height() - 3
        techo = self.techo or max([v for _, s in self.series for v in s if v is not None] + [1])
        p.setPen(QColor("#1e293b"))
        for i in range(5):
            p.drawLine(0, int(h * i / 4) + 1, w, int(h * i / 4) + 1)
        for color, datos in self.series:
            puntos = [QPointF(w - (len(datos) - 1 - i) * w / 30, h - min(v / techo, 1) * (h - 2))
                      for i, v in enumerate(datos) if v is not None]
            p.setPen(QPen(QColor(color), 2))
            p.drawPolyline(QPolygonF(puntos))

def texto(t="", tam=13, color="#e2e8f0"):
    l = QLabel(t)
    l.setStyleSheet(f"font-size:{tam}px; color:{color}; background:transparent;")
    return l

def panel(titulo, color):
    f = QFrame(); f.setObjectName("panel")
    f.setStyleSheet(f"QFrame#panel {{ background:#111c33; border:1px solid {color}; border-radius:14px; }}")
    v = QVBoxLayout(f)
    v.addWidget(texto(titulo, 16))
    return f, v

def barra(color):
    b = QProgressBar(textVisible=False)
    b.setFixedHeight(10)
    b.setStyleSheet("QProgressBar {background:#1e293b; border:none; border-radius:5px;}"
                    f"QProgressBar::chunk {{background:{color}; border-radius:5px;}}")
    return b

class Monitor(QScrollArea):
    def __init__(self, distro):
        super().__init__(widgetResizable=True)
        self.lector = Lector()
        base = QWidget(); base.setObjectName("page")
        self.setWidget(base)
        g = QGridLayout(base)
        for c in range(6):
            g.setColumnStretch(c, 1)

        f, v = panel("🐧 ¡Hola!", AZUL); g.addWidget(f, 0, 0, 1, 3)
        self.salud, self.info, self.hora = texto(tam=15), texto(), texto(color="#94a3b8")
        self.escritorio = os.environ.get("XDG_CURRENT_DESKTOP", ND)
        self.distro = distro
        for w in (self.salud, self.info, self.hora):
            w.setWordWrap(True); v.addWidget(w)

        self.med = {}
        for col, (clave, color) in enumerate((("cpu", AZUL), ("ram", MORADO), ("gpu", VERDE))):
            f, v = panel(clave.upper(), color); g.addWidget(f, 0, 3 + col)
            a, sub, onda = Anillo(color), texto(), Grafica([color])
            sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
            for w in (a, sub, onda):
                v.addWidget(w)
            self.med[clave] = (a, sub, onda)

        f, v = panel("🌡 Temperaturas", AZUL); g.addWidget(f, 1, 0, 1, 4)
        fila = QHBoxLayout(); v.addLayout(fila)
        rejilla = QGridLayout(); fila.addLayout(rejilla, 1)
        colores = (AZUL, VERDE, NARANJA, MORADO)
        self.temps = {}
        for i, (nombre, color) in enumerate(zip(("CPU", "GPU", "Placa base", "Disco"), colores)):
            b, val = barra(color), texto(ND, 15, color)
            for c, w in enumerate((texto(nombre), b, val)):
                rejilla.addWidget(w, i, c)
            self.temps[nombre] = (b, val)
        der = QVBoxLayout(); fila.addLayout(der, 1)
        der.addWidget(texto("100 °C (arriba), 0 °C (abajo)", 11, "#94a3b8"))
        self.g_temp = Grafica(colores, alto=120); der.addWidget(self.g_temp)
        eje = QHBoxLayout(); der.addLayout(eje)
        for i, t in enumerate(("1 min", "30 seg", "Ahora")):
            if i:
                eje.addStretch()
            eje.addWidget(texto(t, 11, "#94a3b8"))

        f, v = panel("📊 Uso del Sistema", AZUL); g.addWidget(f, 1, 4, 1, 2)
        rejilla = QGridLayout(); v.addLayout(rejilla)
        self.usos = {}
        for i, (clave, color) in enumerate((("cpu", AZUL), ("gpu", VERDE), ("ram", MORADO), ("swap", "#06b6d4"))):
            b, val = barra(color), texto(ND)
            for c, w in enumerate((texto(clave.upper()), b, val)):
                rejilla.addWidget(w, i, c)
            self.usos[clave] = (b, val)

        f, v = panel("💾 Almacenamiento (/)", AZUL); g.addWidget(f, 2, 0, 1, 2)
        self.disco, self.disco_txt = Anillo(AZUL), texto()
        v.addWidget(self.disco); v.addWidget(self.disco_txt)

        f, v = panel("🌐 Red", AZUL); g.addWidget(f, 2, 2, 1, 2)
        self.red_txt, self.g_red = texto(tam=15), Grafica([VERDE, MORADO], techo=None, alto=90)
        v.addWidget(self.red_txt); v.addWidget(self.g_red)

        f, v = panel("⚙ Procesos Principales", AZUL); g.addWidget(f, 2, 4, 1, 2)
        rejilla = QGridLayout(); v.addLayout(rejilla)
        rejilla.setColumnStretch(0, 1)
        self.filas = [[texto() for _ in range(3)] for _ in range(6)]
        for i, fila_p in enumerate(self.filas):
            for c, w in enumerate(fila_p):
                rejilla.addWidget(w, i, c)
        for w, t in zip(self.filas[0], ("Proceso", "CPU", "RAM")):
            w.setText(t)
        v.addStretch()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.actualizar)
        self.timer.start(2000)

    def showEvent(self, e):
        super().showEvent(e)
        # Al volver a la vista se empieza de cero para no mezclar datos viejos
        self.lector = Lector()
        for onda in [m[2] for m in self.med.values()] + [self.g_temp, self.g_red]:
            for _, datos in onda.series:
                datos.clear()
        self.actualizar()

    def actualizar(self):
        if not self.isVisible():
            return
        d = self.lector.leer()
        t = d["temps"]
        ghz = f"{d['ghz']:.2f} GHz" if d["ghz"] else ND
        subs = {"cpu": ghz, "ram": d["ram_txt"],
                "gpu": ND if t["GPU"] is None else f"{t['GPU']:.0f} °C"}
        for clave, (anillo, sub, onda) in self.med.items():
            anillo.poner(d[clave]); sub.setText(subs[clave]); onda.agregar(d[clave])
        for nombre, (b, val) in self.temps.items():
            x = t[nombre]
            b.setValue(0 if x is None else int(min(max(x, 0), 100)))
            val.setText(ND if x is None else f"{x:.0f} °C")
        self.g_temp.agregar(*t.values())
        for clave, (b, val) in self.usos.items():
            x = d[clave]
            b.setValue(0 if x is None else int(x))
            val.setText(ND if x is None else f"{x:.0f}%")

        total, usado, libre = d["disco"]
        self.disco.poner(100 * usado / total)
        gb = 2**30
        self.disco_txt.setText(f"Libre: {libre / gb:.0f} GB\nUsado: {usado / gb:.0f} GB\nTotal: {total / gb:.0f} GB")
        vel = lambda x: ND if x is None else f"{x:.1f} KB/s"
        estado = "Conectado" if d["activa"] else "Sin conexión"
        self.red_txt.setText(f"↑ {vel(d['sube'])}   ↓ {vel(d['baja'])}\n● {estado}")
        self.g_red.agregar(d["sube"], d["baja"])
        for i, fila in enumerate(self.filas[1:]):
            uso, mb, nombre = d["procs"][i] if i < len(d["procs"]) else (None, None, "")
            for w, s in zip(fila, (nombre, "" if uso is None else f"{uso:.1f}%",
                                   "" if mb is None else f"{mb:.0f} MB")):
                w.setText(s)

        alertas = [a for a, mal in (("CPU caliente", (t["CPU"] or 0) > 85),
                                    ("RAM casi llena", d["ram"] > 90),
                                    ("Disco casi lleno", usado / total > 0.9)) if mal]
        self.salud.setText("⚠ " + ", ".join(alertas) if alertas else "✔ Sin alertas en los datos disponibles")
        seg = int(float(leer("/proc/uptime").split()[0]))
        self.info.setText(f"Distribución: {self.distro} ({self.escritorio})\nKernel: {platform.release()}\n"
                          f"Tiempo activo: {seg // 3600} h {seg % 3600 // 60} min")
        self.hora.setText("Actualizado: " + time.strftime("%H:%M:%S"))
