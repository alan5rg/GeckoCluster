#!/usr/bin/env python3
# Date: 11.03.2026
# 🦎 GeckoCluster Control Z+
# USE WITH tempudpsend2.sh on your system
# Alan_RG + DulceKali (Leo Bravo Fixed)

import sys
import os
import json
import socket
import threading
from datetime import datetime, timedelta
from collections import deque

from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5 import QtGui
#from PyQt5.QtWidgets import QInputDialog

from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

'''
# MIT Dark Style
import qdarkstyle
from qdarkstyle import load_stylesheet, DarkPalette
from qdarkstyle.light.palette import LightPalette
'''

geckoappversion = "Z+P2"
SERVER_IP = "0.0.0.0"
SERVER_PORT = 12345
TIMEOUT = 90
MAX_HISTORY = 100
user = "yourusername" # implemented for remote SSH login

# -------------------------
# GECKO STYLE'S (Leo Bravo)
# -------------------------
style_sheet = """
QWidget {
    font: 8pt Arial; /* Solucion Geckonica Fuente pequeña dentro del contenido del Qwidget en el QGroupBox */
    font-weight: bold;
    background-color: #19232d; /* MIT Dark Background */
    color: #868686; /* Menos Invasivo Más Dark */    
    margin-top: 0px;
    margin-bottom: 0px;
    margin-left: 0px;
    margin-right: 0px;
}
QPushButton {
    color: #FFFFFF;
}
QGroupBox {
    font: bold 12pt Consolas;    
    border-radius: 5px;
    margin-top: 8px;
}
QGroupBox::title {        
    subcontrol-origin: margin;
    subcontrol-position: top left;
    padding-left: 6px;
    color: #03ff00;
}
"""

# -------------------------
# GRAPH OF TEMP
# -------------------------
class MinerGraph(QWidget):
    def __init__(self):
        super().__init__()
        self.figure = Figure(facecolor='black')
        self.canvas = FigureCanvas(self.figure)
        self.ax = self.figure.add_subplot(111)
        self.ax.set_facecolor('black')
        self.ax.set_ylim(0,100)
        layout = QVBoxLayout(self)
        layout.addWidget(self.canvas)

    def update_graph(self,temps):
        self.ax.clear()
        self.ax.set_facecolor('black')
        self.ax.set_ylim(0,100)
        self.ax.fill_between(range(100),0,40,color='green',alpha=0.5)
        self.ax.fill_between(range(100),40,65,color='orange',alpha=0.5)
        self.ax.fill_between(range(100),65,100,color='red',alpha=0.5)
        if len(temps)<100:
            temps=[0]*(100-len(temps))+temps
        self.ax.plot(range(100),temps[-100:],color='white',linewidth=2)
        self.canvas.draw()

# -------------------------
# UDP LISTENER
# -------------------------
class UDPListener(QObject):
    new_message = pyqtSignal(dict)

    def start(self):
        threading.Thread(target=self.run,daemon=True).start()

    def run(self):
        sock = socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
        sock.bind((SERVER_IP,SERVER_PORT))
        while True:
            data,addr = sock.recvfrom(4096)
            try:
                msg=json.loads(data.decode())
                msg["arrival"]=datetime.utcnow()
                msg["source"]=addr[0]
                self.new_message.emit(msg)
            except:
                pass

