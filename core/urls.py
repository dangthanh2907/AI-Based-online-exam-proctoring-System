from django.urls import path
from . import views

urlpatterns=[
    path("dang-ky/",views.register,name="register"),
    path("",views.dashboard,name="dashboard"),
    path("ky-thi/<int:pk>/",views.exam_detail,name="exam_detail"),
    path("ky-thi/<int:pk>/kiem-tra/",views.precheck,name="precheck"),
    path("ky-thi/<int:pk>/bat-dau/",views.start_exam,name="start_exam"),
    path("lam-bai/<int:pk>/",views.take_exam,name="take_exam"),
    path("lam-bai/<int:pk>/luu/",views.autosave,name="autosave"),
    path("lam-bai/<int:pk>/nop/",views.submit,name="submit"),
    path("lam-bai/<int:pk>/ket-qua/",views.result,name="result"),
    path("giam-sat/<int:pk>/frame/",views.ingest_frame,name="ingest_frame"),
    path("giam-sat/<int:pk>/su-kien/",views.browser_event,name="browser_event"),
    path("giang-vien/ky-thi/<int:pk>/",views.monitor,name="monitor"),
    path("giang-vien/bao-cao/<int:pk>/",views.report,name="report"),
    path("giang-vien/canh-bao/<int:pk>/",views.review,name="review"),
    path("giang-vien/ket-luan/<int:pk>/",views.finalize,name="finalize"),
    path("giang-vien/xuat-excel/<int:pk>/",views.export_xlsx,name="export_xlsx"),
]
