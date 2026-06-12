async function loadHistory() {
  const list = document.getElementById("history-list");
  try {
    const history = await api.get("/api/advice/history?limit=20");
    if (!history.length) {
      list.innerHTML = '<p class="muted">No advice generated yet.</p>';
      return;
    }
    list.innerHTML = history.map((h) => `
      <div class="list-item" style="flex-direction: column; align-items: flex-start;">
        <div class="muted">${new Date(h.created_at).toLocaleString()} · ${h.advice_type}</div>
        <div style="margin-top: 6px;">${h.advice_text.replace(/\n/g, "<br>")}</div>
      </div>
    `).join("");
  } catch (err) {
    list.innerHTML = `<p class="muted">Failed to load: ${err.message}</p>`;
  }
}

document.getElementById("generate-digest").addEventListener("click", async () => {
  const output = document.getElementById("digest-output");
  output.textContent = "Generating digest...";
  try {
    const result = await api.get("/api/advice/digest");
    output.innerHTML = result.advice_text.replace(/\n/g, "<br>");
    loadHistory();
  } catch (err) {
    output.textContent = "Failed to generate digest: " + err.message;
  }
});

document.getElementById("ask-button").addEventListener("click", async () => {
  const question = document.getElementById("question-input").value.trim();
  const output = document.getElementById("ask-output");
  if (!question) return;

  output.textContent = "Thinking...";
  try {
    const result = await api.post("/api/advice/ask", { question });
    output.innerHTML = result.advice_text.replace(/\n/g, "<br>");
    loadHistory();
  } catch (err) {
    output.textContent = "Failed to get advice: " + err.message;
  }
});

document.getElementById("logout-btn").addEventListener("click", async () => {
  await api.post("/api/auth/logout");
  window.location.href = "/login";
});

loadHistory();
