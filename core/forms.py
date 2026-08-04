from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import User


class StudentRegistrationForm(UserCreationForm):
    first_name=forms.CharField(label="Họ",max_length=150)
    last_name=forms.CharField(label="Tên",max_length=150)
    student_code=forms.CharField(label="Mã sinh viên",max_length=30)
    email=forms.EmailField(label="Email")
    gender=forms.ChoiceField(label="Giới tính",choices=User.Gender.choices)
    date_of_birth=forms.DateField(label="Ngày sinh",widget=forms.DateInput(attrs={"type":"date"}))

    class Meta(UserCreationForm.Meta):
        model=User
        fields=("username","first_name","last_name","student_code","email","gender","date_of_birth","password1","password2")

    def save(self,commit=True):
        user=super().save(commit=False); user.role=User.Role.STUDENT
        if commit:user.save()
        return user