# -------------------------
# MINER PANEL
# -------------------------
class MinerPanel(QGroupBox):
    def __init__(self,name):
        super().__init__(f"{name} | N/A °C")        
        self.current_estado = None
        self.name=name
        self.last_seen=datetime.utcnow()
        self.temps=deque(maxlen=MAX_HISTORY)
        self.init_ui()

    # -----------------
    def init_ui(self):
        self.ip=QLabel("IP: N/A")
        self.host=QLabel("Host: N/A")
        self.mac=QLabel("MAC: N/A")
        self.load=QLabel("Load: N/A")
        self.uptime=QLabel("Uptime: N/A")
        self.status=QLabel("STATUS: [WARMUP]")

        self.graph=MinerGraph()
        self.graph.setMinimumWidth(150)
        self.graph.setMinimumHeight(75)

        self.ssh_btn=QPushButton("SSH Conn")
        self.ssh_btn.setFixedHeight(15)
        self.ssh_btn.clicked.connect(self.open_ssh)
                
        #self.reboot_btn=QPushButton("REBOOT")
        #self.reboot_btn.setFixedHeight(15)
        #self.reboot_btn.clicked.connect(self.reboot)

        btn=QHBoxLayout()
        btn.addWidget(self.status)
        btn.addWidget(self.ssh_btn)
        #btn.addWidget(self.reboot_btn)

        miner_widget = QWidget()
        miner_widget.setMinimumSize(380,120)
        miner_layout = QHBoxLayout()
        miner_widget.setLayout(miner_layout)

        data_layout=QVBoxLayout()
        graf_layout=QVBoxLayout()

        data_layout.addWidget(self.ip)
        data_layout.addWidget(self.host)
        data_layout.addWidget(self.mac)
        data_layout.addWidget(self.load)
        data_layout.addWidget(self.uptime)
        #data_layout.addWidget(self.status)
        data_layout.addLayout(btn)
        
        graf_layout.addWidget(self.graph, 1)
        #graf_layout.addLayout(btn, 1)
        #graf_layout.addWidget(self.ssh_btn, 1)
        
        miner_layout.addLayout(data_layout, 5)
        miner_layout.addLayout(graf_layout, 4)

        self.setLayout(miner_layout)
    
    # -----------------
    def update(self,msg):
        self.last_seen=datetime.utcnow()

        ip=msg.get("ip","N/A")
        host=msg.get("hostname","N/A")
        mac=msg.get("mac","N/A")
        temp=msg.get("temp")
        load=msg.get("load","N/A")
        uptime=msg.get("uptime","N/A")

        self.ip.setText(f"IP: {ip}")
        self.host.setText(f"Host: {host}")
        self.mac.setText(f"MAC: {mac}")

        self.load.setText(f"Load: {load}")
        self.uptime.setText(f"Uptime: {uptime}s")
        
        if temp:
            t = float(temp)
            self.temps.append(t)
            self.graph.update_graph(list(self.temps))
            
            self.setTitle(f"[# {self.name} — {t:.1f}°C ]")

            # Determinar estado y color (Fixed by Leo Bravo for PLus Pro 2)
            if t is None:
                state, color = "[UNKNOWN]", "#bfbfbf"
            elif t <= 50:
                state, color = "[COOL]", "#03ff00"
            elif t <= 63:
                state, color = "[WARN]", "#ffd100"
            else:
                state, color = "[ALERT]", "#ff0040"

            # Aplicar estilo solo si cambia el estado (Fixed by Leo Bravo for PLus Pro 2)
            if state != self.current_estado:
                self.setStyleSheet(f"""
                    QWidget {{
                        /* QTBUG-9968: Quirk de herencia — sin esto, el contenido pierde el font */
                        font: bold 8pt Arial; /* Solucion Geckonica Fuente pequeña dentro del contenido del Qwidget en el QGroupBox */                        
                    }}
                    QGroupBox {{
                        /* color: {color}; */
                        /* QTBUG-9968: Quirk de herencia — sin esto, el contenido pierde el font */
                        font: bold 12pt Consolas; /* Fuente del Titulo Geckeada */
                        border: 2px solid {color}; /* Asigna el color del Borde en FUncióm del estado */                        
                    }}
                    QGroupBox::title {{                        
                        color: {color}; /* Asigna el color del Titulo en FUncióm del estado */
                    }}
                """)                
                self.current_estado = state

            # Actualizar label de Estado
            self.status.setText(f"STATUS: {state}")
            self.status.setStyleSheet(f"color:{color}")

    # -----------------
    def check_timeout(self):
        delta=(datetime.utcnow()-self.last_seen).total_seconds()
        if delta>TIMEOUT:
            # Actualizar label de Estado
            self.status.setText("STATUS: [LOST]")
            self.status.setStyleSheet("color:red")

    # -----------------
    def open_ssh(self):
        """ User Dialog for SSH by Leo Bravo for Plus Pro """
        ip = self.ip.text().replace("IP: ", "")
        host = self.host.text().replace("Host: ", "")
        if ip != "N/A":
            # Pedir el usuario con un diálogo
            user, ok = QInputDialog.getText(self, f"SSH >>> {self.name}", f"Ingrese Usuario de Sistema: {self.name}, Host: {host} :")
            
            if ok and user: # Si el usuario presionó OK y no dejó el campo vacío
                os.system(f"xfce4-terminal -e 'ssh {user}@{ip}'")   

    '''
    def reboot(self):
        """ Hay que modificar Systema para que sudo no pida pass... VER!!! """
        import subprocess
        ip = self.ip.text().replace("IP: ", "")
        host = self.host.text().replace("Host: ", "")
        if ip != "N/A":
            user, ok = QInputDialog.getText(
                self, f"Usuario SSH en {self.name}",
                f"Ingrese usuario en system: {self.name}, host: {host} :"
            )
            if ok and user:
                # -t: asigna TTY (necesario para sudo)
                # nohup + & : evita que la sesión SSH cuelgue durante el reboot
                cmd = [
                    "ssh", "-t", f"{user}@{ip}",
                    "nohup sudo reboot >/dev/null 2>&1 &"
                ]
                subprocess.Popen(cmd)  # No bloquea la GUI   
    '''
    
