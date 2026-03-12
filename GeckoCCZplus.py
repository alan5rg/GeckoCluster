#!/usr/bin/env python3
# Date: 11.03.2026
# 🦎 GeckoCluster Control Z+
# USE WITH tempudpsend2.sh on your system
# Alan_RG + DulceKali

import sys
import os
import json
import socket
import threading
from datetime import datetime
from collections import deque

from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5 import QtGui

from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

# MIT Dark Style
import qdarkstyle
from qdarkstyle import load_stylesheet, DarkPalette
from qdarkstyle.light.palette import LightPalette

SERVER_IP = "0.0.0.0"
SERVER_PORT = 12345
TIMEOUT = 90
MAX_HISTORY = 100
user = "yourusername" #not full implemented

# -------------------------
# GECKO STYLE'S
# -------------------------
style_sheet = """
QWidget {
    font: 8pt Arial;
    font-weight: bold;
    background-color: #2E2E2E;
    color: #FFFFFF;
    margin-top: 1px;
    margin-bottom: 1px;
    margin-left: 1px;
    margin-right: 1px;
}

QGroupBox {
    font: 10pt Consolas;
    font-weight: normal;
    border-radius: 7px;
    margin-top: 5px;
}

QGroupBox::title {
    font: bold 12pt Consolas;
    font-weight: bold;
    subcontrol-origin: margin;
    subcontrol-position: top left;
    padding-left: 6px;
    color: #03ff00;
}
"""

PANEL_STYLE_NONE = """
QGroupBox {
    /*font: 10pt Consolas;*/
    /*font-weight: normal;*/
    border: 2px solid #bfbfbf;
    border-radius: 7px;
    margin-top: 5px;

}
QGroupBox::title {
    /*font: bold 16pt Consolas;*/
    /*font-weight: bold;*/
    subcontrol-origin: margin;
    subcontrol-position: top left;
    padding-left: 6px;
    color: #bfbfbf;
}
"""

PANEL_STYLE_OK = """
QGroupBox {
    /*font: 10pt Consolas;*/
    /*font-weight: normal;*/
    border: 2px solid #03ff00;
    border-radius: 7px;
    margin-top: 5px;

}
QGroupBox::title {
    /*font: bold 16pt Consolas;*/
    /*font-weight: bold;*/
    subcontrol-origin: margin;
    subcontrol-position: top left;
    padding-left: 6px;
    color: #03ff00;
}
"""

PANEL_STYLE_WARN = """
QGroupBox {
    /*font: 10pt Consolas;*/
    /*font-weight: normal;*/
    border: 2px solid #ffd100;
    border-radius: 7px;
    margin-top: 5px;

}
QGroupBox::title {
    /*font: bold 16pt Consolas;*/
    /*font-weight: bold;*/
    subcontrol-origin: margin;
    subcontrol-position: top left;
    padding-left: 6px;
    color: #ffd100;
}
"""

