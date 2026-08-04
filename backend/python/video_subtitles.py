import sys
import whisper
import mysql.connector
import os
import subprocess

# ---------------- CONFIG ----------------
FFMPEG_PATH = r"C:\Program Files\ffmpeg-8.0.1-essentials_build\bin\ffmpeg.exe"
os.environ["PATH"] += os.pathsep + os.path.dirname(FFMPEG_PATH)

CHUNK_DURATION = 20

video_path = sys.argv[1]
media_id = sys.argv[2]

model = whisper.load_model("base")

# ---------------- VIDEO DURATION ----------------
probe = subprocess.run(
    [FFMPEG_PATH, "-i", video_path],
    stderr=subprocess.PIPE,
    stdout=subprocess.PIPE,
    text=True
)

duration_line = [l for l in probe.stderr.split("\n") if "Duration" in l][0]
h, m, s = duration_line.split("Duration:")[1].split(",")[0].strip().split(":")
total_duration = int(float(h)*3600 + float(m)*60 + float(s))

# ---------------- DB ----------------
db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="Aishwaryapj@2005",
    database="caption_with_py"
)
cursor = db.cursor()

# Remove old subtitles
cursor.execute("DELETE FROM subtitles WHERE media_id=%s", (media_id,))

last_text = ""
detected_language = "unknown"
prev_end_time = 0.0

# ---------------- PROCESS VIDEO ----------------
for chunk_start in range(0, total_duration, CHUNK_DURATION):
    wav = f"{video_path}_{chunk_start}.wav"

    subprocess.run([
        FFMPEG_PATH, "-y",
        "-i", video_path,
        "-ss", str(chunk_start),
        "-t", str(CHUNK_DURATION),
        "-ac", "1",
        "-ar", "16000",
        wav
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    if not os.path.exists(wav):
        continue

    try:
        result = model.transcribe(
            wav,
            task="translate",              # 🔹 language conversion KEPT
            fp16=False,
            condition_on_previous_text=False
        )
    except:
        os.remove(wav)
        continue

    detected_language = result.get("language", detected_language)
    segments = result.get("segments", [])

    for seg in segments:
        start = seg["start"] + chunk_start
        end = seg["end"] + chunk_start
        text = seg["text"].strip()

        subtitle_text = text if text else "[Music playing]"

        # Fill silent gaps
        if start - prev_end_time > 3.0:
            cursor.execute("""
                INSERT INTO subtitles
                (media_id, start_time, end_time, text, language_detected)
                VALUES (%s,%s,%s,%s,%s)
            """, (
                media_id,
                prev_end_time,
                start,
                "[Music playing]",
                detected_language
            ))

        if subtitle_text != last_text:
            cursor.execute("""
                INSERT INTO subtitles
                (media_id, start_time, end_time, text, language_detected)
                VALUES (%s,%s,%s,%s,%s)
            """, (
                media_id,
                start,
                end,
                subtitle_text,
                detected_language
            ))
            last_text = subtitle_text

        prev_end_time = end

    os.remove(wav)

# ---------------- CAPTION ----------------
cursor.execute("""
    SELECT text FROM subtitles
    WHERE media_id=%s AND text NOT LIKE '[Music%%]'
    LIMIT 1
""", (media_id,))

row = cursor.fetchone()
caption = row[0][:60] if row else "Video Conversation"

cursor.execute("""
    REPLACE INTO captions (media_id, caption_text, language_detected)
    VALUES (%s,%s,%s)
""", (media_id, caption, detected_language))

db.commit()
cursor.close()
db.close()

print("OK")
