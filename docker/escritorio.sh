#!/usr/bin/env bash
# Arranca el escritorio virtual: pantalla :1 (TigerVNC) + gestor de ventanas
# fluxbox + noVNC en el puerto 6080 (se abre desde el navegador).
# Es seguro llamarlo varias veces: si ya esta corriendo, no hace nada.
if pgrep -x Xtigervnc > /dev/null; then exit 0; fi
mkdir -p /tmp/escritorio
Xtigervnc :1 -geometry 1600x900 -depth 24 -SecurityTypes None -localhost yes \
  > /tmp/escritorio/vnc.log 2>&1 &
sleep 2
DISPLAY=:1 fluxbox > /tmp/escritorio/fluxbox.log 2>&1 &
nohup websockify --web /usr/share/novnc 6080 localhost:5901 > /tmp/escritorio/novnc.log 2>&1 &
echo "Escritorio listo: abre el puerto 6080 (pestana PORTS)"
