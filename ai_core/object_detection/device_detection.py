from ultralytics import YOLO
import cv2
from pathlib import Path

class DeviceDetector:
    def __init__(self):
        # Model calculator
        self.calculator_model = YOLO("ai_core/weights/calculator_detector.onnx", task="detect")
        # Model COCO
        self.general_model = YOLO("ai_core/weights/yolo11s.onnx", task="detect")

        self.target_objects = [
            "cell phone", "book", "laptop", "keyboard", "mouse"
        ]

    def calculate_iou(self, boxA, boxB):
        xA = max(boxA[0], boxB[0]) 
        yA = max(boxA[1], boxB[1]) 
        xB = min(boxA[2], boxB[2]) 
        yB = min(boxA[3], boxB[3]) 
        
        inter_area = max(0, xB - xA) * max(0, yB - yA) 
        areaA = ((boxA[2] - boxA[0]) * (boxA[3] - boxA[1])) 
        areaB = ((boxB[2] - boxB[0]) * (boxB[3] - boxB[1])) 
        
        union = areaA + areaB - inter_area 
        if union <= 0: 
            return 0 
        return inter_area / union

    def detect(self, frame):
        detections = []
        calculator_boxes = []

        #quét casio
        calc_results = self.calculator_model(frame, verbose=False)

        for result in calc_results:
            for box in result.boxes:
                conf = float(box.conf[0])
                if conf < 0.5:
                    continue
                x1, y1, x2, y2 = map(int, box.xyxy[0])

                current_box = [x1, y1, x2, y2] 
                calculator_boxes.append(current_box)

                detections.append({
                    "label": "calculator",
                    "confidence": conf,
                    "bbox": current_box
                })

        #quét khác
        general_results = self.general_model(frame, verbose=False)

        for result in general_results:
            for box in result.boxes:
                cls_id = int(box.cls[0])
                label = result.names[cls_id]
                if label not in self.target_objects:
                    continue

                conf = float(box.conf[0])
                if conf < 0.5:
                    continue
                x1, y1, x2, y2 = map(int, box.xyxy[0])

                current_box = [x1, y1, x2, y2] 
                overlap_with_calculator = False

                for calc_box in calculator_boxes:
                    iou = self.calculate_iou(current_box, calc_box)
                    if iou > 0.40:
                        overlap_with_calculator = True
                        break
                
                if overlap_with_calculator:
                    continue

                detections.append({
                    "label": label,
                    "confidence": conf,
                    "bbox": current_box
                })

        return detections
    
#chạy thử
# if __name__ == "__main__":
#     detector = DeviceDetector()
#     cap = cv2.VideoCapture(0)
#     while True:
#         ret, frame = cap.read()
#         if not ret: break
#         detections = detector.detect(frame)
#         for det in detections:
#             x1, y1, x2, y2 = det["bbox"]
#             label = det["label"]
#             conf = det["confidence"]
#             if label in ["calculator", "keyboard", "mouse"]:
#                 color = (0, 255, 0)      #xanh
#             elif label in ["cell phone", "book", "laptop"]:
#                 color = (0, 0, 255)      #đỏ
#             else: 
#                 color = (0, 255, 255)    #vàng
#             cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
#             cv2.putText(frame,f"{label} {conf:.2f}",(x1, y1 - 10),cv2.FONT_HERSHEY_SIMPLEX,0.6,color,2)
#         cv2.imshow("Detector", frame)
#         if cv2.waitKey(1) & 0xFF == ord('q'):
#             break
#     cap.release()
#     cv2.destroyAllWindows()
    