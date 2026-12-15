from ai_core.paths import load_yolo
from ultralytics import YOLO
import dlib
import cv2
from pathlib import Path

class PresenceMonitor:
    def __init__(self):
        self.person_model = load_yolo("yolo11s.onnx")
        self.face_detector = dlib.get_frontal_face_detector()

    def detect(self, frame):
        result = {
            "person_count": 0,
            "face_count": 0,
            "status": "normal",
            "persons": [],
            "faces": []
        }

        #person
        yolo_results = self.person_model(frame, verbose=False)
        persons = []

        for r in yolo_results:
            for box in r.boxes:
                cls_id = int(box.cls[0])
                label = r.names[cls_id]
                conf = float(box.conf[0])

                if label != "person" or conf < 0.50:
                    continue

                x1, y1, x2, y2 = map(int, box.xyxy[0])
                persons.append({
                    "bbox": [x1, y1, x2, y2],
                    "confidence": conf
                })
        result["persons"] = persons
        result["person_count"] = len(persons)

        #face
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = self.face_detector(gray, 0)
        result["face_count"] = len(faces)
        result["faces"] = faces

        #check
        person_count = result["person_count"]
        face_count = result["face_count"]

        if person_count == 0:
            result["status"] = "no_person" #k có ai --> cảnh báo nặng
        elif person_count > 1:
            result["status"] = "multiple_person" # >2 ng
        elif face_count > 1:
            result["status"] = "multiple_person" # >2 ng
        elif person_count == 1 and face_count == 0:
            result["status"] = "face_not_found" #có ng nhưng k có mặt --> cảnh báo nhẹ (nặng nếu nhiều lần)
        else:
            result["status"] = "normal" #ok

        return result

#chạy thử
# if __name__ == "__main__":
#     monitor = PresenceMonitor()
#     cap = cv2.VideoCapture(0)
#     while True:
#         ret, frame = cap.read()
#         if not ret:
#             break
#         result = monitor.detect(frame)
#         status = result["status"]
#         if status == "normal":
#             status_color = (0, 255, 0)   # Xanh
#         elif status == "face_not_found":
#             status_color = (0, 165, 255) # Cam 
#         else:
#             status_color = (0, 0, 255)   # Đỏ 
#         for person in result["persons"]:
#             x1, y1, x2, y2 = person["bbox"]
#             cv2.rectangle(frame, (x1, y1), (x2, y2), (255, 0, 0), 2)
#             cv2.putText(frame, "Person", (x1, y1 - 10),cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 0), 2)
#         for face in result["faces"]:
#             cv2.rectangle(frame,(face.left(), face.top()),(face.right(), face.bottom()),(0, 255, 0),2)
#         cv2.putText(frame, f"Persons: {result['person_count']}", (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 0, 0), 2)
#         cv2.putText(frame, f"Faces: {result['face_count']}", (20, 80), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
#         cv2.putText(frame, status, (20, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.8, status_color, 2)
#         cv2.imshow("Presence Monitor", frame)
#         key = cv2.waitKey(1) & 0xFF
#         if key == 27 or key == ord('q'):
#             break
#     cap.release()
#     cv2.destroyAllWindows()