import cv2


class CameraManager:
    """Defensive wrapper around OpenCV camera discovery."""
    RESOLUTIONS = [(640, 480), (1280, 720), (1920, 1080)]

    @staticmethod
    def available_cameras(limit=6):
        found = []
        backends = [cv2.CAP_DSHOW, cv2.CAP_ANY] if hasattr(cv2, "CAP_DSHOW") else [cv2.CAP_ANY]
        for index in range(limit):
            for backend in backends:
                try:
                    cap = cv2.VideoCapture(index, backend)
                    if cap.isOpened():
                        found.append(index)
                        cap.release()
                        break
                    cap.release()
                except cv2.error:
                    continue
        return found