# -------------------------
# MAIN WINDOW
# -------------------------
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle(f"🦎 GeckoCluster Control {geckoappversion}")
        self.resize(430,313)        
        self.setMinimumWidth(430)
        self.setMinimumHeight(313)
        
        # Icono de aplicación
        self.scriptDir = os.path.dirname(os.path.realpath(__file__))
        self.IconPath = os.path.join(self.scriptDir, 'Icons')   
        self.setWindowIcon(QtGui.QIcon(self.IconPath + os.path.sep + 'appicon.png'))

        self.panels={}
        self.panel_orientation="horizontal"
        self.init_ui()
        self.build_menu()

        # UDP
        self.listener=UDPListener()
        self.listener.new_message.connect(self.handle_message)
        self.listener.start()

        self.timer=QTimer()
        self.timer.timeout.connect(self.check_nodes)
        self.timer.start(2000)

    # -----------------
    def init_ui(self):
        self.central=QWidget()
        self.setCentralWidget(self.central)

        self.layout_nodes=QHBoxLayout()

        self.status_text=QTextEdit()
        self.status_text.setMaximumHeight(90)
        self.status_text.setEnabled(False) # add by Chaman for non editable zone!

        self.container=QWidget()
        self.container.setLayout(self.layout_nodes)

        self.scrolleable_panels_zone=QScrollArea()
        self.scrolleable_panels_zone.setWidget(self.container)
        self.scrolleable_panels_zone.setWidgetResizable(True)

        main_layout=QVBoxLayout(self.central)
        main_layout.addWidget(self.scrolleable_panels_zone)
        main_layout.addWidget(self.status_text)
    
    # -----------------
    def build_menu(self):
        bar=self.menuBar()
        layout_menu=bar.addMenu("Panels Orientation")

        act_h=QAction("Set Horizontal",self)
        act_h.triggered.connect(self.set_horizontal)
        layout_menu.addAction(act_h)

        act_v=QAction("Set Vertical",self)        
        act_v.triggered.connect(self.set_vertical)
        layout_menu.addAction(act_v)
        self.apply_menu_bar_style()

    def apply_menu_bar_style (self):
        """ Men Bar Style by Leo Bravo for Plus Pro """ 
        self.menuBar().setStyleSheet("""
            /* 1. Estilar la barra de menú principal */
            QMenuBar {
                background-color: #19232d; /* MIT Dark Background */
                color: #868686;            /* Texto inactivo */
                border-bottom: 1px solid #2c3e50; /* Opcional: borde sutil */
            }
            /* Estilar los items de la barra (Archivos, Editar, etc.) */
            QMenuBar::item {
                background-color: transparent;
                color: #868686;
                padding: 5px 10px;
                margin: 0px;
            }
            /* Estado: Cuando el item está seleccionado (abre el menú) */
            QMenuBar::item:selected {
                background-color: #2c3e50; /* Un tono más claro para resaltar */
                color: #ffffff;            /* Texto blanco para contraste */
            }
            /* Estado: Cuando el mouse pasa por encima */
            QMenuBar::item:hover {
                background-color: #34495e;
                color: #ffffff;
            }
            /* 2. Estilar los menús desplegables que aparecen al hacer clic */
            QMenu {
                background-color: #19232d;
                color: #868686;
                border: 1px solid #2c3e50;
                padding: 5px;
            }
            /* Items dentro del menú desplegable */
            QMenu::item {
                background-color: transparent;
                padding: 5px 25px 5px 25px; /* Espacio para el icono/check */
                margin: 2px;
            }
            /* Estado: Item seleccionado en el menú desplegable */
            QMenu::item:selected {
                background-color: #2c3e50;
                color: #ffffff;
                border-radius: 4px; /* Opcional: bordes redondeados */
            }
            /* Estado: Hover en el menú desplegable */
            QMenu::item:hover {
                background-color: #34495e;
                color: #ffffff;
            }
        """)   

    def set_horizontal(self):
        self.setMinimumWidth(430)
        self.setMinimumHeight(313)
        self.panel_orientation="horizontal"
        self.rebuild_layout()

    def set_vertical(self):
        self.setMinimumWidth(430)
        self.setMinimumHeight(290)
        #self.rebuild_layout("vertical")
        self.panel_orientation="vertical"
        self.rebuild_layout()

    def rebuild_layout(self):
        """Reconstruye completamente el layout de los mineros"""
        panels = list(self.panels.values())

        # eliminar layout actual
        old_layout = self.layout_nodes

        while old_layout.count():
            item = old_layout.takeAt(0)
            w = item.widget()
            if w:
                w.setParent(None)

        QWidget().setLayout(old_layout)

        # crear nuevo layout        
        if self.panel_orientation == "horizontal":
            self.layout_nodes = QHBoxLayout()
        else:
            self.layout_nodes = QVBoxLayout()

        self.container.setLayout(self.layout_nodes)

        # volver a insertar panels
        for p in panels:
            self.layout_nodes.addWidget(p, 1) # Chaman add ",1" for proportional panels

        self.container.updateGeometry()
        self.container.repaint()

    # -----------------
    def handle_message(self,msg):
        """En cada Reporte de tempudpsend2.sh"""
        name=msg.get("minero","UNKNOWN")

        if name not in self.panels:
            p=MinerPanel(name)
            self.panels[name]=p
            self.layout_nodes.addWidget(p, 1) # Chaman add ",1" for proportional panels

        panel=self.panels[name]
        panel.update(msg)

        self.update_status(msg)
        self.container.updateGeometry()

    # -----------------
    def update_status(self,msg):
        #now=datetime.utcnow().strftime("%H:%M:%S")
        # Restar 3 horas a la hora UTC actual
        now = (datetime.utcnow() - timedelta(hours=3)).strftime("%H:%M:%S")

        text=f"""       Hora: {now} >>> [ Mineros conectados: {len(self.panels)} ]
        
      Último reporte:
        # Minero: {msg.get("minero")}
        # IP: {msg.get("ip")}
        # Temp: {msg.get("temp")} °C"""

        self.status_text.setText(text)

    # -----------------
    def check_nodes(self):
        for p in self.panels.values():
            p.check_timeout()

# -------------------------
# LAUNCHER
# -------------------------
def main():
    app=QApplication(sys.argv)    
    app.setStyleSheet(style_sheet) # Estilo General Al Inicio        
    win=MainWindow()        
    win.show()
    sys.exit(app.exec_())

if __name__=="__main__":
    main()


# tempudpsend2.sh file on remote computers
"""
#!/bin/bash
# ---------------------------------------------------------
# tempudpsend2.sh
# GeckoCluster Telemetry Sender v2.0
# Autor: Alan_RG & DulceKali
# recomendado:
# sudo apt install lm-sensors netcat
# sudo sensors-detect
# ---------------------------------------------------------

# -------- CONFIG --------
COMPUTER_NAME="[NOMBRE, ejemplo: PC_Carlitos]"
SERVER_IP="[IP, ejemplo: 137.137.137.137]"
SERVER_PORT="[PUERTO, ejemplo: 12345]"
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
        "$MINERO_NAME" "$HOST" "$IP" "$MAC" "$TEMP" "$LOAD" "$UPTIME" "$TS")

    # Enviar por UDP
    echo "$JSON" | nc -u -w1 $SERVER_IP $SERVER_PORT

    sleep $INTERVAL

done
"""    