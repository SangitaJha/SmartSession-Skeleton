import os
import urllib.request
from dataclasses import dataclass
from typing import Optional

import numpy as np
try:
    import cv2
    _HAS_CV2 = True
except Exception:
    cv2 = None
    _HAS_CV2 = False


@dataclass
class AnalysisResult:
    face_count: int
    gaze_direction: str  # 'left', 'right', 'up', 'down', 'center'
    emotion: str  # 'neutral', 'happy', 'confused'


class Analyzer:
    def __init__(self):
        self._fallback = False
        if not _HAS_CV2:
            self._fallback = True
            return
        try:
            # Haar cascade for face detection
            self.face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
            # Facemark LBF for 68-point landmarks
            if not hasattr(cv2, 'face'):
                raise RuntimeError('cv2.face not available')
            self.facemark = cv2.face.createFacemarkLBF()
            model_path = self._ensure_lbf_model()
            self.facemark.loadModel(model_path)
        except Exception:
            # Fallback to no-op analyzer if OpenCV contrib features unavailable
            self._fallback = True

    def _ensure_lbf_model(self) -> str:
        assets_dir = os.path.join(os.path.dirname(__file__), 'assets')
        os.makedirs(assets_dir, exist_ok=True)
        model_path = os.path.join(assets_dir, 'lbfmodel.yaml')
        if not os.path.exists(model_path):
            url = 'https://raw.githubusercontent.com/kurnianggoro/GSOC2017/master/data/lbfmodel.yaml'
            urllib.request.urlretrieve(url, model_path)
        return model_path

    def _detect_faces(self, image_gray: np.ndarray) -> list:
        faces = self.face_cascade.detectMultiScale(image_gray, scaleFactor=1.1, minNeighbors=5, minSize=(80, 80))
        return faces.tolist() if isinstance(faces, np.ndarray) else []

    def _landmarks(self, image_gray: np.ndarray, faces: list) -> Optional[np.ndarray]:
        if not faces:
            return None
        # Convert faces to required format [(x,y,w,h)]
        faces_rects = [tuple(map(int, f)) for f in faces[:1]]  # use first face
        ok, landmarks = self.facemark.fit(image_gray, faces_rects)
        if not ok or len(landmarks) == 0:
            return None
        # landmarks[0] has shape (1, 68, 2)
        pts = landmarks[0][0]
        return pts.astype(np.float32)

    def _gaze_direction(self, image_bgr: np.ndarray, lm: Optional[np.ndarray]) -> str:
        h, w = image_bgr.shape[:2]
        frame_center = np.array([w / 2.0, h / 2.0])
        if lm is None or lm.shape[0] < 46:
            return 'center'
        # 68-landmark: eye outer corners left(36), right(45)
        left_eye_outer = lm[36]
        right_eye_outer = lm[45]
        face_center = (left_eye_outer + right_eye_outer) / 2.0
        delta = face_center - frame_center
        x, y = float(delta[0]), float(delta[1])
        thr_x = w * 0.08
        thr_y = h * 0.08
        if abs(x) < thr_x and abs(y) < thr_y:
            return 'center'
        if abs(x) >= abs(y):
            return 'left' if x < 0 else 'right'
        return 'up' if y < 0 else 'down'

    def _emotion(self, lm: Optional[np.ndarray]) -> str:
        if lm is None or lm.shape[0] < 68:
            return 'neutral'
        # 68-landmark indices (dlib-style)
        mouth_left = lm[48]
        mouth_right = lm[54]
        upper_lip = lm[51]
        lower_lip = lm[57]
        eye_left_outer = lm[36]
        eye_right_outer = lm[45]
        brow_left = lm[21]  # left brow inner end
        brow_right = lm[22]  # right brow inner start
        eye_left_up = lm[38]
        eye_right_up = lm[43]

        face_width = np.linalg.norm(eye_right_outer - eye_left_outer)
        if face_width <= 1e-6:
            return 'neutral'

        smile_width = float(np.linalg.norm(mouth_right - mouth_left)) / face_width
        mouth_open = float(np.linalg.norm(lower_lip - upper_lip)) / face_width
        brow_left_gap = abs(float(brow_left[1] - eye_left_up[1])) / face_width
        brow_right_gap = abs(float(brow_right[1] - eye_right_up[1])) / face_width
        brow_gap = (brow_left_gap + brow_right_gap) / 2.0

        vec = eye_right_outer - eye_left_outer
        angle = float(np.degrees(np.arctan2(vec[1], vec[0])))
        tilt = abs(angle)

        smiling = smile_width > 0.42 and mouth_open > 0.02
        furrow = brow_gap < 0.06  # adjusted for 68-landmark scale
        tilted = tilt > 10.0

        if smiling and mouth_open > 0.06:
            return 'happy'
        if (furrow and not smiling) or (tilted and not smiling):
            return 'confused'
        return 'neutral'

    def analyze(self, image_bgr: np.ndarray) -> AnalysisResult:
        if self._fallback or not _HAS_CV2:
            return AnalysisResult(face_count=1, gaze_direction='center', emotion='neutral')
        gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
        faces = self._detect_faces(gray)
        face_count = len(faces)
        lm = self._landmarks(gray, faces)
        gaze = self._gaze_direction(image_bgr, lm)
        emotion = self._emotion(lm)
        return AnalysisResult(face_count=face_count, gaze_direction=gaze, emotion=emotion)
