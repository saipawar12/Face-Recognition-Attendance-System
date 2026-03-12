"""
attendance/admin.py
Register models with Django Admin for easy management.
"""
from django.contrib import admin
from .models import Student, Attendance


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display  = ('student_id', 'name', 'image_count', 'registered_at')
    search_fields = ('student_id', 'name')
    ordering      = ('student_id',)


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display  = ('student', 'date', 'time', 'confidence')
    list_filter   = ('date',)
    search_fields = ('student__student_id', 'student__name')
    ordering      = ('-date', '-time')
