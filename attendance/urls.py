"""
attendance/urls.py
===================
URL patterns for the attendance app.
"""

from django.urls import path
from . import views

app_name = 'attendance'

urlpatterns = [
    # ── Pages ─────────────────────────────────────────────────────────────
    path('',                    views.home,           name='home'),
    path('register/',           views.register,       name='register'),
    path('train/',              views.train,          name='train'),
    path('take-attendance/',    views.take_attendance, name='take_attendance'),
    path('records/',            views.records,        name='records'),

    # ── AJAX / API endpoints ──────────────────────────────────────────────
    path('api/register-student/',  views.api_register_student,  name='api_register_student'),
    path('api/capture-image/',     views.api_capture_image,     name='api_capture_image'),
    path('api/train-model/',       views.api_train_model,       name='api_train_model'),
    path('api/recognize-frame/',   views.api_recognize_frame,   name='api_recognize_frame'),
    path('api/students/',          views.api_students,          name='api_students'),
    path('api/delete-student/<str:student_id>/', views.api_delete_student, name='api_delete_student'),
    path('api/export-csv/<str:date_str>/',       views.api_export_csv,     name='api_export_csv'),
]
