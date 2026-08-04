from pathlib import Path
from math import hypot
import time
import cv2
import dlib

class BlinkDetector:
    def __init__(self):
        self.shape_predictor = dlib.shape_predictor("ai_core/weights/shape_predictor_68_face_landmarks.dat")
        self.EAR_THRESHOLD = 0.21
        self.CONSEC_FRAMES = 3
        self.DROWSY_FRAMES = 75 #~2s
        self.closed_frames = 0
        self.blink_count = 0
        self.last_blink_time = time.time() #chg ảnh tĩnh

    def distance(self, p1, p2):
        return hypot(p1[0] - p2[0], p1[1] - p2[1])

    def eye_aspect_ratio(self, eye_points):
        vertical_1 = self.distance(eye_points[1], eye_points[5])
        vertical_2 = self.distance(eye_points[2], eye_points[4])
        horizontal = self.distance(eye_points[0], eye_points[3])
        if horizontal == 0:
            return 0.0
        return (vertical_1 + vertical_2) / (2.0 * horizontal)

    def detect(self, faces, gray_frame):
        face_count = len(faces) 
        if face_count == 0:
            self.closed_frames = 0
            return {
                "status": "face_not_found",
                "ear": 0.0,
                "blink_count": self.blink_count,
                "blink_detected": False,
                "eyes_closed": False,
                "drowsy": False,
                "face_count": face_count,
                "seconds_since_last_blink": round(time.time() - self.last_blink_time, 2)
            }
        face = faces[0]
        landmarks = self.shape_predictor(gray_frame, face)
        left_eye = [(landmarks.part(i).x, landmarks.part(i).y) for i in range(36, 42)]
        right_eye = [(landmarks.part(i).x, landmarks.part(i).y) for i in range(42, 48)]
        left_ear = self.eye_aspect_ratio(left_eye)
        right_ear = self.eye_aspect_ratio(right_eye)
        ear = (left_ear + right_ear) / 2.0
        blink_detected = False

        eyes_closed_state = ear < self.EAR_THRESHOLD
        if eyes_closed_state:
            self.closed_frames += 1
        else:
            if self.closed_frames >= self.CONSEC_FRAMES:
                self.blink_count += 1
                blink_detected = True
                self.last_blink_time = time.time() 

            self.closed_frames = 0
        drowsy = self.closed_frames >= self.DROWSY_FRAMES

        status = "eyes_open"
        if eyes_closed_state:
            status = "eyes_closed"
        if drowsy:
            status = "drowsy"

        return {
            "status": status,
            "ear": round(ear, 3),
            "blink_count": self.blink_count,
            "blink_detected": blink_detected,
            "eyes_closed": eyes_closed_state,
            "drowsy": drowsy,
            "face_count": face_count,
            "seconds_since_last_blink": round(time.time() - self.last_blink_time, 2) 
        }

#chạy thử
# if __name__ == "__main__":
#     detector = dlib.get_frontal_face_detector()
#     blink_detector = BlinkDetector()
#     cap = cv2.VideoCapture(0)
#     while True:
#         ret, frame = cap.read()
#         if not ret: break
#         gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
#         faces = detector(gray, 0)
#         result = blink_detector.detect(faces, gray)
#         for face in faces:
#             cv2.rectangle(frame, (face.left(), face.top()), (face.right(), face.bottom()), (255, 0, 0), 2)
#         if result["drowsy"]:
#             color = (0, 0, 255)       # Đỏ
#         elif result["eyes_closed"]:
#             color = (0, 165, 255)     # Cam
#         else:
#             color = (0, 255, 0)       # Xanh 
#         cv2.putText(frame, f"STATUS: {result['status'].upper()}", (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
#         cv2.putText(frame, f"EAR: {result['ear']}", (20, 75), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
#         cv2.putText(frame, f"Blinks: {result['blink_count']}", (20, 110), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
#         cv2.putText(frame, f"Last Blink: {result['seconds_since_last_blink']}s ago", (20, 145), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
#         cv2.imshow("Blink Detection", frame)
#         key = cv2.waitKey(1) & 0xFF
#         if key == 27 or key == ord("q"):
#             break
#     cap.release()
#     cv2.destroyAllWindows()