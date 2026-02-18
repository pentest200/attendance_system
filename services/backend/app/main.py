from datetime import datetime, timedelta
import json
from typing import Generator

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from .config import ALLOWED_ORIGINS, DEFAULT_ALLOWED_ORIGINS, MIN_IDENTITY_SIMILARITY
from .db import SessionLocal, engine
from .models import (
    AttendanceRecord,
    AttendanceSession,
    ActivityResponse,
    FaceEmbedding,
    SecurityLog,
    Student,
    Base
)
from .schemas import (
    AttendanceStartRequest,
    AttendanceStartResponse,
    AttendanceVerifyRequest,
    AttendanceVerifyResponse,
    CreateSessionRequest,
    CreateSessionResponse,
    EnrollmentRequest,
    EnrollmentResponse,
    HealthResponse
)
from .security import generate_session_token, serialize_json
from .services.activity import evaluate_activity
from .services.attendance import aggregate
from .services.embeddings import (
    average_embeddings,
    cosine_similarity,
    parse_frames,
    compute_embedding
)
from .services.liveness import liveness_score
from .services.location import get_location
from .services.motion import motion_score
from .services.wifi import get_connected_bssid
from .utils.logging import get_logger

logger = get_logger(__name__)

app = FastAPI(title="Attendance Backend", version="0.1.0")

allowed_origins = ALLOWED_ORIGINS or DEFAULT_ALLOWED_ORIGINS
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


