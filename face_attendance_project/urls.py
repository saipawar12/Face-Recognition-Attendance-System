"""
face_attendance_project/urls.py
Root URL configuration – delegates everything to the attendance app.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('attendance.urls')),   # all app URLs at root
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
