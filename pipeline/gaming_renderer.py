import os
import json
import subprocess
from typing import Optional, Tuple
from pipeline.video_renderer import VideoRenderer

# ==============================================================================
# CONFIGURABLE CROP CONSTANTS
# ==============================================================================

# Gameplay region: occupies the top-left portion of a standard 16:9 gaming video
# Adjust these if the creator's facecam is positioned differently
GAMEPLAY_X_PERCENT = 0.0    # Gameplay starts at left edge
GAMEPLAY_Y_PERCENT = 0.0    # Gameplay starts at top edge
GAMEPLAY_W_PERCENT = 1.0    # Gameplay occupies full width (facecam overlaid on top-right corner)
GAMEPLAY_H_PERCENT = 0.75   # Gameplay occupies top 75% of frame height

# Facecam region: typically bottom-right corner of a 16:9 gaming video
# Adjust these percentages to match the creator's stream layout
FACECAM_X_PERCENT = 0.65   # Facecam starts 65% from left
FACECAM_Y_PERCENT = 0.60   # Facecam starts 60% from top
FACECAM_W_PERCENT = 0.35   # Facecam occupies 35% of total width
FACECAM_H_PERCENT = 0.40   # Facecam occupies 40% of total height


class GamingRenderer:
    """
    Dedicated high-performance FFmpeg rendering engine for Gaming Mode.
    Supports:
    - 'gaming_gameplay_only': Full 9:16 vertical crop of the main gameplay action.
    - 'gaming_gameplay_cam': Split-screen composition (top 70% gameplay, bottom 30% creator facecam).
    - Dynamic gradient overlay, ASS karaoke burned-in subtitles, and custom watermarking.
    """

    def __init__(self, export_dir: str = "exports"):
        self.export_dir = export_dir
        os.makedirs(self.export_dir, exist_ok=True)

    def _get_source_dimensions(self, video_path: str) -> Tuple[int, int]:
        """
        Returns (width, height) of source video using ffprobe.
        Falls back to (1920, 1080) if ffprobe fails or stream is unreadable.
        """
        if not os.path.exists(video_path):
            return 1920, 1080

        try:
            cmd = [
                "ffprobe",
                "-v", "quiet",
                "-print_format", "json",
                "-show_streams",
                video_path
            ]
            result = subprocess.run(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace"
            )
            if result.returncode == 0 and result.stdout:
                data = json.loads(result.stdout)
                streams = data.get("streams", [])
                video_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
                if video_stream:
                    w = int(video_stream.get("width", 1920))
                    h = int(video_stream.get("height", 1080))
                    if w > 0 and h > 0:
                        return w, h
        except Exception as e:
            print(f"[GamingRenderer] ffprobe probe warning: {e}")

        return 1920, 1080

    def render_gaming_clip(self,
                           source_video: str,
                           start_time: float,
                           duration: float,
                           output_filename: str,
                           gaming_layout: str,          # 'gaming_gameplay_only' or 'gaming_gameplay_cam'
                           ass_subtitle_path: Optional[str] = None,
                           watermark_text: Optional[str] = None,
                           export_dir: str = "exports") -> str:
        """
        Executes a single-pass FFmpeg filter complex to render a 1080x1920 vertical gaming short.
        """
        target_dir = export_dir or self.export_dir
        os.makedirs(target_dir, exist_ok=True)
        output_path = os.path.join(target_dir, output_filename)

        src_w, src_h = self._get_source_dimensions(source_video)

        # Compute pixel coordinates from configured percentages
        gw = int(src_w * GAMEPLAY_W_PERCENT)
        gh = int(src_h * GAMEPLAY_H_PERCENT)
        gx = int(src_w * GAMEPLAY_X_PERCENT)
        gy = int(src_h * GAMEPLAY_Y_PERCENT)

        cw = int(src_w * FACECAM_W_PERCENT)
        ch = int(src_h * FACECAM_H_PERCENT)
        cx = int(src_w * FACECAM_X_PERCENT)
        cy = int(src_h * FACECAM_Y_PERCENT)

        # Ensure valid bounds
        gx = max(0, min(gx, src_w - 1))
        gy = max(0, min(gy, src_h - 1))
        gw = max(1, min(gw, src_w - gx))
        gh = max(1, min(gh, src_h - gy))

        cx = max(0, min(cx, src_w - 1))
        cy = max(0, min(cy, src_h - 1))
        cw = max(1, min(cw, src_w - cx))
        ch = max(1, min(ch, src_h - cy))

        # Check for fallback
        has_valid_gameplay_crop = (gw > 10 and gh > 10)
        has_valid_cam_crop = (cw > 10 and ch > 10)

        # Base inputs
        cmd = ["ffmpeg", "-y"]
        cmd.extend(["-ss", f"{start_time:.3f}", "-t", f"{duration:.3f}", "-i", source_video])

        # Bottom gradient overlay (reused from VideoRenderer)
        grad_png = VideoRenderer.ensure_gradient_overlay()
        has_gradient = (grad_png and os.path.exists(grad_png))
        if has_gradient:
            rel_grad = os.path.relpath(grad_png).replace("\\", "/")
            cmd.extend(["-loop", "1", "-i", rel_grad])

        filter_chains = []

        if gaming_layout == "gaming_gameplay_cam":
            # Layout B: Top 70% (1344px) gameplay + Bottom 30% (576px) facecam
            if has_valid_gameplay_crop:
                filter_chains.append(
                    f"[0:v]crop={gw}:{gh}:{gx}:{gy},"
                    f"scale=1080:1344:force_original_aspect_ratio=increase,"
                    f"crop=1080:1344[gameplay_top]"
                )
            else:
                filter_chains.append(
                    f"[0:v]scale=1080:1344:force_original_aspect_ratio=increase,"
                    f"crop=1080:1344[gameplay_top]"
                )

            if has_valid_cam_crop:
                filter_chains.append(
                    f"[0:v]crop={cw}:{ch}:{cx}:{cy},"
                    f"scale=1080:576:force_original_aspect_ratio=increase,"
                    f"crop=1080:576[cam_bottom]"
                )
            else:
                filter_chains.append(
                    f"[0:v]scale=1080:576:force_original_aspect_ratio=increase,"
                    f"crop=1080:576[cam_bottom]"
                )

            # Stack vertically
            filter_chains.append(f"[gameplay_top][cam_bottom]vstack=inputs=2[stacked]")

            # 2px white separator line between regions
            filter_chains.append(f"[stacked]drawbox=x=0:y=1343:w=1080:h=2:color=white@0.9:t=fill[with_line]")
            last_v = "[with_line]"

        else:
            # Layout A: 'gaming_gameplay_only' (Full 9:16 vertical crop)
            if has_valid_gameplay_crop:
                filter_chains.append(
                    f"[0:v]crop={gw}:{gh}:{gx}:{gy},"
                    f"scale=1080:1920:force_original_aspect_ratio=increase,"
                    f"crop=1080:1920[gameplay]"
                )
            else:
                filter_chains.append(
                    f"[0:v]scale=1080:1920:force_original_aspect_ratio=increase,"
                    f"crop=1080:1920[gameplay]"
                )
            last_v = "[gameplay]"

        # Apply bottom gradient overlay on top of full frame
        if has_gradient:
            filter_chains.append(f"[1:v]scale=1080:1920[grad_scaled]")
            filter_chains.append(f"{last_v}[grad_scaled]overlay=0:0:shortest=1[with_grad]")
            last_v = "[with_grad]"

        # Burn ASS subtitles if provided
        if ass_subtitle_path and os.path.exists(ass_subtitle_path):
            try:
                rel_ass = os.path.relpath(ass_subtitle_path).replace("\\", "/")
            except Exception:
                rel_ass = ass_subtitle_path.replace("\\", "/")
            sub_filter = f"{last_v}subtitles=filename={rel_ass}:fontsdir=assets/fonts[with_subs]"
            filter_chains.append(sub_filter)
            last_v = "[with_subs]"

        # Add watermark overlay if provided
        if watermark_text:
            clean_wm = watermark_text.replace("'", "").replace(":", "")
            wm_filter = (
                f"{last_v}drawtext=fontfile='assets/fonts/Montserrat-Bold.ttf':"
                f"text='{clean_wm}':fontsize=34:fontcolor=white@0.8:x=(w-tw)/2:y=120:"
                f"box=1:boxcolor=black@0.45:boxborderw=10[with_wm]"
            )
            filter_chains.append(wm_filter)
            last_v = "[with_wm]"

        # Resample audio
        filter_complex_str = ";".join(filter_chains)

        cmd.extend([
            "-filter_complex", filter_complex_str,
            "-map", last_v,
            "-map", "0:a?",
            "-c:v", "libx264",
            "-preset", "fast",
            "-crf", "20",
            "-c:a", "aac",
            "-b:a", "192k",
            "-t", f"{duration:.3f}",
            "-pix_fmt", "yuv420p",
            output_path
        ])

        print(f"[GamingRenderer] Executing FFmpeg command for layout: {gaming_layout}...")
        try:
            process = subprocess.run(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace"
            )

            if process.returncode != 0:
                print(f"[GamingRenderer] FFmpeg Error:\n{process.stderr}")
                raise RuntimeError(f"FFmpeg rendering failed: {process.stderr[-500:]}")

            return os.path.abspath(output_path)
        except Exception as e:
            if not isinstance(e, RuntimeError):
                print(f"[GamingRenderer] FFmpeg Error:\n{e}")
            raise
