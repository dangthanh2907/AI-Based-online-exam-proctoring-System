import json
from datetime import timedelta
from django.test import TestCase,override_settings
from django.urls import reverse
from django.utils import timezone
from .forms import StudentRegistrationForm
from .models import *
from .services import record_event


class RegistrationTests(TestCase):
    def test_student_registration_form(self):
        form=StudentRegistrationForm({"username":"svnew","first_name":"Nguyen","last_name":"An","student_code":"SVNEW","email":"sv@example.com","gender":"MALE","date_of_birth":"2004-01-02","password1":"SafePass123!","password2":"SafePass123!"})
        self.assertTrue(form.is_valid(),form.errors);user=form.save();self.assertEqual(user.role,User.Role.STUDENT)


class OfficialAttemptTests(TestCase):
    def test_highest_score_is_official_and_tie_uses_earlier(self):
        teacher=User.objects.create_user("teacherx",role="TEACHER");student=User.objects.create_user("studentx",role="STUDENT",student_code="SX");subject=Subject.objects.create(code="S",name="S");now=timezone.now();exam=Exam.objects.create(title="E",subject=subject,teacher=teacher,opens_at=now-timedelta(hours=1),closes_at=now+timedelta(hours=1),status="PUBLISHED",max_attempts=3)
        first=Attempt.objects.create(exam=exam,student=student,number=1,status="SUBMITTED",score=8,max_score=10,submitted_at=now)
        Attempt.objects.create(exam=exam,student=student,number=2,status="SUBMITTED",score=7,max_score=10,submitted_at=now+timedelta(minutes=1))
        self.assertEqual(Attempt.official_for(exam,student),first)


@override_settings(AI_ENABLED=False)
class FlowTests(TestCase):
    def setUp(self):
        self.t=User.objects.create_user("t",password="pass12345",role="TEACHER");self.s=User.objects.create_user("s",password="pass12345",role="STUDENT",student_code="S1");sub=Subject.objects.create(code="T",name="Test");now=timezone.now();self.e=Exam.objects.create(title="Exam",subject=sub,teacher=self.t,opens_at=now-timedelta(hours=1),closes_at=now+timedelta(hours=1),status="PUBLISHED");q=Question.objects.create(subject=sub,created_by=self.t,text="2+2?",points=2);self.c=Choice.objects.create(question=q,text="4",is_correct=True);ExamQuestion.objects.create(exam=self.e,question=q);Assignment.objects.create(exam=self.e,student=self.s);self.client.login(username="s",password="pass12345")
    def test_exam_and_review(self):
        self.client.post(reverse("start_exam",args=[self.e.id]));attempt=Attempt.objects.get();response=self.client.post(reverse("autosave",args=[attempt.id]),json.dumps({"question_id":self.c.question_id,"choice_id":self.c.id}),content_type="application/json");self.assertEqual(response.status_code,200);self.client.post(reverse("submit",args=[attempt.id]));attempt.refresh_from_db();self.assertEqual(float(attempt.score),2);event=record_event(attempt.session,"PHONE",confidence=.9,duration=3);self.client.logout();self.client.login(username="t",password="pass12345");self.client.post(reverse("review",args=[event.id]),{"status":"CONFIRMED"});attempt.session.refresh_from_db();self.assertGreater(attempt.session.reviewed_score,0)

@override_settings(AI_ENABLED=False)
class DeploymentSafetyTests(TestCase):
    def setUp(self):
        self.t=User.objects.create_user("t2",password="pass12345",role="TEACHER");self.other=User.objects.create_user("t3",password="pass12345",role="TEACHER");self.s=User.objects.create_user("s2",password="pass12345",role="STUDENT",student_code="S2");sub=Subject.objects.create(code="D",name="Deploy");now=timezone.now();self.e=Exam.objects.create(title="E2",subject=sub,teacher=self.t,opens_at=now-timedelta(hours=1),closes_at=now+timedelta(hours=1),status="PUBLISHED");Assignment.objects.create(exam=self.e,student=self.s)
    def test_frame_and_event_rejected_after_submit(self):
        self.client.login(username="s2",password="pass12345");self.client.post(reverse("start_exam",args=[self.e.id]));attempt=Attempt.objects.get();self.client.post(reverse("submit",args=[attempt.id]))
        self.assertEqual(self.client.post(reverse("ingest_frame",args=[attempt.id]),"{}",content_type="application/json").status_code,409)
        self.assertEqual(self.client.post(reverse("browser_event",args=[attempt.id]),json.dumps({"type":"TAB_HIDDEN"}),content_type="application/json").status_code,409)
    def test_invalid_json_is_client_error(self):
        self.client.login(username="s2",password="pass12345");self.client.post(reverse("start_exam",args=[self.e.id]));attempt=Attempt.objects.get()
        self.assertEqual(self.client.post(reverse("browser_event",args=[attempt.id]),"not-json",content_type="application/json").status_code,400)
        self.assertEqual(self.client.post(reverse("ingest_frame",args=[attempt.id]),"[]",content_type="application/json").status_code,400)
    def test_evidence_is_private_to_exam_teacher(self):
        import tempfile
        with tempfile.TemporaryDirectory() as root,override_settings(MEDIA_ROOT=root):
            from pathlib import Path
            Path(root,"evidence").mkdir();Path(root,"evidence","x.jpg").write_bytes(b"jpg")
            attempt=Attempt.objects.create(exam=self.e,student=self.s,number=1,status="SUBMITTED");session=ProctorSession.objects.create(attempt=attempt);event=Violation.objects.create(session=session,violation_type="PHONE",description="x");Evidence.objects.create(event=event,file="evidence/x.jpg",sha256="0")
            url="/media/evidence/x.jpg"
            self.assertEqual(self.client.get(url).status_code,302)
            self.client.login(username="s2",password="pass12345");self.assertEqual(self.client.get(url).status_code,403);self.client.logout()
            self.client.login(username="t3",password="pass12345");self.assertEqual(self.client.get(url).status_code,403);self.client.logout()
            self.client.login(username="t2",password="pass12345");response=self.client.get(url);self.assertEqual(response.status_code,200);response.close()
            self.assertEqual(self.client.get("/media/../settings.py").status_code,404)
    def test_healthz(self):
        self.assertEqual(self.client.get("/healthz").status_code,200)
