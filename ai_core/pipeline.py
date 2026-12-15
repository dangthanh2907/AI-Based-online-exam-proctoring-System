import cv2
import dlib
import time
from .biometric_gateway.presence_monitor import PresenceMonitor
from .object_detection.device_detection import DeviceDetector
from .behavior_detection.rechang_detection import RechangDetector
from .facial_analysis.head_pose import HeadPoseEstimator
from .facial_analysis.blink_detection import BlinkDetector
from .facial_analysis.mouth_tracking import MouthTracker
from .facial_analysis.eye_tracking import EyeTracker
from .audio_analysis.audio_detection import AudioDetector
from .temporal.temporal_filter import TemporalFilter
from .risk.risk_engine import RiskEngine

class ProctoringPipeline:
    WEB_AUDIO_THRESHOLD = 0.18

    def __init__(self, enable_server_audio=True, web_mode=False):
        # web_mode: ảnh/âm lượng đến từ trình duyệt, mỗi request được quét đầy đủ.
        self.web_mode = web_mode
        self.face_detector = dlib.get_frontal_face_detector()
        self.presence_monitor = PresenceMonitor()
        self.device_detector = DeviceDetector()
        self.rechang_detector = RechangDetector()
        self.head_pose = HeadPoseEstimator()
        self.blink_detector = BlinkDetector()
        self.mouth_tracker = MouthTracker()
        self.eye_tracker = EyeTracker()
        self.audio_detector = AudioDetector() if enable_server_audio else None
        self.temporal_filter = TemporalFilter()
        self.risk_engine = RiskEngine()
        self.frame_count = 0
        self.presence_interval = 1 if web_mode else 5
        self.behavior_interval = 1 if web_mode else 10
        self.cached_presence = {"status": "normal", "person_count": 1, "face_count": 1}
        self.cached_devices = []
        self.cached_behaviors = []

    def process_frame(self, frame, external_audio_level=None):
        start_time = time.time()
        self.frame_count += 1
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = self.face_detector(gray, 0)
        face_count = len(faces)
        head_res = self.head_pose.estimate_pose(faces, frame)
        if (
            face_count > 0
            and not self.eye_tracker.is_calibrated
            and head_res["status"] == "normal"
        ):
            self.eye_tracker.calibrate(faces, frame)

        #mỗi frame
        #head_res = self.head_pose.estimate_pose(faces, frame)
        blink_res = self.blink_detector.detect(faces, gray)
        mouth_res = self.mouth_tracker.detect(faces, gray)
        eye_res = self.eye_tracker.track(faces, frame)
        if self.audio_detector is not None:
            try:
                audio_res = self.audio_detector.detect()
            except Exception:
                audio_res = {
                    "sound_detected": False,
                    "volume": 0
                }
        else:
            level = float(external_audio_level or 0)
            audio_res = {
                "sound_detected": level > self.WEB_AUDIO_THRESHOLD,
                "volume": round(level, 3)
            }

        #1/5
        if self.frame_count % self.presence_interval == 0 or self.frame_count == 1:
            self.cached_presence = self.presence_monitor.detect(frame)
            self.cached_presence["face_count"] = face_count
            person_count = self.cached_presence.get("person_count", 0)
            if person_count > 0:
                if face_count == 0:
                    self.cached_presence["status"] = "face_not_found"
                elif face_count > 1:
                    self.cached_presence["status"] = "multiple_person"
                elif person_count == 1 and face_count == 1:
                    self.cached_presence["status"] = "normal"
                    
            self.cached_devices = self.device_detector.detect(frame)

        #1/10
        if self.frame_count % self.behavior_interval == 0 or self.frame_count == 1:
            self.cached_behaviors = self.rechang_detector.detect(frame)

        #chuẩn hóa
        normalized_data = {
            "timestamp": time.time(),
            "presence": {
                "status": self.cached_presence.get("status", "normal"),
                "person_count": self.cached_presence.get("person_count", 0),
                "face_count": face_count 
            },
            "head_pose": {
                "status": head_res.get("status", "normal"),
                "yaw": head_res.get("yaw", 0),
                "pitch": head_res.get("pitch", 0),
                "roll": head_res.get("roll", 0)
            },
            "eye_tracking": {
                "status": eye_res.get("status"),
                "gaze": eye_res.get("gaze", "unknown"),
                "avg_diff": eye_res.get("avg_diff", 0)
            },
            "blink": {
                "status": blink_res.get("status", "eyes_open"),
                "ear": blink_res.get("ear", 0),
                "blink_count": blink_res.get("blink_count", 0)
            },
            "mouth": {
                "status": mouth_res.get("status", "normal"),
                "mar": mouth_res.get("mar", 0),
                "speaking": mouth_res.get("speaking", False)
            },
            "audio": {
                "status": "noise_detected" if audio_res.get("sound_detected") else "silent",
                "volume": audio_res.get("volume", 0)
            },
            "devices": [det["label"].lower() for det in self.cached_devices],
            "behaviors": [det["label"].lower() for det in self.cached_behaviors if det["label"].lower() != "normal"],
            "device_details": self.cached_devices,
            "behavior_details": [det for det in self.cached_behaviors if det["label"].lower() != "normal"]
        }
        #luồng logic
        active_alerts = self.temporal_filter.filter(normalized_data)
        risk_report = self.risk_engine.update(active_alerts)
        process_time = time.time() - start_time
        fps = 1.0 / process_time if process_time > 0 else 0
        if self.frame_count > 100000:
            self.frame_count = 1 
        return normalized_data, risk_report, fps

    def release_all(self): #hàm g/phóng pcứng
        if self.audio_detector is not None and hasattr(self.audio_detector, 'release'):
            self.audio_detector.release()