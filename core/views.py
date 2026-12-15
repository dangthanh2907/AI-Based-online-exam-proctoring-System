import json
import mimetypes
from io import BytesIO
from pathlib import Path
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.exceptions import SuspiciousFileOperation
from django.db import IntegrityError,transaction
from django.http import FileResponse,Http404,JsonResponse,HttpResponse,HttpResponseForbidden
from django.shortcuts import get_object_or_404,redirect,render
from django.utils import timezone
from django.utils._os import safe_join
from django.views.decorators.http import require_POST
from .forms import StudentRegistrationForm
from .models import *
from .services import decode_image,record_event,submit_attempt


def _json_body(request):
    try:
        data=json.loads(request.body or "{}")
    except (ValueError,UnicodeDecodeError):return None
    return data if isinstance(data,dict) else None

def _number(value,default=0.0,low=0.0,high=1e6):
    try:number=float(value)
    except (TypeError,ValueError):return default
    return default if number!=number else max(low,min(high,number))

def register(request):
    if request.user.is_authenticated:return redirect("dashboard")
    form=StudentRegistrationForm(request.POST or None)
    if request.method=="POST" and form.is_valid():
        user=form.save();login(request,user);messages.success(request,"Đăng ký tài khoản thành công.");return redirect("dashboard")
    return render(request,"registration/register.html",{"form":form})


@login_required
def dashboard(request):
    if request.user.is_teacher:
        exams=Exam.objects.filter(teacher=request.user) if not request.user.is_superuser else Exam.objects.all()
        return render(request,"core/dashboard.html",{"teacher_mode":True,"exams":exams,"pending":Violation.objects.filter(session__attempt__exam__in=exams,review_status="PENDING").count(),"active":Attempt.objects.filter(exam__in=exams,status="IN_PROGRESS")[:8]})
    return render(request,"core/dashboard.html",{"assignments":Assignment.objects.filter(student=request.user).select_related("exam","exam__subject")})


@login_required
def exam_detail(request,pk):
    exam=get_object_or_404(Exam,pk=pk)
    if not request.user.is_teacher and not Assignment.objects.filter(exam=exam,student=request.user).exists():return HttpResponseForbidden()
    attempts=exam.attempts.filter(student=request.user).order_by("number")
    return render(request,"core/exam_detail.html",{"exam":exam,"attempts":attempts,"official":Attempt.official_for(exam,request.user)})


@login_required
def precheck(request,pk):
    exam=get_object_or_404(Exam,pk=pk);get_object_or_404(Assignment,exam=exam,student=request.user)
    if not exam.is_open:messages.error(request,"Kỳ thi chưa mở hoặc đã kết thúc.");return redirect("exam_detail",pk=pk)
    return render(request,"core/precheck.html",{"exam":exam})


@login_required
@require_POST
def start_exam(request,pk):
    exam=get_object_or_404(Exam,pk=pk);get_object_or_404(Assignment,exam=exam,student=request.user)
    running=Attempt.objects.filter(exam=exam,student=request.user,status="IN_PROGRESS").first()
    if running:return redirect("take_exam",pk=running.id)
    count=Attempt.objects.filter(exam=exam,student=request.user).count()
    if not exam.is_open or count>=exam.max_attempts:messages.error(request,"Không thể bắt đầu lượt thi.");return redirect("exam_detail",pk=pk)
    try:
        with transaction.atomic():attempt=Attempt.objects.create(exam=exam,student=request.user,number=count+1,max_score=exam.max_score);ProctorSession.objects.create(attempt=attempt);ProctorRule.objects.get_or_create(exam=exam)
    except IntegrityError:
        running=Attempt.objects.filter(exam=exam,student=request.user,status="IN_PROGRESS").first()
        return redirect("take_exam",pk=running.id) if running else redirect("exam_detail",pk=pk)
    return redirect("take_exam",pk=attempt.id)


def _student_attempt(request,pk):return get_object_or_404(Attempt.objects.select_related("exam"),pk=pk,student=request.user)


@login_required
def take_exam(request,pk):
    attempt=_student_attempt(request,pk)
    if attempt.status!="IN_PROGRESS":return redirect("result",pk=pk)
    if timezone.now()>=attempt.deadline:submit_attempt(attempt,True);return redirect("result",pk=pk)
    saved={a.question_id:a for a in attempt.answers.select_related("selected_choice")};rows=[(x,saved.get(x.question_id)) for x in attempt.exam.exam_questions.select_related("question").prefetch_related("question__choices")]
    return render(request,"core/take_exam.html",{"attempt":attempt,"rows":rows,"deadline":attempt.deadline.isoformat()})


