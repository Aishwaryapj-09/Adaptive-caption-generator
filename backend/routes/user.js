const express = require("express");
const router = express.Router();
const db = require("../db");

// ✅ REGISTER
router.post("/register", (req, res) => {
  const { name, email, password } = req.body;

  db.query(
    "INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
    [name, email, password],
    (err, result) => {
      if (err) {
        console.log(err);
        return res.status(500).send("User already exists or DB error");
      }
      res.send("User Registered Successfully");
    }
  );
});

// ✅ LOGIN
router.post("/login", (req, res) => {
  const { email, password } = req.body;

  db.query(
    "SELECT * FROM users WHERE email=? AND password=?",
    [email, password],
    (err, result) => {
      if (result.length > 0) {
        res.json(result[0]);
      } else {
        res.status(401).send("Invalid Email or Password");
      }
    }
  );
});

module.exports = router;
