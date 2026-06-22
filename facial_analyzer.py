"""
MirrorMind — Facial Engagement Analyzer
Uses MediaPipe Face Mesh to detect engagement signals from webcam frames:
  - Eye contact estimation (gaze direction proxy)
  - Smile detection
  - Blink rate (nervousness proxy)
  - Head stability (confidence proxy)
"""
import numpy as np
import warnings
warnings.filterwarnings("ignore")

try:
    import mediapipe as mp
    import cv2
    MEDIAPIPE_AVAILABLE = True
except ImportError:
    MEDIAPIPE_AVAILABLE = False


class FacialAnalyzer:
    def __init__(self):
        if not MEDIAPIPE_AVAILABLE:
            self.face_mesh = None
            return
        self.mp_face_mesh = mp.solutions.face_mesh
        self.face_mesh = self.mp_face_mesh.FaceMesh(
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5,
        )
        # landmark indices
        self.LEFT_EYE  = [33, 160, 158, 133, 153, 144]
        self.RIGHT_EYE = [362, 385, 387, 263, 373, 380]
        self.MOUTH     = [61, 291, 39, 181, 0, 17, 269, 405]
        self.NOSE_TIP  = 1
        self.LEFT_IRIS = [468, 469, 470, 471]
        self.RIGHT_IRIS= [473, 474, 475, 476]

        self.blink_history    = []
        self.head_pos_history = []
        self.smile_history    = []
        self.gaze_history     = []

    def _eye_aspect_ratio(self, landmarks, eye_indices, w, h):
        pts = np.array([[landmarks[i].x*w, landmarks[i].y*h] for i in eye_indices])
        # vertical distances
        v1 = np.linalg.norm(pts[1]-pts[5])
        v2 = np.linalg.norm(pts[2]-pts[4])
        # horizontal distance
        hdist = np.linalg.norm(pts[0]-pts[3])
        if hdist == 0:
            return 0
        return (v1+v2) / (2.0*hdist)

    def _mouth_aspect_ratio(self, landmarks, w, h):
        pts = np.array([[landmarks[i].x*w, landmarks[i].y*h] for i in self.MOUTH])
        width  = np.linalg.norm(pts[0]-pts[1])
        height = np.linalg.norm(pts[4]-pts[5])
        if width == 0:
            return 0
        return height / width

    def analyze_frame(self, frame_bgr):
        """Process a single BGR frame. Returns engagement metrics."""
        if not MEDIAPIPE_AVAILABLE or self.face_mesh is None:
            return {"face_detected": False, "error": "MediaPipe not available"}

        h, w = frame_bgr.shape[:2]
        frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        results = self.face_mesh.process(frame_rgb)

        if not results.multi_face_landmarks:
            return {"face_detected": False}

        landmarks = results.multi_face_landmarks[0].landmark

        # Eye Aspect Ratio (blink detection)
        left_ear  = self._eye_aspect_ratio(landmarks, self.LEFT_EYE, w, h)
        right_ear = self._eye_aspect_ratio(landmarks, self.RIGHT_EYE, w, h)
        avg_ear = (left_ear + right_ear) / 2.0
        is_blinking = avg_ear < 0.21

        # Mouth Aspect Ratio (smile proxy)
        mar = self._mouth_aspect_ratio(landmarks, w, h)
        is_smiling = mar > 0.35

        # Head position (nose tip) for stability tracking
        nose = landmarks[self.NOSE_TIP]
        head_pos = (nose.x, nose.y)

        # Gaze estimation (iris position relative to eye corners)
        try:
            left_iris_x = np.mean([landmarks[i].x for i in self.LEFT_IRIS])
            left_eye_l  = landmarks[self.LEFT_EYE[0]].x
            left_eye_r  = landmarks[self.LEFT_EYE[3]].x
            gaze_ratio  = (left_iris_x - left_eye_l) / (left_eye_r - left_eye_l + 1e-6)
            looking_at_camera = 0.35 < gaze_ratio < 0.65
        except Exception:
            gaze_ratio = 0.5
            looking_at_camera = True

        return {
            "face_detected": True,
            "ear": round(avg_ear, 4),
            "is_blinking": is_blinking,
            "mar": round(mar, 4),
            "is_smiling": is_smiling,
            "head_pos": head_pos,
            "gaze_ratio": round(gaze_ratio, 3),
            "looking_at_camera": looking_at_camera,
        }

    def reset_session(self):
        self.blink_history = []
        self.head_pos_history = []
        self.smile_history = []
        self.gaze_history = []

    def add_frame_result(self, result):
        if not result.get("face_detected"):
            return
        self.blink_history.append(result["is_blinking"])
        self.head_pos_history.append(result["head_pos"])
        self.smile_history.append(result["is_smiling"])
        self.gaze_history.append(result["looking_at_camera"])

    def session_summary(self, duration_seconds: float = 30.0) -> dict:
        """Compute session-level engagement metrics."""
        if not self.blink_history:
            return {"error": "No face data collected"}

        n_frames = len(self.blink_history)

        # blink rate (blinks per minute) — count transitions True->False
        blinks = 0
        for i in range(1, n_frames):
            if self.blink_history[i-1] and not self.blink_history[i]:
                blinks += 1
        blink_rate = round(blinks / max(duration_seconds/60, 0.01), 1)

        # normal blink rate: 15-20/min. Nervousness: >25/min. Under-blinking: <10/min (staring)
        if blink_rate > 25:
            blink_label = "High — may indicate nervousness"
        elif blink_rate < 8:
            blink_label = "Low — may indicate intense focus or staring"
        else:
            blink_label = "Normal range"

        # smile percentage
        smile_pct = round(sum(self.smile_history) / n_frames * 100, 1)

        # eye contact percentage
        eye_contact_pct = round(sum(self.gaze_history) / n_frames * 100, 1)

        # head stability (lower std = more stable/confident)
        if len(self.head_pos_history) > 1:
            xs = [p[0] for p in self.head_pos_history]
            ys = [p[1] for p in self.head_pos_history]
            stability = round(100 - min(100, (np.std(xs)+np.std(ys))*1000), 1)
        else:
            stability = 100.0

        # composite engagement score
        engagement_score = round(
            eye_contact_pct * 0.40 +
            stability * 0.30 +
            min(smile_pct*2, 100) * 0.15 +
            (100 if blink_label=="Normal range" else 60) * 0.15,
            1
        )

        return {
            "frames_analyzed":   n_frames,
            "blink_rate_per_min":blink_rate,
            "blink_label":       blink_label,
            "smile_percentage":  smile_pct,
            "eye_contact_pct":   eye_contact_pct,
            "head_stability":    stability,
            "engagement_score":  engagement_score,
        }


