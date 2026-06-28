import os
import json
import subprocess
import yt_dlp
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

FFMPEG_PATH = "C:\\Users\\mdama\\Downloads\\ffmpeg-8.1.2-essentials_build\\ffmpeg-8.1.2-essentials_build\\bin\\ffmpeg.exe"


def download_youtube_audio(youtube_url):
    print(f"[INFO] YouTube se audio download ho rahi hai: {youtube_url}")
    os.makedirs("uploads", exist_ok=True)

    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": "uploads/yt_audio.%(ext)s",
        "postprocessors": [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": "192",
        }],
        "quiet": True,
        "ffmpeg_location": "C:\\Users\\mdama\\Downloads\\ffmpeg-8.1.2-essentials_build\\ffmpeg-8.1.2-essentials_build\\bin",
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(youtube_url, download=True)
        title = info.get("title", "YouTube Video")

    print(f"[INFO] Download complete: {title}")
    return "uploads/yt_audio.mp3", title


def trim_audio_if_large(file_path, max_mb=24):
    file_size_mb = os.path.getsize(file_path) / (1024 * 1024)
    if file_size_mb > max_mb:
        print(f"[INFO] File {file_size_mb:.1f}MB — trim kar rahe hain 10 min tak...")
        trimmed_path = "uploads/yt_audio_trimmed.mp3"
        subprocess.run([
            FFMPEG_PATH,
            "-i", file_path,
            "-t", "600",
            "-y",
            trimmed_path
        ], capture_output=True)
        print("[INFO] Trim complete!")
        return trimmed_path
    return file_path


def audio_to_text(file_path):
    print(f"[INFO] Audio file read ho rahi hai: {file_path}")
    with open(file_path, "rb") as audio_file:
        transcript = client.audio.transcriptions.create(
            model="whisper-large-v3",
            file=audio_file,
            language="hi"
        )
    print("[INFO] Transcription complete!")
    return transcript.text


def make_summary(text):
    print("[INFO] Summary ban rahi hai...")
    prompt = f"""
Tum ek professional content summarizer ho.
Neeche ka transcript analyze karo aur EXACTLY iss format mein JSON return karo:

{{
  "summary": "5-6 line mein poora content ka summary",
  "key_points": ["point 1", "point 2", "point 3", "point 4", "point 5"],
  "action_items": [
    {{"person": "Viewer", "task": "kya seekhna ya karna chahiye"}}
  ],
  "mood": "positive / negative / neutral",
  "duration_saved": "approximate minutes saved"
}}

TRANSCRIPT:
{text}

Sirf JSON return karo, koi extra text nahi. Do not include markdown formatting like ```json.
"""
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3
    )

    result_text = response.choices[0].message.content
    clean_text = result_text.strip()

    if clean_text.startswith("```"):
        lines = clean_text.splitlines()
        if lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        clean_text = "\n".join(lines).strip()

    try:
        result = json.loads(clean_text)
    except json.JSONDecodeError:
        result = {
            "summary": result_text,
            "key_points": ["Could not parse output properly"],
            "action_items": [],
            "mood": "neutral",
            "duration_saved": "N/A"
        }

    print("[INFO] Summary ready!")
    return result


def process_meeting(audio_file_path):
    transcript = audio_to_text(audio_file_path)
    summary_data = make_summary(transcript)
    summary_data["transcript"] = transcript
    return summary_data


def process_youtube(youtube_url):
    audio_path, video_title = download_youtube_audio(youtube_url)
    audio_path = trim_audio_if_large(audio_path)
    transcript = audio_to_text(audio_path)
    summary_data = make_summary(transcript)
    summary_data["transcript"] = transcript
    summary_data["video_title"] = video_title
    return summary_data