from datetime import datetime
import cv2
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPainter, QPen, QColor, QFont
from PySide6.QtWidgets import QWidget


class CameraView(QWidget):
    def __init__(self):
        super().__init__(); self.frame = None; self.face = None; self.show_overlay = True; self.show_face_box = True; self.setMinimumSize(640, 400)

    def set_frame(self, frame, face=None): self.frame = frame; self.face = face; self.update()

    def paintEvent(self, event):
        painter = QPainter(self); painter.fillRect(self.rect(), QColor("#050505"))
        if self.frame is None:
            painter.setPen(QColor("#A8C686")); painter.setFont(QFont("Consolas", 14))
            painter.drawText(self.rect(), Qt.AlignCenter, "NO SIGNAL\nConecta una cámara y pulsa REINTENTAR")
            return
        rgb = cv2.cvtColor(self.frame, cv2.COLOR_BGR2RGB)
        image = QImage(rgb.data, rgb.shape[1], rgb.shape[0], rgb.strides[0], QImage.Format_RGB888).copy()
        target = image.size().scaled(self.size(), Qt.KeepAspectRatio)
        x, y = (self.width()-target.width())//2, (self.height()-target.height())//2
        painter.drawImage(x, y, image.scaled(target, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        if self.show_overlay:
            painter.setPen(QColor("#ff3030")); painter.setFont(QFont("Consolas", 11, QFont.Bold))
            painter.drawText(x+14, y+22, "● REC")
            painter.setPen(QColor("#A8C686")); painter.drawText(x+14, y+target.height()-12, datetime.now().strftime("%Y-%m-%d  %H:%M:%S"))
            painter.drawText(x+target.width()-125, y+22, "▰▰▰▱ BAT")
            if self.show_face_box and self.face:
                face_x, face_y, face_w, face_h = self.face
                scale_x = target.width() / rgb.shape[1]
                scale_y = target.height() / rgb.shape[0]
                painter.setPen(QPen(QColor("#A8C686"), 2))
                painter.drawRect(int(x + face_x * scale_x), int(y + face_y * scale_y),
                                int(face_w * scale_x), int(face_h * scale_y))
