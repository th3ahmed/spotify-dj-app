function formatCurrency(amount, currency) {
  const value = Number(amount);
  return `${currency || ""} ${value.toFixed(2)}`;
}

function renderAccounts(accounts) {
  const grid = document.getElementById("accounts-grid");
  if (!accounts.length) {
    grid.innerHTML = '<p class="muted">No accounts yet. Add one in Settings.</p>';
    return;
  }
  grid.innerHTML = accounts.map((a) => `
    <div class="card" style="margin-bottom: 0;">
      <div class="muted">${a.name}${a.bank ? " · " + a.bank : ""}</div>
      <div class="balance">${a.current_balance !== null ? formatCurrency(a.current_balance, a.currency) : "—"}</div>
    </div>
  `).join("");
}

function renderAlerts(alerts) {
  const list = document.getElementById("alerts-list");
  if (!alerts.length) {
    list.innerHTML = '<p class="muted">No active alerts.</p>';
    return;
  }
  list.innerHTML = alerts.map((a) => `
    <div class="list-item">
      <div>
        <div>${a.title}</div>
        <div class="muted">${a.message}</div>
      </div>
      <div style="text-align: right;">
        <span class="badge ${a.severity}">${a.severity}</span>
        <div style="margin-top: 6px;">
          <button class="secondary" data-ack="${a.id}" style="padding: 4px 10px; font-size: 0.75rem;">Ack</button>
        </div>
      </div>
    </div>
  `).join("");

  list.querySelectorAll("[data-ack]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      await api.post(`/api/alerts/${btn.dataset.ack}/ack`);
      loadDashboard();
    });
  });
}

function renderTransactions(transactions) {
  const list = document.getElementById("recent-transactions-list");
  if (!transactions.length) {
    list.innerHTML = '<p class="muted">No transactions yet.</p>';
    return;
  }
  list.innerHTML = transactions.map((t) => `
    <div class="list-item">
      <div>
        <div>${t.merchant || t.merchant_raw || "Unknown"}</div>
        <div class="muted">${new Date(t.transaction_date).toLocaleDateString()}</div>
      </div>
      <div class="${t.direction === 'debit' ? 'amount-debit' : 'amount-credit'}">
        ${t.direction === 'debit' ? '-' : '+'}${formatCurrency(t.amount, t.currency)}
      </div>
    </div>
  `).join("");
}

async function loadDashboard() {
  try {
    const summary = await api.get("/api/dashboard/summary");
    renderAccounts(summary.accounts);
    renderAlerts(summary.active_alerts);
    renderTransactions(summary.recent_transactions);
  } catch (err) {
    console.error("Failed to load dashboard summary", err);
  }

  try {
    const trends = await api.get("/api/dashboard/spending-trends?days=30");
    renderSpendingChart("spending-chart", trends.by_category);
  } catch (err) {
    console.error("Failed to load spending trends", err);
  }
}

document.getElementById("logout-btn").addEventListener("click", async () => {
  await api.post("/api/auth/logout");
  window.location.href = "/login";
});

loadDashboard();
