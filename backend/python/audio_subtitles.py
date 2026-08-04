import sys
import whisper
import mysql.connector
import os
import subprocess

# -------------------- INPUT --------------------
audio_path = sys.argv[1]
media_id = sys.argv[2]

# -------------------- FFMPEG SETUP --------------------
FFMPEG_PATH = r"C:\Program Files\ffmpeg-8.0.1-essentials_build\bin\ffmpeg.exe"
os.environ["PATH"] += os.pathsep + os.path.dirname(FFMPEG_PATH)

# Convert input → WAV (safe for Whisper)
wav_path = audio_path + "_temp.wav"

subprocess.run(
    [
        FFMPEG_PATH,
        "-y",
        "-i", audio_path,
        "-ac", "1",
        "-ar", "16000",
        wav_path
    ],
    stdout=subprocess.DEVNULL,
    stderr=subprocess.DEVNULL
)

# -------------------- LOAD WHISPER --------------------
model = whisper.load_model("base")

# -------------------- TRANSCRIBE + TRANSLATE --------------------
result = model.transcribe(
    wav_path,
    task="translate",
    fp16=False,
    condition_on_previous_text=False
)

segments = result.get("segments", [])
detected_language = result.get("language", "unknown")

# -------------------- CLEAN TEMP FILE --------------------
if os.path.exists(wav_path):
    os.remove(wav_path)

# -------------------- DATABASE --------------------
db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="Aishwaryapj@2005",
    database="caption_with_py"
)
cursor = db.cursor()

# -------------------- SMART CAPTION SUMMARY --------------------
meaningful_lines = [
    s["text"].strip()
    for s in segments
    if len(s["text"].strip().split()) > 4
]

caption_summary = meaningful_lines[0][:60] if meaningful_lines else "Audio with background sound"

cursor.execute(
    """
    REPLACE INTO captions (media_id, caption_text, language_detected)
    VALUES (%s,%s,%s)
    """,
    (media_id, caption_summary, detected_language)
)

# Remove old subtitles
cursor.execute("DELETE FROM subtitles WHERE media_id=%s", (media_id,))

# -------------------- SAVE SUBTITLES (NO SPEAKER) --------------------
last_text = ""
prev_end = 0.0

for seg in segments:
    start = seg["start"]
    end = seg["end"]
    text = seg["text"].strip()

    # Fill long silent gaps
    if start - prev_end > 3.0:
        cursor.execute(
            """
            INSERT INTO subtitles
            (media_id, start_time, end_time, text, language_detected)
            VALUES (%s,%s,%s,%s,%s)
            """,
            (media_id, prev_end, start, "[Music playing]", detected_language)
        )

    subtitle_text = text if text else "[Music playing]"

    if subtitle_text != last_text:
        cursor.execute(
            """
            INSERT INTO subtitles
            (media_id, start_time, end_time, text, language_detected)
            VALUES (%s,%s,%s,%s,%s)
            """,
            (media_id, start, end, subtitle_text, detected_language)
        )
        last_text = subtitle_text

    prev_end = end

db.commit()
cursor.close()
db.close()

print("OK")
