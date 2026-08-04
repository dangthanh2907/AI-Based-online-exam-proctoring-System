import time

class TemporalFilter:
    def __init__(self):
        print("[INIT] Loading Temporal Filter...")
        self.THRESHOLDS = {
            "no_person": 3.0,
            "face_not_found": 2.0,
            "multiple_person": 1.5,   
            "person_face_mismatch": 1.5, #khi k quét đc mặt
            # Webcam co dao dong landmark nhe du nguoi dung ngoi yen. Cac
            # dau hieu khuon mat can keo dai de khong tao bao cao sai.
            "head_pose": 4.0,
            "gaze": 5.0,
            "mouth": 4.0,
            "audio": 2.0,
            "devices": 1.5,
            "behaviors": 1.5
        }
        self.start_times = {}
        self.active_devices = {}
        self.active_behaviors = {}
        #chống spam trùng alert liên tục
        self.device_alerted = set()
        self.behavior_alerted = set()

    def _check_duration(self, key, is_violating, threshold_key=None):
        if threshold_key is None:
            threshold_key = key
        current_time = time.time()
        if is_violating:
            if key not in self.start_times:
                self.start_times[key] = current_time
            elapsed = current_time - self.start_times[key]
            if elapsed >= self.THRESHOLDS[threshold_key]:
                return True
        else:
            if key in self.start_times:
                del self.start_times[key]
        return False

    def filter(self, raw_data):
        alerts = []
        current_time = time.time()
        presence = raw_data.get("presence", {})
        p_status = presence.get("status", "normal")
        person_count = presence.get("person_count", 0)
        face_count = presence.get("face_count", 0)
        is_no_person = (p_status == "no_person")
        is_face_missing = (p_status == "face_not_found")
        is_multi_person = (p_status == "multiple_person")
        #ảnh/ lưng giấu mặt
        is_person_face_mismatch = (person_count > face_count and person_count > 0)
        if self._check_duration("no_person", is_no_person):
            alerts.append({
                "type": "PRESENCE",
                "status": "no_person",
                "msg": "K co thi sinh truoc camera"
            })

        if self._check_duration("face_not_found", is_face_missing):
            alerts.append({
                "type": "PRESENCE",
                "status": "face_not_found",
                "msg": "K thay khuon mat thi sinh"
            })

        if self._check_duration("multiple_person", is_multi_person):
            alerts.append({
                "type": "PRESENCE",
                "status": "multiple_person",
                "msg": "Co nhieu nguoi"
            })

        if self._check_duration("person_face_mismatch", is_person_face_mismatch):
            alerts.append({
                "type": "PRESENCE",
                "status": "person_face_mismatch",
                "msg": f"YOLO thay {person_count} ng nhung chi thay {face_count} khuon mat"
            })

        head = raw_data.get("head_pose", {})
        head_status = head.get("status", "normal")
        is_head_violating = head_status in ["head_left", "head_right", "head_up", "head_down"]
        if self._check_duration("head_pose", is_head_violating):
            alerts.append({
                "type": "FACIAL",
                "status": head_status,
                "msg": f"Quay dau lien tuc ({head_status})"
            })

        eye = raw_data.get("eye_tracking", {})
        gaze = eye.get("gaze", "center")
        is_gaze_violating = gaze in ["look_left", "look_right"]
        if self._check_duration("gaze", is_gaze_violating):
            alerts.append({
                "type": "FACIAL",
                "status": gaze,
                "msg": f"Liec mat lien tuc ({gaze})"
            })

        mouth = raw_data.get("mouth", {})
        mouth_status = mouth.get("status", "normal")
        is_mouth_violating = mouth_status in ["speaking", "mouth_open_long"]
        if self._check_duration("mouth", is_mouth_violating):
            alerts.append({
                "type": "FACIAL",
                "status": mouth_status,
                "msg": "Mieng bat thuong"
            })

        audio = raw_data.get("audio", {})
        is_audio_violating = audio.get("status") in {"sound_detected","noise_detected"}
        if self._check_duration("audio", is_audio_violating):
            alerts.append({
                "type": "AUDIO",
                "status": "noise_detected",
                "msg": f"Tap am lien tuc (Vol={audio.get('volume', 0)})"
            })

        detected_devices = raw_data.get("devices", [])
        for device in detected_devices:
            if device not in self.active_devices:
                self.active_devices[device] = current_time
                if device in {"cell phone", "mobile", "mobile phone", "phone", "smartphone"}:
                    alerts.append({
                        "type": "DEVICE",
                        "status": device,
                        "msg": "Phat hien dien thoai trong khung hinh"
                    })
                    self.device_alerted.add(device)
            elif (current_time - self.active_devices[device] >= self.THRESHOLDS["devices"] 
                  and device not in self.device_alerted):
                alerts.append({
                    "type": "DEVICE",
                    "status": device,
                    "msg": f"Phat hien vat cam: {device}"
                })
                self.device_alerted.add(device)

        for device in list(self.active_devices.keys()):
            if device not in detected_devices:
                del self.active_devices[device]
                self.device_alerted.discard(device)

        detected_behaviors = raw_data.get("behaviors", [])
        for behavior in detected_behaviors:
            if behavior not in self.active_behaviors:
                self.active_behaviors[behavior] = current_time
                if behavior == "mobile":
                    alerts.append({
                        "type": "BEHAVIOR",
                        "status": "mobile",
                        "msg": "Phat hien su dung dien thoai"
                    })
                    self.behavior_alerted.add(behavior)
            elif (current_time - self.active_behaviors[behavior] >= self.THRESHOLDS["behaviors"] 
                  and behavior not in self.behavior_alerted):
                alerts.append({
                    "type": "BEHAVIOR",
                    "status": behavior,
                    "msg": f"Hanh vi bat thuong: {behavior}"
                })
                self.behavior_alerted.add(behavior)

        for behavior in list(self.active_behaviors.keys()):
            if behavior not in detected_behaviors:
                del self.active_behaviors[behavior]
                self.behavior_alerted.discard(behavior)

        return alerts
