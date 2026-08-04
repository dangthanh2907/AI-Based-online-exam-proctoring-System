from pathlib import Path
from collections import deque
import cv2
import dlib
import numpy as np

class EyeTracker:
    def __init__(self):
        self.predictor = dlib.shape_predictor("ai_core/weights/shape_predictor_68_face_landmarks.dat")
        self.calibrated_left_ratio = 0.5
        self.calibrated_right_ratio = 0.5
        self.is_calibrated = False
        self.horizontal_threshold = 0.15
        self.history = deque(maxlen=5)

    def extract_eye_region(self,frame,landmarks,points):
        eye_points = np.array([
                (landmarks.part(p).x, landmarks.part(p).y) for p in points
            ], dtype=np.int32
        )
        x, y, w, h = cv2.boundingRect(eye_points)
        margin = 2
        x = max(0, x - margin)
        y = max(0, y - margin)
        eye = frame[y:y+h+margin,x:x+w+margin]
        return eye

    def estimate_gaze_ratio(self,eye_roi):
        if eye_roi.size == 0: return None
        gray = cv2.cvtColor(eye_roi,cv2.COLOR_BGR2GRAY)
        gray = cv2.GaussianBlur( gray, (5, 5), 0)
        _, thresh = cv2.threshold(gray,0,255,cv2.THRESH_BINARY_INV+ cv2.THRESH_OTSU)
        contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        if len(contours) == 0: return None
        largest = max(contours, key=cv2.contourArea)
        M = cv2.moments(largest)
        if M["m00"] == 0: return None
        cx = int( M["m10"] / M["m00"])
        width = eye_roi.shape[1]
        return cx / width

    def calibrate(self,faces,frame):
        if len(faces) == 0: return False
        face = faces[0]
        landmarks = self.predictor(frame,face)
        left_eye = self.extract_eye_region(frame, landmarks,[36, 37, 38, 39, 40, 41])
        right_eye = self.extract_eye_region(frame, landmarks, [42, 43, 44, 45, 46, 47])
        left_ratio = self.estimate_gaze_ratio(left_eye)
        right_ratio = self.estimate_gaze_ratio( right_eye)

        if (left_ratio is None or right_ratio is None): return False
        self.calibrated_left_ratio = left_ratio
        self.calibrated_right_ratio = right_ratio
        self.is_calibrated = True
        print(f"[INFO] Calibration completed "f"(L={left_ratio:.3f}, "f"R={right_ratio:.3f})")
        return True

    def track(self,faces,frame):
        if len(faces) == 0:
            return {
                "status": "face_not_found",
                "gaze": "unknown",
                "avg_diff": 0.0
            }
        face = faces[0]
        landmarks = self.predictor(frame,face)
        left_eye = self.extract_eye_region(frame,landmarks,[36, 37, 38, 39, 40, 41])
        right_eye = self.extract_eye_region(frame, landmarks, [42, 43, 44, 45, 46, 47])
        left_ratio = self.estimate_gaze_ratio(left_eye)
        right_ratio = self.estimate_gaze_ratio(right_eye)

        if (left_ratio is None or right_ratio is None):
            return {
                "status": "tracking_failed",
                "gaze": "unknown",
                "avg_diff": 0.0
            }
        
        if not self.is_calibrated:
            return {
                "status": "need_calibration",
                "gaze": "unknown",
                "avg_diff": 0.0
            }

        left_diff = (left_ratio- self.calibrated_left_ratio )
        right_diff = (right_ratio - self.calibrated_right_ratio)
        avg_diff = ( left_diff + right_diff) / 2.0

        self.history.append(avg_diff)
        avg_diff = float(np.mean(self.history))
        gaze = "center"
        if avg_diff > self.horizontal_threshold:
            gaze = "look_left"
        elif avg_diff < -self.horizontal_threshold:
            gaze = "look_right"
        return {
            "status": "ok",
            "gaze": gaze,
            "avg_diff": round(avg_diff, 3),
            "left_ratio": round(left_ratio, 3),
            "right_ratio": round(right_ratio, 3)
        }

# chạy thử
# if __name__ == "__main__":
#     detector = dlib.get_frontal_face_detector()
#     tracker = EyeTracker()
#     cap = cv2.VideoCapture(0)
#     print("ấn SPACE --> CALIBRATE")
#     while True:
#         ret, frame = cap.read()
#         if not ret: break
#         gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
#         faces = detector(gray, 0)
#         result = tracker.track(faces, frame)
#         if result["status"] == "need_calibration":
#             color = (0, 165, 255) # Màu cam
#             text = "PRESS SPACE TO CALIBRATE"
#             diff_text = "Diff: N/A"
#         elif result["status"] == "face_not_found":
#             color = (0, 0, 255) # Màu đỏ
#             text = "FACE NOT FOUND"
#             diff_text = "Diff: N/A"
#         elif result["status"] == "tracking_failed":
#             color = (0, 0, 255)
#             text = "TRACKING FAILED"
#             diff_text = "Diff: N/A"
#         else:
#             if result["gaze"] == "center":
#                 color = (0, 255, 0) # Xanh
#             else:
#                 color = (0, 0, 255) # Đỏ
#             text = result["gaze"].upper()
#             diff_text = f"Smoothed Diff: {result['avg_diff']}"
#         cv2.putText(frame, text, (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
#         cv2.putText(frame, diff_text, (20, 80), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
#         cv2.imshow("Advanced Eye Tracker (Moving Average)", frame)
#         key = cv2.waitKey(1) & 0xFF
#         if key == 32:  # ấn Spacebar
#             tracker.calibrate(faces, frame)
#         if key == 27 or key == ord("q"):
#             break
#     cap.release()
#     cv2.destroyAllWindows()