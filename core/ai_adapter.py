import threading

_pipes = {}
_lock = threading.Lock()
MAP={"no_person":"NO_PERSON","face_not_found":"FACE_MISSING","multiple_person":"MULTIPLE_PERSON","person_face_mismatch":"FACE_MISSING","head_left":"HEAD_TURN","head_right":"HEAD_TURN","head_up":"HEAD_TURN","head_down":"HEAD_TURN","look_left":"LOOK_AWAY","look_right":"LOOK_AWAY","speaking":"SPEAKING","mouth_open_long":"SPEAKING","noise_detected":"NOISE","cell phone":"PHONE","book":"BOOK","laptop":"LAPTOP","mobile":"PHONE","cheating":"OTHER"}
def _confidence_for(status, data):
    aliases = {
        "cell phone": {"cell phone", "phone", "smartphone", "mobile phone"},
        "mobile": {"mobile"},
        "book": {"book"},
        "laptop": {"laptop"},
    }
    wanted = aliases.get(status, {status})
    details = data.get("device_details", []) + data.get("behavior_details", [])
    matches = [float(item.get("confidence", 0)) for item in details if item.get("label") in wanted]
    return max(matches, default=0.8)


def analyze(session_id,blob,audio=0):
    try:
        import cv2,numpy as np
        from ai_core.pipeline import ProctoringPipeline
    except Exception as e:return {"available":False,"error":str(e),"events":[],"face":False}
    with _lock:
        if session_id not in _pipes:
            _pipes[session_id]=ProctoringPipeline(enable_server_audio=False, web_mode=True)
        pipe=_pipes[session_id]
    frame=cv2.imdecode(np.frombuffer(blob,dtype=np.uint8),cv2.IMREAD_COLOR)
    if frame is None:return {"available":True,"events":[],"face":False}
    data,report,fps=pipe.process_frame(frame,external_audio_level=audio); events=[]
    for alert in report.get("alerts",[]):
        status = str(alert.get("status","")).lower()
        kind=MAP.get(status)
        if kind:
            events.append({
                "kind":kind,
                "description":alert.get("msg",kind),
                "confidence":_confidence_for(status, data),
                "raw":alert,
            })
    detections = data.get("device_details", []) + data.get("behavior_details", [])
    return {
        "available":True,
        "events":events,
        "face":data.get("presence",{}).get("face_count",0)>0,
        "fps":round(fps,1),
        "detections":detections,
        "risk_report":report,
    }
