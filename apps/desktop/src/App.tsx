import { useRef, useState } from "react";
import {
  createSession,
  enrollStudent,
  startAttendance,
  submitAttendance
} from "./api/client";
import ActivityPrompt from "./components/ActivityPrompt";
import StatusPill from "./components/StatusPill";
import type {
  ActivityQuestion,
  AttendanceResult,
  ClientLocation,
  EnrollmentResult,
  SessionCreateResult
} from "./types";
import { collectAttendanceFrames } from "./modules/attendance";
import { collectEnrollmentFrames } from "./modules/enrollment";

const CAMERA_LABELS = [
  "Look straight",
  "Turn left",
  "Turn right",
  "Look up",
  "Look down"
];

export default function App() {
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);

  const [studentId, setStudentId] = useState("");
  const [studentName, setStudentName] = useState("");
  const [sessionToken, setSessionToken] = useState("");
  const [statusText, setStatusText] = useState("Idle");
  const [cameraStatus, setCameraStatus] = useState("Camera not started");
  const [activityQuestion, setActivityQuestion] = useState<ActivityQuestion | null>(
    null
  );
  const [activityAnswer, setActivityAnswer] = useState("");
  const [attendanceResult, setAttendanceResult] = useState<AttendanceResult | null>(
    null
  );
  const [enrollmentResult, setEnrollmentResult] = useState<EnrollmentResult | null>(
    null
  );
  const [professorId, setProfessorId] = useState("PROF-001");
  const [classroomId, setClassroomId] = useState("ROOM-101");
  const [durationMinutes, setDurationMinutes] = useState(45);
  const [allowedBssids, setAllowedBssids] = useState("");
  const [centerLat, setCenterLat] = useState("");
  const [centerLon, setCenterLon] = useState("");
  const [radiusMeters, setRadiusMeters] = useState("");
  const [activityText, setActivityText] = useState(
    "What color is the projector screen right now?"
  );
  const [optionA, setOptionA] = useState("White");
  const [optionB, setOptionB] = useState("Black");
  const [optionC, setOptionC] = useState("Blue");
  const [optionD, setOptionD] = useState("Green");
  const [correctOption, setCorrectOption] = useState("A");
  const [sessionResult, setSessionResult] = useState<SessionCreateResult | null>(
    null
  );
  const [clientLocation, setClientLocation] = useState<ClientLocation | null>(
    null
  );
  const [locationStatus, setLocationStatus] = useState("Location not requested");

  const detectionEntries = attendanceResult
    ? Object.entries(attendanceResult.breakdown)
    : [];

  const weights: Record<string, number> = {
    identity: 30,
    liveness: 20,
    wifi: 15,
    location: 10,
    motion: 10,
    activity: 10
  };

  const getTone = (value: number) => {
    if (value >= 0.75) {
      return "ok";
    }
    if (value >= 0.5) {
      return "warn";
    }
    return "error";
  };

  const startCamera = async () => {
    if (streamRef.current) {
      return;
    }

    try {
      setCameraStatus("Camera initializing...");
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { width: 1280, height: 720 },
        audio: false
      });
      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        await videoRef.current.play();
      }
      setCameraStatus("Camera ready");
    } catch (error) {
      console.error(error);
      setCameraStatus("Camera unavailable, continuing...");
    }
  };

  const stopCamera = () => {
    if (!streamRef.current) {
      return;
    }

    streamRef.current.getTracks().forEach((track) => track.stop());
    streamRef.current = null;
    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
    setCameraStatus("Camera stopped");
  };

  const handleEnrollment = async () => {
    setStatusText("Enrollment in progress...");
    setEnrollmentResult(null);
    await startCamera();

    const video = videoRef.current;
    if (!video) {
      setStatusText("Camera unavailable, enrollment stopped");
      return;
    }

    const frames = await collectEnrollmentFrames(video, CAMERA_LABELS.length, 900);
    const payload = {
      studentId,
      name: studentName,
      frames
    };

    try {
      const result = await enrollStudent(payload);
      setEnrollmentResult(result);
      setStatusText("Enrollment completed");
    } catch (error) {
      console.error(error);
      setStatusText("Enrollment failed, check backend logs");
    }
  };

  const handleAttendanceStart = async () => {
    setStatusText("Starting attendance...");
    setAttendanceResult(null);
    setActivityAnswer("");
    await startCamera();

    try {
      const question = await startAttendance({ studentId, sessionToken });
      setActivityQuestion(question);
      setStatusText("Waiting for activity response...");
    } catch (error) {
      console.error(error);
      setStatusText("Session validation failed");
    }
  };

  const handleAttendanceSubmit = async () => {
    const video = videoRef.current;
    if (!video) {
      setStatusText("Camera unavailable, attendance stopped");
      return;
    }

    setStatusText("Verifying attendance...");

    try {
      const frames = await collectAttendanceFrames(video, 10, 350);
      const result = await submitAttendance({
        studentId,
        sessionToken,
        frames,
        activityAnswer,
        clientLocation: clientLocation ?? undefined
      });
      setAttendanceResult(result);
      setStatusText("Verification complete");
    } catch (error) {
      console.error(error);
      setStatusText("Verification failed, check backend logs");
    }
  };

  const handleLocationPermission = () => {
    if (!navigator.geolocation) {
      setLocationStatus("Geolocation not supported");
      return;
    }

    setLocationStatus("Requesting location permission...");
    navigator.geolocation.getCurrentPosition(
      (position) => {
        setClientLocation({
          lat: position.coords.latitude,
          lon: position.coords.longitude,
          accuracyMeters: position.coords.accuracy
        });
        setLocationStatus("Location permission granted");
      },
      (error) => {
        console.error(error);
        setLocationStatus("Location permission denied");
      },
      { enableHighAccuracy: false, timeout: 5000, maximumAge: 10000 }
    );
  };

  const handleSessionCreate = async () => {
    setStatusText("Creating session...");
    setSessionResult(null);

    const options = [optionA, optionB, optionC, optionD];
    const bssids = allowedBssids
      .split(",")
      .map((value) => value.trim())
      .filter(Boolean);

    if (bssids.length === 0) {
      setStatusText("Allowed BSSIDs are required");
      return;
    }

    const lat = centerLat.trim();
    const lon = centerLon.trim();
    const radius = radiusMeters.trim();
    let location = undefined;

    if (lat || lon || radius) {
      const parsedLat = Number(lat);
      const parsedLon = Number(lon);
      const parsedRadius = Number(radius);

      if (
        Number.isNaN(parsedLat) ||
        Number.isNaN(parsedLon) ||
        Number.isNaN(parsedRadius)
      ) {
        setStatusText("Geofence values must be valid numbers");
        return;
      }

      location = {
        centerLat: parsedLat,
        centerLon: parsedLon,
        radiusMeters: parsedRadius
      };
    }

    try {
      const result = await createSession({
        professorId,
        classroomId,
        durationMinutes,
        allowedBssids: bssids,
        location,
        activity: {
          question: activityText,
          options,
          correctOption
        }
      });
      setSessionResult(result);
      setSessionToken(result.sessionToken);
      setStatusText("Session created");
    } catch (error) {
      console.error(error);
      setStatusText("Session creation failed");
    }
  };

  return (
    <div className="app">
      <header className="hero">
        <div>
          <h1>Attendance Desktop</h1>
          <p>Physical presence verification using sensor fusion.</p>
        </div>
        <div className="status">
          <StatusPill label={cameraStatus} tone="info" />
          <StatusPill label={statusText} tone="warn" />
        </div>
      </header>

      <main className="grid">
        <section className="panel">
          <h2>Professor panel</h2>
          <label>
            Professor ID
            <input
              value={professorId}
              onChange={(event) => setProfessorId(event.target.value)}
              placeholder="e.g. PROF-001"
            />
          </label>
          <label>
            Classroom ID
            <input
              value={classroomId}
              onChange={(event) => setClassroomId(event.target.value)}
              placeholder="e.g. ROOM-101"
            />
          </label>
          <label>
            Duration (minutes)
            <input
              type="number"
              min={1}
              max={240}
              value={durationMinutes}
              onChange={(event) => setDurationMinutes(Number(event.target.value))}
            />
          </label>
          <label>
            Allowed BSSIDs (comma separated)
            <input
              value={allowedBssids}
              onChange={(event) => setAllowedBssids(event.target.value)}
              placeholder="aa:bb:cc:dd:ee:ff, 11:22:33:44:55:66"
            />
          </label>
          <div className="panel panel-muted">
            <h3>Geofence (optional)</h3>
            <div className="row">
              <label className="field">
                Center lat
                <input
                  type="number"
                  step="0.000001"
                  value={centerLat}
                  onChange={(event) => setCenterLat(event.target.value)}
                  placeholder="27.7172"
                />
              </label>
              <label className="field">
                Center lon
                <input
                  type="number"
                  step="0.000001"
                  value={centerLon}
                  onChange={(event) => setCenterLon(event.target.value)}
                  placeholder="85.3240"
                />
              </label>
              <label className="field">
                Radius (m)
                <input
                  type="number"
                  step="1"
                  value={radiusMeters}
                  onChange={(event) => setRadiusMeters(event.target.value)}
                  placeholder="80"
                />
              </label>
            </div>
            <div className="note">
              Leave blank to skip location verification.
            </div>
          </div>
          <div className="panel panel-muted">
            <h3>In-class activity</h3>
            <label>
              Question
              <input
                value={activityText}
                onChange={(event) => setActivityText(event.target.value)}
              />
            </label>
            <label>
              Option A
              <input
                value={optionA}
                onChange={(event) => setOptionA(event.target.value)}
              />
            </label>
            <label>
              Option B
              <input
                value={optionB}
                onChange={(event) => setOptionB(event.target.value)}
              />
            </label>
            <label>
              Option C
              <input
                value={optionC}
                onChange={(event) => setOptionC(event.target.value)}
              />
            </label>
            <label>
              Option D
              <input
                value={optionD}
                onChange={(event) => setOptionD(event.target.value)}
              />
            </label>
            <label>
              Correct option
              <select
                value={correctOption}
                onChange={(event) => setCorrectOption(event.target.value)}
              >
                <option value="A">A</option>
                <option value="B">B</option>
                <option value="C">C</option>
                <option value="D">D</option>
              </select>
            </label>
          </div>
          <div className="row">
            <button type="button" onClick={handleSessionCreate}>
              Start class & generate token
            </button>
          </div>
          {sessionResult ? (
            <div className="result">
              Session token: {sessionResult.sessionToken}
              <div className="subtle">Expires: {sessionResult.expiresAt}</div>
            </div>
          ) : null}
        </section>

        <section className="panel">
          <h2>Student enrollment</h2>
          <label>
            Student ID
            <input
              value={studentId}
              onChange={(event) => setStudentId(event.target.value)}
              placeholder="e.g. STU-001"
            />
          </label>
          <label>
            Student name
            <input
              value={studentName}
              onChange={(event) => setStudentName(event.target.value)}
              placeholder="Full name"
            />
          </label>
          <div className="row">
            <button type="button" onClick={handleEnrollment}>
              Start enrollment
            </button>
            <button type="button" onClick={stopCamera} className="ghost">
              Stop camera
            </button>
          </div>
          <ol className="pose-list">
            {CAMERA_LABELS.map((label) => (
              <li key={label}>{label}</li>
            ))}
          </ol>
          {enrollmentResult ? (
            <div className="result">
              Enrollment status: {enrollmentResult.status}, vector size:{" "}
              {enrollmentResult.embeddingSize}
            </div>
          ) : null}
        </section>

        <section className="panel">
          <h2>Attendance session</h2>
          <label>
            Student ID
            <input
              value={studentId}
              onChange={(event) => setStudentId(event.target.value)}
              placeholder="e.g. STU-001"
            />
          </label>
          <label>
            Session token
            <input
              value={sessionToken}
              onChange={(event) => setSessionToken(event.target.value)}
              placeholder="TOKEN-XXXX"
            />
          </label>
          <div className="row">
            <button type="button" onClick={handleAttendanceStart}>
              Start camera
            </button>
            <button type="button" onClick={stopCamera} className="ghost">
              Stop camera
            </button>
          </div>
          <div className="row">
            <button type="button" onClick={handleLocationPermission}>
              Allow location
            </button>
            <StatusPill label={locationStatus} tone="info" />
          </div>
          <ActivityPrompt
            question={activityQuestion}
            selectedOption={activityAnswer}
            onSelect={setActivityAnswer}
          />
          <div className="row">
            <button
              type="button"
              onClick={handleAttendanceSubmit}
              disabled={!activityQuestion || activityAnswer.length === 0}
            >
              Submit response
            </button>
          </div>
          {attendanceResult ? (
            <div className="result">
              Decision: {attendanceResult.status} ({attendanceResult.confidence}%)
            </div>
          ) : null}
          {attendanceResult ? (
            <div className="panel panel-muted">
              <h3>Detection status</h3>
              <div className="detection-grid">
                {detectionEntries.map(([key, value]) => (
                  <div
                    key={key}
                    className={`detection-item detection-${getTone(value)}`}
                  >
                    <span className="detection-label">{key}</span>
                    <span className="detection-value">
                      {Math.round(value * 100)}% ({weights[key] ?? 0}%)
                    </span>
                  </div>
                ))}
              </div>
              {attendanceResult.notes.length > 0 ? (
                <div className="detection-notes">
                  {attendanceResult.notes.map((note, index) => (
                    <div key={`${note}-${index}`} className="note">
                      {note}
                    </div>
                  ))}
                </div>
              ) : (
                <div className="note">All sensors reported successfully.</div>
              )}
            </div>
          ) : null}
        </section>

        <section className="panel panel-video">
          <h2>Camera feed</h2>
          <video ref={videoRef} muted playsInline />
        </section>
      </main>
    </div>
  );
}
