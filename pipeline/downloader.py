import os
import re
import json
import subprocess
from typing import Dict, Any, Optional

class VideoDownloader:
    """
    Handles downloading videos from YouTube or local file uploads,
    and extracts key video metadata (duration, resolution, fps, bitrate).
    """

    def __init__(self, download_dir: str = "uploads"):
        self.download_dir = download_dir
        os.makedirs(self.download_dir, exist_ok=True)

    def download_youtube(self, url: str, progress_callback=None) -> Dict[str, Any]:
        """
        Downloads a YouTube video using yt-dlp in the highest MP4 quality up to 1080p.
        """
        # Clean URL
        url = url.strip()
        output_template = os.path.join(self.download_dir, "%(id)s_%(title).50s.%(ext)s")
        
        # Safe filename template
        cmd = [
            "yt-dlp",
            "-f", "bestvideo[ext=mp4][height<=1080]+bestaudio[ext=m4a]/best[ext=mp4]/best",
            "--merge-output-format", "mp4",
            "-o", output_template,
            "--no-playlist",
            "--print-json",
            url
        ]
        
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding='utf-8',
            errors='replace'
        )
        
        stdout, stderr = process.communicate()
        
        if process.returncode != 0:
            # Fallback simpler format
            cmd_fallback = [
                "yt-dlp",
                "-f", "b[ext=mp4]/b",
                "-o", output_template,
                "--no-playlist",
                "--print-json",
                url
            ]
            process_fb = subprocess.Popen(
                cmd_fallback,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding='utf-8',
                errors='replace'
            )
            stdout, stderr = process_fb.communicate()
            if process_fb.returncode != 0:
                raise RuntimeError(f"YouTube download failed: {stderr}")

        # Parse json output
        video_info = None
        filepath = None
        for line in stdout.splitlines():
            line = line.strip()
            if line.startswith("{") and line.endswith("}"):
                try:
                    video_info = json.loads(line)
                    break
                except Exception:
                    continue

        if video_info:
            filepath = video_info.get("_filename")
            if not filepath or not os.path.exists(filepath):
                # Search download_dir for video_id
                vid_id = video_info.get("id")
                for fname in os.listdir(self.download_dir):
                    if vid_id in fname and fname.endswith(".mp4"):
                        filepath = os.path.join(self.download_dir, fname)
                        break

        if not filepath or not os.path.exists(filepath):
            # Find the most recently created mp4 in download_dir
            mp4_files = [os.path.join(self.download_dir, f) for f in os.listdir(self.download_dir) if f.endswith(".mp4")]
            if mp4_files:
                filepath = max(mp4_files, key=os.path.getctime)
            else:
                raise FileNotFoundError("Downloaded video file not found on disk.")

        metadata = self.get_video_metadata(filepath)
        if video_info:
            metadata["title"] = video_info.get("title", os.path.basename(filepath))
            metadata["thumbnail"] = video_info.get("thumbnail", "")
            metadata["uploader"] = video_info.get("uploader", "")
        else:
            metadata["title"] = os.path.basename(filepath)

        return metadata

    def get_video_metadata(self, filepath: str) -> Dict[str, Any]:
        """
        Uses ffprobe to extract accurate duration, resolution, fps, and audio details.
        """
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"Video file does not exist: {filepath}")

        cmd = [
            "ffprobe",
            "-v", "quiet",
            "-print_format", "json",
            "-show_format",
            "-show_streams",
            filepath
        ]
        
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf-8')
        if result.returncode != 0:
            raise RuntimeError(f"FFprobe failed: {result.stderr}")

        data = json.loads(result.stdout)
        format_info = data.get("format", {})
        streams = data.get("streams", [])

        video_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
        audio_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)

        duration = float(format_info.get("duration", 0))
        width = int(video_stream.get("width", 0)) if video_stream else 0
        height = int(video_stream.get("height", 0)) if video_stream else 0
        
        # Compute FPS
        fps = 30.0
        if video_stream and "r_frame_rate" in video_stream:
            try:
                num, den = video_stream["r_frame_rate"].split("/")
                fps = float(num) / float(den) if float(den) != 0 else 30.0
            except Exception:
                fps = 30.0

        return {
            "filepath": os.path.abspath(filepath),
            "filename": os.path.basename(filepath),
            "duration": duration,
            "width": width,
            "height": height,
            "aspect_ratio": round(width / height, 2) if height > 0 else 1.78,
            "fps": round(fps, 2),
            "has_audio": audio_stream is not None,
            "size_mb": round(os.path.getsize(filepath) / (1024 * 1024), 2)
        }
