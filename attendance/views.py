"""
attendance/views.py
====================
All Django views for the Face Recognition Attendance System.

Page views  : home, register, train, take_attendance, records
API views   : api_register_student, api_capture_image, api_train_model,
              api_recognize_frame, api_students, api_delete_student,
              api_export_csv
"""

import os
import cv2
import json
import base64
import numpy as np
import pandas as pd
from datetime import date, datetime

from django.shortcuts import render
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST, require_GET
from django.conf import settings
from django.utils import timezone

from .models import Student, Attendance
from face_scripts.face_trainer import train_model
from face_scripts.face_recognizer import recognize_frame


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _today_csv_path() -> str:
    """Return the absolute path for today's attendance CSV file."""
    date_str = date.today().strftime("%Y-%m-%d")
    return os.path.join(settings.ATTENDANCE_DIR, f"attendance_{date_str}.csv")


def _write_attendance_csv(student: Student, attendance_date: date, time_str: str):
    """
    Append one attendance row to the daily CSV file.
    Creates the file with headers if it doesn't exist yet.
    """
    csv_path = _today_csv_path()
    row = {
        "StudentID": student.student_id,
        "Name":      student.name,
        "Date":      attendance_date.strftime("%Y-%m-%d"),
        "Time":      time_str,
    }
    if os.path.exists(csv_path):
        df = pd.read_csv(csv_path)
        # Guard against duplicate rows in the CSV as well
        if not ((df["StudentID"] == student.student_id) &
                (df["Date"] == row["Date"])).any():
            df = pd.concat([df, pd.DataFrame([row])], ignore_index=True)
            df.to_csv(csv_path, index=False)
    else:
        pd.DataFrame([row]).to_csv(csv_path, index=False)


# ─── Page Views ───────────────────────────────────────────────────────────────

def home(request):
    """Dashboard: show system statistics."""
    total_students   = Student.objects.count()
    today_attendance = Attendance.objects.filter(date=date.today()).count()
    model_trained    = os.path.exists(
        os.path.join(settings.TRAINER_DIR, "trainer.pkl")
    )
    total_records    = Attendance.objects.count()

    context = {
        "total_students":   total_students,
        "today_attendance": today_attendance,
        "model_trained":    model_trained,
        "total_records":    total_records,
    }
    return render(request, "attendance/home.html", context)


def register(request):
    """Student registration page."""
    return render(request, "attendance/register.html")


def train(request):
    """Train the face recognition model page."""
    students     = Student.objects.all()
    model_trained = os.path.exists(
        os.path.join(settings.TRAINER_DIR, "trainer.pkl")
    )
    context = {
        "students":     students,
        "model_trained": model_trained,
    }
    return render(request, "attendance/train.html", context)


def take_attendance(request):
    """Real-time attendance taking page."""
    model_trained = os.path.exists(
        os.path.join(settings.TRAINER_DIR, "trainer.pkl")
    )
    return render(request, "attendance/take_attendance.html",
                  {"model_trained": model_trained})


def records(request):
    """Attendance records page – filter by date."""
    # Build a list of dates that have records in the DB
    dates_with_records = (
        Attendance.objects
        .dates('date', 'day', order='DESC')
    )

    selected_date_str = request.GET.get("date", "")
    attendance_list   = []

    if selected_date_str:
        try:
            sel_date        = datetime.strptime(selected_date_str, "%Y-%m-%d").date()
            attendance_list = (
                Attendance.objects
                .filter(date=sel_date)
                .select_related("student")
                .order_by("time")
            )
        except ValueError:
            pass
    elif dates_with_records:
        # Default: most recent date
        sel_date        = dates_with_records[0]
        selected_date_str = sel_date.strftime("%Y-%m-%d")
        attendance_list = (
            Attendance.objects
            .filter(date=sel_date)
            .select_related("student")
            .order_by("time")
        )

    context = {
        "dates_with_records": dates_with_records,
        "selected_date":      selected_date_str,
        "attendance_list":    attendance_list,
    }
    return render(request, "attendance/records.html", context)


