let currentPage = 1;
const pageSize = 25;

function formatCurrency(amount, currency) {
  const value = Number(amount);
  return `${currency || ""} ${value.toFixed(2)}`;
}

async function loadFilters() {
  try {
    const accounts = await api.get("/api/accounts");
    const accountSelect = document.getElementById("filter-account");
    accounts.forEach((a) => {
      const opt = document.createElement("option");
      opt.value = a.id;
      opt.textContent = a.name;
      accountSelect.appendChild(opt);
    });
  } catch (err) {
    console.error("Failed to load accounts", err);
  }

  try {
    const categories = await api.get("/api/categories");
    const categorySelect = document.getElementById("filter-category");
    categories.forEach((c) => {
      const opt = document.createElement("option");
      opt.value = c.id;
      opt.textContent = c.name;
      categorySelect.appendChild(opt);
    });
  } catch (err) {
    console.error("Failed to load categories", err);
  }
}

function buildQuery() {
  const params = new URLSearchParams();
  params.set("page", currentPage);
  params.set("page_size", pageSize);

  const accountId = document.getElementById("filter-account").value;
  const categoryId = document.getElementById("filter-category").value;
  const from = document.getElementById("filter-from").value;
  const to = document.getElementById("filter-to").value;

  if (accountId) params.set("account_id", accountId);
  if (categoryId) params.set("category_id", categoryId);
  if (from) params.set("from_", from);
  if (to) params.set("to", to);

  return params.toString();
}

async function loadTransactions() {
  const list = document.getElementById("transactions-list");
  list.innerHTML = '<p class="muted">Loading...</p>';

  try {
    const data = await api.get(`/api/transactions?${buildQuery()}`);
    if (!data.items.length) {
      list.innerHTML = '<p class="muted">No transactions found.</p>';
      return;
    }

    list.innerHTML = data.items.map((t) => `
      <div class="list-item">
        <div>
          <div>${t.merchant || t.merchant_raw || "Unknown"}</div>
          <div class="muted">${new Date(t.transaction_date).toLocaleDateString()} ${t.category_source ? "· " + t.category_source : ""}</div>
        </div>
        <div class="${t.direction === 'debit' ? 'amount-debit' : 'amount-credit'}">
          ${t.direction === 'debit' ? '-' : '+'}${formatCurrency(t.amount, t.currency)}
        </div>
      </div>
    `).join("");
  } catch (err) {
    list.innerHTML = `<p class="muted">Failed to load: ${err.message}</p>`;
  }
}

document.getElementById("apply-filters").addEventListener("click", () => {
  currentPage = 1;
  loadTransactions();
});

document.getElementById("prev-page").addEventListener("click", () => {
  if (currentPage > 1) {
    currentPage -= 1;
    loadTransactions();
  }
});

document.getElementById("next-page").addEventListener("click", () => {
  currentPage += 1;
  loadTransactions();
});

document.getElementById("logout-btn").addEventListener("click", async () => {
  await api.post("/api/auth/logout");
  window.location.href = "/login";
});

loadFilters();
loadTransactions();
