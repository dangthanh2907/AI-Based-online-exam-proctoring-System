from pathlib import Path
import cv2
import dlib
import numpy as np

class HeadPoseEstimator:
    def __init__(self):
        self.shape_predictor = dlib.shape_predictor("ai_core/weights/shape_predictor_68_face_landmarks.dat")
        self.model_points = np.array([
            (0.0, 0.0, 0.0),
            (0.0, -330.0, -65.0),
            (-225.0, 170.0, -135.0),
            (225.0, 170.0, -135.0),
            (-150.0, -150.0, -125.0),
            (150.0, -150.0, -125.0)
        ], dtype=np.float64)
        self.dist_coeffs = np.zeros((4, 1),dtype=np.float64)

    def build_camera_matrix(self,width,height):
        focal_length = width
        center = (width / 2,height / 2)
        return np.array([
            [focal_length, 0, center[0]],
            [0, focal_length, center[1]],
            [0, 0, 1]
        ], dtype=np.float64)

    def normalize_pitch(self, raw_pitch):
        if raw_pitch > 90:
            return raw_pitch - 180
        if raw_pitch < -90:
            return raw_pitch + 180
        return raw_pitch

    def estimate_pose(self,faces,frame):
        if faces is None or len(faces) == 0:
            return {
                "status": "face_not_found",
                "yaw": 0.0,
                "pitch": 0.0,
                "roll": 0.0,
                "face_count": 0,
                "nose_vector": None
            }
        h, w = frame.shape[:2]
        camera_matrix = self.build_camera_matrix(w,h)
        face = faces[0]
        landmarks = self.shape_predictor(frame,face)
        image_points = np.array([
            (landmarks.part(30).x, landmarks.part(30).y),
            (landmarks.part(8).x, landmarks.part(8).y),
            (landmarks.part(36).x, landmarks.part(36).y),
            (landmarks.part(45).x, landmarks.part(45).y),
            (landmarks.part(48).x, landmarks.part(48).y),
            (landmarks.part(54).x, landmarks.part(54).y)
        ], dtype=np.float64)

        success, rotation_vector, translation_vector = cv2.solvePnP(
            self.model_points,
            image_points,
            camera_matrix,
            self.dist_coeffs,
            flags=cv2.SOLVEPNP_ITERATIVE
        )
        if not success:
            return {
                "status": "pose_estimation_failed",
                "yaw": 0.0,
                "pitch": 0.0,
                "roll": 0.0,
                "face_count": len(faces),
                "nose_vector": None
            }
        rotation_matrix, _ = cv2.Rodrigues(rotation_vector)
        angles, _, _, _, _, _ = cv2.RQDecomp3x3(rotation_matrix)
        raw_pitch = float(angles[0])
        raw_yaw = float(angles[1])
        raw_roll = float(angles[2])
        pitch = self.normalize_pitch(raw_pitch)
        yaw = raw_yaw
        roll = raw_roll
        nose_end_point, _ = cv2.projectPoints(
            np.array([(0.0, 0.0, 1000.0)]),
            rotation_vector,
            translation_vector,
            camera_matrix,
            self.dist_coeffs
        )
        p1 = (int(image_points[0][0]),int(image_points[0][1]))
        p2 = (int(nose_end_point[0][0][0]),int(nose_end_point[0][0][1]))

        status = "normal"
        if yaw <= -20:
            status = "head_left"
        elif yaw >= 20:
            status = "head_right"
        elif pitch >= 12:
            status = "head_down"
        elif pitch <= -12:
            status = "head_up"
        return {
            "status": status,
            "yaw": round(yaw, 2),
            "pitch": round(pitch, 2),
            "roll": round(roll, 2),
            "face_count": len(faces),
            "nose_vector": (p1, p2)
        }

#chạy thử
# if __name__ == "__main__":
#     detector = dlib.get_frontal_face_detector()
#     estimator = HeadPoseEstimator()
#     cap = cv2.VideoCapture(0)
#     while True:
#         ret, frame = cap.read()
#         if not ret: break
#         gray = cv2.cvtColor( frame, cv2.COLOR_BGR2GRAY)
#         faces = detector(gray, 0)
#         result = estimator.estimate_pose( faces,frame)
#         color = ((0, 255, 0)
#             if result["status"] == "normal"
#             else (0, 0, 255)
#         )
#         if result["nose_vector"]:
#             cv2.line(frame,result["nose_vector"][0],result["nose_vector"][1],(255, 0, 0),2)
#         cv2.putText(frame,f"Status: {result['status']}",(20, 40),cv2.FONT_HERSHEY_SIMPLEX,0.7,color,2)
#         cv2.putText(frame,f"Yaw: {result['yaw']}",(20, 80),cv2.FONT_HERSHEY_SIMPLEX,0.7,color,2)
#         cv2.putText(frame,f"Pitch: {result['pitch']}",(20, 120),cv2.FONT_HERSHEY_SIMPLEX,0.7,color,2)
#         cv2.imshow("Head Pose Estimation",frame)
#         key = cv2.waitKey(1) & 0xFF
#         if key == 27 or key == ord("q"): break
#     cap.release()
#     cv2.destroyAllWindows()