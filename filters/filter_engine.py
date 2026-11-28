import cv2
import numpy as np

FILTERS = {
    "RAW WEBCAM": "Imagen original sin procesamiento",
    "VGA WEBCAM": "Píxeles, ruido y color deslavado",
    "DIGITAL CAMERA 2004": "Cálida, nítida y saturada",
    "CCD SENSOR": "Altas luces y color CCD",
    "VHS": "Cinta analógica e interferencia RGB",
    "CAMCORDER 90s": "Video suave de cinta",
    "LOW QUALITY": "Compresión extrema y píxeles",
    "CYBER GRUNGE": "Frío, profundo y digital",
    "NIGHT VISION": "Verde nocturno granular",
    "DREAMY DIGITAL": "Bloom cálido y nostálgico",
}

DEFAULTS = {"brightness": 0, "contrast": 100, "saturation": 100, "sharpness": 0,
            "grain": 0, "pixelation": 0, "aberration": 0, "vignette": 0,
            "blur": 0, "bloom": 0, "rgb_shift": 0, "intensity": 100}


def _resize_pixelate(img, factor):
    h, w = img.shape[:2]
    small = cv2.resize(img, (max(8, w // factor), max(8, h // factor)), interpolation=cv2.INTER_AREA)
    return cv2.resize(small, (w, h), interpolation=cv2.INTER_NEAREST)


def _noise(img, amount):
    noise = np.random.normal(0, amount, img.shape).astype(np.int16)
    return np.clip(img.astype(np.int16) + noise, 0, 255).astype(np.uint8)


def _vignette(img, amount):
    h, w = img.shape[:2]
    y, x = np.ogrid[-1:1:h*1j, -1:1:w*1j]
    mask = 1 - (x*x + y*y) * amount / 200
    return np.clip(img.astype(float) * np.clip(mask, .25, 1)[..., None], 0, 255).astype(np.uint8)


def _shift_rgb(img, px):
    if not px: return img
    b, g, r = cv2.split(img)
    matrix = np.float32([[1, 0, px], [0, 1, 0]])
    return cv2.merge((cv2.warpAffine(b, matrix, (img.shape[1], img.shape[0])), g,
                      cv2.warpAffine(r, matrix, (img.shape[1], img.shape[0]))))


class FilterEngine:
    def process(self, frame, preset, controls):
        c = {**DEFAULTS, **controls}
        image = frame.copy()
        if preset == "VGA WEBCAM":
            image = _resize_pixelate(image, 4); image = _noise(image, 12)
            image = cv2.convertScaleAbs(image, alpha=.82, beta=8)
        elif preset == "DIGITAL CAMERA 2004":
            image = cv2.convertScaleAbs(image, alpha=1.18, beta=7)
            image = cv2.cvtColor(image, cv2.COLOR_BGR2HSV); image[:,:,1] = np.clip(image[:,:,1]*1.18, 0, 255)
            image = cv2.cvtColor(image, cv2.COLOR_HSV2BGR); image = _noise(image, 4)
            image = cv2.filter2D(image, -1, np.array([[0,-1,0],[-1,5,-1],[0,-1,0]]))
        elif preset == "CCD SENSOR":
            image = cv2.convertScaleAbs(image, alpha=1.08, beta=3); image = _noise(image, 3)
            image[:,:,2] = np.clip(image[:,:,2]*1.08, 0, 255)
        elif preset == "VHS":
            image = cv2.GaussianBlur(image, (5,5), 0); image = _shift_rgb(image, 5); image = _noise(image, 16)
            image[::4] = (image[::4].astype(float) * .58).astype(np.uint8)
        elif preset == "CAMCORDER 90s":
            image = cv2.GaussianBlur(image, (3,3), 0); image = cv2.convertScaleAbs(image, alpha=.82, beta=15)
            image = _shift_rgb(_noise(image, 8), 2)
        elif preset == "LOW QUALITY":
            image = _resize_pixelate(image, 10); image = _noise(image, 18)
        elif preset == "CYBER GRUNGE":
            image = cv2.convertScaleAbs(image, alpha=1.35, beta=-15); image[:,:,0] = np.clip(image[:,:,0]*1.2,0,255)
            image = _shift_rgb(_noise(image, 10), 3); image = _vignette(image, 55)
        elif preset == "NIGHT VISION":
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY); gray = cv2.convertScaleAbs(gray, alpha=1.7, beta=18)
            # cv2.merge requires all channels to share the same depth.
            blue = cv2.convertScaleAbs(gray, alpha=.12)
            red = cv2.convertScaleAbs(gray, alpha=.25)
            image = cv2.merge((blue, gray, red)); image = _vignette(_noise(image, 13), 65)
        elif preset == "DREAMY DIGITAL":
            soft = cv2.GaussianBlur(image, (0,0), 9); image = cv2.addWeighted(image, .72, soft, .42, 8)
            image[:,:,2] = np.clip(image[:,:,2]*1.08, 0, 255); image = _noise(image, 2)
        # universal controls
        image = cv2.convertScaleAbs(image, alpha=c["contrast"] / 100, beta=c["brightness"])
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV); hsv[:,:,1] = np.clip(hsv[:,:,1].astype(float)*c["saturation"]/100,0,255)
        image = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
        if c["pixelation"]: image = _resize_pixelate(image, 1 + c["pixelation"] // 10)
        if c["blur"]: image = cv2.GaussianBlur(image, (0,0), c["blur"] / 8)
        if c["sharpness"]: image = cv2.addWeighted(image, 1+c["sharpness"]/100, cv2.GaussianBlur(image,(0,0),3), -c["sharpness"]/100, 0)
        if c["grain"]: image = _noise(image, c["grain"] / 4)
        if c["aberration"] or c["rgb_shift"]: image = _shift_rgb(image, (c["aberration"] + c["rgb_shift"])/12)
        if c["vignette"]: image = _vignette(image, c["vignette"])
        if c["bloom"]:
            image = cv2.addWeighted(image, 1, cv2.GaussianBlur(image, (0,0), c["bloom"] / 8), c["bloom"] / 180, 0)
        if preset != "RAW WEBCAM" and c["intensity"] < 100:
            image = cv2.addWeighted(frame, 1-c["intensity"]/100, image, c["intensity"]/100, 0)
        return image
