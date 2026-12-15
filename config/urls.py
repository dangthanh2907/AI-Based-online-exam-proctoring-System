from django.conf import settings
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.http import HttpResponse
from django.urls import include,path,re_path
from core import views as core_views
urlpatterns=[path("healthz",lambda request:HttpResponse("ok"),name="healthz"),path("admin/",admin.site.urls),path("dang-nhap/",auth_views.LoginView.as_view(template_name="registration/login.html"),name="login"),path("dang-xuat/",auth_views.LogoutView.as_view(),name="logout"),re_path(r"^media/(?P<path>.+)$",core_views.protected_media,name="media"),path("",include("core.urls"))]