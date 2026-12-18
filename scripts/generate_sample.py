import os
import subprocess

def create_sample_video(output_path=None):
    if not output_path:
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        output_path = os.path.join(base_dir, "uploads", "sample_podcast.mp4")
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    if os.path.exists(output_path):
        return os.path.abspath(output_path)

    cmd = [
        "ffmpeg", "-y",
        "-f", "lavfi",
        "-i", "testsrc=size=1920x1080:rate=30",
        "-f", "lavfi",
        "-i", "sine=frequency=440:beep_factor=4:rate=44100",
        "-t", "30",
        "-vf", "drawtext=text='AUTOCLIP V3 SAMPLE PODCAST':fontcolor=white:fontsize=48:x=(w-tw)/2:y=(h-th)/2:box=1:boxcolor=black@0.6:boxborderw=10",
        "-c:v", "libx264",
        "-preset", "ultrafast",
        "-c:a", "aac",
        "-pix_fmt", "yuv420p",
        output_path
    ]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("Sample created at:", output_path)
    return os.path.abspath(output_path)

if __name__ == "__main__":
    create_sample_video()
