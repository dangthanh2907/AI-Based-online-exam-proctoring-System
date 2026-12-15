from datetime import timedelta
from django.contrib.auth.models import AbstractUser
from django.conf import settings
from django.db import models
from django.db.models import Sum
from django.utils import timezone

class User(AbstractUser):
    class Role(models.TextChoices): ADMIN="ADMIN","Quản trị viên"; TEACHER="TEACHER","Giảng viên/Giám thị"; STUDENT="STUDENT","Thí sinh"
    class Gender(models.TextChoices): MALE="MALE","Nam"; FEMALE="FEMALE","Nữ"; OTHER="OTHER","Khác"
    role=models.CharField(max_length=15,choices=Role.choices,default=Role.STUDENT)
    student_code=models.CharField(max_length=30,blank=True,null=True,unique=True)
    gender=models.CharField(max_length=10,choices=Gender.choices,blank=True)
    date_of_birth=models.DateField(null=True,blank=True)
    reference_photo=models.ImageField(upload_to="faces/",blank=True,null=True)
    @property
    def is_teacher(self): return self.role in {self.Role.TEACHER,self.Role.ADMIN} or self.is_superuser

class Subject(models.Model):
    code=models.CharField(max_length=20,unique=True); name=models.CharField(max_length=150)
    def __str__(self): return f"{self.code} - {self.name}"

class Exam(models.Model):
    class Status(models.TextChoices): DRAFT="DRAFT","Bản nháp"; PUBLISHED="PUBLISHED","Đã công bố"; FINISHED="FINISHED","Đã kết thúc"
    title=models.CharField(max_length=200); subject=models.ForeignKey(Subject,on_delete=models.PROTECT); teacher=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="exams")
    description=models.TextField(blank=True); instructions=models.TextField(default="Không rời tab, luôn giữ khuôn mặt trong camera.")
    duration_minutes=models.PositiveIntegerField(default=45); opens_at=models.DateTimeField(); closes_at=models.DateTimeField(); status=models.CharField(max_length=15,choices=Status.choices,default=Status.DRAFT)
    show_result=models.BooleanField(default=True); allow_calculator=models.BooleanField(default=False); max_attempts=models.PositiveSmallIntegerField(default=1)
    def __str__(self): return self.title
    @property
    def is_open(self): return self.status==self.Status.PUBLISHED and self.opens_at<=timezone.now()<=self.closes_at
    @property
    def closed_reason(self):
        now=timezone.now()
        if self.status==self.Status.DRAFT: return "Kỳ thi đang ở trạng thái bản nháp, giảng viên chưa công bố."
        if self.status==self.Status.FINISHED: return "Kỳ thi đã kết thúc."
        if now<self.opens_at: return "Kỳ thi chưa đến giờ mở."
        if now>self.closes_at: return "Kỳ thi đã hết thời gian."
        if not self.exam_questions.exists(): return "Kỳ thi chưa có câu hỏi."
        return ""
    @property
    def max_score(self): return sum(x.question.points for x in self.exam_questions.select_related("question"))

class Question(models.Model):
    class Type(models.TextChoices): SINGLE="SINGLE","Trắc nghiệm"; ESSAY="ESSAY","Tự luận"
    subject=models.ForeignKey(Subject,on_delete=models.PROTECT); created_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT); text=models.TextField(); question_type=models.CharField(max_length=10,choices=Type.choices,default=Type.SINGLE); points=models.DecimalField(max_digits=6,decimal_places=2,default=1); explanation=models.TextField(blank=True)
    def __str__(self): return self.text[:80]
class Choice(models.Model):
    question=models.ForeignKey(Question,on_delete=models.CASCADE,related_name="choices"); text=models.CharField(max_length=500); is_correct=models.BooleanField(default=False); order=models.PositiveSmallIntegerField(default=1)
    class Meta: ordering=["order","id"]
class ExamQuestion(models.Model):
    exam=models.ForeignKey(Exam,on_delete=models.CASCADE,related_name="exam_questions"); question=models.ForeignKey(Question,on_delete=models.PROTECT); order=models.PositiveIntegerField(default=1)
    class Meta: ordering=["order","id"]; constraints=[models.UniqueConstraint(fields=["exam","question"],name="uniq_exam_question")]
class Assignment(models.Model):
    exam=models.ForeignKey(Exam,on_delete=models.CASCADE,related_name="assignments"); student=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE,related_name="assignments")
    class Meta: constraints=[models.UniqueConstraint(fields=["exam","student"],name="uniq_assignment")]
class Attempt(models.Model):
    class Status(models.TextChoices): IN_PROGRESS="IN_PROGRESS","Đang làm"; SUBMITTED="SUBMITTED","Đã nộp"; AUTO="AUTO","Tự động nộp"
    exam=models.ForeignKey(Exam,on_delete=models.PROTECT,related_name="attempts"); student=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="attempts"); number=models.PositiveSmallIntegerField(default=1); started_at=models.DateTimeField(auto_now_add=True); submitted_at=models.DateTimeField(null=True,blank=True); status=models.CharField(max_length=15,choices=Status.choices,default=Status.IN_PROGRESS); score=models.DecimalField(max_digits=8,decimal_places=2,default=0); max_score=models.DecimalField(max_digits=8,decimal_places=2,default=0)
    @property
    def deadline(self): return min(self.started_at+timedelta(minutes=self.exam.duration_minutes),self.exam.closes_at)
    @classmethod
    def official_for(cls, exam, student):
        return cls.objects.filter(exam=exam,student=student,status__in=[cls.Status.SUBMITTED,cls.Status.AUTO]).order_by("-score","submitted_at","id").first()
    @property
    def is_official(self):
        best=self.official_for(self.exam,self.student); return bool(best and best.pk==self.pk)
    class Meta: constraints=[models.UniqueConstraint(fields=["exam","student","number"],name="uniq_attempt")]