@login_required
@require_POST
def autosave(request,pk):
    attempt=_student_attempt(request,pk)
    if attempt.status!="IN_PROGRESS" or timezone.now()>=attempt.deadline:return JsonResponse({"ok":False,"expired":True},status=409)
    try:
        p=json.loads(request.body);q=get_object_or_404(Question,pk=p.get("question_id"),examquestion__exam=attempt.exam);choice=get_object_or_404(Choice,pk=p["choice_id"],question=q) if p.get("choice_id") else None
        a,_=Answer.objects.update_or_create(attempt=attempt,question=q,defaults={"selected_choice":choice,"text":p.get("text","")[:10000],"marked":bool(p.get("marked"))});return JsonResponse({"ok":True,"saved":a.updated_at.isoformat()})
    except Exception:return JsonResponse({"ok":False},status=400)


@login_required
@require_POST
def submit(request,pk):
    attempt=_student_attempt(request,pk);submit_attempt(attempt,timezone.now()>=attempt.deadline);messages.success(request,"Đã nộp bài thành công.");return redirect("result",pk=pk)


@login_required
def result(request,pk):
    attempt=get_object_or_404(Attempt.objects.select_related("exam","student"),pk=pk)
    if attempt.student!=request.user and not request.user.is_teacher:return HttpResponseForbidden()
    official=Attempt.official_for(attempt.exam,attempt.student)
    return render(request,"core/result.html",{"attempt":attempt,"official":official,"is_official":bool(official and official.pk==attempt.pk)})


@login_required
@require_POST
def ingest_frame(request,pk):
    session=get_object_or_404(ProctorSession.objects.select_related("attempt__exam"),attempt_id=pk,attempt__student=request.user)
    if session.attempt.status!="IN_PROGRESS":return JsonResponse({"ok":False,"expired":True},status=409)
    p=_json_body(request)
    if p is None:return JsonResponse({"ok":False},status=400)
    blob=decode_image(p.get("image"));audio=_number(p.get("audio"),0,0,1)
    if not blob:return JsonResponse({"ok":False},status=400)
    session.frames+=1;out={"available":False,"events":[],"face":False}
    if settings.AI_ENABLED:
        from .ai_adapter import analyze
        out=analyze(session.id,blob,audio)
    if out.get("face"):session.face_frames+=1
    for event in out.get("events",[]):record_event(session,event["kind"],event["description"],event.get("confidence",.8),image=p.get("image"),raw=event.get("raw"))
    if not out.get("available") and audio>.18:record_event(session,"NOISE","Mức âm thanh vượt ngưỡng",.7,image=p.get("image"),source="BROWSER_AUDIO")
    session.recalc().save()
    return JsonResponse({"ok":True,"ai":out.get("available"),"ai_error":out.get("error"),"score":session.ai_score,"events":[event.get("kind") for event in out.get("events",[])],"detections":out.get("detections",[]),"fps":out.get("fps")})


@login_required
@require_POST
def browser_event(request,pk):
    session=get_object_or_404(ProctorSession.objects.select_related("attempt__exam"),attempt_id=pk,attempt__student=request.user)
    if session.attempt.status!="IN_PROGRESS":return JsonResponse({"ok":False,"expired":True},status=409)
    p=_json_body(request)
    if p is None:return JsonResponse({"ok":False},status=400)
    kind=p.get("type");allowed={"TAB_HIDDEN","FULLSCREEN_EXIT","CAMERA_OFF","NETWORK_LOST","COPY_PASTE"}
    if kind not in allowed:return JsonResponse({"ok":False},status=400)
    if kind=="CAMERA_OFF":session.camera_interruptions+=1
    if kind=="NETWORK_LOST":session.network_interruptions+=1
    event=record_event(session,kind,confidence=1,duration=_number(p.get("duration"),0,0,3600),image=p.get("image"),source="BROWSER",raw={"type":kind});session.save();return JsonResponse({"ok":True,"event":event.id})


def _teacher_attempt(request,pk):
    attempt=get_object_or_404(Attempt.objects.select_related("exam","student"),pk=pk)
    return attempt if request.user.is_teacher and (request.user.is_superuser or attempt.exam.teacher==request.user) else None


@login_required
def monitor(request,pk):
    exam=get_object_or_404(Exam,pk=pk)
    if not request.user.is_teacher or (not request.user.is_superuser and exam.teacher!=request.user):return HttpResponseForbidden()
    active=list(exam.attempts.filter(status="IN_PROGRESS").select_related("student"))
    official=[]
    for assignment in exam.assignments.select_related("student"):
        best=Attempt.official_for(exam,assignment.student)
        if best:official.append(best)
    return render(request,"core/monitor.html",{"exam":exam,"attempts":active+official})


