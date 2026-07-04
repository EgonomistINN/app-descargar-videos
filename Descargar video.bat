@echo off
chcp 65001 >nul
title Descargar video de YouTube
cd /d "%~dp0"
python "descargar_gui.py" %*
