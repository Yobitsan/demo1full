import os
import subprocess
from faster_whisper import WhisperModel
OUTPUT_DIR = "outputs"
model = WhisperModel(
    "base",
    device="cpu",
    compute_type="int8"
)
def format_timestamp(seconds):
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds - int(seconds)) * 1000)

    return (
        f"{hours:02}:{minutes:02}:"
        f"{secs:02},{millis:03}"
    )
def process_video(video_id, video_path):

    print(f"[START] Processing {video_path}")

    output_folder = os.path.join(
        OUTPUT_DIR,
        video_id
    )
    transcript_path = os.path.join(output_folder, "transcript.txt")

    os.makedirs(
        output_folder,
        exist_ok=True
    )

    audio_path = os.path.join(
        output_folder,
        "audio.wav"
    )

    subprocess.run(
        [
            "ffmpeg",
            "-i",
            video_path,
            "-vn",
            "-acodec",
            "pcm_s16le",
            audio_path
        ],
        check=True
    )

    print("Audio extraction complete")
    segments, info = model.transcribe(
    audio_path,
    word_timestamps=True
)
    segments=list(segments)
    srt_path = os.path.join(
        output_folder,
        "subtitles.srt"
    )
    with open(transcript_path, "w", encoding="utf-8") as f:
        for segment in segments: f.write(segment.text + "\n")
    print(f"[DONE] {video_id}")
    srt_index = 1

    with open(srt_path, "w", encoding="utf-8") as f:

        for segment in segments:

            words = segment.words
            if not segment.words:
                continue
            for i in range(0, len(words), 3):
                chunk = words[i:i + 3]

                start = format_timestamp(
                    chunk[0].start
                )

                end = format_timestamp(
                    chunk[-1].end
                )

                text = " ".join(
                    word.word.strip()
                    for word in chunk
                )

                f.write(f"{srt_index}\n")
                f.write(f"{start} --> {end}\n")
                f.write(f"{text}\n\n")

                srt_index += 1
    output_video_path = os.path.join(
        output_folder,
        "video_with_subtitles.mp4"
    )
    srt_path_ffmpeg = srt_path.replace("\\", "/")
    subprocess.run(
        [
            "ffmpeg",
            "-i",
            video_path,
            "-vf",
            f"subtitles={srt_path_ffmpeg}:force_style='Alignment=2,MarginV=60'",
            "-c:a",
            "copy",
            output_video_path
        ],
        check=True
    )
    return {
        "video_id": video_id,
        "audio": audio_path,
        "transcript": transcript_path,
        "subtitles": srt_path,
        "video": output_video_path
    }