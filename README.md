# Face Recognition Attendance System
### Built with Django + OpenCV + scikit-learn

---

## Project Structure

```
face_attendance_django/
│
├── manage.py
├── requirements.txt
├── README.md
│
├── face_attendance_project/          # Django project settings
│   ├── __init__.py
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
│
├── attendance/                       # Main Django app
│   ├── __init__.py
│   ├── apps.py
│   ├── admin.py
│   ├── models.py                     # Student + Attendance models
│   ├── views.py                      # All page + API views
│   ├── urls.py                       # URL routing
│   ├── templates/attendance/
│   │   ├── base.html                 # Shared layout + sidebar
│   │   ├── home.html                 # Dashboard
│   │   ├── register.html             # Student registration + webcam capture
│   │   ├── train.html                # Train the model
│   │   ├── take_attendance.html      # Real-time attendance
│   │   └── records.html              # View + export records
│   └── static/attendance/
│       ├── css/style.css             # Full dark-theme UI
│       └── js/main.js                # Shared JS utilities
│
├── face_scripts/                     # Face recognition logic
│   ├── __init__.py
│   ├── face_trainer.py               # Training pipeline (KNN)
│   └── face_recognizer.py            # Real-time recognition
│
├── media/
│   ├── student_images/               # Face images per student
│   │   └── <student_id>/
│   │       ├── STU001_1.jpg
│   │       └── ...
│   └── trainer/
│       ├── trainer.pkl               # Trained KNN model
│       └── labels.json               # student_id → name map
│
└── attendance_records/               # CSV files per day
    └── attendance_2024-01-15.csv
```

---

## Step-by-Step Setup

### 1. Create a virtual environment
```bash
python -m venv venv

# On Windows:
venv\Scripts\activate

# On macOS/Linux:
source venv/bin/activate
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Apply database migrations
```bash
python manage.py migrate
```

### 4. (Optional) Create an admin superuser
```bash
python manage.py createsuperuser
```

### 5. Run the development server
```bash
python manage.py runserver
```

### 6. Open the app
Visit **http://127.0.0.1:8000** in your browser.

---

## How to Use

### Step 1 – Register a Student
1. Go to **Register Student** page.
2. Enter the Student ID and Full Name, click **Register Student**.
3. Click **Start Camera** — the webcam will open.
4. Stay still and face the camera. Images are captured automatically (30 total).
5. Press **Space** to capture manually if needed.

### Step 2 – Train the Model
1. Go to **Train Model** page.
2. Click **Train Model**.
3. Wait for the "Training Complete" confirmation.
4. Re-train whenever new students are added.

### Step 3 – Take Attendance
1. Go to **Take Attendance** page.
2. Click **Start Recognition**.
3. Students look at the camera — attendance is marked automatically.
4. Recognised names appear in the live feed panel.

### Step 4 – View Records
1. Go to **Attendance Records**.
2. Select a date from the dropdown.
3. Click **Export CSV** to download the file.

---

## API Endpoints (used internally by JavaScript)

| Method | URL | Description |
|--------|-----|-------------|
| POST | `/api/register-student/` | Register a new student |
| POST | `/api/capture-image/` | Save a face image |
| POST | `/api/train-model/` | Trigger model training |
| POST | `/api/recognize-frame/` | Recognise faces in a frame |
| GET  | `/api/students/` | List all students |
| DELETE | `/api/delete-student/<id>/` | Delete a student |
| GET  | `/api/export-csv/<date>/` | Download attendance CSV |

---

## Technical Notes

### Face Detection
- Uses **OpenCV Haarcascade** (`haarcascade_frontalface_default.xml`)
- Bundled with OpenCV — no external download needed

### Face Recognition
- Features: 100×100 grayscale + histogram equalisation → flattened vector
- Classifier: **K-Nearest Neighbours** (scikit-learn) with Euclidean distance
- Threshold: distance < 8000 → confident match (tune in `face_recognizer.py`)

### Attendance Storage
- **Database**: Django SQLite (source of truth, prevents duplicates)
- **CSV**: `attendance_records/attendance_YYYY-MM-DD.csv` (for export/sharing)

### Tips for Better Recognition
- Capture images in good, even lighting
- Capture from slightly different angles
- Minimum 10 images per student (30 recommended)
- Re-train after adding new students
- Adjust `DISTANCE_THRESHOLD` in `face_recognizer.py` for your environment

---

## Requirements

```
Django==4.2.7
opencv-python==4.8.1.78
opencv-contrib-python==4.8.1.78
numpy==1.24.3
Pillow==10.1.0
pandas==2.1.3
scikit-learn==1.3.2
```
"# Face-Recognition-Attendance-System" 
