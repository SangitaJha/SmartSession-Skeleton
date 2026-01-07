# SmartSession - AI-Powered Student Engagement & Proctoring System

A full-stack real-time application that monitors student engagement and academic integrity through computer vision and WebSocket communication.

##  Project Overview

SmartSession captures video from students, analyzes their behavior in real-time, and provides actionable insights to teachers through a live dashboard. The system detects:

- **Proctoring (Integrity)**: Face disappearance, multiple faces, prolonged gaze deviation
- **Engagement (Confusion)**: Facial expression analysis combining brow furrow, head tilt, and smile detection

##  Architecture

### Three-Tier Design

```
┌─────────────────┐         ┌──────────────────┐         ┌─────────────────┐
│  Student UI     │────────▶│  FastAPI Server  │────────▶│  Teacher UI     │
│  (React/Vite)   │         │  (WebSockets)    │         │  (React/Vite)   │
│                 │  frames │                  │ telemetry│                 │
│  Video Capture  │  (WS)   │  CV Analysis     │  (WS)   │  Live Dashboard │
└─────────────────┘         └──────────────────┘         └─────────────────┘
                                     │
                                     │ analyze
                                     ▼
                            ┌──────────────────┐
                            │  ML Engine       │
                            │  (OpenCV + LBF)  │
                            │  Face Detection  │
                            │  68-pt Landmarks │
                            └──────────────────┘
```

### Technology Stack

**Backend:**
- FastAPI (async WebSocket server)
- OpenCV + Facemark LBF (68-point facial landmarks)
- Haar Cascade (face detection)
- Python 3.12+

**Frontend:**
- React 18
- Vite (build tool)
- Chart.js (timeline visualization)
- WebSocket API

**Communication:**
- WebSocket `/ws/student` - receives base64 JPEG frames (~5 FPS)
- WebSocket `/ws/teacher` - broadcasts analysis results to all teachers
- HTTP `/health` - server health check

##  Custom Confusion Detection Algorithm

The core innovation is detecting student confusion through facial analysis:

### Metrics Calculated:
1. **Smile Width**: Distance between mouth corners, normalized by face width
2. **Mouth Openness**: Vertical distance between upper/lower lip
3. **Brow Furrow**: Gap between eyebrows and upper eyelids (small = furrowed)
4. **Head Tilt**: Angle of eye-line from horizontal (degrees)

### Classification Logic:
```python
# Thresholds (68-landmark specific)
smiling = smile_width > 0.42 AND mouth_open > 0.02
furrow = brow_gap < 0.06  # tighter brows indicate confusion
tilted = abs(head_angle) > 10°

# Emotion States
if smiling AND mouth_open > 0.06:
    emotion = "happy"
elif (furrow AND NOT smiling) OR (tilted AND NOT smiling):
    emotion = "confused"  # KEY INSIGHT: Confusion without happiness
else:
    emotion = "neutral"
```

**Why This Works:**
- Students often furrow brows when concentrating on difficult problems
- Head tilting indicates trying to understand from different angle
- Absence of smile distinguishes confusion from engagement/interest

## 🚨 Proctoring Logic

### Face Count Detection
- Uses Haar Cascade for fast face counting
- Flags: 0 faces (left screen) or >1 face (unauthorized help)

### Gaze Tracking
- Approximates gaze by comparing face center to frame center
- Tracks consecutive "away" duration
- **Alert threshold: 4 continuous seconds** looking away

### Status Colors
- 🟢 **Green**: Student is Focused
- 🟡 **Yellow**: Confused or brief look away (<4s)
- 🔴 **Red**: Proctor Alert (missing face, multiple faces, or prolonged gaze deviation)

## 📊 Teacher Dashboard Features

1. **Real-time Status Banner**: Color-coded current state
2. **Engagement Timeline**: Chart showing last 5 minutes
   - Y-axis: 0=Focused, 1=Confused, 2=Alert
3. **Auto-updates**: Receives broadcasts when student behavior changes

## 🚀 Setup & Run Instructions

### Prerequisites
- Python 3.12+ with pip
- Node.js 18+ with npm
- Webcam access

### Backend Setup
```bash
cd SmartSession-Skeleton

# Create virtual environment
python -m venv .venv

# Activate (Windows)
.\.venv\Scripts\activate

# Install dependencies
pip install -r backend/requirements.txt

# Start server
python -m uvicorn backend.app:app --host 127.0.0.1 --port 8002
```

