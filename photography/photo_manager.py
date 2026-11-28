from datetime import datetime
from pathlib import Path
import cv2


class PhotoManager:
    def __init__(self, directory):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)

    def save(self, frame, fmt="jpg"):
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = self.directory / f"RETROCAM_{stamp}.{fmt.lower()}"
        if not cv2.imwrite(str(path), frame):
            raise OSError("No se pudo escribir la fotografía")
        return path
