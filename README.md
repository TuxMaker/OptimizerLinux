# Linux Optimizer 🐧

Herramienta gráfica (PyQt6) que reúne en un solo lugar el mantenimiento más común de Linux: actualizar, limpiar, ajustar el rendimiento y preparar el equipo para jugar.

Detecta tu distribución y adapta los comandos. **Antes de ejecutar algo te muestra cada comando con su explicación y te pide confirmación.**

> ⚠️ Proyecto en desarrollo. Revisa siempre los comandos antes de aceptar y úsalo bajo tu propia responsabilidad.

<!-- Agrega aquí una captura: ![Captura de Linux Optimizer](docs/captura.png) -->

## Características

- **Optimización rápida:** actualizar, limpiar caché de paquetes, reducir registros del sistema, borrar miniaturas, quitar runtimes Flatpak sin uso, TRIM para SSD y ajuste de swappiness.
- **Perfiles:** *Seguro*, *Recomendado* y *Extremo* (cambian swappiness, días de registros conservados y qué tan agresiva es la limpieza).
- **Pasos por distro:** los comandos exactos para tu gestor de paquetes, cada uno explicado, con botón para copiarlos.
- **Modo Gaming:** instala GameMode y MangoHud si faltan, cambia el perfil de energía del CPU y da las líneas de lanzamiento para Steam.
- **Monitor del sistema:** CPU, RAM, GPU, temperaturas, disco, red y procesos en tiempo real, leídos de `/proc` y `/sys`. Lo que no esté disponible se muestra como N/D.
- **Herramientas de diagnóstico (solo lectura):** tiempo de arranque, errores del arranque, servicios con fallos, procesos que más CPU usan, carpetas más pesadas, discos SSD/HDD y temperaturas.
- **Reversible:** el ajuste de swappiness se puede deshacer desde Herramientas.

## Distribuciones compatibles

| Familia | Gestor |
|---|---|
| Arch, CachyOS y derivadas | `pacman` |
| Ubuntu, Debian, Mint y derivadas | `apt` |
| Fedora y derivadas | `dnf` |
| openSUSE (Tumbleweed y Leap) | `zypper` |

Si tu distribución no se reconoce, la app abre pero no habilita la ejecución de comandos.

## Requisitos

- Python 3
- PyQt6
- `pkexec` (paquete **polkit**) para los pasos que necesitan root

Opcionales: `power-profiles-daemon` (perfil de CPU), `flatpak`, `lm_sensors` (temperaturas).

Instalar PyQt6 y polkit:

```bash
# Arch / CachyOS
sudo pacman -S python-pyqt6 polkit
# Ubuntu / Debian / Mint
sudo apt install python3-pyqt6 pkexec
# Fedora
sudo dnf install python3-pyqt6 polkit
# openSUSE
sudo zypper install python3-qt6 polkit
```

> En Ubuntu/Debian más antiguos el paquete de `pkexec` se llama `policykit-1`.

## Uso

```bash
git clone https://github.com/TU_USUARIO/TU_REPOSITORIO.git
cd TU_REPOSITORIO
python3 linux_optimizer_redesign.py
```

Para añadirlo al menú de aplicaciones:

```bash
./instalar.sh            # crea el acceso directo
./instalar.sh --quitar   # lo elimina
```

## Estructura

| Archivo | Para qué sirve |
|---|---|
| `linux_optimizer_redesign.py` | Interfaz principal |
| `monitor_view.py` | Vista del monitor del sistema (debe estar junto al principal) |
| `tux.png` | Imagen de la portada (opcional) |
| `instalar.sh` | Instala o quita el acceso directo del menú |
| `optimizador.sh` | Versión en terminal (menú o `./optimizador.sh limpiar`, `info`, etc.) |

## Qué modifica en tu sistema

- Los comandos que tú confirmes: actualizaciones, limpieza de paquetes y registros, TRIM y modo del CPU.
- `/etc/sysctl.d/99-linux-optimizer.conf` (swappiness). Si ya existía una configuración tuya, se guarda una copia `.bak`.
- `~/.cache/thumbnails/` (miniaturas, que se regeneran solas).
- `~/.local/share/applications/linux-optimizer.desktop` (solo si usas `instalar.sh`).

No envía datos a internet ni instala nada sin mostrártelo antes.

## Contribuir

Los reportes de errores, ideas y *pull requests* son bienvenidos. Si reportas un error, incluye tu distribución, la versión de Python y PyQt6, y el texto del registro de la app.

## Licencia

Consulta el archivo [`LICENSE`](LICENSE).

## Créditos

- Hecho con Python y PyQt6.
- Tux, la mascota de Linux, fue creado por Larry Ewing con The GIMP.
