from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
import asyncio
import base64
import io
import time
import json
from typing import List, Dict, Optional

import numpy as np
import cv2

from backend.ml.engine import Analyzer, AnalysisResult


app = FastAPI()

app.add_middleware(
	CORSMiddleware,
	allow_origins=["*"],
	allow_credentials=True,
	allow_methods=["*"],
	allow_headers=["*"],
)


class TeacherHub:
	def __init__(self):
		self._connections: List[WebSocket] = []

	async def connect(self, ws: WebSocket):
		await ws.accept()
		self._connections.append(ws)

	def disconnect(self, ws: WebSocket):
		if ws in self._connections:
			self._connections.remove(ws)

	async def broadcast(self, message: Dict):
		data = json.dumps(message)
		for ws in list(self._connections):
			try:
				await ws.send_text(data)
			except Exception:
				self.disconnect(ws)


teacher_hub = TeacherHub()
analyzer = Analyzer()


class SessionState:
	def __init__(self):
		self.gaze_away_since: Optional[float] = None
		self.gaze_direction: str = "center"
		self.timeline: List[Dict] = []

	def update_timeline(self, status: str):
		now = time.time()
		self.timeline.append({"t": now, "status": status})
		# keep last 5 minutes
		cutoff = now - 300
		self.timeline = [p for p in self.timeline if p["t"] >= cutoff]


session_state = SessionState()


def decode_base64_image(data_url: str) -> np.ndarray:
	if data_url.startswith("data:image"):
		comma = data_url.find(",")
		payload = data_url[comma + 1 :]
	else:
		payload = data_url
	img_bytes = base64.b64decode(payload)
	img_arr = np.frombuffer(img_bytes, dtype=np.uint8)
	img = cv2.imdecode(img_arr, cv2.IMREAD_COLOR)
	return img


def compute_status(result: AnalysisResult) -> Dict:
	status = "Focused"
	color = "green"
	proctor_alert = False

	if result.face_count == 0 or result.face_count > 1:
		status = "Proctor Alert"
		color = "red"
		proctor_alert = True
	elif result.emotion == "confused":
		status = "Student is Confused"
		color = "yellow"
	elif result.gaze_direction != "center":
		status = f"Looking {result.gaze_direction}"
		color = "yellow"
	else:
		status = "Student is Focused"
		color = "green"

	return {
		"status": status,
		"color": color,
		"proctor_alert": proctor_alert,
		"emotion": result.emotion,
		"face_count": result.face_count,
		"gaze_direction": result.gaze_direction,
		"timestamp": time.time(),
	}


@app.websocket("/ws/teacher")
async def ws_teacher(ws: WebSocket):
	print("Teacher connected")
	await teacher_hub.connect(ws)
	try:
		# Keep alive; broadcast loop handles disconnects on send
		while True:
			await asyncio.sleep(60)
	except WebSocketDisconnect:
		teacher_hub.disconnect(ws)


@app.websocket("/ws/student")
async def ws_student(ws: WebSocket):
	print("Student connected")
	await ws.accept()
	try:
		while True:
			msg = await ws.receive_text()
			data = json.loads(msg)
			frame = data.get("frame")
			img = decode_base64_image(frame)

			result = analyzer.analyze(img)

			# gaze away duration tracking
			if result.gaze_direction != "center":
				if session_state.gaze_away_since is None:
					session_state.gaze_away_since = time.time()
			else:
				session_state.gaze_away_since = None

			away_long = False
			if session_state.gaze_away_since is not None:
				away_long = (time.time() - session_state.gaze_away_since) >= 4.0

			status_payload = compute_status(result)
			if away_long:
				status_payload["status"] = "Proctor Alert"
				status_payload["color"] = "red"
				status_payload["proctor_alert"] = True

			session_state.update_timeline(status_payload["status"])
			status_payload["timeline"] = session_state.timeline

			await teacher_hub.broadcast(status_payload)

	except WebSocketDisconnect:
		pass


@app.get("/health")
async def health():
	return {"status": "ok"}

