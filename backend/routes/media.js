const express = require("express");
const router = express.Router();
const db = require("../db");
const multer = require("multer");
const { exec } = require("child_process");
const fs = require("fs");
const path = require("path");

/* ------------------------------------------------
   MULTER CONFIG
-------------------------------------------------- */
const storage = multer.diskStorage({
  destination: (req, file, cb) => cb(null, "uploads/"),
  filename: (req, file, cb) => cb(null, Date.now() + "-" + file.originalname),
});
const upload = multer({ storage });

/* ------------------------------------------------
   UPLOAD IMAGE
-------------------------------------------------- */
router.post("/upload/image", upload.single("file"), (req, res) => {
  const { user_id } = req.body;

  if (!req.file)
    return res.status(400).json({ success: false, message: "No file received" });

  if (!user_id)
    return res.status(400).json({ success: false, message: "User ID missing" });

  db.query(
    "INSERT INTO media_files (user_id, file_name, media_type) VALUES (?, ?, ?)",
    [user_id, req.file.filename, "image"],
    (err, result) => {
      if (err) {
        console.error("IMAGE UPLOAD ERROR:", err);
        return res.status(500).json({ success: false, error: err.message });
      }
      res.json({ success: true, media_id: result.insertId });
    }
  );
});

/* ------------------------------------------------
   UPLOAD AUDIO
-------------------------------------------------- */
router.post("/upload/audio", upload.single("file"), (req, res) => {
  const { user_id } = req.body;

  if (!req.file)
    return res.status(400).json({ success: false, message: "No file received" });

  if (!user_id)
    return res.status(400).json({ success: false, message: "User ID missing" });

  db.query(
    "INSERT INTO media_files (user_id, file_name, media_type) VALUES (?, ?, ?)",
    [user_id, req.file.filename, "audio"],
    (err, result) => {
      if (err) {
        console.error("AUDIO UPLOAD ERROR:", err);
        return res.status(500).json({ success: false, error: err.message });
      }
      res.json({ success: true, media_id: result.insertId });
    }
  );
});

/* ------------------------------------------------
   UPLOAD VIDEO
-------------------------------------------------- */
router.post("/upload/video", upload.single("file"), (req, res) => {
  const { user_id } = req.body;

  if (!req.file)
    return res.status(400).json({ success: false, message: "No file received" });

  if (!user_id)
    return res.status(400).json({ success: false, message: "User ID missing" });

  db.query(
    "INSERT INTO media_files (user_id, file_name, media_type) VALUES (?, ?, ?)",
    [user_id, req.file.filename, "video"],
    (err, result) => {
      if (err) {
        console.error("VIDEO UPLOAD ERROR:", err);
        return res.status(500).json({ success: false, error: err.message });
      }
      res.json({ success: true, media_id: result.insertId });
    }
  );
});

/* ------------------------------------------------
   FETCH USER FILES
-------------------------------------------------- */
router.get("/user-files/:user_id", (req, res) => {
  db.query(
    `
    SELECT 
      mf.id,
      mf.file_name,
      mf.media_type,
      mf.upload_time,
      c.caption_text,
      (SELECT COUNT(*) FROM subtitles WHERE media_id = mf.id) AS subtitle_available
    FROM media_files mf
    LEFT JOIN captions c ON mf.id = c.media_id
    WHERE mf.user_id = ?
    ORDER BY mf.id DESC
    `,
    [req.params.user_id],
    (err, result) => {
      if (err) {
        console.error("FETCH FILES ERROR:", err);
        return res.status(500).json({ error: "Database error" });
      }
      res.json(result);
    }
  );
});

/* ------------------------------------------------
   IMAGE CAPTION GENERATION
-------------------------------------------------- */
router.get("/generate-caption/:media_id", (req, res) => {
  const id = req.params.media_id;
  

  db.query("SELECT file_name FROM media_files WHERE id=?", [id], (err, rows) => {
    if (err || rows.length === 0)
      return res.json({ success: false, message: "File not found" });

    const imgPath = path.join(__dirname, "../uploads", rows[0].file_name);
    const scriptPath = path.join(__dirname, "../python/image_caption.py");

    const { spawn } = require("child_process");

    const theme = req.query.theme || "neutral";

const py = spawn(
  "python",
  [scriptPath, imgPath, id, theme]
);



    let output = "";

    py.stdout.on("data", d => output += d.toString());
    py.stderr.on("data", e => console.error("IMAGE PYTHON ERROR:", e.toString()));
    py.on("close", () => {
      res.json({ success: true, caption: output.trim() });
    });
  });
});


