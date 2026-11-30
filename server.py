"""
OSHA Worker Ergonomics & Compliance Suite - Web Application & Streaming Server
Provides:
1. Static asset serving for HTML5, CSS, and JS.
2. Real-time MJPEG live stream with MediaPipe AR HUD overlay (/video-feed).
3. Live webcam (cv2.VideoCapture(0)) and video file analysis.
4. Video Recording Engine (/api/start-recording and /api/stop-recording).
5. Video File Upload & Processing (/api/upload-video).
6. Real-time Telemetry & SQLite Audit Logs REST API.
"""

import cgi
import datetime
import hashlib
import http.server
import json
import mimetypes
import os
import sqlite3
import sys
import threading
import time
from urllib.parse import parse_qs, urlparse

import cv2
import numpy as np

# Ensure project root is in path
PROJECT_ROOT = os.path.abspath(os.path.dirname(__file__))
sys.path.insert(0, PROJECT_ROOT)

from main import ErgonomicsAuditApp
from core.ergonomics_chatbot import ErgonomicsChatbot

FRONTEND_DIR = os.path.join(PROJECT_ROOT, "frontend")
RECORDINGS_DIR = os.path.join(PROJECT_ROOT, "recordings")
DB_PATH = os.path.join(PROJECT_ROOT, "warehouse_safety_audit.db")
SNAPSHOTS_DIR = os.path.join(PROJECT_ROOT, "snapshots")

CHATBOT = ErgonomicsChatbot()

os.makedirs(RECORDINGS_DIR, exist_ok=True)
os.makedirs(SNAPSHOTS_DIR, exist_ok=True)

# Ensure proper MIME types
mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("text/css", ".css")
mimetypes.add_type("image/svg+xml", ".svg")
mimetypes.add_type("image/png", ".png")
mimetypes.add_type("image/jpeg", ".jpg")
mimetypes.add_type("video/mp4", ".mp4")
mimetypes.add_type("audio/mpeg", ".mp3")


def normalize_droidcam_url(raw_input: str) -> str:
    """
    Normalizes any user-entered DroidCam IP/URL format into a valid MJPEG video stream URL.
    Examples:
    - '192.168.1.15' -> 'http://192.168.1.15:4747/video'
    - '192.168.1.15:4747' -> 'http://192.168.1.15:4747/video'
    - 'http://192.168.1.15:4747' -> 'http://192.168.1.15:4747/video'
    - 'http://192.168.1.15:4747/mjpegfeed' -> 'http://192.168.1.15:4747/mjpegfeed'
    """
    url = raw_input.strip()
    if not url:
        return ""
    if url.startswith("url:"):
        url = url[4:].strip()
    if url.startswith("droidcam:"):
        url = url[9:].strip()
    if url.startswith(("http://", "https://", "rtsp://")):
        return url
    if "://" in url:
        return url
    if ":" in url:
        host, port_path = url.split(":", 1)
        if "/" in port_path:
            return f"http://{host}:{port_path}"
        return f"http://{host}:{port_path}/video"
    if "/" in url:
        host, path = url.split("/", 1)
        return f"http://{host}:4747/{path}"
    return f"http://{url}:4747/video"


normalize_stream_url = normalize_droidcam_url


def scan_available_cameras(max_to_test: int = 6, active_index: int = None) -> list:
    """Probes video capture devices to list all available hardware and virtual webcams (USB, laptop, OBS, capture cards)."""
    cameras = []
    for i in range(max_to_test):
        if active_index is not None and i == active_index:
            label = "Cámara Principal / Integrada" if i == 0 else f"Cámara Externa / USB {i}"
            cameras.append({
                "id": f"cam:{i}",
                "index": i,
                "name": f"Cámara {i}: {label} (Activa)",
            })
            continue

        try:
            cap = cv2.VideoCapture(i, cv2.CAP_DSHOW)
            if not cap.isOpened():
                cap = cv2.VideoCapture(i)
            if cap.isOpened():
                ret, _ = cap.read()
                cap.release()
                if ret:
                    label = "Cámara Principal / Integrada" if i == 0 else f"Cámara Externa / USB {i}"
                    cameras.append({
                        "id": f"cam:{i}",
                        "index": i,
                        "name": f"Cámara {i}: {label}",
                    })
        except Exception:
            pass
    if not cameras:
        cameras.append({
            "id": "cam:0",
            "index": 0,
            "name": "Cámara 0: Dispositivo de Video Principal",
        })
    return cameras


