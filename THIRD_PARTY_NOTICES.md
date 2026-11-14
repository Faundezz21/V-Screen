# Avisos de terceros / Third-party notices

Vortex-Screen distribuye en la carpeta `bin/` componentes de terceros. Cada uno
mantiene su propia licencia; la licencia MIT del archivo `LICENSE` **no** se aplica
a ellos. Los textos completos están en la carpeta [`licenses/`](licenses/).

Vortex-Screen no está afiliado ni respaldado por Genymobile, Google, el proyecto
FFmpeg ni ningún otro de los proyectos listados. "Android" es una marca de Google LLC.

| Archivo(s) en `bin/` | Proyecto | Versión | Licencia | Texto |
|---|---|---|---|---|
| `vortex-engine.exe`, `scrcpy-server` | [scrcpy](https://github.com/Genymobile/scrcpy) | 5.0.1 | Apache 2.0 | [licenses/scrcpy-Apache-2.0.txt](licenses/scrcpy-Apache-2.0.txt) |
| `avcodec-63.dll`, `avformat-63.dll`, `avutil-61.dll`, `swresample-7.dll` | [FFmpeg](https://ffmpeg.org) | 9.0.2 | LGPL 2.1 o posterior | [licenses/FFmpeg-LGPL-2.1.txt](licenses/FFmpeg-LGPL-2.1.txt) |
| (incluido dentro de `avcodec-63.dll`) | [dav1d](https://code.videolan.org/videolan/dav1d) | 1.5.4 | BSD 2-Clause | [licenses/dav1d-BSD-2-Clause.txt](licenses/dav1d-BSD-2-Clause.txt) |
| `SDL3.dll` | [SDL](https://libsdl.org) | 3.4.18 | zlib | [licenses/SDL3-zlib.txt](licenses/SDL3-zlib.txt) |
| `libusb-1.0.dll` | [libusb](https://libusb.info) | 1.0.30 | LGPL 2.1 o posterior | [licenses/libusb-LGPL-2.1.txt](licenses/libusb-LGPL-2.1.txt) |
| `adb.exe`, `AdbWinApi.dll`, `AdbWinUsbApi.dll` | [Android SDK Platform-Tools](https://developer.android.com/tools/releases/platform-tools) | 37.0.1 | Términos del Android SDK ([developer.android.com/studio/terms](https://developer.android.com/studio/terms)); código fuente de adb en AOSP bajo Apache 2.0 | — |
| `libwinpthread-1.dll` | [mingw-w64 winpthreads](https://www.mingw-w64.org) (incluido con Platform-Tools) | — | MIT / BSD | [licenses/winpthreads-MIT.txt](licenses/winpthreads-MIT.txt) |

## scrcpy (Apache 2.0)

    Copyright (C) 2018 Genymobile
    Copyright (C) 2018-2026 Romain Vimont

`vortex-engine.exe` es una **versión modificada** del cliente `scrcpy.exe` 5.0.1:
el texto del banner se cambió a "Vortex-Screen v3.0 // Hecho por Faundezz21" y el
ejecutable no incluye símbolos de depuración. El resto del funcionamiento es el de
scrcpy 5.0.1. `scrcpy-server` es el archivo oficial
de la release 5.0.1 sin cambios (SHA-256
`764eb6f79811d5211fe9df341120882ba9994c7a61b897d7bf3fb662e53bc536`).

Código fuente original: <https://github.com/Genymobile/scrcpy/tree/v5.0.1>

## Componentes LGPL (FFmpeg y libusb)

FFmpeg y libusb se usan como bibliotecas dinámicas (DLL) separadas y sin
modificaciones, tal como las publica scrcpy en su release oficial para Windows
(`scrcpy-win64-v5.0.1.zip`). Puedes reemplazar esas DLL por tu propia versión
compilada de la misma biblioteca.

FFmpeg se compiló **sin** `--enable-gpl` ni `--enable-nonfree`, por lo que se
aplica la LGPL 2.1+. La configuración exacta de compilación está en el script
[`app/deps/ffmpeg.sh`](https://github.com/Genymobile/scrcpy/blob/v5.0.1/app/deps/ffmpeg.sh)
de scrcpy.

Código fuente correspondiente:

- FFmpeg 9.0.2: <https://ffmpeg.org/releases/ffmpeg-9.0.2.tar.xz>
- libusb 1.0.30: <https://github.com/libusb/libusb/releases/tag/v1.0.30>
- dav1d 1.5.4: <https://code.videolan.org/videolan/dav1d/-/tags/1.5.4>
- Scripts de compilación usados: <https://github.com/Genymobile/scrcpy/tree/v5.0.1/app/deps>

Si necesitas una copia del código fuente de estos componentes y los enlaces no
funcionan, abre un issue en este repositorio y te la proporcionaremos durante al
menos tres años desde la publicación de la release correspondiente.
