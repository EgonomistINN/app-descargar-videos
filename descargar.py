#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Descargador de videos de YouTube en máxima calidad (video + audio HD).
Uso:
    - Doble clic en "Descargar video.bat" (interfaz gráfica), o
    - python descargar_gui.py
    - python descargar.py
    - python descargar.py "https://www.youtube.com/watch?v=..."
Los videos se guardan en la carpeta "Descargas" junto a este script.
"""

import os
import sys
import glob
import shutil

# Asegura que la consola pueda imprimir acentos/emojis sin reventar.
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

try:
    import yt_dlp
except ImportError:
    print("Falta yt-dlp. Instálalo con:  python -m pip install -U yt-dlp")
    input("\nPresiona ENTER para salir...")
    sys.exit(1)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CARPETA_SALIDA = os.path.join(BASE_DIR, "Descargas")


def buscar_ffmpeg():
    """Devuelve la ruta a ffmpeg: primero del PATH, si no, del paquete de winget."""
    en_path = shutil.which("ffmpeg")
    if en_path:
        return os.path.dirname(en_path)
    patron = os.path.join(
        os.environ.get("LOCALAPPDATA", ""),
        "Microsoft", "WinGet", "Packages",
        "Gyan.FFmpeg*", "**", "bin", "ffmpeg.exe",
    )
    encontrados = glob.glob(patron, recursive=True)
    if encontrados:
        return os.path.dirname(encontrados[0])
    return None


def descargar(url, on_progress=None, on_log=None):
    def log(mensaje):
        if on_log:
            on_log(mensaje)
        else:
            print(mensaje)

    os.makedirs(CARPETA_SALIDA, exist_ok=True)

    opciones = {
        # Compatible con TODOS los dispositivos (celulares, tablets, smart TV, PC):
        # video H.264 (avc1) + audio AAC (m4a) en contenedor .mp4.
        # Se prioriza la mejor calidad H.264; si no existiera, recae en lo mejor disponible.
        "format": (
            "bestvideo[vcodec^=avc1]+bestaudio[acodec^=mp4a]/"
            "bestvideo[ext=mp4]+bestaudio[ext=m4a]/"
            "best[ext=mp4]/best"
        ),
        "merge_output_format": "mp4",
        "outtmpl": os.path.join(CARPETA_SALIDA, "%(title)s [%(id)s].%(ext)s"),
        "noplaylist": True,
        # Garantiza que el resultado final sea un .mp4 reproducible en cualquier móvil:
        # recodifica el audio a AAC si viniera en otro códec (ej. Opus).
        "postprocessors": [
            {
                "key": "FFmpegVideoConvertor",
                "preferedformat": "mp4",
            }
        ],
        # Reintenta fragmentos (útil en directos/lives)
        "retries": 10,
        "fragment_retries": 10,
        "concurrent_fragment_downloads": 5,
    }

    if on_progress:
        opciones["progress_hooks"] = [on_progress]

    ffmpeg_dir = buscar_ffmpeg()
    if ffmpeg_dir:
        opciones["ffmpeg_location"] = ffmpeg_dir
    else:
        log(
            "AVISO: no se encontró ffmpeg. Es posible que no se una el audio con el video "
            "en la máxima calidad. Instálalo con: winget install Gyan.FFmpeg"
        )

    with yt_dlp.YoutubeDL(opciones) as ydl:
        ydl.download([url])


def main():
    if len(sys.argv) > 1:
        url = sys.argv[1].strip()
    else:
        url = input("Pega el link del video de YouTube y presiona ENTER:\n> ").strip()

    if not url:
        print("No se ingresó ningún link.")
        input("\nPresiona ENTER para salir...")
        return

    print(f"\nDescargando en máxima calidad...\nCarpeta: {CARPETA_SALIDA}\n")
    try:
        descargar(url)
        print(f"\n✅ Listo. Revisa la carpeta:\n{CARPETA_SALIDA}")
    except Exception as e:
        print(f"\n❌ Error al descargar: {e}")

    input("\nPresiona ENTER para salir...")


if __name__ == "__main__":
    main()