class ErgonomicsStreamManager:
    """Manages video acquisition, MediaPipe processing, live MJPEG streaming, and MP4 recording."""

    def __init__(self):
        self.app = ErgonomicsAuditApp(
            model_complexity=1,  # Lower complexity for smooth real-time 30 FPS video streaming
            enable_ghost=True,
            enable_wedge=True,
            enable_filter=True,
            db_path=DB_PATH,
        )
        self.lock = threading.Lock()
        self.cap = None
        self.active_source = "demo-warehouse"
        self.running = True

        self.latest_jpeg = None
        self.latest_telemetry = {}

        # Process baseline demo image on startup so initial telemetry is fully populated
        demo_init_img = os.path.join(PROJECT_ROOT, "Gemini_Generated_Image_dbwenzdbwenzdbwe.jpg")
        if os.path.exists(demo_init_img):
            try:
                init_frame = cv2.imread(demo_init_img)
                if init_frame is not None:
                    self.app.process_frame(init_frame, frame_number=1)
                    self.latest_telemetry = getattr(self.app, "latest_telemetry", {})
            except Exception as e:
                print(f"[!] Initial frame processing warning: {e}")

        # Camera mirror mode (True by default so movement matches user reflection)
        self.mirror_camera = True

        # Recording state
        self.is_recording = False
        self.video_writer = None
        self.current_recording_path = None
        self.current_recording_name = None
        self.recording_start_time = None
        self.recording_frame_count = 0

        # Background thread
        self.thread = threading.Thread(target=self._capture_worker, daemon=True)
        self.thread.start()

    def set_source(self, source_name: str) -> dict:
        with self.lock:
            # Check if this is a camera device request
            is_cam = (source_name == "webcam" or source_name.startswith("cam:"))
            was_cam = (self.active_source == "webcam" or self.active_source.startswith("cam:"))

            if is_cam and was_cam and self.cap is not None and self.cap.isOpened():
                cur_idx = 0 if self.active_source == "webcam" else int(self.active_source.split(":")[1])
                req_idx = 0 if source_name == "webcam" else int(source_name.split(":")[1])
                if cur_idx == req_idx:
                    self.active_source = source_name
                    print(f"[*] Camera index {req_idx} is already active and capturing.")
                    return {"status": "OK", "source": self.active_source, "camera_index": req_idx}

            # Check if it is the exact same source already running
            if self.active_source == source_name and self.cap is not None and self.cap.isOpened():
                return {"status": "OK", "source": self.active_source}

            self.active_source = source_name
            if self.cap:
                self.cap.release()
                self.cap = None

            # 1. Optical or Virtual Cameras by Index (cam:0, cam:1, cam:2, etc.)
            if is_cam:
                idx = 0
                if source_name.startswith("cam:"):
                    try:
                        idx = int(source_name.split(":")[1])
                    except Exception:
                        idx = 0

                print(f"[*] Opening camera device index {idx}...")
                cap = None
                # Try backends: DirectShow first, then default
                for backend in [cv2.CAP_DSHOW, cv2.CAP_ANY]:
                    c = cv2.VideoCapture(idx, backend) if backend is not None else cv2.VideoCapture(idx)
                    if c.isOpened():
                        # Try HD 1280x720 first
                        c.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
                        c.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
                        ret, test_frame = c.read()
                        if ret and test_frame is not None:
                            cap = c
                            break
                        # If 1280x720 failed to produce frame, re-open with native resolution
                        c.release()
                        c = cv2.VideoCapture(idx, backend) if backend is not None else cv2.VideoCapture(idx)
                        if c.isOpened():
                            ret, test_frame = c.read()
                            if ret and test_frame is not None:
                                cap = c
                                break
                            c.release()

                if cap and cap.isOpened():
                    self.cap = cap
                    print(f"[+] Camera index {idx} opened successfully!")
                    return {"status": "OK", "source": self.active_source, "camera_index": idx}
                else:
                    print(f"[!] Failed to open camera device index {idx}.")
                    return {
                        "status": "ERROR",
                        "message": f"No se pudo acceder a la Cámara {idx}. Verifica que esté conectada y que ninguna otra aplicación (como Zoom o Teams) la esté usando."
                    }

            # 2. DroidCam Wi-Fi IP / Network Video Stream
            elif (source_name.startswith("url:") or 
                  source_name.startswith("droidcam:") or
                  source_name.startswith("http://") or 
                  source_name.startswith("https://") or 
                  source_name.startswith("rtsp://")):

                raw_val = source_name.split(":", 1)[1] if (source_name.startswith("url:") or source_name.startswith("droidcam:")) else source_name
                url = normalize_droidcam_url(raw_val)
                print(f"[*] Connecting to DroidCam / IP stream: {url}")

                os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "timeout;4000000"
                cap = cv2.VideoCapture(url)
                if cap.isOpened():
                    ret, test_frame = cap.read()
                    if ret and test_frame is not None:
                        self.cap = cap
                        self.active_source = f"url:{url}"
                        print(f"[+] DroidCam stream connected successfully: {url}")
                        return {"status": "OK", "source": self.active_source, "url": url}
                    else:
                        cap.release()
                        return {
                            "status": "ERROR",
                            "message": f"El teléfono respondió pero no envió video en {url}. Asegúrate de que la app DroidCam esté abierta en pantalla."
                        }
                else:
                    return {
                        "status": "ERROR",
                        "message": f"No se pudo conectar a {url}. Verifica que el celular y la PC estén en la misma red Wi-Fi y que la IP sea correcta."
                    }

            # 3. Video File
            elif source_name.startswith("file:"):
                file_path = source_name[5:]
                if os.path.exists(file_path):
                    self.cap = cv2.VideoCapture(file_path)
                    print(f"[+] Video file opened: {file_path}")
                else:
                    return {"status": "ERROR", "message": f"File not found: {file_path}"}

            return {"status": "OK", "source": self.active_source}

    def update_settings(self, settings: dict) -> dict:
        with self.lock:
            if "enable_ghost" in settings:
                self.app.enable_ghost = bool(settings["enable_ghost"])
            if "enable_wedge" in settings:
                self.app.enable_wedge = bool(settings["enable_wedge"])
            if "enable_brackets" in settings:
                self.app.enable_brackets = bool(settings["enable_brackets"])

            self.refresh_demo_frame()
            return {
                "status": "OK",
                "enable_ghost": self.app.enable_ghost,
                "enable_wedge": self.app.enable_wedge,
                "enable_brackets": getattr(self.app, "enable_brackets", True),
            }

    def render_demo_jpeg(self, source_name: str = None) -> bytes:
        if source_name is None:
            source_name = self.active_source

        if source_name == "demo-grid":
            raw_path = os.path.join(PROJECT_ROOT, "Gemini_Generated_Image_778fj6778fj6778f.jpg")
        else:
            raw_path = os.path.join(PROJECT_ROOT, "Gemini_Generated_Image_dbwenzdbwenzdbwe.jpg")

        if os.path.exists(raw_path):
            raw = cv2.imread(raw_path)
            if raw is not None:
                rendered = self.app.process_frame(raw, frame_number=1)
                self.latest_telemetry = getattr(self.app, "latest_telemetry", {})
                _, buf = cv2.imencode(".jpg", rendered, [cv2.IMWRITE_JPEG_QUALITY, 85])
                return buf.tobytes()
        return self.latest_jpeg or b""

    def refresh_demo_frame(self):
        if self.active_source.startswith("demo-"):
            jpeg = self.render_demo_jpeg(self.active_source)
            if jpeg:
                self.latest_jpeg = jpeg

    def start_recording(self) -> dict:
        with self.lock:
            if self.is_recording:
                return {"status": "ALREADY_RECORDING", "filename": self.current_recording_name}

            now_str = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            self.current_recording_name = f"auditoria_ergonomia_{now_str}.mp4"
            self.current_recording_path = os.path.join(RECORDINGS_DIR, self.current_recording_name)

            # Standard video dimensions for output
            w, h = 1280, 720
            if self.cap and self.cap.isOpened():
                cw = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                ch = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                if cw > 0 and ch > 0:
                    w, h = cw, ch

            fourcc = cv2.VideoWriter_fourcc(*"mp4v")
            self.video_writer = cv2.VideoWriter(self.current_recording_path, fourcc, 20.0, (w, h))
            self.is_recording = True
            self.recording_start_time = time.time()
            self.recording_frame_count = 0

            print(f"[+] Recording STARTED -> {self.current_recording_path}")
            return {
                "status": "RECORDING_STARTED",
                "filename": self.current_recording_name,
                "path": self.current_recording_path,
            }

    def stop_recording(self) -> dict:
        with self.lock:
            if not self.is_recording:
                return {"status": "NOT_RECORDING"}

            self.is_recording = False
            duration = round(time.time() - (self.recording_start_time or time.time()), 1)
            frames = self.recording_frame_count

            if self.video_writer:
                self.video_writer.release()
                self.video_writer = None

            print(f"[+] Recording STOPPED: {self.current_recording_name} ({duration}s, {frames} frames)")
            return {
                "status": "RECORDING_STOPPED",
                "filename": self.current_recording_name,
                "url": f"/recordings/{self.current_recording_name}",
                "duration_s": duration,
                "frame_count": frames,
            }

    def get_recording_status(self) -> dict:
        with self.lock:
            duration = 0.0
            if self.is_recording and self.recording_start_time:
                duration = round(time.time() - self.recording_start_time, 1)

            return {
                "is_recording": self.is_recording,
                "filename": self.current_recording_name,
                "duration_s": duration,
                "frames": self.recording_frame_count,
            }

    def trigger_manual_snapshot(self) -> dict:
        with self.lock:
            if self.latest_jpeg:
                now_dt = datetime.datetime.now()
                filename = f"manual_snapshot_{now_dt.strftime('%Y%m%d_%H%M%S')}.jpg"
                filepath = os.path.join(SNAPSHOTS_DIR, filename)
                with open(filepath, "wb") as f:
                    f.write(self.latest_jpeg)
                return {
                    "status": "OK",
                    "filename": filename,
                    "url": f"/snapshots/{filename}",
                    "timestamp": now_dt.strftime("%Y-%m-%d %H:%M:%S"),
                }
            return {"status": "ERROR", "message": "No hay fotograma de video activo disponible."}

    def toggle_mirror(self, state: bool = None) -> bool:
        with self.lock:
            if state is None:
                self.mirror_camera = not self.mirror_camera
            else:
                self.mirror_camera = bool(state)
            print(f"[*] Camera mirror mode set to: {self.mirror_camera}")
            return self.mirror_camera

    def _capture_worker(self):
        """Continuously captures frames, applies MediaPipe AR pipeline, and saves video if recording."""
        frame_idx = 0

        while self.running:
            raw_frame = None

            with self.lock:
                if self.cap and self.cap.isOpened():
                    ret, frame = self.cap.read()
                    if ret:
                        is_cam = (
                            self.active_source == "webcam"
                            or self.active_source.startswith("cam:")
                            or self.active_source.startswith("url:")
                            or self.active_source.startswith("droidcam:")
                        )
                        if self.mirror_camera and is_cam:
                            raw_frame = cv2.flip(frame, 1)
                        else:
                            raw_frame = frame
                    else:
                        # If video file reached end, loop it
                        if self.active_source.startswith("file:"):
                            self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)

            if raw_frame is None:
                # If we are on a live camera source, render an informative standby frame instead of warehouse!
                if self.active_source == "webcam" or self.active_source.startswith("cam:"):
                    standby = np.zeros((720, 1280, 3), dtype=np.uint8)
                    cv2.putText(standby, "INICIANDO CAMARA DEL COMPUTADOR...", (280, 360),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (56, 189, 248), 2, cv2.LINE_AA)
                    cv2.putText(standby, "Por favor espera mientras el sensor se activa", (310, 400),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (148, 163, 184), 1, cv2.LINE_AA)
                    _, buf = cv2.imencode(".jpg", standby, [cv2.IMWRITE_JPEG_QUALITY, 80])
                    self.latest_jpeg = buf.tobytes()
                elif self.active_source.startswith("url:") or self.active_source.startswith("droidcam:"):
                    standby = np.zeros((720, 1280, 3), dtype=np.uint8)
                    cv2.putText(standby, "CONECTANDO A DROIDCAM (CELULAR)...", (320, 360),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (56, 189, 248), 2, cv2.LINE_AA)
                    _, buf = cv2.imencode(".jpg", standby, [cv2.IMWRITE_JPEG_QUALITY, 80])
                    self.latest_jpeg = buf.tobytes()
                else:
                    # Use current demo static image as fallback
                    if self.active_source == "demo-grid":
                        demo_img_path = os.path.join(PROJECT_ROOT, "audit_result_grid.png")
                    else:
                        demo_img_path = os.path.join(PROJECT_ROOT, "audit_result_warehouse.png")

                    if os.path.exists(demo_img_path):
                        with open(demo_img_path, "rb") as f:
                            self.latest_jpeg = f.read()
                time.sleep(0.04)
                continue

            frame_idx += 1

            # Process frame with full MediaPipe Pose and AR HUD
            try:
                rendered = self.app.process_frame(raw_frame, frame_number=frame_idx)
            except Exception as e:
                rendered = raw_frame

            # Write to active recording if enabled
            with self.lock:
                if self.is_recording and self.video_writer:
                    try:
                        self.video_writer.write(rendered)
                        self.recording_frame_count += 1
                    except Exception as err:
                        print(f"[!] Error writing frame: {err}")

                self.latest_telemetry = getattr(self.app, "latest_telemetry", {})

            # Encode to JPEG for MJPEG stream
            _, buf = cv2.imencode(".jpg", rendered, [cv2.IMWRITE_JPEG_QUALITY, 80])
            self.latest_jpeg = buf.tobytes()

            time.sleep(0.02)  # Maintain ~30-40 FPS loop


