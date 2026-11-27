#!/usr/bin/env bash
# Arranca (o repara) el escritorio virtual: pantalla :1 (TigerVNC) + fluxbox
# + noVNC en el puerto 6080. Revisa cada pieza por separado, asi que se puede
# ejecutar cuantas veces haga falta:   bash .devcontainer/escritorio.sh
mkdir -p /tmp/escritorio
if ! pgrep -x Xtigervnc > /dev/null; then
  rm -f /tmp/.X1-lock /tmp/.X11-unix/X1
  setsid nohup Xtigervnc :1 -geometry 1600x900 -depth 24 -SecurityTypes None -localhost \
    > /tmp/escritorio/vnc.log 2>&1 < /dev/null &
  sleep 2
fi
if ! pgrep -x fluxbox > /dev/null; then
  DISPLAY=:1 setsid nohup fluxbox > /tmp/escritorio/fluxbox.log 2>&1 < /dev/null &
fi
if ! pgrep -f websockify > /dev/null; then
  setsid nohup websockify --web /usr/share/novnc 6080 localhost:5901 \
    > /tmp/escritorio/novnc.log 2>&1 < /dev/null &
fi
sleep 1
echo "Escritorio listo: abre el puerto 6080 (pestana PORTS / PUERTOS)"
