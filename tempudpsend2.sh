#!/bin/bash
# ---------------------------------------------------------
# tempudpsend2.sh
# GeckoCluster Telemetry Sender v2.0
# Autor: Alan_RG & DulceKali
# recomendado:
# sudo apt install lm-sensors netcat
# sudo sensors-detect
# agregar como servicio en el systema
# ---------------------------------------------------------

# -------- CONFIG --------
COMPUTER_NAME="COmputer NAme"
SERVER_IP="XXX.XXX.XXX.XXX"
SERVER_PORT="12345"
INTERVAL=60
# ------------------------

HOST=$(hostname)

# Detectar interfaz activa automáticamente
IFACE=$(ip route show default 2>/dev/null | awk '/default/ {print $5}')

# Fallback si no se detecta
if [ -z "$IFACE" ]; then
    IFACE=$(ip -o link show | awk -F': ' '{print $2}' | grep -v lo | head -n1)
fi

while true; do

    # IP
    IP=$(hostname -I | awk '{print $1}')

    # MAC de interfaz activa
    MAC=$(cat /sys/class/net/$IFACE/address 2>/dev/null)

    # Temperatura CPU (busca Tctl o Tdie)
    TEMP=$(sensors 2>/dev/null | awk '
        /Tctl/ {print $2; exit}
        /Tdie/ {print $2; exit}
    ' | tr -d '+°C')

    # fallback si no encuentra sensor
    if [ -z "$TEMP" ]; then
        TEMP="0"
    fi

    # Load average
    LOAD=$(awk '{print $1}' /proc/loadavg)

    # Uptime en segundos
    UPTIME=$(cut -d. -f1 /proc/uptime)

    # Timestamp UTC
    TS=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

    # JSON payload
    JSON=$(printf '{"minero":"%s","hostname":"%s","ip":"%s","mac":"%s","temp":"%s","load":"%s","uptime":"%s","ts_iso":"%s"}' \
        "$COMPUTER_NAME" "$HOST" "$IP" "$MAC" "$TEMP" "$LOAD" "$UPTIME" "$TS")

    # Enviar por UDP
    echo "$JSON" | nc -u -w1 $SERVER_IP $SERVER_PORT

    sleep $INTERVAL

done
