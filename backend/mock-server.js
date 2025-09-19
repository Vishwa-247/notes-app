import express from "express";
import bodyParser from "body-parser";
import cors from "cors";
import { v4 as uuidv4 } from "uuid";

const app = express();
app.use(cors());
app.use(bodyParser.json());

let notes = [];

app.post("/api/notes", (req, res) => {
  const { title, body } = req.body;
  const note = {
    id: uuidv4(),
    title,
    body,
    createdAt: new Date().toISOString(),
  };
;
  notes.push(note);
  res.status(201).json(note);
});

app.get("/api/notes/:id", (req, res) => {
  const note = notes.find((n) => n.id === req.params.id);
  if (!note) return res.status(404).json({ message: "Not found" });
  res.json(note);
});

app.patch("/api/notes/:id", (req, res) => {
  const note = notes.find((n) => n.id === req.params.id);
  if (!note) return res.status(404).json({ message: "Not found" });
  Object.assign(note, req.body);
  res.json(note);
});

app.delete("/api/notes/:id", (req, res) => {
  notes = notes.filter((n) => n.id !== req.params.id);
  res.json({ message: "Deleted" });
});

const PORT = 3000;
app.listen(PORT, () =>
  console.log(`✅ Mock API running at http://localhost:${PORT}`)
);
