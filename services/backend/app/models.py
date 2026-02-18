from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class Student(Base):
    __tablename__ = "students"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_seen = Column(DateTime)

    embedding = relationship("FaceEmbedding", back_populates="student", uselist=False)


class FaceEmbedding(Base):
    __tablename__ = "face_embeddings"

    id = Column(Integer, primary_key=True)
    student_id = Column(String, ForeignKey("students.id"), nullable=False, unique=True)
    vector_json = Column(Text, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow)

    student = relationship("Student", back_populates="embedding")


class AttendanceSession(Base):
    __tablename__ = "attendance_sessions"

    token = Column(String, primary_key=True)
    professor_id = Column(String, nullable=False)
    classroom_id = Column(String, nullable=False)
    allowed_bssids = Column(Text, nullable=True)
    center_lat = Column(Float)
    center_lon = Column(Float)
    radius_meters = Column(Float)
    expires_at = Column(DateTime, nullable=False)
    activity_question = Column(Text, nullable=False)
    activity_options = Column(Text, nullable=False)
    activity_correct = Column(String, nullable=False)


class AttendanceRecord(Base):
    __tablename__ = "attendance_records"

    id = Column(Integer, primary_key=True)
    student_id = Column(String, nullable=False)
    session_token = Column(String, nullable=False)
    status = Column(String, nullable=False)
    confidence = Column(Float, nullable=False)
    breakdown_json = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class ActivityResponse(Base):
    __tablename__ = "activity_responses"

    id = Column(Integer, primary_key=True)
    student_id = Column(String, nullable=False)
    session_token = Column(String, nullable=False)
    answer = Column(String, nullable=False)
    is_correct = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class SecurityLog(Base):
    __tablename__ = "security_logs"

    id = Column(Integer, primary_key=True)
    event_type = Column(String, nullable=False)
    details = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
