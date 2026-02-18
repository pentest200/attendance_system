# Desktop Native Attendance System

A native desktop application for classroom attendance verification using multi-layer sensor fusion. Combines face recognition, Wi-Fi proximity, GPS location, liveness detection, motion analysis, and in-class activity checks into a single confidence score.

## Features

- **Face Recognition** — Haar-cascade face detection with dominant-face selection (largest bounding box, ambiguity rejection, minimum-size filter) and cosine-similarity identity matching.
- **Liveness Detection** — Frame-to-frame micro-motion variance to distinguish live users from static images.
- **Wi-Fi Proximity** — BSSID matching against a professor-defined allowlist (Linux `iw` / Windows `netsh`).
- **GPS Location** — Optional geo-fence check against a session centre point.
- **Motion Analysis** — Normalized frame-difference score to verify natural movement.
- **In-Class Activity** — Multiple-choice question/answer per session to prove real-time presence.
- **Weighted Confidence Aggregation** — Identity 30 %, Liveness 20 %, Wi-Fi 15 %, Location 10 %, Motion 10 %, Activity 10 %, Buffer 5 %.
- **Hard Identity Gate** — Attendance is rejected when cosine similarity falls below a configurable threshold (`MIN_IDENTITY_SIMILARITY`, default 0.82).

## Project Structure

```
.
├── apps/desktop/              # Tauri + React desktop client
│   ├── src/                   # React components & API client
│   ├── src-tauri/             # Rust Tauri backend (Cargo.toml)
│   ├── package.json           # Node.js dependencies
│   └── vite.config.ts
├── services/backend/          # FastAPI local backend
│   ├── app/
│   │   ├── main.py            # API routes
│   │   ├── config.py          # Environment & thresholds
│   │   ├── models.py          # SQLAlchemy models
│   │   ├── schemas.py         # Pydantic request/response schemas
│   │   ├── security.py        # Token signing & verification
│   │   ├── services/          # Detection & scoring modules
│   │   │   ├── attendance.py  # Weighted score aggregation
│   │   │   ├── embeddings.py  # Face detection & embedding
│   │   │   ├── liveness.py    # Liveness scoring
│   │   │   ├── motion.py      # Motion scoring
│   │   │   ├── location.py    # GPS location
│   │   │   ├── wifi.py        # Wi-Fi BSSID detection
│   │   │   └── activity.py    # Activity evaluation
│   │   └── utils/
│   └── requirements.txt       # Python dependencies
├── shared/schemas/api.json    # API contract definitions
├── docs/system_design.md      # Architecture documentation
└── migrations/init.sql        # Database schema
```

## Prerequisites

| Tool | Version |
|------|---------|
| Python | 3.10+ |
| Node.js | 18+ |
| Rust | 1.70+ (with `cargo`) |
| Tauri CLI | 1.5+ |

## Getting Started

### 1. Backend

```bash
cd services/backend
python -m venv .venv

# Activate virtual environment
# Windows
.venv\Scripts\Activate.ps1
# Linux / macOS
source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --port 8088 --reload
```

### 2. Desktop Client

```bash
cd apps/desktop
npm install
npm run tauri dev
```

This starts both the Vite dev server (port 1420) and the Tauri native window.

### Build for Production

```bash
cd apps/desktop
npm run tauri build
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/health` | Health check |
| POST | `/api/session/create` | Create an attendance session |
| POST | `/api/enroll` | Enroll a student (capture face frames) |
| POST | `/api/attendance/start` | Start attendance (retrieve activity question) |
| POST | `/api/attendance/verify` | Verify attendance (face + sensors) |

See [shared/schemas/api.json](shared/schemas/api.json) for full request/response contracts.

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `ATTENDANCE_DB_PATH` | SQLite database path | `attendance.sqlite3` |
| `ATTENDANCE_SECRET_KEY` | Token signing secret | `dev-secret-change` |
| `ATTENDANCE_ALLOWED_ORIGINS` | Comma-separated CORS origins | `http://localhost:1420` |
| `ATTENDANCE_IP_GEO_URL` | IP geolocation endpoint (lat/lon) | — |
| `ATTENDANCE_MIN_IDENTITY_SIMILARITY` | Minimum cosine similarity for identity pass | `0.82` |

## Database

SQLite with tables: `students`, `face_embeddings`, `attendance_sessions`, `attendance_records`, `activity_responses`, `security_logs`. Schema auto-created on startup via SQLAlchemy; reference SQL in [migrations/init.sql](services/backend/migrations/init.sql).

## Security & Privacy

- Raw camera frames are processed in memory only — never persisted.
- Face embeddings are stored as normalised numeric vectors.
- Every verification decision is logged with per-sensor scores.
- Missing sensors reduce confidence; they do not hard-fail attendance.
- Session tokens are HMAC-signed with a configurable secret.

## Dependencies

- **Python**: FastAPI, Uvicorn, Pydantic, SQLAlchemy, NumPy, OpenCV, MediaPipe — see [requirements.txt](services/backend/requirements.txt)
- **Node.js**: React 18, Vite 5, Tauri API/CLI — see [package.json](apps/desktop/package.json)
- **Rust**: Tauri 1.5, Serde — see [Cargo.toml](apps/desktop/src-tauri/Cargo.toml)

## License

Private — not licensed for redistribution.
