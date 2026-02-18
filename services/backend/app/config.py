import os

DB_PATH = os.getenv("ATTENDANCE_DB_PATH", "attendance.sqlite3")
SECRET_KEY = os.getenv("ATTENDANCE_SECRET_KEY", "dev-secret-change")
ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv("ATTENDANCE_ALLOWED_ORIGINS", "").split(",")
    if origin.strip()
]
DEFAULT_ALLOWED_ORIGINS = ["http://localhost:1420", "http://127.0.0.1:1420"]
MIN_IDENTITY_SIMILARITY = float(os.getenv("ATTENDANCE_MIN_IDENTITY_SIMILARITY", "0.82"))
