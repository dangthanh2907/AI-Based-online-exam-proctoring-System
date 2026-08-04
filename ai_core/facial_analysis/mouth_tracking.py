from math import hypot
from collections import deque
import cv2
import dlib

class MouthTracker:
    def __init__(self):
        self.shape_predictor = dlib.shape_predictor("ai_core/weights/shape_predictor_68_face_landmarks.dat")
        self.MAR_THRESHOLD = 0.27         
        self.MAX_OPEN_FRAMES = 90      
        self.MAR_HISTORY_SIZE = 30
        self.SPEAKING_VARIATION_THRESHOLD = 0.08
        self.SPEAKING_CONSEC_FRAMES = 15  
        self.mouth_open_frames = 0
        self.mar_history = deque(maxlen=self.MAR_HISTORY_SIZE)
        self.speaking_frames_counter = 0 

    def distance(self, p1, p2):
        return hypot(p1[0] - p2[0], p1[1] - p2[1])

    def mouth_aspect_ratio(self, mouth_points):
        vertical_1 = self.distance(mouth_points[1], mouth_points[7])
        vertical_2 = self.distance(mouth_points[3], mouth_points[5])
        horizontal = self.distance(mouth_points[0], mouth_points[4])
        if horizontal == 0:
            return 0.0
        return (vertical_1 + vertical_2) / (2.0 * horizontal)

    def detect(self, faces, gray_frame):
        face_count = len(faces)
        if face_count == 0:
            self.mouth_open_frames = 0
            self.speaking_frames_counter = 0
            self.mar_history.clear()
            return {
                "status": "face_not_found",
                "mar": 0.0,
                "mar_range": 0.0,
                "mouth_open": False,
                "mouth_open_long": False,
                "speaking": False,
                "mouth_open_frames": 0,
                "face_count": 0
            }
        face = faces[0]
        landmarks = self.shape_predictor(gray_frame, face)
        mouth_points = [
            (landmarks.part(i).x, landmarks.part(i).y)
            for i in range(60, 68)
        ]
        mar = self.mouth_aspect_ratio(mouth_points)
        self.mar_history.append(mar)

        is_mouth_open = mar >= self.MAR_THRESHOLD

        if is_mouth_open:
            self.mouth_open_frames += 1
        else:
            self.mouth_open_frames = 0

        mouth_open_long = self.mouth_open_frames >= self.MAX_OPEN_FRAMES
        mar_range = 0.0
        is_speaking = False

        if len(self.mar_history) >= 15:
            mar_range = max(self.mar_history) - min(self.mar_history)

            #new
            recent_history = list(self.mar_history)[-5:]
            recent_range = max(recent_history) - min(recent_history)
            is_static_position = recent_range < 0.03


            if mar_range >= self.SPEAKING_VARIATION_THRESHOLD and not is_static_position:#sửa
                self.speaking_frames_counter = min(self.MAR_HISTORY_SIZE, self.speaking_frames_counter + 1) 
            else:
                self.speaking_frames_counter = max(0, self.speaking_frames_counter - 3)

        if self.speaking_frames_counter >= self.SPEAKING_CONSEC_FRAMES:
            is_speaking = True

        status = "normal"
        if mouth_open_long:
            status = "mouth_open_long"  
        elif is_speaking:
            status = "speaking"         
        elif is_mouth_open:
            status = "mouth_open"      
        else:
            status = "normal"

        return {
            "status": status,
            "mar": round(mar, 3),
            "mar_range": round(mar_range, 3),
            "mouth_open": is_mouth_open,
            "mouth_open_long": mouth_open_long,
            "speaking": is_speaking,
            "mouth_open_frames": self.mouth_open_frames,
            "face_count": face_count,
            "mouth_points": mouth_points
        }

# chạy thử
# if __name__ == "__main__":
#     detector = dlib.get_frontal_face_detector()
#     mouth_tracker = MouthTracker()
#     cap = cv2.VideoCapture(0)
#     while True:
#         ret, frame = cap.read()
#         if not ret:break
#         gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
#         faces = detector(gray, 0)
#         result = mouth_tracker.detect(faces, gray)
#         for face in faces:
#             cv2.rectangle(frame, (face.left(), face.top()), (face.right(), face.bottom()), (255, 0, 0), 2)
#         if "mouth_points" in result:
#             for point in result["mouth_points"]:
#                 cv2.circle(frame, point, 2, (0, 255, 255), -1)
#         if result["status"] == "speaking":
#             color = (0, 0, 255)       # Đỏ 
#         elif result["status"] == "mouth_open_long":
#             color = (0, 165, 255)     # Cam
#         elif result["status"] == "mouth_open":
#             color = (0, 255, 255)     # Vàng
#         else:
#             color = (0, 255, 0)       # Xanh
#         cv2.putText(frame, f"STATUS: {result['status'].upper()}", (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
#         cv2.putText(frame, f"MAR: {result['mar']}", (20, 80), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
#         cv2.putText(frame, f"MAR Range: {result['mar_range']}", (20, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
#         cv2.putText(frame, f"Speaking Counter: {mouth_tracker.speaking_frames_counter}/{mouth_tracker.SPEAKING_CONSEC_FRAMES}", (20, 160), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
#         cv2.putText(frame, f"Open Frames: {result['mouth_open_frames']}", (20, 200), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
#         cv2.imshow("Mouth Tracking", frame)
#         key = cv2.waitKey(1) & 0xFF
#         if key == 27 or key == ord("q"):
#             break
#     cap.release()
#     cv2.destroyAllWindows()