@login_required
def report(request,pk):
    attempt=_teacher_attempt(request,pk)
    if not attempt:return HttpResponseForbidden()
    official=Attempt.official_for(attempt.exam,attempt.student)
    if official and attempt.status!="IN_PROGRESS" and official.pk!=attempt.pk:
        messages.info(request,"Báo cáo chính thức sử dụng lượt có điểm cao nhất.");return redirect("report",pk=official.pk)
    session=get_object_or_404(ProctorSession.objects.prefetch_related("events__evidence"),attempt=attempt);report_obj,_=Report.objects.get_or_create(session=session,defaults={"ai_conclusion":session.risk_level})
    return render(request,"core/report.html",{"attempt":attempt,"session":session,"events":session.events.all(),"report":report_obj})


@login_required
@require_POST
def review(request,pk):
    event=get_object_or_404(Violation.objects.select_related("session__attempt__exam","session__attempt__student"),pk=pk);attempt=event.session.attempt
    if not request.user.is_teacher or (not request.user.is_superuser and attempt.exam.teacher!=request.user):return HttpResponseForbidden()
    official=Attempt.official_for(attempt.exam,attempt.student)
    if official and official.pk!=attempt.pk:return HttpResponseForbidden("Chỉ đánh giá lượt thi chính thức có điểm cao nhất.")
    status=request.POST.get("status");allowed={x[0] for x in Violation.Review.choices}
    if status in allowed:event.review_status=status;event.teacher_note=request.POST.get("note","")[:3000];event.reviewed_by=request.user;event.reviewed_at=timezone.now();event.save();event.session.recalc().save();AuditLog.objects.create(user=request.user,action="REVIEW_EVENT",object_id=str(event.id),details={"status":status})
    return redirect("report",pk=attempt.id)


@login_required
@require_POST
def finalize(request,pk):
    attempt=_teacher_attempt(request,pk)
    if not attempt:return HttpResponseForbidden()
    official=Attempt.official_for(attempt.exam,attempt.student)
    if official and official.pk!=attempt.pk:return HttpResponseForbidden("Chỉ hoàn tất báo cáo lượt thi chính thức.")
    session=attempt.session;report_obj,_=Report.objects.get_or_create(session=session);conclusion=request.POST.get("conclusion")
    if conclusion in {x[0] for x in Report.CONCLUSIONS}:report_obj.teacher_conclusion=conclusion;report_obj.final_note=request.POST.get("note","")[:5000];report_obj.finalized_by=request.user;report_obj.finalized_at=timezone.now();report_obj.ai_conclusion=session.risk_level;report_obj.save();session.status="REVIEWED";session.recalc().save();messages.success(request,"Đã hoàn tất báo cáo.")
    return redirect("report",pk=pk)


@login_required
def export_xlsx(request,pk):
    attempt=_teacher_attempt(request,pk)
    if not attempt:return HttpResponseForbidden()
    official=Attempt.official_for(attempt.exam,attempt.student)
    if official and official.pk!=attempt.pk:return redirect("export_xlsx",pk=official.pk)
    from openpyxl import Workbook
    workbook=Workbook();sheet=workbook.active;sheet.title="Báo cáo";session=attempt.session
    sheet.append(["BÁO CÁO GIÁM SÁT"]);sheet.append(["Thí sinh",attempt.student.get_full_name() or attempt.student.username]);sheet.append(["Kỳ thi",attempt.exam.title]);sheet.append(["Điểm bài thi",f"{attempt.score}/{attempt.max_score}"]);sheet.append(["Điểm AI",session.ai_score]);sheet.append(["Điểm xác nhận",session.reviewed_score]);sheet.append([]);sheet.append(["Thời gian","Loại","Thời lượng","Tin cậy","Điểm","Đánh giá","Ghi chú"])
    for event in session.events.order_by("started_at"):sheet.append([event.started_at.strftime("%d/%m/%Y %H:%M:%S"),event.display_name,event.duration,event.confidence,event.risk_points,event.get_review_status_display(),event.teacher_note])
    output=BytesIO();workbook.save(output);response=HttpResponse(output.getvalue(),content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet");response["Content-Disposition"]=f'attachment; filename="report-{attempt.id}.xlsx"';return response

@login_required
def protected_media(request,path):
    if not request.user.is_teacher:return HttpResponseForbidden()
    try:full=Path(safe_join(settings.MEDIA_ROOT,path))
    except SuspiciousFileOperation:raise Http404
    if not full.is_file():raise Http404
    if not request.user.is_superuser:
        owned=path.startswith("evidence/") and Evidence.objects.filter(file=path,event__session__attempt__exam__teacher=request.user).exists()
        if not owned:return HttpResponseForbidden()
    return FileResponse(open(full,"rb"),content_type=mimetypes.guess_type(full.name)[0] or "application/octet-stream")