**Note**: On first run, the LBF landmark model (~50MB) downloads automatically to `backend/ml/assets/`.

### Frontend Setup
```bash
cd frontend

# Install dependencies
npm install

# Start dev server
npm run dev
```

Vite will print the local URL (e.g., http://localhost:5173)

### Configure WebSocket URL (if needed)
Create `frontend/.env.local`:
```env
VITE_BACKEND_WS_URL=ws://127.0.0.1:8002
```

### Usage Flow
1. Open **Student Page** (`/student`) → Grant camera permission → Status: Connected
2. Open **Teacher Page** (`/teacher`) → See live updates
3. Test proctoring: Look away for 5+ seconds → Dashboard turns red

## 🔑 Key Files

| File | Purpose |
|------|---------|
| `backend/app.py` | FastAPI WebSocket endpoints, session state |
| `backend/ml/engine.py` | Computer vision pipeline (face detection, landmarks, emotion) |
| `frontend/src/student.jsx` | Video capture + frame streaming |
| `frontend/src/teacher.jsx` | Live dashboard + Chart.js timeline |
| `backend/requirements.txt` | Python dependencies |
| `frontend/package.json` | Node dependencies |

## 🧪 Testing Scenarios

| Action | Expected Teacher View |
|--------|----------------------|
| Student looks at screen | Green: "Student is Focused" |
| Student looks away briefly | Yellow: "Looking left/right/up/down" |
| Student looks away 5+ seconds | Red: "Proctor Alert" |
| Student furrows brow, no smile | Yellow: "Student is Confused" |
| Student covers camera | Red: "Proctor Alert" (no face) |
| Second person enters frame | Red: "Proctor Alert" (multiple faces) |

## 🎥 Video Demo Requirements

For submission, record screen showing:
1. Student view capturing video
2. Teacher dashboard updating in real-time
3. Narration of confusion detection code block in `backend/ml/engine.py` (`_emotion` method)
4. Demonstration of all three states (Focused, Confused, Alert)

## 📝 Architectural Decisions

### Why WebSockets over HTTP Polling?
- Lower latency (~200ms vs 1-2s)
- Reduced server load (persistent connection)
- True real-time push updates to teachers

### Why OpenCV over MediaPipe?
- MediaPipe had Windows compatibility issues in testing
- OpenCV Facemark LBF provides stable 68-point landmarks
- Haar Cascade is fast for face counting (no ML overhead)

### Why 68-Point Landmarks?
- Industry standard (dlib model)
- Well-documented indices for facial features
- Accurate mouth, eye, and brow tracking

### Why 4-Second Gaze Threshold?
- Balance between false positives (natural glances) and true cheating
- Research shows legitimate looks at notes/reference take <3s
- Configurable in `backend/app.py` line ~145

## 🔒 Production Considerations

**Not Included (Would Add for Production):**
- User authentication (JWT tokens)
- Multi-session support (room IDs)
- Video recording/playback
- Database for historical analytics
- HTTPS/WSS encryption
- Rate limiting
- GPU acceleration for CV processing

## 📄 License & Disclaimer

Educational project. Not intended for real-world proctoring without additional privacy/security measures.

## 🐛 Troubleshooting

**"Disconnected" on Student Page:**
- Ensure backend running: `curl http://127.0.0.1:8002/health`
- Check `frontend/.env.local` has correct WS URL
- Restart frontend after env changes

**"Waiting..." on Teacher Page:**
- Teacher only updates when student is connected
- Open student page first, then teacher

**OpenCV cv2.face Error:**
- Run: `pip uninstall opencv-python && pip install opencv-contrib-python==4.10.0.84`

**Port Already in Use:**
- Change backend port: `--port 8003`
- Update `VITE_BACKEND_WS_URL` to match

## 📤 Submission Guidelines

### 1. GitHub Repository:
- Clean, modular code
- A `requirements.txt` file
- A `README.md` that explains how to run it and your architectural approach

### 2. The "Integrity" Video:
- Record a short (max 3 min) screen share of the app in action
- **Crucial**: In the video, narrate briefly how your "Confusion Detection" logic works. Show us the code block responsible for it.

### 3. Submission Link: 
[Insert your Google Form/Email here]

### 🎥 Demo Video
- Google Drive: https://drive.google.com/file/d/1GmElAeBR8Qtssl2kM-wEqKqRE9PscwqS/view?usp=drivesdk

**Good luck. Show us how you build!**
