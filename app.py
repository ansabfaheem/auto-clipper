import os
import uuid
import shutil
import threading
from typing import List, Dict, Any, Optional
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from pipeline.downloader import VideoDownloader
from pipeline.analyzer import VideoAnalyzer
from pipeline.face_tracker import FaceTracker
from pipeline.transcriber import SpeechTranscriber
from pipeline.subtitle_engine import SubtitleEngine
from pipeline.broll_manager import BRollManager
from pipeline.video_renderer import VideoRenderer
from pipeline.caption_generator import SEOCaptionGenerator
from pipeline.gaming_analyzer import GamingAnalyzer
from pipeline.gaming_renderer import GamingRenderer

app = FastAPI(title="AutoClip V3 Pro", description="AI Video Clipper & Short-Form Factory")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Directories
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
EXPORT_DIR = os.path.join(BASE_DIR, "exports")
BROLL_DIR = os.path.join(BASE_DIR, "assets", "broll")
STATIC_DIR = os.path.join(BASE_DIR, "static")

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(EXPORT_DIR, exist_ok=True)
os.makedirs(BROLL_DIR, exist_ok=True)
os.makedirs(STATIC_DIR, exist_ok=True)

# Mount statics and exports for browser video playback & download
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
app.mount("/exports_media", StaticFiles(directory=EXPORT_DIR), name="exports_media")
app.mount("/uploads_media", StaticFiles(directory=UPLOAD_DIR), name="uploads_media")
app.mount("/broll_media", StaticFiles(directory=BROLL_DIR), name="broll_media")

# Pipeline instances
downloader = VideoDownloader(UPLOAD_DIR)
analyzer = VideoAnalyzer()
face_tracker = FaceTracker()
transcriber = SpeechTranscriber()
subtitle_engine = SubtitleEngine()
broll_manager = BRollManager(BROLL_DIR)
renderer = VideoRenderer(EXPORT_DIR)
seo_generator = SEOCaptionGenerator()
gaming_analyzer = GamingAnalyzer()
gaming_renderer = GamingRenderer()

# In-memory background jobs registry
jobs: Dict[str, Dict[str, Any]] = {}

@app.get("/")
def serve_home():
    index_file = os.path.join(STATIC_DIR, "index.html")
    if os.path.exists(index_file):
        return FileResponse(index_file)
    return {"message": "AutoClip V3 backend active. UI is loading..."}

@app.get("/api/ingest/sample")
def ingest_sample():
    sample_path = os.path.abspath(os.path.join(UPLOAD_DIR, "sample_podcast.mp4"))
    if not os.path.exists(sample_path):
        from scripts.generate_sample import create_sample_video
        sample_path = create_sample_video(sample_path)
    metadata = downloader.get_video_metadata(sample_path)
    metadata["title"] = "The Secret to Viral Short-Form (Demo Podcast)"
    return {"status": "success", "video": metadata}

# ----------------- INGESTION -----------------

class YouTubeIngestRequest(BaseModel):
    url: str

@app.post("/api/ingest/youtube")
def ingest_youtube(req: YouTubeIngestRequest):
    if not req.url or not req.url.startswith("http"):
        raise HTTPException(status_code=400, detail="Invalid YouTube URL")
    try:
        metadata = downloader.download_youtube(req.url)
        return {"status": "success", "video": metadata}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/ingest/upload")