/* ------------------------------------------------
   AUDIO CAPTION + SUBTITLES
-------------------------------------------------- */
router.get("/generate-audio-subtitles/:media_id", (req, res) => {
  const id = req.params.media_id;

  db.query("SELECT file_name FROM media_files WHERE id=?", [id], (err, rows) => {
    if (err || rows.length === 0)
      return res.json({ success: false, message: "File not found" });

    const audioPath = path.join(__dirname, "../uploads", rows[0].file_name);
    const scriptPath = path.join(__dirname, "../python/audio_subtitles.py");

    const command = `python "${scriptPath}" "${audioPath}" ${id}`;
    exec(command, (error, stdout, stderr) => {
      if (error) {
        console.error("AUDIO PYTHON ERROR:", stderr);
        return res.json({ success: false, error: stderr });
      }
      res.json({ success: true, message: "Audio captions & subtitles generated" });
    });
  });
});

/* ------------------------------------------------
   VIDEO CAPTION + SUBTITLES
-------------------------------------------------- */
router.get("/generate-video-subtitles/:media_id", (req, res) => {
  const id = req.params.media_id;

  db.query("SELECT file_name FROM media_files WHERE id=?", [id], (err, rows) => {
    if (err || rows.length === 0)
      return res.json({ success: false, message: "File not found" });

    const videoPath = path.join(__dirname, "../uploads", rows[0].file_name);
    const scriptPath = path.join(__dirname, "../python/video_subtitles.py");

    const command = `python "${scriptPath}" "${videoPath}" ${id}`;
    exec(command, (error, stdout, stderr) => {
      if (error) {
        console.error("VIDEO PYTHON ERROR:", stderr);
        return res.json({ success: false, error: stderr });
      }
      res.json({ success: true, message: "Video subtitles generated" });
    });
  });
});

/* ------------------------------------------------
   UPDATE CAPTION
-------------------------------------------------- */
router.post("/update-caption", (req, res) => {
  db.query(
    "UPDATE captions SET caption_text=? WHERE media_id=?",
    [req.body.caption_text, req.body.media_id],
    err => {
      if (err) return res.status(500).json({ success: false });
      res.json({ success: true });
    }
  );
});

/* ------------------------------------------------
   DELETE MEDIA + FILE
-------------------------------------------------- */
router.get("/delete-media/:media_id", (req, res) => {
  const id = req.params.media_id;

  db.query("SELECT file_name FROM media_files WHERE id=?", [id], (err, rows) => {
    if (!rows || rows.length === 0)
      return res.json({ success: false });

    fs.unlinkSync("uploads/" + rows[0].file_name);

    db.query("DELETE FROM captions WHERE media_id=?", [id]);
    db.query("DELETE FROM subtitles WHERE media_id=?", [id]);
    db.query("DELETE FROM media_files WHERE id=?", [id]);

    res.json({ success: true });
  });
});

/* ------------------------------------------------
   FETCH SUBTITLES (NO SPEAKER)
-------------------------------------------------- */
/* ------------------------------------------------
   FETCH SUBTITLES (FINAL SAFE VERSION)
-------------------------------------------------- */
router.get("/subtitles/:media_id", (req, res) => {
  const mediaId = Number(req.params.media_id);

  db.query(
    `
    SELECT 
      \`start_time\`,
      \`end_time\`,
      \`text\`
    FROM \`subtitles\`
    WHERE \`media_id\` = ?
    ORDER BY \`start_time\`
    `,
    [mediaId],
    (err, rows) => {
      if (err) {
        console.error("❌ SUBTITLES QUERY FAILED:");
        console.error(err);
        return res.status(500).json({ error: err.message });
      }

      res.json(rows);
    }
  );
});






module.exports = router;