# ─── API Views ────────────────────────────────────────────────────────────────

@csrf_exempt
@require_POST
def api_register_student(request):
    """
    POST /api/register-student/
    Body: { student_id, name }
    Creates a Student record in the database.
    """
    try:
        data       = json.loads(request.body)
        student_id = data.get("student_id", "").strip()
        name       = data.get("name", "").strip()

        if not student_id or not name:
            return JsonResponse({"success": False,
                                 "message": "Student ID and Name are required."})

        if Student.objects.filter(student_id=student_id).exists():
            return JsonResponse({"success": False,
                                 "message": f"Student ID '{student_id}' is already registered."})

        student = Student.objects.create(student_id=student_id, name=name)

        # Create the image directory for this student
        os.makedirs(student.image_dir, exist_ok=True)

        return JsonResponse({
            "success":    True,
            "message":    f"Student '{name}' registered successfully!",
            "student_id": student_id,
        })
    except Exception as e:
        return JsonResponse({"success": False, "message": str(e)})


@csrf_exempt
@require_POST
def api_capture_image(request):
    """
    POST /api/capture-image/
    Body: { student_id, image }   (image is base64 data-URL)
    Detects face in the frame and saves the cropped grayscale image to disk.
    """
    try:
        data       = json.loads(request.body)
        student_id = data.get("student_id", "").strip()
        image_b64  = data.get("image", "")

        if not student_id or not image_b64:
            return JsonResponse({"success": False, "message": "Missing data."})

        # Fetch student from DB
        try:
            student = Student.objects.get(student_id=student_id)
        except Student.DoesNotExist:
            return JsonResponse({"success": False,
                                 "message": "Student not found. Register first."})

        # Maximum images per student
        MAX_IMAGES = 30
        if student.image_count >= MAX_IMAGES:
            return JsonResponse({
                "success":     False,
                "message":     f"Already captured {MAX_IMAGES} images. You can train the model now.",
                "image_count": student.image_count,
            })

        # ── Decode base64 image ──────────────────────────────────────────
        header, encoded = image_b64.split(",", 1)
        img_bytes = base64.b64decode(encoded)
        nparr     = np.frombuffer(img_bytes, np.uint8)
        frame     = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        if frame is None:
            return JsonResponse({"success": False, "message": "Invalid image data."})

        # ── Detect face with Haarcascade ─────────────────────────────────
        gray    = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        )
        faces = cascade.detectMultiScale(
            gray, scaleFactor=1.3, minNeighbors=5, minSize=(80, 80)
        )

        if len(faces) == 0:
            return JsonResponse({"success": False,
                                 "message": "No face detected. Please look directly at the camera."})

        # ── Save the largest detected face crop ──────────────────────────
        x, y, w, h   = max(faces, key=lambda f: f[2] * f[3])  # largest face
        face_crop    = gray[y:y+h, x:x+w]
        face_resized = cv2.resize(face_crop, (200, 200))
        face_eq      = cv2.equalizeHist(face_resized)           # normalise lighting

        os.makedirs(student.image_dir, exist_ok=True)
        new_count = student.image_count + 1
        img_path  = os.path.join(student.image_dir, f"{student_id}_{new_count}.jpg")
        cv2.imwrite(img_path, face_eq)

        # Update count in DB
        student.image_count = new_count
        student.save(update_fields=["image_count"])

        return JsonResponse({
            "success":     True,
            "message":     f"Image {new_count}/{MAX_IMAGES} captured successfully.",
            "image_count": new_count,
            "max_images":  MAX_IMAGES,
        })

    except Exception as e:
        return JsonResponse({"success": False, "message": f"Error: {str(e)}"})


