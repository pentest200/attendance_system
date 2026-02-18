from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str


class ActivityQuestionPayload(BaseModel):
    question: str
    options: List[str]
    correctOption: str


class LocationPayload(BaseModel):
    centerLat: float
    centerLon: float
    radiusMeters: float


class CreateSessionRequest(BaseModel):
    professorId: str
    classroomId: str
    durationMinutes: int = Field(ge=1, le=240)
    allowedBssids: List[str] = []
    location: Optional[LocationPayload] = None
    activity: ActivityQuestionPayload


class CreateSessionResponse(BaseModel):
    sessionToken: str
    expiresAt: datetime


class EnrollmentRequest(BaseModel):
    studentId: str
    name: str
    frames: List[str]


class EnrollmentResponse(BaseModel):
    studentId: str
    embeddingSize: int
    status: str


class AttendanceStartRequest(BaseModel):
    studentId: str
    sessionToken: str


class AttendanceStartResponse(BaseModel):
    sessionToken: str
    question: str
    options: List[str]


class AttendanceVerifyRequest(BaseModel):
    studentId: str
    sessionToken: str
    frames: List[str]
    activityAnswer: str
    clientLocation: Optional["ClientLocationPayload"] = None


class ClientLocationPayload(BaseModel):
    lat: float
    lon: float
    accuracyMeters: Optional[float] = None


class AttendanceVerifyResponse(BaseModel):
    status: str
    confidence: float
    breakdown: dict
    notes: List[str]