PANEL_STYLE_HOT = """
QGroupBox {
    /*font: 10pt Consolas;*/
    /*font-weight: normal;*/
    border: 2px solid #ff0040;
    border-radius: 7px;
    margin-top: 5px;
    
}
QGroupBox::title {
    /*font: bold 16pt Consolas;*/
    /*font-weight: bold;*/
    subcontrol-origin: margin;
    subcontrol-position: top left;
    padding-left: 6px;
    color: #ff0040;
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

        self.current_style = None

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

        self.status=QLabel("STATUS: WARMUP")

        self.graph=MinerGraph()
        self.graph.setMinimumWidth(150)
        self.graph.setMinimumHeight(75)

        self.ssh_btn=QPushButton("SSH")
        self.ssh_btn.setFixedHeight(15)
        self.reboot_btn=QPushButton("REBOOT")
        self.reboot_btn.setFixedHeight(15)

        btn=QHBoxLayout()
        btn.addWidget(self.ssh_btn)
        btn.addWidget(self.reboot_btn)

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
        data_layout.addWidget(self.status)
        
        graf_layout.addWidget(self.graph, 1)
        #graf_layout.addLayout(btn, 1)
        
        miner_layout.addLayout(data_layout, 1)
        miner_layout.addLayout(graf_layout, 1)

        self.setLayout(miner_layout)
        
        self.ssh_btn.clicked.connect(self.open_ssh)
        self.reboot_btn.clicked.connect(self.reboot)
    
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

            # Determinar estado y color
            if t is None:
                state, color, style = "[S/LECTURA]", "#bfbfbf", PANEL_STYLE_NONE
            elif t <= 50:
                state, color, style = "[OK]", "#03ff00", PANEL_STYLE_OK
            elif t <= 63:
                state, color, style = "[WARN]", "#ffd100", PANEL_STYLE_WARN
            else:
                state, color, style = "CRÍTICO", "#ff0040", PANEL_STYLE_HOT

            # Aplicar estilo solo si cambia
            if style != self.current_style:
                self.setStyleSheet(f"""
                    QWidget {{
                        font: bold 8pt Arial; /* Solucion Geckonica Fuente pequeña dentro del contenido del Qwidget en el QGroupBox */
                        margin-top: 0px;
                        margin-bottom: 0px;
                        margin-left: 0px;
                        margin-right: 0px; 
                    }}
                    QGroupBox {{
                        color: {color};
                        font: bold 12pt Consolas; /* Fuente del Titulo Geckeada */
                        border: 2px solid {color};
                        border-radius: 5px;
                        margin-top: 8px;
                        margin-bottom: 0px;
                        margin-left: 0px;
                        margin-right: 0px;
                    }}
                    QGroupBox::title {{
                        color: {color}; /* Asigna el color del Titulo en FUncióm del estado */
                    }}
                """)
                self.current_style = style

            # Actualizar status interno
            self.status.setText(f"STATUS: {state}")
            self.status.setStyleSheet(f"color:{color}")

    # -----------------

    def check_timeout(self):

        delta=(datetime.utcnow()-self.last_seen).total_seconds()

        if delta>TIMEOUT:
            self.status.setText("STATUS: LOST")
            self.status.setStyleSheet("color:red")

    # -----------------

    def open_ssh(self):

        ip=self.ip.text().replace("IP: ","")

        if ip!="N/A":
            os.system(f"xfce4-terminal -e 'ssh {user}@{ip}'")

    def reboot(self):

        ip=self.ip.text().replace("IP: ","")

        if ip!="N/A":
            os.system(f"ssh {user}@{ip} sudo reboot")

# -------------------------
# MAIN WINDOW
# -------------------------
class MainWindow(QMainWindow):

    def __init__(self):

        super().__init__()

        self.setWindowTitle("🦎 GeckoCluster Control Z+")
        self.resize(440,300)
        self.setMinimumWidth(430)
        self.setMinimumHeight(290)
        
        # Icono de aplicación
        self.scriptDir = os.path.dirname(os.path.realpath(__file__))
        self.IconPath = os.path.join(self.scriptDir, 'Icons')   
        self.setWindowIcon(QtGui.QIcon(self.IconPath + os.path.sep + 'appicon.png'))

        self.panels={}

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

        self.scroll=QScrollArea()
        self.container=QWidget()
        self.container.setLayout(self.layout_nodes)
        self.scroll.setWidget(self.container)
        self.scroll.setWidgetResizable(True)

        layout=QVBoxLayout(self.central)
        layout.addWidget(self.scroll)
        layout.addWidget(self.status_text)
    
    # -----------------

    def build_menu(self):

        bar=self.menuBar()

        layout_menu=bar.addMenu("Layout")

        act_h=QAction("Horizontal",self)
        act_v=QAction("Vertical",self)

        act_h.triggered.connect(self.set_horizontal)
        act_v.triggered.connect(self.set_vertical)

        layout_menu.addAction(act_h)
        layout_menu.addAction(act_v)

    def set_horizontal(self):
        
        self.rebuild_layout("horizontal")

    def set_vertical(self):
        
        self.setMinimumWidth(430)
        self.setMinimumHeight(290)
        self.rebuild_layout("vertical")

    def rebuild_layout(self, orientation):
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
        if orientation == "horizontal":
            self.layout_nodes = QHBoxLayout()
        else:
            self.layout_nodes = QVBoxLayout()

        self.container.setLayout(self.layout_nodes)

        # volver a insertar panels
        for p in panels:
            self.layout_nodes.addWidget(p)

        self.container.updateGeometry()
        self.container.repaint()

    # -----------------

    def handle_message(self,msg):

        name=msg.get("minero","UNKNOWN")

        if name not in self.panels:

            p=MinerPanel(name)
            self.panels[name]=p
            self.layout_nodes.addWidget(p)

        panel=self.panels[name]
        panel.update(msg)

        self.update_status(msg)
        self.container.updateGeometry()

    # -----------------

    def update_status(self,msg):

        now=datetime.utcnow().strftime("%H:%M:%S")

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
    app.setStyleSheet(style_sheet)
    #app.setStyleSheet(qdarkstyle.load_stylesheet(DarkPalette))

    win=MainWindow()
    #win.resize(1600,800)
    win.show()

    sys.exit(app.exec_())

if __name__=="__main__":
    main()