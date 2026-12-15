from ai_core.paths import load_yolo
from ultralytics import YOLO
from pathlib import Path
import cv2

class RechangDetector:
    def __init__(self):
        self.model = load_yolo("behavior_detector.onnx")

    def detect(self, frame):
        detections = []
        results = self.model(frame, verbose=False)

        for result in results:
            for box in result.boxes:
                conf = float(box.conf[0])
                if conf < 0.50:
                    continue

                cls_id = int(box.cls[0])
                label = result.names[cls_id]
                x1, y1, x2, y2 = map(int, box.xyxy[0])

                detections.append({
                    "label": label,
                    "confidence": conf,
                    "bbox": [x1, y1, x2, y2]
                })
        return detections

#chạy thử
# if __name__ == "__main__":
#     detector = RechangDetector()
#     cap = cv2.VideoCapture(0)
#     while True:
#         ret, frame = cap.read()
#         if not ret: break
#         detections = detector.detect(frame)
#         for det in detections:
#             x1, y1, x2, y2 = det["bbox"]
#             label = det["label"]
#             conf = det["confidence"]
#             label_lower = label.lower()
#             if "cheating" in label_lower:
#                 color = (0, 0, 255)      # đỏ
#             elif "mobile" in label_lower:
#                 color = (0, 165, 255)    # cam
#             else:
#                 color = (0, 255, 0)      # xanh
#             cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
#             cv2.putText(frame,f"{label} {conf:.2f}",(x1, y1 - 10),cv2.FONT_HERSHEY_SIMPLEX,0.6,color,2)
#         cv2.imshow("Behavior Detector", frame)
#         key = cv2.waitKey(1) & 0xFF
#         if key == ord('q') or key == 27:
#             break
#     cap.release()
#     cv2.destroyAllWindows()