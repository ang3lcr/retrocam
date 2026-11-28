import os
from pathlib import Path
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QGridLayout, QLabel,
    QPushButton, QComboBox, QSlider, QGroupBox, QFileDialog, QMessageBox)
from ui.camera_view import CameraView
from ui.styles import STYLE
from filters.filter_engine import FILTERS, DEFAULTS


class MainWindow(QMainWindow):
    capture_clicked = Signal()
    camera_changed = Signal(int)
    resolution_changed = Signal(tuple)
    reset_clicked = Signal()
    retry_clicked = Signal()
    processing_changed = Signal()

    def __init__(self):
        super().__init__(); self.setWindowTitle("RETROCAM // DIGITAL IMAGING SYSTEM"); self.resize(1280, 780); self.setStyleSheet(STYLE)
        self.controls = DEFAULTS.copy(); self.mode = "NORMAL"; self._build()

    def _build(self):
        root = QWidget(); self.setCentralWidget(root); layout = QHBoxLayout(root); layout.setContentsMargins(10,10,10,10)
        center = QVBoxLayout(); self.view = CameraView(); center.addWidget(self.view, 1)
        self.status = QLabel("● STANDBY"); self.status.setObjectName("lcd"); center.addWidget(self.status); layout.addLayout(center, 1)
        self.sidebar = QWidget(); side = QVBoxLayout(self.sidebar); side.setContentsMargins(0, 0, 0, 0); side.setSpacing(8); layout.addWidget(self.sidebar)
        filters = QGroupBox("FILTER BANK"); fl = QVBoxLayout(filters); self.filter_box=QComboBox(); self.filter_box.addItems(FILTERS.keys()); fl.addWidget(self.filter_box)
        self.filter_desc=QLabel(FILTERS[self.filter_box.currentText()]); self.filter_desc.setWordWrap(True); fl.addWidget(self.filter_desc); self.filter_box.currentTextChanged.connect(lambda x:(self.filter_desc.setText(FILTERS[x]), self.processing_changed.emit())); side.addWidget(filters)
        image = QGroupBox("IMAGE TUNING"); grid=QGridLayout(image); self.sliders={}
        labels = [("brightness","Brillo",-100,100),("contrast","Contraste",0,200),("saturation","Saturación",0,200),("sharpness","Nitidez",0,100),("grain","Grano",0,100),("pixelation","Pixelación",0,100),("aberration","Aberración",0,100),("vignette","Viñeta",0,100),("blur","Desenfoque",0,100),("bloom","Bloom",0,100),("rgb_shift","RGB shift",0,100),("intensity","Filtro",0,100)]
        for row,(key,title,lo,hi) in enumerate(labels):
            label=QLabel(title); slider=QSlider(Qt.Horizontal); slider.setRange(lo,hi); slider.setValue(DEFAULTS[key]); value=QLabel(str(DEFAULTS[key])); value.setFixedWidth(28)
            slider.valueChanged.connect(lambda v,k=key,l=value: (self.controls.__setitem__(k,v),l.setText(str(v)),self.processing_changed.emit()))
            grid.addWidget(label,row,0); grid.addWidget(slider,row,1); grid.addWidget(value,row,2); self.sliders[key]=slider
        side.addWidget(image)
        controls=QGroupBox("CAMERA CONTROL"); cl=QGridLayout(controls)
        self.camera_box=QComboBox(); self.res_box=QComboBox(); self.res_box.addItems(["640 × 480","1280 × 720","1920 × 1080"])
        self.camera_box.currentIndexChanged.connect(lambda i:self.camera_changed.emit(self.camera_box.itemData(i)))
        self.res_box.currentTextChanged.connect(self._resolution)
        cl.addWidget(QLabel("Cámara"),0,0);cl.addWidget(self.camera_box,0,1);cl.addWidget(QLabel("Resolución"),1,0);cl.addWidget(self.res_box,1,1)
        self.mirror=QPushButton("ESPEJO"); self.mirror.setCheckable(True); self.mirror.toggled.connect(lambda _: self.processing_changed.emit()); self.overlay=QPushButton("HUD");self.overlay.setCheckable(True);self.overlay.setChecked(True);self.overlay.toggled.connect(lambda x:setattr(self.view,"show_overlay",x)); self.overlay.toggled.connect(lambda _:self.view.update()); self.face_box=QPushButton("ROSTRO");self.face_box.setCheckable(True);self.face_box.setChecked(True);self.face_box.toggled.connect(lambda x:setattr(self.view,"show_face_box",x));self.face_box.toggled.connect(lambda _:self.view.update())
        cl.addWidget(self.mirror,2,0);cl.addWidget(self.overlay,2,1);side.addWidget(controls)
        cl.addWidget(self.face_box,3,0,1,2)
        self.shutter=QPushButton("● CAPTURAR");self.shutter.setObjectName("shutter");self.shutter.clicked.connect(self.capture_clicked);side.addWidget(self.shutter)
        row=QHBoxLayout(); self.timer=QComboBox();self.timer.addItems(["Sin temporizador","3 segundos","5 segundos","10 segundos"]);row.addWidget(self.timer); self.format=QComboBox();self.format.addItems(["JPG","PNG"]);row.addWidget(self.format);side.addLayout(row)
        actions=QHBoxLayout(); reset=QPushButton("RESET");reset.clicked.connect(self.reset_clicked); retry=QPushButton("REINTENTAR");retry.clicked.connect(self.retry_clicked); folder=QPushButton("FOTOS");folder.clicked.connect(self.open_photos); self.solo_camera=QPushButton("SOLO CÁMARA");self.solo_camera.setCheckable(True);self.solo_camera.toggled.connect(self.toggle_controls); full=QPushButton("FULLSCREEN");full.clicked.connect(self.fullscreen); viewfinder=QPushButton("VIEWFINDER");viewfinder.clicked.connect(self.viewfinder)
        for b in (reset,retry,folder,self.solo_camera,full,viewfinder):actions.addWidget(b)
        side.addLayout(actions); side.addStretch()

    def _resolution(self, text):
        a,b = text.split(" × "); self.resolution_changed.emit((int(a),int(b)))
    def set_cameras(self, indexes):
        self.camera_box.blockSignals(True);self.camera_box.clear()
        for i in indexes:self.camera_box.addItem(f"CAM {i:02d}",i)
        self.camera_box.blockSignals(False)
    def set_status(self, text): self.status.setText("● " + text)
    def reset_controls(self):
        self.controls=DEFAULTS.copy()
        for key,slider in self.sliders.items(): slider.setValue(DEFAULTS[key])
    def open_photos(self):
        path = str(Path.home()/"RETROCAM"/"photos"); Path(path).mkdir(parents=True,exist_ok=True); os.startfile(path) if os.name=="nt" else os.system(f'xdg-open "{path}"')
    def fullscreen(self): self.showFullScreen()
    def toggle_controls(self, hidden):
        """Keeps the windowed view while giving the camera all available space."""
        self.sidebar.setVisible(not hidden)
        self.status.setVisible(not hidden)
    def viewfinder(self):
        self.mode = "VIEWFINDER"; self.menuBar().hide(); self.sidebar.hide(); self.showMaximized()
    def keyPressEvent(self, event):
        if event.key() == Qt.Key_C and self.solo_camera.isChecked():
            self.solo_camera.setChecked(False)
            return
        if event.key()==Qt.Key_Escape:
            self.showNormal(); self.menuBar().show(); self.sidebar.show(); self.mode="NORMAL"
        else: super().keyPressEvent(event)
