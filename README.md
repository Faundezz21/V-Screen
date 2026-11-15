<p align="center">
  <img src="bin/icon.png" width="160" alt="Vortex-Screen Logo" />
</p>

# ⚡ Vortex-Screen v3.0 ⚡
> **Espejo y control de Android en Windows a 120 Hz**  
> **Desarrollado con dedicación por [Faundezz21](https://github.com/Faundezz21)**

[![Version](https://img.shields.io/badge/version-3.0.0-cyan.svg)](https://github.com/Faundezz21/Vortex-Screen)
[![Developer](https://img.shields.io/badge/developer-Faundezz21-purple.svg)](https://github.com/Faundezz21)
[![Engine](https://img.shields.io/badge/engine-Direct3D11%20%7C%20120FPS-magenta.svg)](https://github.com/Faundezz21/Vortex-Screen)
[![Platform](https://img.shields.io/badge/platform-Android%20%7C%20Windows-green.svg)](https://github.com/Faundezz21/Vortex-Screen)

---

<p align="center">
  <img src="docs/captura.webp" alt="Ventana de Vortex-Screen mostrando un teléfono Android junto al dock lateral" width="360" />
</p>

## 🚀 ¿Qué es Vortex-Screen?

**Vortex-Screen** muestra y controla la pantalla de tu Android desde el PC:

- Motor basado en [scrcpy](https://github.com/Genymobile/scrcpy) 5.0.1 (SDL3 / FFmpeg), hasta **120 FPS** y **16 Mbps**.
- Fija la pantalla del teléfono en **120 Hz** mientras está abierto y la restaura al cerrar.
- Audio del teléfono en el PC en tiempo real.
- Control con mouse y teclado. Si el teléfono bloquea el control remoto (Xiaomi/HyperOS, OPPO, etc.), cambia solo a **modo UHID** (mouse y teclado virtuales).

---

## 💻 Cómo abrirlo

Doble clic en **`Vortex-Screen.vbs`** (o en el acceso directo `Vortex-Screen.lnk`). Se abre la ventana del teléfono con el dock lateral, sin ventanas de consola.

## 🎛️ Dock lateral

| Botón | Qué hace |
|---|---|
| **Grabar** | Graba la pantalla en MP4 dentro de `recordings/` |
| **Captura** | Guarda una captura en `screenshots/` |
| **Enviar** | Pasa archivos o APK del PC al teléfono |
| **Recibir** | Descarga archivos del teléfono a `Descargas_del_Telefono/` |
| **Rotar** | Alterna vertical / horizontal |
| **Pantalla** | Apaga o enciende la pantalla física del teléfono |
| **Volumen / Atrás / Inicio / Recientes** | Controles rápidos del teléfono |

También puedes arrastrar archivos sobre la ventana del teléfono para enviarlos (los APK se instalan solos).

---

## 📱 Xiaomi / Redmi / POCO

Para el control táctil normal (sin modo UHID), activa en Opciones de desarrollador **"Depuración USB (ajustes de seguridad)"** y reinicia el teléfono. Después borra `vortex_input_mode.txt` para volver al modo normal.

> Las apps de streaming con DRM (HBO Max, Netflix, Disney+...) se ven en negro en cualquier espejo de pantalla: es su protección anticopia.

---

## 📜 Licencia y créditos

El código de Vortex-Screen (dock, lanzador, logo e íconos) está bajo licencia **MIT**: ver [`LICENSE`](LICENSE).

Vortex-Screen se apoya en software de terceros incluido en `bin/`, cada uno con su propia licencia:

- **[scrcpy](https://github.com/Genymobile/scrcpy)** 5.0.1 de Genymobile y Romain Vimont (Apache 2.0). `vortex-engine.exe` es una versión modificada de su cliente.
- **FFmpeg** 9.0.2 y **libusb** 1.0.30 (LGPL 2.1+), **SDL** 3.4.18 (zlib), **dav1d** 1.5.4 (BSD).
- **adb** de Android SDK Platform-Tools 37.0.1 (términos del Android SDK).

Detalle completo, código fuente y textos de licencia en [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) y la carpeta [`licenses/`](licenses/).

Vortex-Screen no está afiliado a Genymobile ni a Google. Android es una marca de Google LLC.

---

⚡ **Vortex-Screen** — *Máxima fluidez y control total de tu Android desde Windows.*  
👑 **Desarrollado con dedicación por [Faundezz21](https://github.com/Faundezz21)**.
