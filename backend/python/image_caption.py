import os

# 🔒 SAFE MODE (DO NOT TOUCH)
os.environ["TOKENIZERS_PARALLELISM"] = "false"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"
os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"

import sys
import mysql.connector
from PIL import Image
from transformers import BlipProcessor, BlipForConditionalGeneration

# --------------------------------------------------
# ARGUMENTS FROM NODE
# --------------------------------------------------
image_path = sys.argv[1]
media_id = sys.argv[2]
theme = sys.argv[3] if len(sys.argv) > 3 else "neutral"

# --------------------------------------------------
# LOAD BLIP (OFFLINE)
# --------------------------------------------------
processor = BlipProcessor.from_pretrained(
    "Salesforce/blip-image-captioning-base",
    use_fast=False
)

model = BlipForConditionalGeneration.from_pretrained(
    "Salesforce/blip-image-captioning-base",
    use_safetensors=False
)

model.eval()

# --------------------------------------------------
# LOAD IMAGE
# --------------------------------------------------
image = Image.open(image_path).convert("RGB")

# --------------------------------------------------
# STEP 1: BASE CAPTION (IMAGE ONLY)
# --------------------------------------------------
inputs = processor(images=image, return_tensors="pt")

output_ids = model.generate(
    **inputs,
    max_length=30,
    num_beams=5,
    repetition_penalty=1.8,
    length_penalty=1.0,
    early_stopping=True
)

base_caption = processor.decode(
    output_ids[0],
    skip_special_tokens=True
).lower().strip()

# --------------------------------------------------
# STEP 2: REMOVE REPETITIONS (GENERIC FIX)
# --------------------------------------------------
def remove_repeated_words(text):
    words = text.split()
    cleaned = []
    for w in words:
        if not cleaned or w != cleaned[-1]:
            cleaned.append(w)
    return " ".join(cleaned)

base_caption = remove_repeated_words(base_caption)

# --------------------------------------------------
# STEP 3: FALLBACK FOR TEXT-HEAVY POSTERS
# --------------------------------------------------
if len(base_caption.split()) < 3:
    base_caption = "a scene with people and dramatic visual elements"

# --------------------------------------------------
# STEP 4: APPLY THEME (TONE + STRUCTURE ONLY)
# --------------------------------------------------
def apply_theme(base, theme):
    if theme == "neutral":
        return base

    if theme == "simple":   # renamed from kids
        return "This picture shows " + base + " in a simple way."

    if theme == "explanatory":  # renamed from educational
        return base + ". This image explains the scene clearly."

    if theme == "formal":   # renamed from news
        return "The image depicts " + base + "."

    if theme == "passive":
        return base.replace(" shows ", " is shown ")

    return base

caption = apply_theme(base_caption, theme).capitalize()

# --------------------------------------------------
# SAVE TO DATABASE
# --------------------------------------------------
db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="Aishwaryapj@2005",
    database="caption_with_py",
    port=3306,
    auth_plugin="mysql_native_password"
)

cursor = db.cursor()
cursor.execute(
    "INSERT INTO captions (media_id, caption_text) VALUES (%s, %s)",
    (media_id, caption)
)
db.commit()

cursor.close()
db.close()

# --------------------------------------------------
# RETURN TO NODE
# --------------------------------------------------
print(caption)