@app.on_event("startup")
def on_startup() -> None:
    Base.metadata.create_all(bind=engine)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.post("/api/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="ok")


@app.post("/api/session/create", response_model=CreateSessionResponse)
def create_session(
    payload: CreateSessionRequest,
    db: Session = Depends(get_db)
) -> CreateSessionResponse:
    token = generate_session_token()
    expires_at = datetime.utcnow() + timedelta(minutes=payload.durationMinutes)
    allowed_bssids = [value.lower() for value in payload.allowedBssids]

    session = AttendanceSession(
        token=token,
        professor_id=payload.professorId,
        classroom_id=payload.classroomId,
        allowed_bssids=serialize_json(allowed_bssids),
        expires_at=expires_at,
        activity_question=payload.activity.question,
        activity_options=serialize_json(payload.activity.options),
        activity_correct=payload.activity.correctOption,
        center_lat=payload.location.centerLat if payload.location else None,
        center_lon=payload.location.centerLon if payload.location else None,
        radius_meters=payload.location.radiusMeters if payload.location else None
    )

    db.add(session)
    db.commit()

    return CreateSessionResponse(sessionToken=token, expiresAt=expires_at)


@app.post("/api/enroll", response_model=EnrollmentResponse)
def enroll_student(
    payload: EnrollmentRequest,
    db: Session = Depends(get_db)
) -> EnrollmentResponse:
    frames, notes = parse_frames(payload.frames)
    if not frames:
        raise HTTPException(status_code=400, detail="No valid frames")

    embeddings = []
    for frame in frames:
        try:
            embeddings.append(compute_embedding(frame))
        except ValueError:
            notes.append("No single dominant face detected")

    if not embeddings:
        raise HTTPException(status_code=400, detail="No usable face frames")

    averaged = average_embeddings(embeddings)

    student = db.query(Student).filter(Student.id == payload.studentId).first()
    if student is None:
        student = Student(id=payload.studentId, name=payload.name)
        db.add(student)
    else:
        student.name = payload.name

    embedding = db.query(FaceEmbedding).filter(
        FaceEmbedding.student_id == payload.studentId
    ).first()
    if embedding is None:
        embedding = FaceEmbedding(
            student_id=payload.studentId,
            vector_json=json.dumps(averaged)
        )
        db.add(embedding)
        status = "ENROLLED"
    else:
        embedding.vector_json = json.dumps(averaged)
        status = "UPDATED"

    db.commit()

    if notes:
        db.add(SecurityLog(event_type="frame_parse", details="; ".join(notes)))
        db.commit()

    return EnrollmentResponse(
        studentId=payload.studentId,
        embeddingSize=len(averaged),
        status=status
    )


@app.post("/api/attendance/start", response_model=AttendanceStartResponse)
def attendance_start(
    payload: AttendanceStartRequest,
    db: Session = Depends(get_db)
) -> AttendanceStartResponse:
    session = db.query(AttendanceSession).filter(
        AttendanceSession.token == payload.sessionToken
    ).first()

    if session is None or session.expires_at < datetime.utcnow():
        raise HTTPException(status_code=403, detail="Invalid session token")

    return AttendanceStartResponse(
        sessionToken=session.token,
        question=session.activity_question,
        options=json.loads(session.activity_options)
    )


@app.post("/api/attendance/verify", response_model=AttendanceVerifyResponse)
def attendance_verify(
    payload: AttendanceVerifyRequest,
    db: Session = Depends(get_db)
) -> AttendanceVerifyResponse:
    session = db.query(AttendanceSession).filter(
        AttendanceSession.token == payload.sessionToken
    ).first()
    if session is None or session.expires_at < datetime.utcnow():
        raise HTTPException(status_code=403, detail="Invalid session token")

    student = db.query(Student).filter(Student.id == payload.studentId).first()
    if student is None or student.embedding is None:
        raise HTTPException(status_code=404, detail="Student not enrolled")

    frames, notes = parse_frames(payload.frames)
    if not frames:
        raise HTTPException(status_code=400, detail="No valid frames")

    stored_embedding = json.loads(student.embedding.vector_json)
    live_embeddings = []
    for frame in frames:
        try:
            live_embeddings.append(compute_embedding(frame))
        except ValueError:
            notes.append("No single dominant face detected")

    if not live_embeddings:
        raise HTTPException(status_code=400, detail="No usable face frames")

    live_embedding = average_embeddings(live_embeddings)
    similarity = cosine_similarity(stored_embedding, live_embedding)

    if similarity >= 0.9:
        identity_score = 1.0
    elif similarity >= 0.8:
        identity_score = 0.6
    else:
        identity_score = 0.2
        notes.append("Face similarity below threshold")

    liveness, liveness_note = liveness_score(frames)
    if liveness_note:
        notes.append(liveness_note)

    wifi_info = get_connected_bssid()
    allowed = json.loads(session.allowed_bssids or "[]")
    wifi_score = 0.5
    wifi_available = False
    if wifi_info.get("bssid"):
        detected_bssid = wifi_info["bssid"].lower()
        wifi_available = True
        wifi_score = 1.0 if detected_bssid in allowed else 0.2
    else:
        notes.append(wifi_info.get("note", "Wi-Fi unavailable"))

    if payload.clientLocation:
        location = {
            "lat": payload.clientLocation.lat,
            "lon": payload.clientLocation.lon,
            "note": "Client location"
        }
    else:
        location = get_location()
    location_available = location.get("lat") is not None
    location_score = 0.5
    if location_available and session.center_lat is not None:
        distance_ok = (
            abs(location["lat"] - session.center_lat) < 0.001
            and abs(location["lon"] - session.center_lon) < 0.001
        )
        location_score = 1.0 if distance_ok else 0.2
    elif session.center_lat is not None:
        notes.append(location.get("note", "Location unavailable"))

    motion = motion_score(frames)

    activity_eval = evaluate_activity(payload.activityAnswer, session.activity_correct)
    activity_score = activity_eval["score"]

    scores = {
        "identity": identity_score,
        "liveness": liveness,
        "wifi": wifi_score,
        "location": location_score,
        "motion": motion,
        "activity": activity_score
    }

    availability = {
        "identity": True,
        "liveness": True,
        "wifi": wifi_available,
        "location": location_available,
        "motion": True,
        "activity": True
    }

    confidence = aggregate(scores, availability)
    identity_ok = similarity >= MIN_IDENTITY_SIMILARITY
    if not identity_ok:
        status = "ABSENT"
        confidence = min(confidence, 0.49)
    else:
        status = "PRESENT" if confidence >= 0.75 else "ABSENT"

    db.add(
        AttendanceRecord(
            student_id=payload.studentId,
            session_token=session.token,
            status=status,
            confidence=confidence * 100.0,
            breakdown_json=json.dumps(scores)
        )
    )

    db.add(
        ActivityResponse(
            student_id=payload.studentId,
            session_token=session.token,
            answer=payload.activityAnswer,
            is_correct=activity_eval["is_correct"]
        )
    )

    if notes:
        db.add(SecurityLog(event_type="attendance_notes", details="; ".join(notes)))

    db.commit()

    return AttendanceVerifyResponse(
        status=status,
        confidence=round(confidence * 100.0, 2),
        breakdown=scores,
        notes=notes
    )
