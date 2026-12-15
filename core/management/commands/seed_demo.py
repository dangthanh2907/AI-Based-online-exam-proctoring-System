from datetime import timedelta
from decimal import Decimal
from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.utils import timezone
from core.models import *
class Command(BaseCommand):
    def add_arguments(self,parser):parser.add_argument("--force",action="store_true",help="Cho phép tạo tài khoản mẫu khi DEBUG tắt (không dùng trên production).")
    def handle(self,*args,**kwargs):
        if not settings.DEBUG and not kwargs["force"]:raise CommandError("seed_demo tạo tài khoản mẫu với mật khẩu công khai; chỉ chạy khi DJANGO_DEBUG=1 hoặc dùng --force.")
        admin,_=User.objects.get_or_create(username="admin",defaults={"first_name":"Quản trị","role":"ADMIN","is_staff":True,"is_superuser":True});admin.set_password("Admin@123");admin.is_staff=admin.is_superuser=True;admin.save()
        teacher,_=User.objects.get_or_create(username="teacher",defaults={"first_name":"Nguyễn","last_name":"Minh Anh","role":"TEACHER"});teacher.set_password("Teacher@123");teacher.save()
        student,_=User.objects.get_or_create(username="student",defaults={"first_name":"Trần","last_name":"Khánh Linh","role":"STUDENT","student_code":"SV001"});student.set_password("Student@123");student.save()
        student2,_=User.objects.get_or_create(username="student2",defaults={"first_name":"Lê","last_name":"Hoàng Nam","role":"STUDENT","student_code":"SV002"});student2.set_password("Student@123");student2.save()
        sub,_=Subject.objects.get_or_create(code="CSE401",defaults={"name":"Trí tuệ nhân tạo"});now=timezone.now();exam,_=Exam.objects.get_or_create(title="Kiểm tra giữa kỳ – Trí tuệ nhân tạo",teacher=teacher,defaults={"subject":sub,"description":"Kỳ thi mẫu tích hợp giám sát AI.","duration_minutes":45,"opens_at":now-timedelta(hours=1),"closes_at":now+timedelta(days=7),"status":"PUBLISHED"});ProctorRule.objects.get_or_create(exam=exam)
        data=[("Học máy có giám sát sử dụng loại dữ liệu nào?",["Dữ liệu không nhãn","Dữ liệu có nhãn","Không cần dữ liệu","Chỉ âm thanh"],1),("Thuật toán nào dùng cho phân loại?",["Linear Regression","K-means","Logistic Regression","PCA"],2),("Precision phản ánh điều gì?",["Tỷ lệ dự đoán dương tính đúng","Tốc độ train","Kích thước dữ liệu","Số epoch"],0),("Overfitting là gì?",["Tốt trên train, kém trên dữ liệu mới","Mô hình quá nhỏ","Không có dữ liệu","Learning rate bằng 0"],0),("ONNX có vai trò gì?",["Thiết kế HTML","Chạy model trên runtime độc lập","Tạo database","Mã hóa password"],1)]
        for order,(text,choices,correct) in enumerate(data,1):
            q,_=Question.objects.get_or_create(subject=sub,created_by=teacher,text=text,defaults={"points":Decimal("2")})
            if not q.choices.exists():
                for i,t in enumerate(choices):Choice.objects.create(question=q,text=t,is_correct=i==correct,order=i+1)
            ExamQuestion.objects.get_or_create(exam=exam,question=q,defaults={"order":order})
        Assignment.objects.get_or_create(exam=exam,student=student);Assignment.objects.get_or_create(exam=exam,student=student2)
        a=Attempt.objects.filter(exam=exam,student=student2).first()
        if not a:a=Attempt.objects.create(exam=exam,student=student2,status="SUBMITTED",submitted_at=now,score=8,max_score=10)
        s,_=ProctorSession.objects.get_or_create(attempt=a,defaults={"status":"COMPLETED","frames":120,"face_frames":111,"coverage":92.5})
        if not s.events.exists():
            for i,(kind,name,conf,dur,sev,pts) in enumerate([("LOOK_AWAY","Nhìn ra ngoài màn hình",.82,4.2,"LOW",5),("SPEAKING","Nói chuyện",.76,6.7,"MEDIUM",15),("PHONE","Phát hiện điện thoại",.94,3.1,"CRITICAL",60),("TAB_HIDDEN","Rời tab thi",1,12,"HIGH",20)]):Violation.objects.create(session=s,violation_type=kind,display_name=name,description=name,confidence=conf,duration=dur,severity=sev,risk_points=pts,occurrences=max(1,int(dur*2)),started_at=now-timedelta(minutes=30-i*6),ended_at=now-timedelta(minutes=30-i*6)+timedelta(seconds=dur),source="DEMO")
        s.recalc().save();Report.objects.get_or_create(session=s,defaults={"ai_conclusion":s.risk_level});self.stdout.write(self.style.SUCCESS("Đã tạo dữ liệu mẫu: teacher/Teacher@123, student/Student@123, admin/Admin@123"))
