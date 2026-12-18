import os
import cv2
import numpy as np
from typing import List, Tuple, Dict, Any

class FaceTracker:
    """
    Advanced AI Speaker & Face Tracker using OpenCV Deep Learning YuNet ONNX detector.
    Tracks human faces across time and builds dynamic, smooth camera panning expressions
    to keep the active speaker centered in 9:16 vertical shorts.
    """

    def __init__(self, model_path: str = "assets/face_detection_yunet.onnx"):
        self.model_path = model_path
        self.detector = None
        self.haar_cascade = None

        if os.path.exists(self.model_path):
            try:
                self.detector = cv2.FaceDetectorYN.create(self.model_path, "", (320, 320), score_threshold=0.6)
            except Exception as e:
                print(f"[FaceTracker] Warning: YuNet init failed: {e}")

        # Fallback Haar cascade
        cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        if os.path.exists(cascade_path):
            self.haar_cascade = cv2.CascadeClassifier(cascade_path)

    def detect_face_in_frame(self, frame: np.ndarray) -> Optional[Tuple[int, int, int, int]]:
        """
        Detects primary speaker face box (x, y, w, h) in frame using YuNet or Haar cascade.
        """
        h, w = frame.shape[:2]
        
        # 1. Try Deep Learning YuNet
        if self.detector is not None:
            try:
                self.detector.setInputSize((w, h))
                _, faces = self.detector.detect(frame)
                if faces is not None and len(faces) > 0:
                    # Sort by confidence * area to get the primary speaker
                    best_face = None
                    max_score = -1.0
                    for f in faces:
                        fx, fy, fw, fh = int(f[0]), int(f[1]), int(f[2]), int(f[3])
                        conf = float(f[14])
                        area = fw * fh
                        score = conf * area
                        if score > max_score and fw > 20 and fh > 20:
                            max_score = score
                            best_face = (max(0, fx), max(0, fy), min(w - fx, fw), min(h - fy, fh))
                    if best_face:
                        return best_face
            except Exception as e:
                pass

        # 2. Fallback Haar
        if self.haar_cascade is not None:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = self.haar_cascade.detectMultiScale(gray, scaleFactor=1.15, minNeighbors=3, minSize=(30, 30))
            if len(faces) > 0:
                faces = sorted(faces, key=lambda f: f[2] * f[3], reverse=True)
                return tuple(faces[0])

        return None

    def analyze_speaker_trajectory(self, video_path: str, start_time: float, duration: float, sample_interval: float = 0.5) -> Dict[str, Any]:
        """
        Samples video frames every sample_interval seconds.
        Generates dynamic camera pan trajectory and FFmpeg dynamic crop expression.
        """
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            return {"is_dynamic": False, "crop_expr": None, "crop_w": 607, "crop_h": 1080, "crop_x": 0}

        src_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        src_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        native_fps = cap.get(cv2.CAP_PROP_FPS) or 30.0

        if src_width <= 0 or src_height <= 0:
            cap.release()
            return {"is_dynamic": False, "crop_expr": None, "crop_w": 607, "crop_h": 1080, "crop_x": 0}

        target_aspect = 9.0 / 16.0
        crop_w = int(src_height * target_aspect)
        if crop_w > src_width:
            crop_w = src_width

        max_x = max(0, src_width - crop_w)
        default_center_x = src_width / 2.0
        default_crop_x = int(max(0, min(max_x, default_center_x - (crop_w / 2.0))))

        total_frames = int(duration * native_fps)
        step_frames = max(1, int(native_fps * sample_interval))
        start_frame = int(start_time * native_fps)

        cap.set(cv2.CAP_PROP_POS_FRAMES, start_frame)

        raw_points = [] # list of (rel_time, crop_x)
        last_crop_x = default_crop_x

        frame_idx = 0
        while frame_idx < total_frames:
            ret, frame = cap.read()
            if not ret:
                break

            if frame_idx % step_frames == 0:
                rel_t = frame_idx / native_fps
                face = self.detect_face_in_frame(frame)
                if face:
                    fx, fy, fw, fh = face
                    face_center_x = fx + (fw / 2.0)
                    desired_crop_x = int(face_center_x - (crop_w / 2.0))
                    desired_crop_x = max(0, min(max_x, desired_crop_x))
                    
                    # Deadzone threshold: only shift if movement > 35px
                    if abs(desired_crop_x - last_crop_x) > 35:
                        last_crop_x = desired_crop_x
                
                raw_points.append((rel_t, last_crop_x))

            frame_idx += 1

        cap.release()

        if not raw_points:
            return {
                "is_dynamic": False,
                "crop_w": crop_w,
                "crop_h": src_height,
                "crop_x": default_crop_x,
                "ffmpeg_crop_filter": f"crop={crop_w}:{src_height}:{default_crop_x}:0"
            }

        # Smooth points with moving average to eliminate sudden jumps
        smoothed_points = []
        alpha = 0.3
        running_x = float(raw_points[0][1])
        for t, x in raw_points:
            running_x = alpha * x + (1.0 - alpha) * running_x
            clamped_x = int(max(0, min(max_x, round(running_x))))
            smoothed_points.append((round(t, 2), clamped_x))

        # Check if camera actually needs to move
        all_x = [p[1] for p in smoothed_points]
        if max(all_x) - min(all_x) < 25:
            # Virtually static
            median_x = int(np.median(all_x))
            return {
                "is_dynamic": False,
                "crop_w": crop_w,
                "crop_h": src_height,
                "crop_x": median_x,
                "ffmpeg_crop_filter": f"crop={crop_w}:{src_height}:{median_x}:0"
            }

        # Build dynamic time-varying FFmpeg crop expression:
        # crop=w:h:x='if(lt(t, t1), x0 + (x1-x0)*(t-t0)/(t1-t0), ...)'
        # To avoid overly complex nested strings, group into key change intervals
        key_intervals = [smoothed_points[0]]
        for pt in smoothed_points[1:]:
            if abs(pt[1] - key_intervals[-1][1]) >= 20:
                key_intervals.append(pt)
        if smoothed_points[-1] not in key_intervals:
            key_intervals.append(smoothed_points[-1])

        # Construct piecewise linear interpolation expression for FFmpeg
        expr = f"{key_intervals[-1][1]}"
        for i in range(len(key_intervals) - 2, -1, -1):
            t_curr, x_curr = key_intervals[i]
            t_next, x_next = key_intervals[i+1]
            dt = max(0.1, t_next - t_curr)
            # Smooth interpolation between keyframe i and keyframe i+1
            interp = f"({x_curr}+({x_next}-{x_curr})*(t-{t_curr:.2f})/{dt:.2f})"
            expr = f"if(lt(t,{t_next:.2f}),{interp},{expr})"

        final_crop_expr = f"min(max(0,{expr}),{max_x})"

        return {
            "is_dynamic": True,
            "crop_w": crop_w,
            "crop_h": src_height,
            "crop_x": int(smoothed_points[0][1]),
            "crop_expr": final_crop_expr,
            "ffmpeg_crop_filter": f"crop={crop_w}:{src_height}:'{final_crop_expr}':0"
        }
