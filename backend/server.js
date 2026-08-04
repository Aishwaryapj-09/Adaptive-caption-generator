const express = require("express");
const cors = require("cors");
const path = require("path");
const db = require("./db");

const userRoutes = require("./routes/user");
const mediaRoutes = require("./routes/media");

const app = express();
app.use(cors());
app.use(express.json());
app.use(express.urlencoded({ extended: true }));

// ✅ Static folders
app.use("/uploads", express.static(path.join(__dirname, "uploads")));
app.use(express.static(path.join(__dirname, "../frontend"))); // ✅ VERY IMPORTANT

// ✅ API routes
app.use("/user", userRoutes);
app.use("/media", mediaRoutes);

// ✅ Frontend Page Routing (GUI CONTROL)


app.get("/", (req, res) => {
  res.sendFile(path.join(__dirname, "../frontend/index.html"));
});

app.get("/login", (req, res) => {
  res.sendFile(path.join(__dirname, "../frontend/login.html"));
});

app.get("/register", (req, res) => {
  res.sendFile(path.join(__dirname, "../frontend/register.html"));
});

app.get("/upload", (req, res) => {
  res.sendFile(path.join(__dirname, "../frontend/upload.html"));
});

app.get("/upload-details", (req, res) => {
  res.sendFile(path.join(__dirname, "../frontend/upload-details.html"));
});

// ✅ Server start
app.listen(5000, () => {
  console.log("MySQL Connected");
  console.log("Server running on http://localhost:5000");
});
