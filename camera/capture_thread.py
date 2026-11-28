import time
import threading
from pathlib import Path
import cv2
from PySide6.QtCore import QThread, Signal
from filters.filter_engine import FilterEngine


class CaptureThread(QThread):
    frame_ready = Signal(object)
    status = Signal(str)

    def __init__(self, camera_index=0, resolution=(1280, 720), fps=30):
        super().__init__()
        self.camera_index, self.resolution, self.target_fps = camera_index, resolution, fps
        self.running = True
        self.engine = FilterEngine()
        self._filter_name, self._controls, self._mirror = "RAW WEBCAM", {}, False
        self._settings_lock = threading.Lock()
        self.face_detector, self.detector_kind = self._create_face_detector()
        self._last_face = None
        self._frame_number = 0

    @staticmethod
    def _create_face_detector():
        """Use YuNet when available; retain Haar as a compatibility fallback."""
        model = Path(__file__).resolve().parents[1] / "assets" / "models" / "face_detection_yunet_2023mar.onnx"
        create_yunet = getattr(cv2, "FaceDetectorYN_create", None)
        if create_yunet and model.is_file():
            try:
                return create_yunet(str(model), "", (320, 320), .75, .3, 5000), "yunet"
            except cv2.error:
                pass
        cv_data = getattr(cv2, "data", None)
        cascade_path = getattr(cv_data, "haarcascades", "") + "haarcascade_frontalface_default.xml"
        cascade_class = getattr(cv2, "CascadeClassifier", None)
        if cascade_class:
            detector = cascade_class(cascade_path)
            if not detector.empty():
                return detector, "haar"
        return None, None

    def set_processing(self, filter_name, controls, mirror):
        with self._settings_lock:
            self._filter_name = filter_name
            self._controls = controls.copy()
            self._mirror = mirror

    def _processing_settings(self):
        with self._settings_lock:
            return self._filter_name, self._controls.copy(), self._mirror

    def _open_camera(self):
        """Try DirectShow, then OpenCV's default backend if it fails."""
        backends = [cv2.CAP_DSHOW, cv2.CAP_ANY] if hasattr(cv2, "CAP_DSHOW") else [cv2.CAP_ANY]
        for backend in backends:
            try:
                cap = cv2.VideoCapture(self.camera_index, backend)
                if cap.isOpened():
                    return cap
                cap.release()
            except cv2.error:
                continue
        return None

    def _detect_face(self, frame, mirrored):
        """Detect periodically and retain the last position between scans."""
        self._frame_number += 1
        if self.face_detector is None or self._frame_number % 3:
            return self._last_face
        if self.detector_kind == "yunet":
            self.face_detector.setInputSize((frame.shape[1], frame.shape[0]))
            _, faces = self.face_detector.detect(frame)
        else:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = self.face_detector.detectMultiScale(gray, scaleFactor=1.15, minNeighbors=5,
                                                         minSize=(50, 50))
        if faces is not None and len(faces):
            x, y, width, height = max(faces, key=lambda face: face[2] * face[3])[:4]
            if mirrored:
                x = frame.shape[1] - x - width
            self._last_face = (int(x), int(y), int(width), int(height))
        else:
            self._last_face = None
        return self._last_face

    def run(self):
        cap = self._open_camera()
        if cap is None:
            self.status.emit("NO CAMERA — conecta o selecciona una webcam")
            return
        tracker_state = "FACE TRACKING ON" if self.face_detector is not None else "FACE TRACKING OFF"
        try:
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.resolution[0])
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.resolution[1])
            cap.set(cv2.CAP_PROP_FPS, self.target_fps)
            self.status.emit(f"CAMERA READY | {tracker_state}")
        except cv2.error:
            self.status.emit(f"CAMERA READY — configuración nativa | {tracker_state}")

        last = time.monotonic()
        while self.running:
            try:
                ok, frame = cap.read()
            except cv2.error:
                self.status.emit("CAMERA SIGNAL LOST")
                break
            if not ok:
                self.status.emit("CAMERA SIGNAL LOST")
                break
            filter_name, controls, mirror = self._processing_settings()
            face = self._detect_face(frame, mirror)
            if mirror:
                frame = cv2.flip(frame, 1)
            try:
                processed = self.engine.process(frame, filter_name, controls)
            except cv2.error as error:
                self.status.emit(f"FILTER ERROR: {error.err}")
                processed = frame
            self.frame_ready.emit((processed, face))
            delay = max(0, 1 / self.target_fps - (time.monotonic() - last))
            if delay:
                self.msleep(int(delay * 1000))
            last = time.monotonic()
        cap.release()

    def stop(self):
        self.running = False
        self.wait(1500)
