from django.contrib import admin,messages
from django.contrib.auth.admin import UserAdmin
from django.db.models import Count
from .models import *

admin.site.site_header="ProctorAI – Quản trị hệ thống thi"
admin.site.site_title="ProctorAI"
admin.site.index_title="Quản lý thi trực tuyến"


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display=("username","get_full_name","student_code","role","email","is_active")
    list_filter=("role","gender","is_active")
    search_fields=("username","first_name","last_name","student_code","email")
    fieldsets=UserAdmin.fieldsets+(("Thông tin CDIO",{"fields":("role","student_code","gender","date_of_birth","reference_photo")}),)
    add_fieldsets=UserAdmin.add_fieldsets+(("Thông tin CDIO",{"fields":("first_name","last_name","email","role","student_code","gender","date_of_birth")}),)


class ChoiceInline(admin.TabularInline):
    model=Choice;extra=4;fields=("order","text","is_correct")


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display=("short_text","subject","question_type","points","created_by")
    list_filter=("subject","question_type");search_fields=("text",);inlines=(ChoiceInline,)
    def short_text(self,obj):return obj.text[:90]
    short_text.short_description="Nội dung câu hỏi"


class ExamQuestionInline(admin.TabularInline):
    model=ExamQuestion;extra=1;autocomplete_fields=("question",);ordering=("order",)


class AssignmentInline(admin.TabularInline):
    model=Assignment;extra=1;autocomplete_fields=("student",)


class ProctorRuleInline(admin.StackedInline):
    model=ProctorRule;extra=0;max_num=1;fields=("enabled","save_evidence","cooldown","weights")


@admin.register(Exam)
class ExamAdmin(admin.ModelAdmin):
    list_display=("title","subject","teacher","status","opens_at","closes_at","max_attempts","student_count","question_count")
    list_filter=("status","subject","teacher");search_fields=("title","description");date_hierarchy="opens_at"
    inlines=(ExamQuestionInline,AssignmentInline,ProctorRuleInline)
    actions=("assign_all_students","publish_exams")
    fieldsets=(("Thông tin kỳ thi",{"fields":("title","subject","teacher","description","instructions")}),
               ("Thời gian và lượt thi",{"fields":("opens_at","closes_at","duration_minutes","max_attempts")}),
               ("Công bố và tùy chọn",{"fields":("status","show_result","allow_calculator")}))
    @admin.action(description="Phân công cho tất cả sinh viên")
    def assign_all_students(self,request,queryset):
        students=User.objects.filter(role=User.Role.STUDENT,is_active=True);created=0
        for exam in queryset:
            rows=[Assignment(exam=exam,student=student) for student in students]
            before=exam.assignments.count();Assignment.objects.bulk_create(rows,ignore_conflicts=True);created+=exam.assignments.count()-before
        self.message_user(request,f"Đã tạo {created} phân công mới.",messages.SUCCESS)
    @admin.action(description="Công bố kỳ thi đã chọn")
    def publish_exams(self,request,queryset):
        count=queryset.update(status=Exam.Status.PUBLISHED);self.message_user(request,f"Đã công bố {count} kỳ thi.",messages.SUCCESS)
    def get_queryset(self,request):return super().get_queryset(request).annotate(_students=Count("assignments",distinct=True),_questions=Count("exam_questions",distinct=True))
    def student_count(self,obj):return obj._students
    def question_count(self,obj):return obj._questions
    student_count.short_description="Sinh viên";question_count.short_description="Số câu"


@admin.register(Assignment)
class AssignmentAdmin(admin.ModelAdmin):
    list_display=("exam","student","student_code");list_filter=("exam",);search_fields=("student__username","student__first_name","student__last_name","student__student_code","exam__title");autocomplete_fields=("exam","student")
    def student_code(self,obj):return obj.student.student_code
    student_code.short_description="Mã sinh viên"


@admin.register(Attempt)
class AttemptAdmin(admin.ModelAdmin):
    list_display=("id","student","exam","number","status","score","max_score","official","submitted_at");list_filter=("status","exam");search_fields=("student__username","student__student_code","exam__title")
    def official(self,obj):return obj.is_official
    official.boolean=True;official.short_description="Kết quả chính thức"


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):list_display=("code","name");search_fields=("code","name")

@admin.register(Violation)
class ViolationAdmin(admin.ModelAdmin):list_display=("display_name","session","confidence","risk_points","review_status","started_at");list_filter=("violation_type","review_status","severity");search_fields=("display_name","description")

admin.site.register([Choice,ExamQuestion,Answer,ProctorRule,ProctorSession,Evidence,Report,AuditLog])
