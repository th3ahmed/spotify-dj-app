let lastOverviewText = "";

async function loadExistingOverview() {
  try {
    const overview = await api.get("/api/overview");
    if (overview.structured_summary) {
      document.getElementById("proposal-json").value = JSON.stringify(overview.structured_summary, null, 2);
      document.getElementById("proposal-card").style.display = "block";
    }
    if (overview.raw_overview_text) {
      document.getElementById("overview-text").value = overview.raw_overview_text;
    }
  } catch (err) {
    console.error("Failed to load existing overview", err);
  }
}

async function parseOverview() {
  const text = document.getElementById("overview-text").value.trim();
  const errorEl = document.getElementById("parse-error");
  errorEl.textContent = "";

  if (!text) {
    errorEl.textContent = "Please enter some text describing your finances.";
    return;
  }

  lastOverviewText = text;
  const btn = document.getElementById("parse-btn");
  btn.disabled = true;
  btn.textContent = "Parsing...";

  try {
    const result = await api.post("/api/overview", { text });
    document.getElementById("proposal-json").value = JSON.stringify(result.structured_summary, null, 2);
    document.getElementById("proposal-card").style.display = "block";
    document.getElementById("proposal-card").scrollIntoView({ behavior: "smooth" });
  } catch (err) {
    errorEl.textContent = "Failed to parse: " + err.message;
  } finally {
    btn.disabled = false;
    btn.textContent = "Parse with AI";
  }
}

async function confirmOverview() {
  const successEl = document.getElementById("confirm-success");
  successEl.textContent = "";

  let structured;
  try {
    structured = JSON.parse(document.getElementById("proposal-json").value);
  } catch (err) {
    successEl.textContent = "Invalid JSON: " + err.message;
    return;
  }

  try {
    await api.post("/api/overview/confirm", { structured_summary: structured });
    successEl.textContent = "Saved! Your financial profile has been updated.";
  } catch (err) {
    successEl.textContent = "Failed to save: " + err.message;
  }
}

document.getElementById("parse-btn").addEventListener("click", parseOverview);
document.getElementById("confirm-btn").addEventListener("click", confirmOverview);
document.getElementById("reparse-btn").addEventListener("click", parseOverview);

document.getElementById("logout-btn").addEventListener("click", async () => {
  await api.post("/api/auth/logout");
  window.location.href = "/login";
});

loadExistingOverview();