class Answer(models.Model):
    attempt=models.ForeignKey(Attempt,on_delete=models.CASCADE,related_name="answers"); question=models.ForeignKey(Question,on_delete=models.PROTECT); selected_choice=models.ForeignKey(Choice,on_delete=models.PROTECT,null=True,blank=True); text=models.TextField(blank=True); marked=models.BooleanField(default=False); is_correct=models.BooleanField(null=True,blank=True); points=models.DecimalField(max_digits=6,decimal_places=2,default=0); updated_at=models.DateTimeField(auto_now=True)
    class Meta: constraints=[models.UniqueConstraint(fields=["attempt","question"],name="uniq_answer")]

def default_weights(): return {"LOOK_AWAY":5,"HEAD_TURN":8,"SPEAKING":15,"NOISE":10,"FACE_MISSING":20,"TAB_HIDDEN":20,"FULLSCREEN_EXIT":15,"MULTIPLE_PERSON":40,"NO_PERSON":40,"BOOK":40,"LAPTOP":40,"PHONE":60,"CAMERA_OFF":30,"NETWORK_LOST":15,"COPY_PASTE":10,"OTHER":10}
class ProctorRule(models.Model):
    exam=models.OneToOneField(Exam,on_delete=models.CASCADE,related_name="rule"); enabled=models.BooleanField(default=True); save_evidence=models.BooleanField(default=True); weights=models.JSONField(default=default_weights); cooldown=models.FloatField(default=3)
class ProctorSession(models.Model):
    class Status(models.TextChoices): ACTIVE="ACTIVE","Đang giám sát"; COMPLETED="COMPLETED","Đã hoàn thành"; REVIEWED="REVIEWED","Đã đánh giá"
    attempt=models.OneToOneField(Attempt,on_delete=models.CASCADE,related_name="session"); status=models.CharField(max_length=15,choices=Status.choices,default=Status.ACTIVE); started_at=models.DateTimeField(auto_now_add=True); ended_at=models.DateTimeField(null=True,blank=True); ai_score=models.FloatField(default=0); reviewed_score=models.FloatField(default=0); coverage=models.FloatField(default=100); frames=models.PositiveIntegerField(default=0); face_frames=models.PositiveIntegerField(default=0); camera_interruptions=models.PositiveIntegerField(default=0); network_interruptions=models.PositiveIntegerField(default=0)
    def recalc(self):
        self.ai_score=min(100,float(self.events.aggregate(t=Sum("risk_points"))["t"] or 0)); self.reviewed_score=min(100,float(self.events.filter(review_status="CONFIRMED").aggregate(t=Sum("risk_points"))["t"] or 0)); self.coverage=round(self.face_frames*100/self.frames,1) if self.frames else 100; return self
    @property
    def risk_level(self): return "Nghi vấn cao" if self.ai_score>=80 else "Nghi vấn" if self.ai_score>=50 else "Cần chú ý" if self.ai_score>=20 else "Bình thường"
class Violation(models.Model):
    TYPES=[(x,x) for x in default_weights()]
    class Review(models.TextChoices): PENDING="PENDING","Chờ đánh giá"; CONFIRMED="CONFIRMED","Xác nhận vi phạm"; REJECTED="REJECTED","Cảnh báo sai"; NEED_MORE="NEED_MORE","Cần xem thêm"
    session=models.ForeignKey(ProctorSession,on_delete=models.CASCADE,related_name="events"); violation_type=models.CharField(max_length=30,choices=TYPES); display_name=models.CharField(max_length=100); source=models.CharField(max_length=30,default="AI"); started_at=models.DateTimeField(default=timezone.now); ended_at=models.DateTimeField(default=timezone.now); duration=models.FloatField(default=0); confidence=models.FloatField(default=1); severity=models.CharField(max_length=15,default="MEDIUM"); risk_points=models.FloatField(default=0); description=models.TextField(); raw_data=models.JSONField(default=dict); occurrences=models.PositiveIntegerField(default=1); review_status=models.CharField(max_length=15,choices=Review.choices,default=Review.PENDING); reviewed_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.SET_NULL,null=True,blank=True,related_name="reviews"); reviewed_at=models.DateTimeField(null=True,blank=True); teacher_note=models.TextField(blank=True)
    class Meta: ordering=["-started_at"]
class Evidence(models.Model):
    event=models.ForeignKey(Violation,on_delete=models.CASCADE,related_name="evidence"); file=models.ImageField(upload_to="evidence/%Y/%m/%d/"); captured_at=models.DateTimeField(default=timezone.now); sha256=models.CharField(max_length=64)
class Report(models.Model):
    CONCLUSIONS=[("NO_VIOLATION","Không phát hiện vi phạm"),("INSUFFICIENT","Chưa đủ bằng chứng"),("MINOR","Vi phạm nhẹ"),("SERIOUS","Vi phạm nghiêm trọng"),("ESCALATE","Đề nghị xem xét thêm")]
    session=models.OneToOneField(ProctorSession,on_delete=models.CASCADE,related_name="report"); ai_conclusion=models.CharField(max_length=50,blank=True); teacher_conclusion=models.CharField(max_length=30,choices=CONCLUSIONS,blank=True); final_note=models.TextField(blank=True); finalized_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.SET_NULL,null=True,blank=True); finalized_at=models.DateTimeField(null=True,blank=True)
class AuditLog(models.Model):
    user=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.SET_NULL,null=True,blank=True); action=models.CharField(max_length=100); object_id=models.CharField(max_length=50); details=models.JSONField(default=dict); created_at=models.DateTimeField(auto_now_add=True)
