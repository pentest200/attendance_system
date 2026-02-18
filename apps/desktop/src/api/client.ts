import type {
  ActivityQuestion,
  AttendanceResult,
  ClientLocation,
  EnrollmentResult,
  SessionCreateResult
} from "../types";

const BASE_URL = "http://127.0.0.1:8088";

async function postJson<T>(path: string, body: unknown): Promise<T> {
  const response = await fetch(`${BASE_URL}${path}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify(body)
  });

  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || `Request failed: ${response.status}`);
  }

  return response.json() as Promise<T>;
}

export async function enrollStudent(payload: {
  studentId: string;
  name: string;
  frames: string[];
}): Promise<EnrollmentResult> {
  return postJson<EnrollmentResult>("/api/enroll", payload);
}

export async function startAttendance(payload: {
  studentId: string;
  sessionToken: string;
}): Promise<ActivityQuestion> {
  return postJson<ActivityQuestion>("/api/attendance/start", payload);
}

export async function submitAttendance(payload: {
  studentId: string;
  sessionToken: string;
  frames: string[];
  activityAnswer: string;
  clientLocation?: ClientLocation;
}): Promise<AttendanceResult> {
  return postJson<AttendanceResult>("/api/attendance/verify", payload);
}

export async function createSession(payload: {
  professorId: string;
  classroomId: string;
  durationMinutes: number;
  allowedBssids: string[];
  location?: {
    centerLat: number;
    centerLon: number;
    radiusMeters: number;
  };
  activity: {
    question: string;
    options: string[];
    correctOption: string;
  };
}): Promise<SessionCreateResult> {
  return postJson<SessionCreateResult>("/api/session/create", payload);
}