def generate_synthetic_session(profile: str = "confident") -> dict:
    """
    Generate realistic synthetic facial metrics for demo purposes
    when webcam isn't available (e.g. in cloud deployment / testing).
    """
    np.random.seed(hash(profile) % 1000)

    profiles = {
        "confident": {"eye_contact": (75,90), "stability": (80,95), "smile": (15,30), "blink": (14,19)},
        "nervous":   {"eye_contact": (35,55), "stability": (45,65), "smile": (2,8),   "blink": (26,38)},
        "neutral":   {"eye_contact": (55,70), "stability": (65,80), "smile": (8,15),  "blink": (16,24)},
    }
    p = profiles.get(profile, profiles["neutral"])

    eye_contact = round(np.random.uniform(*p["eye_contact"]), 1)
    stability   = round(np.random.uniform(*p["stability"]), 1)
    smile       = round(np.random.uniform(*p["smile"]), 1)
    blink       = round(np.random.uniform(*p["blink"]), 1)

    blink_label = ("High — may indicate nervousness" if blink > 25
                   else "Low — may indicate intense focus or staring" if blink < 8
                   else "Normal range")

    engagement = round(eye_contact*0.40 + stability*0.30 + min(smile*2,100)*0.15 +
                       (100 if blink_label=="Normal range" else 60)*0.15, 1)

    return {
        "frames_analyzed": 450,
        "blink_rate_per_min": blink,
        "blink_label": blink_label,
        "smile_percentage": smile,
        "eye_contact_pct": eye_contact,
        "head_stability": stability,
        "engagement_score": engagement,
    }
