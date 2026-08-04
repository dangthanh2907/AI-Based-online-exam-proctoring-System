import time

class RiskEngine:
    def __init__(self):
        print("[INIT] Loading Risk Engine...")
        self.SCORES = {
            # Presence
            "no_person": 80, 
            "face_not_found": 30,
            "multiple_person": 80,
            "person_face_mismatch": 60,
            # Head pose
            "head_left": 15,
            "head_right": 15,
            "head_up": 10,
            "head_down": 20,
            # Eye
            "look_left": 10,
            "look_right": 10,
            # Mouth
            "speaking": 25,
            "mouth_open_long": 10,
            # Audio
            "noise_detected": 15,
            # Devices
            "calculator": 0,
            "cell phone": 100,
            "book": 100,
            "laptop": 100,
            # Behaviors
            "mobile": 100,
            "cheating": 20 #test chưa ok lắm nên score thấp
        }
        self.current_score = 0
        self.last_update = time.time()
        self.DECAY_PER_SECOND = 3
        self.active_violations = set()

    def _apply_decay(self):
        now = time.time()
        elapsed = now - self.last_update
        decay = elapsed * self.DECAY_PER_SECOND
        self.current_score = max(0,self.current_score - decay)
        self.last_update = now

    def update(self, alerts):
        self._apply_decay()
        current_frame_statuses = set()
        for alert in alerts:
            status = alert["status"]
            current_frame_statuses.add(status)
            if status not in self.active_violations:
                self.current_score += self.SCORES.get(status, 0)
                self.active_violations.add(status)#thêm
        
        self.active_violations = current_frame_statuses#thêm
        self.current_score = min(1000,self.current_score)
        level = self.get_risk_level()
        return {
            "risk_score": round(self.current_score, 1),
            "risk_level": level,
            "alerts": alerts,
            "active_violations": list(self.active_violations),
            "timestamp": time.time()
        }

    def get_risk_level(self):
        score = self.current_score
        if score >= 80:
            return "RED"
        if score >= 50:
            return "WARNING"
        if score >= 20:
            return "CAUTION"
        return "NORMAL"

    def reset(self):
        self.current_score = 0
        self.last_update = time.time()
        self.active_violations.clear()