async def ingest_upload(file: UploadFile = File(...)):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file selected")
    
    clean_name = f"{uuid.uuid4().hex[:8]}_{file.filename.replace(' ', '_')}"
    dest_path = os.path.join(UPLOAD_DIR, clean_name)
    
    with open(dest_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    try:
        metadata = downloader.get_video_metadata(dest_path)
        metadata["title"] = file.filename
        return {"status": "success", "video": metadata}
    except Exception as e:
        if os.path.exists(dest_path):
            os.remove(dest_path)
        raise HTTPException(status_code=500, detail=f"Failed to inspect video: {str(e)}")

# ----------------- AI CLIP DISCOVERY -----------------

class AnalyzeClipsRequest(BaseModel):
    filepath: str
    duration: float
    clip_count: int = 5
    target_clip_length: int = 45

@app.post("/api/analyze/clips")
def analyze_video_clips(req: AnalyzeClipsRequest):
    if not os.path.exists(req.filepath):
        raise HTTPException(status_code=404, detail="Video file not found")
    
    try:
        # 1. Transcribe full video to extract spoken text and word timestamps
        # Supports full video transcription including 1 hour+ large videos (up to full duration)
        max_scan_duration = float(req.duration) if (req.duration and req.duration > 0) else None
        transcript = transcriber.transcribe(req.filepath, start_time=0.0, duration=max_scan_duration)
        
        # 2. Discover distinct semantic highlight clips snapping to sentence boundaries
        clips = analyzer.discover_clips_from_transcript(
            transcript_segments=transcript,
            total_duration=req.duration,
            clip_count=req.clip_count,
            target_clip_len=req.target_clip_length
        )
        return {"status": "success", "clips": clips, "transcript_count": len(transcript)}
    except Exception as e:
        # Fallback to audio energy if transcription encounters any issue
        print(f"[AnalyzeClips] Transcript scan fallback: {e}")
        rms_levels = analyzer.extract_audio_levels(req.filepath, interval=1.0)
        clips = analyzer.suggest_clips_fallback(req.duration, req.clip_count, req.target_clip_length)
        return {"status": "success", "clips": clips, "fallback": True}

# ----------------- STAGE 2: TRANSCRIPTION & ASSESSMENT -----------------

class FullTranscribeRequest(BaseModel):
    filepath: str
    max_duration: Optional[float] = None

@app.post("/api/stage2/transcribe_full")
def stage2_transcribe_full(req: FullTranscribeRequest):
    if not os.path.exists(req.filepath):
        raise HTTPException(status_code=404, detail="Video file not found")
    try:
        result = transcriber.transcribe_full_assessment(req.filepath, req.max_duration)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

class TranscribeRequest(BaseModel):
    filepath: str
    start_time: float
    duration: float

@app.post("/api/transcribe")
def transcribe_clip_segment(req: TranscribeRequest):
    if not os.path.exists(req.filepath):
        raise HTTPException(status_code=404, detail="Video file not found")
    
    try:
        segments = transcriber.transcribe(req.filepath, req.start_time, req.duration)
        return {"status": "success", "segments": segments}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/caption/styles")
def get_caption_styles():
    return {"status": "success", "styles": subtitle_engine.get_available_styles()}

# ----------------- B-ROLL FOOTAGE -----------------

@app.get("/api/broll/list")
def list_brolls():
    return {"status": "success", "brolls": broll_manager.list_broll_options()}

@app.post("/api/broll/upload")
async def upload_broll(file: UploadFile = File(...)):
    clean_name = f"custom_{uuid.uuid4().hex[:6]}_{file.filename.replace(' ', '_')}"
    dest_path = os.path.join(BROLL_DIR, clean_name)
    with open(dest_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    return {"status": "success", "broll": {"id": clean_name, "filename": clean_name, "name": file.filename}}

# ----------------- STAGE 4: BATCH RENDERING & AI HIGHLIGHTS -----------------

class ClipItem(BaseModel):
    id: Optional[int] = 1
    start: float
    duration: float
    title: Optional[str] = "Viral Short"
    quote: Optional[str] = None
    tag: Optional[str] = None
    words: Optional[list] = None

class BatchRenderRequest(BaseModel):
    source_video: str
    clips: List[ClipItem]
    aspect_ratio: str = "9:16"
    layout: str = "fullscreen"  # 'fullscreen', 'split_broll', 'square_reel'
    broll_filename: Optional[str] = None
    broll_ratio: float = 0.5
    style_id: str = "hormozi"
    enable_captions: bool = True
    enable_bottom_gradient: bool = True
    enable_face_tracking: bool = True
    trim_silence: bool = False
    watermark_text: Optional[str] = None

ClipItem.model_rebuild()
BatchRenderRequest.model_rebuild()

batch_jobs: Dict[str, Dict[str, Any]] = {}

def execute_batch_render(batch_id: str, req: BatchRenderRequest):
    b_job = batch_jobs[batch_id]
    total_clips = len(req.clips)
    b_job["status"] = "processing"
    b_job["total"] = total_clips
    b_job["completed_count"] = 0
    b_job["seo_captions"] = []

    broll_full_path = None
    if req.layout == "split_broll" and req.broll_filename:
        broll_full_path = os.path.join(BROLL_DIR, req.broll_filename)
        if not os.path.exists(broll_full_path):
            broll_full_path = os.path.join(BROLL_DIR, "subway_surfers.mp4")

    for idx, clip in enumerate(req.clips):
        clip_num = idx + 1
        b_job["current_clip"] = clip_num
        b_job["current_title"] = clip.title or f"Clip #{clip_num}"
        b_job["progress"] = int((idx / max(1, total_clips)) * 100)
        b_job["step"] = f"Rendering clip {clip_num} of {total_clips}: {clip.title}..."

        try:
            # 1. AI Face tracking (YuNet Deep Learning with dynamic camera panning)
            crop_params = None
            is_gaming_layout = req.layout in ("gaming_gameplay_only", "gaming_gameplay_cam")
            if req.enable_face_tracking and req.aspect_ratio == "9:16" and not is_gaming_layout:
                try:
                    crop_params = face_tracker.analyze_speaker_trajectory(
                        req.source_video, clip.start, clip.duration
                    )
                except Exception as fe:
                    print(f"[FaceTracker] Warning on clip {clip_num}: {fe}")

            # 2. Transcribe clip segment for precise word-by-word karaoke captions & SEO text
            clip_segments = transcriber.transcribe(req.source_video, clip.start, clip.duration)
            clip_spoken_text = " ".join([seg.get("text", "") for seg in clip_segments]).strip()
            if not clip_spoken_text:
                clip_spoken_text = clip.quote or clip.title or ""

            # 3. Subtitles generation if captions are enabled
            ass_path = None
            if req.enable_captions:
                # If clip segments had no speech tokens, synthesize high-energy captions so every video gets captions
                if not clip_segments:
                    clip_segments = transcriber._generate_fallback_captions(clip.duration)
                ass_filename = f"subs_{batch_id}_{clip_num}.ass"
                ass_path = os.path.join(EXPORT_DIR, ass_filename)
                subtitle_engine.generate_ass_file(
                    segments=clip_segments,
                    output_path=ass_path,
                    style_id=req.style_id,
                    clip_start_offset=clip.start
                )

            # 4. Render 1080p Short
            out_filename = f"autoclip_{batch_id}_clip{clip_num}_{req.aspect_ratio.replace(':', 'x')}.mp4"
            
            # Check if this is a gaming layout render
            is_gaming_layout = req.layout in ("gaming_gameplay_only", "gaming_gameplay_cam")

            if is_gaming_layout:
                final_mp4 = gaming_renderer.render_gaming_clip(
                    source_video=req.source_video,
                    start_time=clip.start,
                    duration=clip.duration,
                    output_filename=out_filename,
                    gaming_layout=req.layout,
                    ass_subtitle_path=ass_path,
                    watermark_text=req.watermark_text,
                    export_dir=EXPORT_DIR
                )
            else:
                final_mp4 = renderer.render_clip(
                    source_video=req.source_video,
                    start_time=clip.start,
                    duration=clip.duration,
                    output_filename=out_filename,
                    aspect_ratio=req.aspect_ratio,
                    layout=req.layout,
                    broll_video=broll_full_path,
                    broll_ratio=req.broll_ratio,
                    ass_subtitle_path=ass_path,
                    crop_params=crop_params,
                    enable_bottom_gradient=req.enable_bottom_gradient,
                    trim_silence=req.trim_silence,
                    watermark_text=req.watermark_text
                )

            # 5. Generate SEO caption with exactly 5 hashtags from the clip transcript
            seo_caption = seo_generator.generate_clip_caption(
                clip_index=clip_num,
                transcript_text=clip_spoken_text,
                clip_title=clip.title
            )

            b_job["completed_count"] += 1
            rendered_item = {
                "clip_num": clip_num,
                "title": clip.title,
                "filename": out_filename,
                "url": f"/exports_media/{out_filename}",
                "duration": clip.duration,
                "start": clip.start,
                "end": round(clip.start + clip.duration, 1),
                "size_mb": round(os.path.getsize(final_mp4) / (1024 * 1024), 2),
                "seo_caption": seo_caption
            }
            b_job["rendered_clips"].append(rendered_item)
            b_job["seo_captions"].append(seo_caption)

        except Exception as e:
            print(f"[BatchRender] Error on clip {clip_num}: {e}")
            b_job["errors"].append({"clip_num": clip_num, "error": str(e)})

    b_job["progress"] = 100
    b_job["status"] = "completed"
    b_job["step"] = f"Finished! All {b_job['completed_count']} shorts generated successfully."

@app.post("/api/render/batch")
def trigger_batch_render(req: BatchRenderRequest, background_tasks: BackgroundTasks):
    if not os.path.exists(req.source_video):
        raise HTTPException(status_code=404, detail="Source video not found")
    if not req.clips:
        raise HTTPException(status_code=400, detail="No clips provided")

    batch_id = uuid.uuid4().hex[:8]
    batch_jobs[batch_id] = {
        "batch_id": batch_id,
        "status": "queued",
        "progress": 5,
        "step": "Initializing batch queue...",
        "total": len(req.clips),
        "completed_count": 0,
        "rendered_clips": [],
        "seo_captions": [],
        "errors": []
    }

    background_tasks.add_task(execute_batch_render, batch_id, req)
    return {"status": "success", "batch_id": batch_id}

class Stage4DiscoverAndRenderRequest(BaseModel):
    filepath: str
    duration: float
    clip_count: int = 10
    clip_duration: float = 60.0
    enable_captions: bool = True
    enable_bottom_gradient: bool = True
    style_id: str = "hormozi"
    enable_face_tracking: bool = True
    watermark_text: Optional[str] = None
    aspect_ratio: str = "9:16"
    layout: str = "fullscreen"
    broll_filename: Optional[str] = None
    enable_retention_bar: bool = False
    retention_bar_color: str = "red"
    trim_silence: bool = False
    sentences: Optional[List[Dict[str, Any]]] = None
    mode: str = "podcast"                        # "podcast" or "gaming"
    gaming_sub_mode: str = "long_form"           # "long_form" or "short_clip"
    gaming_layout: str = "gaming_gameplay_only"  # "gaming_gameplay_only" or "gaming_gameplay_cam"

@app.post("/api/stage4/discover_and_render")
def stage4_discover_and_render(req: Stage4DiscoverAndRenderRequest, background_tasks: BackgroundTasks):
    if not os.path.exists(req.filepath):
        raise HTTPException(status_code=404, detail="Video file not found")

    # 1. Use existing assessed sentences or transcribe full video length for large videos (>1hr)
    sentences = req.sentences
    if not sentences:
        max_scan_duration = float(req.duration) if (req.duration and req.duration > 0) else None
        sentences = transcriber.transcribe(req.filepath, start_time=0.0, duration=max_scan_duration, return_sentences=True)

    # 2. AI discovers best viral parts with STRICT exact duration
    if req.mode == "gaming":
        if req.gaming_sub_mode == "short_clip":
            single = gaming_analyzer.discover_single_highlight(
                transcript_segments=sentences,
                total_duration=req.duration,
                target_len=req.clip_duration
            )
            discovered_clips = [single]
        else:  # long_form
            discovered_clips = gaming_analyzer.discover_clips(
                transcript_segments=sentences,
                total_duration=req.duration,
                clip_count=req.clip_count,
                target_clip_len=req.clip_duration
            )
    else:
        # existing podcast path — unchanged
        discovered_clips = analyzer.discover_clips_from_transcript(
            transcript_segments=sentences,
            total_duration=req.duration,
            clip_count=req.clip_count,
            target_clip_len=req.clip_duration,
            strict_duration=True
        )

    batch_id = uuid.uuid4().hex[:8]
    batch_jobs[batch_id] = {
        "batch_id": batch_id,
        "status": "queued",
        "progress": 5,
        "step": f"Discovered {len(discovered_clips)} engaging highlights. Initializing rendering engine...",
        "total": len(discovered_clips),
        "completed_count": 0,
        "discovered_clips": discovered_clips,
        "rendered_clips": [],
        "seo_captions": [],
        "errors": []
    }

    render_req = BatchRenderRequest(
        source_video=req.filepath,
        clips=[ClipItem(
            id=c.get("id", idx + 1),
            start=c.get("start", 0.0),
            duration=c.get("duration", req.clip_duration),
            title=c.get("title", f"Clip #{idx + 1}"),
            quote=c.get("quote"),
            tag=c.get("tag"),
            words=c.get("words", [])
        ) for idx, c in enumerate(discovered_clips)],
        aspect_ratio=req.aspect_ratio,
        layout=req.gaming_layout if req.mode == "gaming" else req.layout,
        broll_filename=req.broll_filename,
        style_id=req.style_id,
        enable_captions=req.enable_captions,
        enable_bottom_gradient=req.enable_bottom_gradient,
        enable_face_tracking=req.enable_face_tracking,
        trim_silence=req.trim_silence,
        watermark_text=req.watermark_text
    )

    background_tasks.add_task(execute_batch_render, batch_id, render_req)
    return {
        "status": "success", 
        "batch_id": batch_id, 
        "discovered_clips": discovered_clips,
        "total_clips": len(discovered_clips)
    }

@app.get("/api/batch_jobs/{batch_id}")
def get_batch_job_status(batch_id: str):
    if batch_id not in batch_jobs:
        return {"status": "completed", "step": "Job finished or session ended.", "progress": 100, "completed_count": 0, "rendered_clips": [], "seo_captions": []}
    return batch_jobs[batch_id]

# ----------------- STAGE 6: SEO CAPTION GENERATION -----------------

class GenerateSEORequest(BaseModel):
    clips: List[Dict[str, Any]]

@app.post("/api/captions/generate_seo")
def generate_seo_captions(req: GenerateSEORequest):
    results = []
    for c in req.clips:
        idx = c.get("clip_num") or c.get("id") or 1
        text = c.get("transcript_text") or c.get("quote") or c.get("title") or ""
        title = c.get("title", f"Clip #{idx}")
        caption = seo_generator.generate_clip_caption(idx, text, title)
        results.append(caption)
    return {"status": "success", "captions": results}

# ----------------- STAGE 5: ZIP EXPORT DOWNLOADS -----------------

import zipfile
import io
from fastapi.responses import Response

@app.get("/api/batch_jobs/{batch_id}/zip")
def download_batch_zip(batch_id: str):
    """
    Combines all fully rendered videos from a specific batch into a ZIP archive.
    """
    if batch_id not in batch_jobs:
        raise HTTPException(status_code=404, detail="Batch job not found")
    
    b_job = batch_jobs[batch_id]
    rendered = b_job.get("rendered_clips", [])
    if not rendered:
        raise HTTPException(status_code=404, detail="No rendered clips in this batch yet")

    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zip_file:
        for item in rendered:
            fname = item["filename"]
            fpath = os.path.join(EXPORT_DIR, fname)
            if os.path.exists(fpath):
                zip_file.write(fpath, arcname=fname)

    zip_buffer.seek(0)
    return Response(
        content=zip_buffer.getvalue(),
        media_type="application/zip",
        headers={"Content-Disposition": f"attachment; filename=autoclip_batch_{batch_id}_shorts.zip"}
    )

class ZipSelectedRequest(BaseModel):
    filenames: List[str]

@app.post("/api/exports/zip_selected")
def download_selected_exports_zip(req: ZipSelectedRequest):
    """
    Zips any selected list of clips into a single combined ZIP download.
    """
    if not req.filenames:
        raise HTTPException(status_code=400, detail="No files selected")

    zip_buffer = io.BytesIO()
    found_count = 0
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zip_file:
        for fname in req.filenames:
            clean_name = os.path.basename(fname)
            fpath = os.path.join(EXPORT_DIR, clean_name)
            if os.path.exists(fpath):
                zip_file.write(fpath, arcname=clean_name)
                found_count += 1

    if found_count == 0:
        raise HTTPException(status_code=404, detail="None of the selected video files were found on disk")

    zip_buffer.seek(0)
    return Response(
        content=zip_buffer.getvalue(),
        media_type="application/zip",
        headers={"Content-Disposition": f"attachment; filename=autoclip_selected_{found_count}_shorts.zip"}
    )

@app.get("/api/exports/zip")
def download_all_exports_zip():
    """
    Zips all exported MP4 shorts into a single instant download package.
    """
    if not os.path.exists(EXPORT_DIR):
        raise HTTPException(status_code=404, detail="No exports found")

    mp4_files = [f for f in os.listdir(EXPORT_DIR) if f.endswith(".mp4")]
    if not mp4_files:
        raise HTTPException(status_code=404, detail="No exported shorts to download")

    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zip_file:
        for fname in mp4_files:
            fpath = os.path.join(EXPORT_DIR, fname)
            zip_file.write(fpath, arcname=fname)

    zip_buffer.seek(0)
    return Response(
        content=zip_buffer.getvalue(),
        media_type="application/zip",
        headers={"Content-Disposition": "attachment; filename=autoclip_all_shorts.zip"}
    )

@app.get("/api/jobs/{job_id}")
def get_job_status(job_id: str):
    if job_id not in jobs:
        return {"status": "completed", "step": "Job finished or session ended.", "progress": 100}
    return jobs[job_id]

# ----------------- EXPORT GALLERY -----------------

@app.get("/api/exports")
def list_exports():
    results = []
    if os.path.exists(EXPORT_DIR):
        files = [f for f in os.listdir(EXPORT_DIR) if f.endswith(".mp4")]
        # Sort by creation time newest first
        files.sort(key=lambda x: os.path.getctime(os.path.join(EXPORT_DIR, x)), reverse=True)
        for fname in files:
            fpath = os.path.join(EXPORT_DIR, fname)
            results.append({
                "filename": fname,
                "url": f"/exports_media/{fname}",
                "size_mb": round(os.path.getsize(fpath) / (1024 * 1024), 2),
                "created_at": os.path.getctime(fpath)
            })
    return {"status": "success", "exports": results}

@app.delete("/api/exports/{filename}")
def delete_export(filename: str):
    clean_name = os.path.basename(filename)
    fpath = os.path.join(EXPORT_DIR, clean_name)
    if os.path.exists(fpath):
        os.remove(fpath)
        return {"status": "success", "deleted": clean_name}
    raise HTTPException(status_code=404, detail="File not found")

@app.post("/api/exports/clear_all")
def clear_all_exports():
    deleted = 0
    if os.path.exists(EXPORT_DIR):
        for f in os.listdir(EXPORT_DIR):
            fp = os.path.join(EXPORT_DIR, f)
            try:
                if os.path.isfile(fp):
                    os.remove(fp)
                    deleted += 1
            except Exception:
                pass
    return {"status": "success", "deleted_count": deleted}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=True)
