const form = document.getElementById("parse-form");
const fileInput = document.getElementById("resume-file");
const statusEl = document.getElementById("status");
const outputEl = document.getElementById("output");

const allowedExtensions = [".pdf", ".doc", ".docx"];

function getExtension(name) {
  const index = name.lastIndexOf(".");
  if (index < 0) {
    return "";
  }
  return name.slice(index).toLowerCase();
}

function setStatus(message, type = "info") {
  statusEl.textContent = message;
  statusEl.dataset.type = type;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();

  const file = fileInput.files && fileInput.files[0];
  if (!file) {
    setStatus("Please select a file first.", "error");
    return;
  }

  const extension = getExtension(file.name);
  if (!allowedExtensions.includes(extension)) {
    setStatus("Only .pdf, .doc, and .docx files are allowed.", "error");
    return;
  }

  const body = new FormData();
  body.append("file", file);

  setStatus("Parsing...", "info");
  outputEl.textContent = "{}";

  try {
    const response = await fetch("/api/parse", {
      method: "POST",
      body,
    });
    const payload = await response.json();

    if (!response.ok) {
      setStatus(payload.error || "Parse failed.", "error");
      outputEl.textContent = JSON.stringify(payload, null, 2);
      return;
    }

    setStatus("Parse complete.", "success");
    outputEl.textContent = JSON.stringify(payload, null, 2);
  } catch (error) {
    setStatus("Request failed. Is the backend running?", "error");
    outputEl.textContent = JSON.stringify({ error: String(error) }, null, 2);
  }
});
