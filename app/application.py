from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QMessageBox
from app.config import PHOTO_DIR
from camera.camera_manager import CameraManager
from camera.capture_thread import CaptureThread
from photography.photo_manager import PhotoManager
from ui.main_window import MainWindow


class RetroCamApplication(MainWindow):
    def __init__(self):
        super().__init__(); self.photos=PhotoManager(PHOTO_DIR); self.thread=None; self.latest=None
        self.capture_clicked.connect(self.capture);self.camera_changed.connect(self.restart_camera);self.resolution_changed.connect(lambda _: self.restart_camera());self.reset_clicked.connect(self.reset_controls);self.retry_clicked.connect(self.detect_cameras);self.processing_changed.connect(self.sync_processing)
        cameras=CameraManager.available_cameras();self.set_cameras(cameras)
        if cameras:self.start_camera(cameras[0])
        else:self.set_status("NO CAMERA DETECTED")
    def detect_cameras(self):
        cameras = CameraManager.available_cameras(); self.set_cameras(cameras)
        if cameras: self.start_camera(cameras[0])
        else: self.set_status("NO CAMERA DETECTED")

    def start_camera(self, index):
        if index is None:return
        self.thread=CaptureThread(index, tuple(map(int,self.res_box.currentText().split(" × "))));self.thread.frame_ready.connect(self.on_frame);self.thread.status.connect(self.set_status);self.sync_processing();self.thread.start()
    def restart_camera(self, *_):
        if self.thread:self.thread.stop()
        index=self.camera_box.currentData(); self.start_camera(index)
    def sync_processing(self):
        if self.thread:
            self.thread.set_processing(self.filter_box.currentText(), self.controls, self.mirror.isChecked())
    def on_frame(self, payload):
        frame, face = payload
        self.latest = frame
        self.view.set_frame(frame, face)
    def capture(self):
        if self.latest is None:return
        seconds=int(self.timer.currentText().split()[0]) if self.timer.currentIndex() else 0
        if seconds:
            self.set_status(f"CAPTURA EN {seconds}...");QTimer.singleShot(seconds*1000,self._save)
        else:self._save()
    def _save(self):
        try:
            path=self.photos.save(self.latest,self.format.currentText().lower());self.set_status(f"SAVED: {path.name}")
        except OSError as error:QMessageBox.critical(self,"Error de fotografía",str(error))
    def closeEvent(self,event):
        if self.thread:self.thread.stop()
        event.accept()
