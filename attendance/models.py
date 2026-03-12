"""
attendance/models.py
=====================
Django models for the Face Recognition Attendance System.

Two models:
  Student   – stores student profile info + path to their face-image folder
  Attendance – records each attendance event (linked to a Student)

Note: Attendance is *also* written to CSV files for easy export/sharing.
      The CSV is the primary reporting medium; the DB is the source of truth.
"""

from django.db import models
from django.utils import timezone


class Student(models.Model):
    """
    Represents a registered student in the system.
    Face images are stored on disk under:
        media/student_images/<student_id>/
    """
    student_id   = models.CharField(max_length=50, unique=True,
                                    verbose_name="Student ID")
    name         = models.CharField(max_length=150, verbose_name="Full Name")
    registered_at = models.DateTimeField(default=timezone.now,
                                         verbose_name="Registration Date")
    image_count  = models.PositiveIntegerField(default=0,
                                               verbose_name="Captured Images")

    class Meta:
        ordering = ['student_id']
        verbose_name = "Student"
        verbose_name_plural = "Students"

    def __str__(self):
        return f"{self.student_id} – {self.name}"

    @property
    def image_dir(self):
        """Absolute path to this student's face-image directory."""
        from django.conf import settings
        import os
        return os.path.join(settings.STUDENT_IMAGES_DIR, self.student_id)


class Attendance(models.Model):
    """
    Records a single attendance event.
    Each student can only be marked once per calendar date.
    """
    student     = models.ForeignKey(Student, on_delete=models.CASCADE,
                                    related_name='attendances')
    date        = models.DateField(default=timezone.now,
                                   verbose_name="Date")
    time        = models.TimeField(auto_now_add=True,
                                   verbose_name="Time")
    marked_at   = models.DateTimeField(auto_now_add=True)
    # confidence score returned by the recogniser (0-100)
    confidence  = models.FloatField(default=0.0,
                                    verbose_name="Confidence %")

    class Meta:
        # Prevent duplicate entries for the same student on the same day
        unique_together = ('student', 'date')
        ordering = ['-date', '-time']
        verbose_name = "Attendance Record"
        verbose_name_plural = "Attendance Records"

    def __str__(self):
        return f"{self.student.name} – {self.date} {self.time}"
