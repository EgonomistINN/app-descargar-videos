#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Interfaz gráfica para el descargador de videos de YouTube.
Uso: python descargar_gui.py  o  doble clic en "Descargar video.bat"
"""

import os
import sys
import threading
import tkinter as tk
from tkinter import ttk, messagebox

try:
    import yt_dlp
except ImportError:
    root = tk.Tk()
    root.withdraw()
    messagebox.showerror(
        "Dependencia faltante",
        "Falta yt-dlp.\n\nInstálalo con:\npython -m pip install -U yt-dlp",
    )
    sys.exit(1)

from descargar import CARPETA_SALIDA, descargar


class AppDescargador(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Descargar video de YouTube")
        self.geometry("560x320")
        self.minsize(480, 280)
        self.resizable(True, True)

        self._descargando = False
        self._construir_ui()
        self.protocol("WM_DELETE_WINDOW", self._al_cerrar)

    def _construir_ui(self):
        marco = ttk.Frame(self, padding=16)
        marco.pack(fill=tk.BOTH, expand=True)

        ttk.Label(
            marco,
            text="Descargador de YouTube",
            font=("Segoe UI", 14, "bold"),
        ).pack(anchor=tk.W)

        ttk.Label(
            marco,
            text="Pega el enlace del video y pulsa Descargar.",
            font=("Segoe UI", 9),
        ).pack(anchor=tk.W, pady=(4, 12))

        fila_url = ttk.Frame(marco)
        fila_url.pack(fill=tk.X, pady=(0, 8))

        self.var_url = tk.StringVar()
        self.entrada_url = ttk.Entry(fila_url, textvariable=self.var_url, font=("Segoe UI", 10))
        self.entrada_url.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
        self.entrada_url.bind("<Return>", lambda _: self._iniciar_descarga())
        self.entrada_url.focus_set()

        ttk.Button(fila_url, text="Pegar", command=self._pegar, width=8).pack(side=tk.LEFT)

        fila_botones = ttk.Frame(marco)
        fila_botones.pack(fill=tk.X, pady=(0, 12))

        self.btn_descargar = ttk.Button(
            fila_botones,
            text="Descargar",
            command=self._iniciar_descarga,
        )
        self.btn_descargar.pack(side=tk.LEFT, padx=(0, 8))

        ttk.Button(
            fila_botones,
            text="Abrir carpeta Descargas",
            command=self._abrir_carpeta,
        ).pack(side=tk.LEFT)

        self.var_progreso = tk.DoubleVar(value=0)
        self.barra = ttk.Progressbar(
            marco,
            variable=self.var_progreso,
            maximum=100,
            mode="determinate",
        )
        self.barra.pack(fill=tk.X, pady=(0, 6))

        self.lbl_estado = ttk.Label(marco, text="Listo.", font=("Segoe UI", 9))
        self.lbl_estado.pack(anchor=tk.W, pady=(0, 8))

        marco_log = ttk.LabelFrame(marco, text="Registro", padding=8)
        marco_log.pack(fill=tk.BOTH, expand=True)

        self.txt_log = tk.Text(
            marco_log,
            height=6,
            font=("Consolas", 9),
            state=tk.DISABLED,
            wrap=tk.WORD,
        )
        scroll = ttk.Scrollbar(marco_log, orient=tk.VERTICAL, command=self.txt_log.yview)
        self.txt_log.configure(yscrollcommand=scroll.set)
        self.txt_log.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self._log(f"Carpeta de salida: {CARPETA_SALIDA}")

    def _pegar(self):
        try:
            texto = self.clipboard_get().strip()
            if texto:
                self.var_url.set(texto)
        except tk.TclError:
            pass

    def _abrir_carpeta(self):
        os.makedirs(CARPETA_SALIDA, exist_ok=True)
        os.startfile(CARPETA_SALIDA)

    def _log(self, mensaje):
        self.txt_log.configure(state=tk.NORMAL)
        self.txt_log.insert(tk.END, mensaje + "\n")
        self.txt_log.see(tk.END)
        self.txt_log.configure(state=tk.DISABLED)

    def _establecer_estado(self, texto):
        self.lbl_estado.configure(text=texto)

    def _iniciar_descarga(self):
        if self._descargando:
            return

        url = self.var_url.get().strip()
        if not url:
            messagebox.showwarning("Enlace vacío", "Pega un enlace de YouTube para continuar.")
            return

        self._descargando = True
        self.btn_descargar.configure(state=tk.DISABLED)
        self.var_progreso.set(0)
        self._establecer_estado("Preparando descarga...")
        self._log(f"\n--- Descargando: {url}")

        threading.Thread(target=self._ejecutar_descarga, args=(url,), daemon=True).start()

    def _ejecutar_descarga(self, url):
        def on_log(mensaje):
            self.after(0, lambda: self._log(mensaje))

        def on_progress(d):
            if d.get("status") == "downloading":
                total = d.get("total_bytes") or d.get("total_bytes_estimate")
                descargado = d.get("downloaded_bytes", 0)
                if total:
                    pct = min(descargado / total * 100, 100)
                    velocidad = d.get("_speed_str") or ""
                    eta = d.get("_eta_str") or ""
                    texto = f"Descargando… {pct:.0f}%"
                    if velocidad:
                        texto += f"  ·  {velocidad}"
                    if eta:
                        texto += f"  ·  ETA {eta}"
                    self.after(0, lambda p=pct, t=texto: (self.var_progreso.set(p), self._establecer_estado(t)))
            elif d.get("status") == "finished":
                self.after(0, lambda: self._establecer_estado("Procesando archivo…"))

        try:
            descargar(url, on_progress=on_progress, on_log=on_log)
            self.after(0, self._descarga_ok)
        except Exception as e:
            self.after(0, lambda: self._descarga_error(str(e)))

    def _descarga_ok(self):
        self._descargando = False
        self.btn_descargar.configure(state=tk.NORMAL)
        self.var_progreso.set(100)
        self._establecer_estado("Listo. Video guardado en Descargas.")
        self._log("Descarga completada.")
        messagebox.showinfo("Completado", f"Video guardado en:\n{CARPETA_SALIDA}")

    def _descarga_error(self, error):
        self._descargando = False
        self.btn_descargar.configure(state=tk.NORMAL)
        self.var_progreso.set(0)
        self._establecer_estado("Error en la descarga.")
        self._log(f"Error: {error}")
        messagebox.showerror("Error", f"No se pudo descargar el video:\n\n{error}")

    def _al_cerrar(self):
        if self._descargando:
            if not messagebox.askyesno(
                "Descarga en curso",
                "Hay una descarga en progreso.\n¿Cerrar de todos modos?",
            ):
                return
        self.destroy()


def main():
    app = AppDescargador()
    app.mainloop()


if __name__ == "__main__":
    main()
