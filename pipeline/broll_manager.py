import os
import cv2
import numpy as np
import subprocess
from typing import List, Dict, Any

class BRollManager:
    """
    Manages background B-roll and gameplay footage (Subway Surfers, Minecraft, GTA, ASMR)
    for split-screen viral shorts.
    """

    DEFAULT_PRESETS = [
        {"id": "subway_surfers", "name": "Subway Surfers High Speed", "filename": "subway_surfers.mp4"},
        {"id": "minecraft_parkour", "name": "Minecraft Impossible Parkour", "filename": "minecraft_parkour.mp4"},
        {"id": "gta_mega_ramp", "name": "GTA V Mega Ramp Stunt", "filename": "gta_ramp.mp4"},
        {"id": "asmr_satisfying", "name": "Kinetic Sand & Soap Cutting", "filename": "asmr_soap.mp4"}
    ]

    def __init__(self, broll_dir: str = "assets/broll"):
        self.broll_dir = broll_dir
        os.makedirs(self.broll_dir, exist_ok=True)
        self._ensure_starter_broll()

    def _ensure_starter_broll(self):
        """
        Creates a dynamic procedural satisfying gameplay-style loop if assets are empty.
        """
        starter_path = os.path.join(self.broll_dir, "subway_surfers.mp4")
        if not os.path.exists(starter_path):
            self._generate_satisfying_gameplay_loop(starter_path, duration=15)

    def _generate_satisfying_gameplay_loop(self, output_path: str, duration: int = 15, fps: int = 30):
        """
        Generates a visually captivating, 60fps-smooth synthetic high-speed runner loop
        resembling endless runner rails & neon obstacles.
        """
        width = 1080
        height = 960
        total_frames = duration * fps
        
        # Temp avi for raw frames
        temp_avi = output_path + ".temp.avi"
        fourcc = cv2.VideoWriter_fourcc(*'MJPG')
        out = cv2.VideoWriter(temp_avi, fourcc, fps, (width, height))

        for f in range(total_frames):
            frame = np.zeros((height, width, 3), dtype=np.uint8)
            # Cyberpunk dark background
            frame[:] = (15, 12, 24)

            # Draw pseudo-3D perspective tracks
            horizon_y = int(height * 0.3)
            center_x = width // 2

            # Moving ground grid lines
            offset = (f * 18) % 80
            for y_line in range(horizon_y + offset, height, 80):
                line_progress = (y_line - horizon_y) / (height - horizon_y)
                thickness = max(1, int(line_progress * 4))
                color_b = int(255 * line_progress)
                color_g = int(140 * line_progress)
                color_r = int(50 * line_progress)
                cv2.line(frame, (0, y_line), (width, y_line), (color_b, color_g, color_r), thickness)

            # Perspective rails (Subway tracks)
            lanes = [-380, -130, 130, 380]
            for lane_x in lanes:
                cv2.line(frame, (center_x, horizon_y), (center_x + lane_x, height), (0, 240, 255), 3)

            # Moving runner cube / avatar
            avatar_x = center_x + int(np.sin(f * 0.08) * 130)
            avatar_y = int(height * 0.78)
            cv2.rectangle(frame, (avatar_x - 35, avatar_y - 60), (avatar_x + 35, avatar_y), (0, 255, 128), -1)
            cv2.rectangle(frame, (avatar_x - 35, avatar_y - 60), (avatar_x + 35, avatar_y), (255, 255, 255), 3)

            # Obstacles flying towards camera
            obs_cycle = (f * 14) % (height - horizon_y)
            obs_y = horizon_y + obs_cycle
            obs_scale = (obs_y - horizon_y) / (height - horizon_y)
            if obs_scale > 0.1:
                obs_w = int(100 * obs_scale)
                obs_h = int(60 * obs_scale)
                ox = center_x - int(130 * obs_scale)
                cv2.rectangle(frame, (ox - obs_w//2, obs_y - obs_h), (ox + obs_w//2, obs_y), (255, 50, 80), -1)

            # Speed lines & HUD
            cv2.putText(frame, "SATISFYING GAMEPLAY B-ROLL", (width // 2 - 280, 70), 
                        cv2.FONT_HERSHEY_DUPLEX, 1.0, (255, 255, 255), 2, cv2.LINE_AA)
            cv2.putText(frame, f"SCORE: {f * 47:06d}", (width // 2 - 120, 120), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 255), 2, cv2.LINE_AA)

            out.write(frame)

        out.release()

        # Convert to clean fast MP4 via FFmpeg
        subprocess.run([
            "ffmpeg", "-y", "-i", temp_avi,
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "fast",
            output_path
        ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        if os.path.exists(temp_avi):
            try:
                os.remove(temp_avi)
            except Exception:
                pass

    def list_broll_options(self) -> List[Dict[str, Any]]:
        """
        Lists all available B-roll video files in assets/broll.
        """
        items = []
        for fname in os.listdir(self.broll_dir):
            if fname.lower().endswith(('.mp4', '.mov', '.webm', '.mkv')):
                fpath = os.path.join(self.broll_dir, fname)
                items.append({
                    "id": fname,
                    "name": fname.replace("_", " ").replace("-", " ").rsplit(".", 1)[0].title(),
                    "filename": fname,
                    "filepath": os.path.abspath(fpath),
                    "size_mb": round(os.path.getsize(fpath) / (1024 * 1024), 2)
                })
        return items
