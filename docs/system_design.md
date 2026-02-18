# System design

## Desktop application architecture
- UI: React inside Tauri for native desktop delivery.
- Camera module: browser media stack inside the Tauri webview.
- Sensor modules: Wi-Fi and location are collected by the local backend using OS commands.
- Verification engine: local FastAPI service calculates identity, liveness, proximity, location, motion, and activity scores.
- Confidence aggregator: weighted model with a buffer to prevent single-sensor failures from hard-failing attendance.

## OS-specific Wi-Fi BSSID detection
- Linux: the backend uses iw to enumerate interfaces and reads the connected BSSID.
- Windows: the backend uses netsh wlan show interfaces and parses the BSSID field.
- If Wi-Fi is disconnected or unavailable, the proximity score is reduced but not zeroed.

## Camera and liveness pipeline
- Client captures a short burst of frames after camera start.
- Backend decodes frames and extracts a compact face embedding.
- Liveness uses micro-motion variance to detect live activity.
- Identity similarity uses cosine similarity with thresholds for pass, partial, and fail.

## Motion analysis logic
- Uses frame-to-frame differences to compute a normalized variance score.
- Low variance reduces score but does not invalidate attendance.

## In-class activity module
- Session creation stores a question, options, and correct answer.
- Students receive the question after start and respond once.
- Backend stores the response and applies the activity score.

## Backend API contracts
- JSON payloads are defined in shared/schemas/api.json.
- All requests return structured responses and logs are recorded for failures.

## Database schema
- students: student identity and metadata
- face_embeddings: per-student embedding vectors
- attendance_sessions: active and historical sessions
- attendance_records: per-attendance decisions with score breakdown
- activity_responses: stored activity answers and correctness
- security_logs: audit logs for sensor failures and anomalies

## Security and privacy
- Raw images are processed in memory only.
- Embeddings are stored as numeric vectors.
- All sensor gaps are logged and scored as partial signals.