# Global Stream Manager instance
STREAM_MANAGER = ErgonomicsStreamManager()


class ErgonomicsHTTPHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=FRONTEND_DIR, **kwargs)

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache, no-store, must-revalidate, max-age=0")
        self.send_header("Pragma", "no-cache")
        self.send_header("Expires", "0")
        super().end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)

        # 1. Live MJPEG Video Stream
        if path == "/video-feed":
            # Switch source if query parameter provided and different from active
            if "source" in query:
                src = query["source"][0]
                if src != STREAM_MANAGER.active_source:
                    STREAM_MANAGER.set_source(src)

            self.send_response(200)
            self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
            self.send_header("Cache-Control", "no-cache, private, must-revalidate")
            self.send_header("Pragma", "no-cache")
            self.end_headers()

            try:
                while STREAM_MANAGER.running:
                    jpeg = STREAM_MANAGER.latest_jpeg
                    if jpeg:
                        self.wfile.write(b"--frame\r\n")
                        self.wfile.write(b"Content-Type: image/jpeg\r\n")
                        self.wfile.write(f"Content-Length: {len(jpeg)}\r\n\r\n".encode("utf-8"))
                        self.wfile.write(jpeg)
                        self.wfile.write(b"\r\n")
                    time.sleep(0.035)  # ~28 FPS delivery
            except (ConnectionResetError, BrokenPipeError, ConnectionAbortedError):
                pass
            return

        # 1b. Render dynamic demo frame with live visualizer settings
        if path == "/render-demo":
            src = query.get("source", ["demo-warehouse"])[0]
            jpeg = STREAM_MANAGER.render_demo_jpeg(src)
            self.send_response(200)
            self.send_header("Content-Type", "image/jpeg")
            self.send_header("Content-Length", str(len(jpeg)))
            self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
            self.send_header("Pragma", "no-cache")
            self.send_header("Expires", "0")
            self.end_headers()
            try:
                self.wfile.write(jpeg)
            except (ConnectionResetError, BrokenPipeError, ConnectionAbortedError):
                pass
            return

        # 2. API: Status
        if path == "/api/status":
            rec_status = STREAM_MANAGER.get_recording_status()
            self.send_json_response({
                "status": "ONLINE",
                "active_source": STREAM_MANAGER.active_source,
                "engine": "MediaPipe Pose (33 3D Keypoints)",
                "fps": 30.0,
                "active_protocol": "REBA + NIOSH Lifting Equation",
                "is_recording": rec_status["is_recording"],
                "recording_duration_s": rec_status["duration_s"],
            })
            return

        # 3. API: Real-time Telemetry
        if path == "/api/telemetry":
            self.send_json_response(STREAM_MANAGER.latest_telemetry)
            return

        # 4. API: SQLite Audit Logs
        if path == "/api/audit-logs":
            limit = int(query.get("limit", [10])[0])
            logs = self._fetch_audit_logs(limit)
            self.send_json_response(logs)
            return

        # 5. API: Recording Status
        if path == "/api/recording-status":
            self.send_json_response(STREAM_MANAGER.get_recording_status())
            return

        # 5b. API: Available Cameras & DroidCam Sources
        if path == "/api/available-cameras":
            active_idx = None
            if STREAM_MANAGER.active_source == "webcam":
                active_idx = 0
            elif STREAM_MANAGER.active_source.startswith("cam:"):
                try:
                    active_idx = int(STREAM_MANAGER.active_source.split(":")[1])
                except Exception:
                    pass
            cams = scan_available_cameras(active_index=active_idx)
            self.send_json_response({
                "cameras": cams,
                "active_source": STREAM_MANAGER.active_source,
            })
            return

        # 5c. API: Chatbot Quick Questions
        if path == "/api/chat-quick-questions":
            self.send_json_response({
                "questions": [
                    "¿Cómo está mi postura en este momento?",
                    "¿Cómo levantar una carga pesada correctamente?",
                    "¿Cuáles son los ángulos seguros para rodillas y espalda?",
                    "¿Qué significa el score REBA y cómo se calcula?",
                    "¿Qué es la ecuación NIOSH y el torque L5/S1?",
                    "¿Cómo ajustar mi puesto de trabajo y silla ergonómica?",
                    "¿Qué pausas activas puedo hacer para el dolor de espalda?",
                ]
            })
            return

        # 5d. API: Latest Violation with Automatic Snapshot & Biomechanical Diagnosis
        if path == "/api/latest-violation":
            violation = getattr(STREAM_MANAGER.app, "latest_violation", None)
            if not violation and os.path.exists(DB_PATH):
                snaps = self._fetch_snapshots(1)
                if snaps:
                    violation = snaps[0]
            self.send_json_response(violation or {"status": "NO_VIOLATIONS"})
            return

        # 5e. API: Snapshots History
        if path == "/api/snapshots":
            limit = int(query.get("limit", [20])[0])
            snaps = self._fetch_snapshots(limit)
            self.send_json_response(snaps)
            return

        # 5f. Serve Bad Posture Snapshot Images
        if path.startswith("/snapshots/"):
            snap_name = path.replace("/snapshots/", "").strip("/")
            snap_file = os.path.join(SNAPSHOTS_DIR, snap_name)
            if os.path.exists(snap_file):
                self._serve_file(snap_file, "image/jpeg", as_attachment=False)
                return
            else:
                self.send_error(404, "Snapshot file not found")
                return

        # 5g. Neural Female TTS On-Demand Generation
        if path == "/api/tts-audio":
            text = query.get("text", [""])[0].strip()
            voice = query.get("voice", ["es-CO-SalomeNeural"])[0]
            if not text:
                self.send_error(400, "Missing text parameter")
                return

            text_hash = hashlib.md5(f"{voice}:{text}".encode("utf-8")).hexdigest()
            cache_dir = os.path.join(FRONTEND_DIR, "assets", "audio", "cache")
            os.makedirs(cache_dir, exist_ok=True)
            cached_file = os.path.join(cache_dir, f"{text_hash}.mp3")

            if not os.path.exists(cached_file):
                import asyncio
                import edge_tts

                async def _gen():
                    comm = edge_tts.Communicate(text, voice, rate="-4%", pitch="+2Hz")
                    await comm.save(cached_file)

                try:
                    asyncio.run(_gen())
                except Exception as ex:
                    print(f"[TTS Error] {ex}")
                    self.send_error(500, f"TTS generation error: {ex}")
                    return

            if os.path.exists(cached_file):
                self._serve_file(cached_file, "audio/mpeg", as_attachment=False)
                return
            else:
                self.send_error(500, "Failed to generate audio")
                return

        # 5h. Serve Pre-generated Neural Audio Files
        if path.startswith("/assets/audio/"):
            rel_audio = path.replace("/assets/audio/", "").lstrip("/")
            audio_path = os.path.join(FRONTEND_DIR, "assets", "audio", rel_audio)
            if os.path.exists(audio_path):
                self._serve_file(audio_path, "audio/mpeg", as_attachment=False)
                return
            else:
                self.send_error(404, "Audio file not found")
                return

        # 6. Serve Downloadable Recordings
        if path.startswith("/recordings/"):
            rec_filename = path.replace("/recordings/", "").strip("/")
            file_path = os.path.join(RECORDINGS_DIR, rec_filename)
            if os.path.exists(file_path):
                self._serve_file(file_path, "video/mp4", as_attachment=False)
                return
            else:
                self.send_error(404, "Recording not found")
                return

        # 7. Serve Root Audit Images if requested
        if path in ["/audit_result_warehouse.png", "/audit_result_grid.png", "/audit_result_collage.png"]:
            file_name = path.lstrip("/")
            full_path = os.path.join(PROJECT_ROOT, file_name)
            if os.path.exists(full_path):
                self._serve_file(full_path, "image/png")
                return

        # 5i. API: Camera Mirror Status
        if path == "/api/mirror-status":
            self.send_json_response({"status": "OK", "mirror": STREAM_MANAGER.mirror_camera})
            return

        # 8. Fallback to standard frontend static files
        super().do_GET()

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path

        # 1-mirror. API: Toggle or Set Camera Mirror Orientation
        if path == "/api/toggle-mirror":
            data = self._read_json_body()
            st = data.get("mirror") if isinstance(data, dict) and "mirror" in data else None
            new_st = STREAM_MANAGER.toggle_mirror(st)
            self.send_json_response({"status": "OK", "mirror": new_st})
            return

        # 1. API: Set Video Source (Webcam or File)
        if path == "/api/set-source":
            data = self._read_json_body()
            src = data.get("source", "demo-warehouse")
            res = STREAM_MANAGER.set_source(src)
            self.send_json_response(res)
            return

        # 1-snap. API: Trigger Snapshot Manually
        if path == "/api/trigger-snapshot":
            res = STREAM_MANAGER.trigger_manual_snapshot()
            self.send_json_response(res)
            return

        # 1b. API: Connect Network / IP Camera / Mobile Stream
        if path in ["/api/connect-ip-camera", "/api/connect-droidcam", "/api/connect-stream"]:
            data = self._read_json_body()
            raw_url = data.get("url") or data.get("ip") or ""
            if not raw_url:
                self.send_json_response({"status": "ERROR", "message": "Por favor ingresa la IP o URL de la cámara"}, status=400)
                return
            res = STREAM_MANAGER.set_source(f"url:{raw_url}")
            self.send_json_response(res)
            return

        # 1b. API: Update visualizer settings (ghost avatar, back wedge, brackets)
        if path == "/api/settings":
            data = self._read_json_body()
            res = STREAM_MANAGER.update_settings(data)
            self.send_json_response(res)
            return

        # 2. API: Start Recording
        if path == "/api/start-recording":
            res = STREAM_MANAGER.start_recording()
            self.send_json_response(res)
            return

        # 3. API: Stop Recording
        if path == "/api/stop-recording":
            res = STREAM_MANAGER.stop_recording()
            self.send_json_response(res)
            return

        # 3b. API: Ergonomics AI Chatbot
        if path == "/api/chat":
            data = self._read_json_body()
            message = data.get("message", "")
            telemetry = STREAM_MANAGER.latest_telemetry
            chat_res = CHATBOT.answer_query(message, live_telemetry=telemetry)
            self.send_json_response(chat_res)
            return

        # 4. API: Upload Video File
        if path == "/api/upload-video":
            content_type = self.headers.get("Content-Type", "")
            if "multipart/form-data" in content_type:
                form = cgi.FieldStorage(
                    fp=self.rfile,
                    headers=self.headers,
                    environ={"REQUEST_METHOD": "POST", "CONTENT_TYPE": content_type},
                )
                if "video" in form:
                    file_item = form["video"]
                    now_str = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                    orig_name = os.path.basename(file_item.filename or "video.mp4")
                    save_name = f"uploaded_{now_str}_{orig_name}"
                    save_path = os.path.join(RECORDINGS_DIR, save_name)

                    with open(save_path, "wb") as f_out:
                        f_out.write(file_item.file.read())

                    # Automatically set uploaded video as active source
                    STREAM_MANAGER.set_source(f"file:{save_path}")

                    self.send_json_response({
                        "status": "UPLOAD_SUCCESS",
                        "filename": save_name,
                        "path": save_path,
                    })
                    return

            self.send_json_response({"status": "ERROR", "message": "Invalid video upload payload"}, status=400)
            return

        self.send_error(404, "Endpoint not found")

    def _read_json_body(self) -> dict:
        try:
            length = int(self.headers.get("Content-Length", 0))
            if length > 0:
                raw = self.rfile.read(length).decode("utf-8")
                return json.loads(raw)
        except Exception:
            pass
        return {}

    def send_json_response(self, data, status=200):
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def _serve_file(self, file_path, content_type, as_attachment=False):
        try:
            size = os.path.getsize(file_path)
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(size))
            if as_attachment:
                self.send_header("Content-Disposition", f'attachment; filename="{os.path.basename(file_path)}"')
            self.end_headers()
            with open(file_path, "rb") as f:
                while chunk := f.read(65536):
                    self.wfile.write(chunk)
        except Exception as e:
            self.send_error(500, f"Error reading file: {e}")

    def _fetch_audit_logs(self, limit=10):
        if not os.path.exists(DB_PATH):
            return []

        try:
            conn = sqlite3.connect(DB_PATH)
            cur = conn.cursor()
            cur.execute("""
                SELECT id, timestamp, frame_number, trunk_angle_deg, knee_angle_deg,
                       l5s1_torque_nm, reba_score, risk_level, violation_reason,
                       snapshot_path, explanation
                FROM ergonomics_audit_events
                ORDER BY id DESC
                LIMIT ?
            """, (limit,))
            rows = cur.fetchall()
            conn.close()

            logs = []
            for r in rows:
                logs.append({
                    "id": r[0],
                    "timestamp": r[1],
                    "frame_number": r[2],
                    "trunk_angle_deg": r[3],
                    "knee_angle_deg": r[4],
                    "l5s1_torque_nm": r[5],
                    "reba_score": r[6],
                    "risk_level": r[7],
                    "violation_reason": r[8],
                    "snapshot_path": r[9] if len(r) > 9 and r[9] else "",
                    "explanation": r[10] if len(r) > 10 and r[10] else "",
                })
            return logs
        except Exception:
            try:
                conn = sqlite3.connect(DB_PATH)
                cur = conn.cursor()
                cur.execute("""
                    SELECT id, timestamp, frame_number, trunk_angle_deg, knee_angle_deg,
                           l5s1_torque_nm, reba_score, risk_level, violation_reason
                    FROM ergonomics_audit_events
                    ORDER BY id DESC
                    LIMIT ?
                """, (limit,))
                rows = cur.fetchall()
                conn.close()
                logs = []
                for r in rows:
                    logs.append({
                        "id": r[0],
                        "timestamp": r[1],
                        "frame_number": r[2],
                        "trunk_angle_deg": r[3],
                        "knee_angle_deg": r[4],
                        "l5s1_torque_nm": r[5],
                        "reba_score": r[6],
                        "risk_level": r[7],
                        "violation_reason": r[8],
                        "snapshot_path": "",
                        "explanation": "",
                    })
                return logs
            except Exception:
                return []

    def _fetch_snapshots(self, limit=20):
        if not os.path.exists(DB_PATH):
            return []

        try:
            conn = sqlite3.connect(DB_PATH)
            cur = conn.cursor()
            cur.execute("""
                SELECT id, timestamp, frame_number, trunk_angle_deg, knee_angle_deg,
                       l5s1_torque_nm, reba_score, risk_level, violation_reason,
                       snapshot_path, explanation
                FROM ergonomics_audit_events
                WHERE snapshot_path IS NOT NULL AND snapshot_path != ''
                ORDER BY id DESC
                LIMIT ?
            """, (limit,))
            rows = cur.fetchall()
            conn.close()

            snaps = []
            for r in rows:
                snaps.append({
                    "id": r[0],
                    "timestamp": r[1],
                    "frame_number": r[2],
                    "trunk_angle_deg": r[3],
                    "knee_angle_deg": r[4],
                    "l5s1_torque_nm": r[5],
                    "reba_score": r[6],
                    "risk_level": r[7],
                    "violation_reason": r[8],
                    "snapshot_path": r[9],
                    "explanation": r[10] if len(r) > 10 and r[10] else "",
                })
            return snaps
        except Exception:
            return []


def run_server(port=8080):
    server_address = ("0.0.0.0", port)
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    httpd = http.server.ThreadingHTTPServer(server_address, ErgonomicsHTTPHandler)
    print(f"[*] OSHA Ergonomics Web Server running at: http://127.0.0.1:{port}/ and http://localhost:{port}/")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n[*] Server stopping...")
        STREAM_MANAGER.running = False
        httpd.server_close()


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
    run_server(port)
