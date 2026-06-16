from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse
from redis import Redis
from rq import Queue
from rq.job import Job
import uuid
import os
from fastapi.middleware.cors import CORSMiddleware
app = FastAPI(title="AI Video Subtitle Generator")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Replace "*" with your frontend URL in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# Redis connection
redis_conn = Redis(host="localhost", port=6379, db=0)
queue = Queue("subtitle_jobs", connection=redis_conn)

# Directories
UPLOAD_DIR = "uploads"
OUTPUT_DIR = "outputs"

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)


@app.get("/")
def root():
    return {
        "message": "AI Video Subtitle Generator API",
        "docs": "/docs"
    }


@app.post("/upload")
async def upload_video(file: UploadFile = File(...)):
    allowed_extensions = [".mp4", ".mov", ".avi", ".mkv"]

    ext = os.path.splitext(file.filename)[1].lower()

    if ext not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail="Unsupported video format"
        )

    video_id = str(uuid.uuid4())

    video_path = os.path.join(
        UPLOAD_DIR,
        f"{video_id}{ext}"
    )

    with open(video_path, "wb") as f:
        f.write(await file.read())

    # worker function will live in tasks.py
    job = queue.enqueue(
        "tasks.process_video",
        video_id,
        video_path,
        job_timeout="30m"
    )

    return {
        "video_id": video_id,
        "job_id": job.id,
        "status": "queued"
    }


@app.get("/status/{job_id}")
def get_status(job_id: str):
    try:
        job = Job.fetch(job_id, connection=redis_conn)

        return {
            "job_id": job.id,
            "status": job.get_status(),
            "result": job.result
        }

    except Exception:
        raise HTTPException(
            status_code=404,
            detail="Job not found"
        )


@app.get("/download/transcript/{video_id}")
def download_transcript(video_id: str):
    path = os.path.join(
        OUTPUT_DIR,
        video_id,
        "transcript.txt"
    )

    if not os.path.exists(path):
        raise HTTPException(
            status_code=404,
            detail="Transcript not found"
        )

    return FileResponse(
        path,
        media_type="text/plain",
        filename="transcript.txt"
    )


@app.get("/download/subtitles/{video_id}")
def download_subtitles(video_id: str):
    path = os.path.join(
        OUTPUT_DIR,
        video_id,
        "subtitles.srt"
    )

    if not os.path.exists(path):
        raise HTTPException(
            status_code=404,
            detail="Subtitles not found"
        )

    return FileResponse(
        path,
        media_type="application/octet-stream",
        filename="subtitles.srt"
    )


@app.get("/download/video/{video_id}")
def download_video(video_id: str):
    path = os.path.join(
        OUTPUT_DIR,
        video_id,
        "video_with_subtitles.mp4"
    )

    if not os.path.exists(path):
        raise HTTPException(
            status_code=404,
            detail="Processed video not found"
        )

    return FileResponse(
        path,
        media_type="video/mp4",
        filename="video_with_subtitles.mp4"
    )