@csrf_exempt
@require_POST
def api_train_model(request):
    """
    POST /api/train-model/
    Triggers the face recognition model training pipeline.
    """
    try:
        # Build a simple dict of {student_id: name} for the trainer
        students_map = {s.student_id: s.name
                        for s in Student.objects.all()}

        result = train_model(
            student_img_dir=str(settings.STUDENT_IMAGES_DIR),
            trainer_dir=str(settings.TRAINER_DIR),
            students=students_map,
        )
        return JsonResponse(result)
    except Exception as e:
        return JsonResponse({"success": False, "message": str(e)})


@csrf_exempt
@require_POST
def api_recognize_frame(request):
    """
    POST /api/recognize-frame/
    Body: { image }   (base64 data-URL from webcam)
    Runs face recognition; marks attendance in DB + CSV if confident match.
    """
    try:
        data      = json.loads(request.body)
        image_b64 = data.get("image", "")

        if not image_b64:
            return JsonResponse({"success": False, "faces": []})

        # Decode image
        header, encoded = image_b64.split(",", 1)
        img_bytes = base64.b64decode(encoded)
        nparr     = np.frombuffer(img_bytes, np.uint8)
        frame     = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        if frame is None:
            return JsonResponse({"success": False, "faces": [],
                                 "error": "Invalid image"})

        # Build students map for recognizer
        students_map = {s.student_id: s.name
                        for s in Student.objects.all()}

        # Run recognition
        face_results = recognize_frame(
            frame=frame,
            trainer_dir=str(settings.TRAINER_DIR),
            students=students_map,
        )

        # Mark attendance for confident recognitions
        newly_marked = []
        for r in face_results:
            if r.get("confident") and r.get("student_id") != "Unknown":
                try:
                    student     = Student.objects.get(student_id=r["student_id"])
                    today       = date.today()
                    time_str    = datetime.now().strftime("%H:%M:%S")
                    confidence  = r.get("confidence_pct", 0.0)

                    # get_or_create prevents duplicates (unique_together constraint)
                    obj, created = Attendance.objects.get_or_create(
                        student=student,
                        date=today,
                        defaults={"confidence": confidence},
                    )
                    if created:
                        _write_attendance_csv(student, today, time_str)
                        newly_marked.append(student.name)

                except Student.DoesNotExist:
                    pass

        return JsonResponse({
            "success":      True,
            "faces":        face_results,
            "newly_marked": newly_marked,
        })

    except Exception as e:
        return JsonResponse({"success": False, "faces": [], "error": str(e)})


@require_GET
def api_students(request):
    """GET /api/students/ – return all students as JSON."""
    data = list(Student.objects.values(
        "student_id", "name", "registered_at", "image_count"
    ))
    return JsonResponse({"students": data})


@csrf_exempt
def api_delete_student(request, student_id):
    """DELETE /api/delete-student/<student_id>/ – remove a student."""
    if request.method != "DELETE":
        return JsonResponse({"success": False, "message": "Method not allowed."}, status=405)
    try:
        student = Student.objects.get(student_id=student_id)
        # Remove images from disk
        import shutil
        if os.path.exists(student.image_dir):
            shutil.rmtree(student.image_dir)
        student.delete()
        return JsonResponse({"success": True, "message": "Student deleted."})
    except Student.DoesNotExist:
        return JsonResponse({"success": False, "message": "Student not found."})


@require_GET
def api_export_csv(request, date_str):
    """GET /api/export-csv/<YYYY-MM-DD>/ – download the CSV for that date."""
    csv_path = os.path.join(
        settings.ATTENDANCE_DIR, f"attendance_{date_str}.csv"
    )
    if not os.path.exists(csv_path):
        return HttpResponse("No attendance record found for this date.", status=404)

    with open(csv_path, "rb") as f:
        response = HttpResponse(f.read(), content_type="text/csv")
        response["Content-Disposition"] = (
            f'attachment; filename="attendance_{date_str}.csv"'
        )
        return response
