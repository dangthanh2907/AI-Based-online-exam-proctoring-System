import cv2
import time
from ai_core.pipeline import ProctoringPipeline

def draw_border(frame, color, thickness=8):
    h, w = frame.shape[:2]
    cv2.rectangle(frame,(0, 0),(w - 1, h - 1),color,thickness)

def main():
    pipeline = ProctoringPipeline()
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("[ERROR] Không mở được webcam")
        return
    print("[SUCCESS]  Nhấn 'Q' để tắt")

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                print("[WARNING] Không thể đọc dữ liệu từ webcam")
                break
            h, w = frame.shape[:2]
            normalized_data, risk_report, fps = pipeline.process_frame(frame)
            risk_score = risk_report.get("risk_score", 0.0)
            risk_level = risk_report.get("risk_level", "NORMAL")
            if risk_level == "RED":
                border_color = (0, 0, 255)       # Đỏ
            elif risk_level == "WARNING":
                border_color = (0, 165, 255)     # Cam
            elif risk_level == "CAUTION":
                border_color = (0, 255, 255)     # Vàng
            else:
                border_color = (0, 255, 0)       # Xanh

            draw_border(frame, border_color, thickness=10)
            cv2.putText(frame,f"FPS: {int(fps)}",(25, 40),cv2.FONT_HERSHEY_SIMPLEX,0.6,(255, 255, 255),1,cv2.LINE_AA)
            cv2.putText(frame,f"RISK SCORE: {risk_score}",(25, 75),cv2.FONT_HERSHEY_SIMPLEX, 0.7, border_color,2,cv2.LINE_AA)
            cv2.putText(frame,f"LEVEL: {risk_level}",(25, 110),cv2.FONT_HERSHEY_SIMPLEX, 0.7, border_color, 2, cv2.LINE_AA)
            cv2.putText(frame,f"Presence: {normalized_data['presence']['status']}",(25, 145),cv2.FONT_HERSHEY_SIMPLEX,0.5,(200, 200, 200),1,cv2.LINE_AA)
            cv2.putText( frame,f"Head: {normalized_data['head_pose']['status']}",(25, 170),cv2.FONT_HERSHEY_SIMPLEX,0.5,(200, 200, 200),1, cv2.LINE_AA)
            cv2.putText(frame,f"Eye: {normalized_data['eye_tracking']['gaze']}",(25, 195),cv2.FONT_HERSHEY_SIMPLEX,0.5,(200, 200, 200),1,cv2.LINE_AA)
            cv2.putText( frame,f"Mouth: {normalized_data['mouth']['status']}",(25, 220),cv2.FONT_HERSHEY_SIMPLEX,0.5,(200, 200, 200), 1, cv2.LINE_AA)
            cv2.putText(frame,f"Audio: {normalized_data['audio']['status']}",(25, 245),cv2.FONT_HERSHEY_SIMPLEX,0.5,(200, 200, 200), 1, cv2.LINE_AA)
            devices = normalized_data.get("devices", [])
            if devices:
                device_text = f"Device: {', '.join(devices)}"
                device_color = (0, 255, 255) # Màu vàng cảnh báo trực quan
            else:
                device_text = "Device: none"
                device_color = (200, 200, 200)
            cv2.putText(frame,device_text,(25, 270),cv2.FONT_HERSHEY_SIMPLEX, 0.5,device_color,1,cv2.LINE_AA)

            alerts = risk_report.get("alerts", [])
            if alerts:
                y_start = h - 25 - (len(alerts) * 25)
                cv2.rectangle(frame, (12, y_start - 25), (420, h - 12), (0, 0, 0), -1)
                cv2.putText(frame, "ACTIVE VIOLATIONS:",(25, y_start),cv2.FONT_HERSHEY_SIMPLEX,0.55,(255, 255, 255),1,cv2.LINE_AA)

                for alert in alerts:
                    y_start += 25
                    display_msg = alert.get("msg", alert.get("status", "Unknown"))
                    cv2.putText(frame, f"[!] {display_msg}",(35, y_start),cv2.FONT_HERSHEY_SIMPLEX,0.5,(0, 0, 255), 1, cv2.LINE_AA)

            cv2.imshow("Online Exam Proctoring System", frame)
            key = cv2.waitKey(1)
            if key == 27 or key == ord("q"): break
    finally:
        cap.release()
        pipeline.release_all()
        cv2.destroyAllWindows()
        print("[FINISHED] Đã giải phóng toàn bộ camera, luồng âm thanh và đóng ứng dụng")

if __name__ == "__main__":
    main()