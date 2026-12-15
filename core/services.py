import base64,hashlib,time
from datetime import timedelta
from decimal import Decimal
from django.core.files.base import ContentFile
from django.db import OperationalError,transaction
from django.utils import timezone
from .models import *

NAMES={"LOOK_AWAY":"Nhìn ra ngoài màn hình","HEAD_TURN":"Quay đầu","SPEAKING":"Nói chuyện","NOISE":"Tiếng ồn","FACE_MISSING":"Không thấy khuôn mặt","TAB_HIDDEN":"Rời tab thi","FULLSCREEN_EXIT":"Thoát toàn màn hình","MULTIPLE_PERSON":"Nhiều người","NO_PERSON":"Không có thí sinh","BOOK":"Sách/tài liệu","LAPTOP":"Máy tính khác","PHONE":"Điện thoại","CAMERA_OFF":"Tắt/mất camera","NETWORK_LOST":"Mất kết nối","COPY_PASTE":"Sao chép/dán","OTHER":"Hành vi bất thường"}
def decode_image(data):
    try:
        if not data or "," not in data or len(data)>7_000_000:return None
        return base64.b64decode(data.split(",",1)[1],validate=True)
    except Exception:return None
def severity(weight): return "CRITICAL" if weight>=60 else "HIGH" if weight>=40 else "MEDIUM" if weight>=15 else "LOW"
def record_event(session,kind,description=None,confidence=1,duration=0,image=None,source="AI",raw=None):
    last_error=None
    for attempt_no in range(4):
        try:
            with transaction.atomic():
                rule,_=ProctorRule.objects.get_or_create(exam=session.attempt.exam); now=timezone.now(); weight=float(rule.weights.get(kind,10)); points=round(weight*max(.5,min(1,float(confidence)))*min(1.5,max(1,float(duration)/2)),1)
                event=session.events.filter(violation_type=kind,source=source,ended_at__gte=now-timedelta(seconds=rule.cooldown),review_status="PENDING").first()
                if event:
                    event.ended_at=now; event.duration=max(event.duration,(now-event.started_at).total_seconds(),float(duration)); event.confidence=max(event.confidence,float(confidence)); event.risk_points=max(event.risk_points,points); event.occurrences+=1; event.save()
                else:event=Violation.objects.create(session=session,violation_type=kind,display_name=NAMES.get(kind,kind),source=source,started_at=now-timedelta(seconds=float(duration)),ended_at=now,duration=duration,confidence=confidence,severity=severity(weight),risk_points=points,description=description or NAMES.get(kind,kind),raw_data=raw or {})
                blob=decode_image(image)
                if rule.save_evidence and blob and not event.evidence.exists():
                    digest=hashlib.sha256(blob).hexdigest(); evidence=Evidence(event=event,sha256=digest); evidence.file.save(f"event-{event.id}.jpg",ContentFile(blob),save=True)
                session.recalc().save(); return event
        except OperationalError as exc:
            if "locked" not in str(exc).lower():raise
            last_error=exc;time.sleep(.12*(attempt_no+1))
    raise last_error

def _release_ai(session_id):
    from .ai_adapter import release
    release(session_id)

def submit_attempt(attempt,automatic=False):
    last_error=None
    for attempt_no in range(4):
        try:
            with transaction.atomic():
                attempt.refresh_from_db()
                if attempt.status!="IN_PROGRESS":return attempt
                total=Decimal("0"); maximum=Decimal("0")
                for item in attempt.exam.exam_questions.select_related("question"):
                    q=item.question; maximum+=q.points; a=attempt.answers.filter(question=q).select_related("selected_choice").first()
                    if a and q.question_type!="ESSAY": a.is_correct=bool(a.selected_choice and a.selected_choice.is_correct); a.points=q.points if a.is_correct else 0; total+=a.points; a.save()
                attempt.score=total; attempt.max_score=maximum; attempt.status="AUTO" if automatic else "SUBMITTED"; attempt.submitted_at=timezone.now(); attempt.save()
                if hasattr(attempt,"session"): attempt.session.status="COMPLETED"; attempt.session.ended_at=timezone.now(); attempt.session.recalc().save(); transaction.on_commit(lambda sid=attempt.session.id:_release_ai(sid))
                return attempt
        except OperationalError as exc:
            if "locked" not in str(exc).lower():raise
            last_error=exc;time.sleep(.15*(attempt_no+1))
    raise last_error
