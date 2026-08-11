// dashboard.js
// Fetches data from the Flask API and renders it using Chart.js.
// Every fetch checks response.ok so failures are visible instead of silent.

let charts = {};
let currentEventId = null;

function showError(msg) {
  const banner = document.getElementById("error-banner");
  banner.textContent = msg;
  banner.classList.remove("hidden");
  document.getElementById("conn-status").classList.add("down");
}

function clearError() {
  document.getElementById("error-banner").classList.add("hidden");
  document.getElementById("conn-status").classList.remove("down");
}

async function apiFetch(url, options = {}) {
  const res = await fetch(url, options);
  if (!res.ok) {
    let detail = "";
    try { detail = (await res.json()).error || ""; } catch (_) {}
    throw new Error(`${options.method || "GET"} ${url} failed (${res.status})${detail ? ": " + detail : ""}`);
  }
  return res.json();
}

function severityCount(bySeverity, name) {
  const row = bySeverity.find((r) => r.severity === name);
  return row ? row.c : 0;
}

function destroyIfExists(key) {
  if (charts[key]) charts[key].destroy();
}

function badge(value) {
  return `<span class="badge badge-${value}">${value}</span>`;
}

function renderCards(stats) {
  document.getElementById("stat-total").textContent = stats.total;
  document.getElementById("stat-open").textContent = stats.open;
  document.getElementById("stat-critical").textContent = severityCount(stats.by_severity, "critical");
  document.getElementById("stat-high").textContent = severityCount(stats.by_severity, "high");
}

function renderTimeline(stats) {
  destroyIfExists("timeline");
  const ctx = document.getElementById("chart-timeline");
  charts.timeline = new Chart(ctx, {
    type: "line",
    data: {
      labels: stats.timeline.map((r) => r.hour.replace("T", " ") + ":00"),
      datasets: [{
        label: "Alerts",
        data: stats.timeline.map((r) => r.c),
        borderColor: "#58a6ff",
        backgroundColor: "rgba(88,166,255,0.15)",
        fill: true,
        tension: 0.3,
      }],
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        x: { ticks: { color: "#8b949e", maxTicksLimit: 8 }, grid: { color: "#30363d" } },
        y: { ticks: { color: "#8b949e" }, grid: { color: "#30363d" } },
      },
    },
  });
}

function renderSeverity(stats) {
  destroyIfExists("severity");
  const ctx = document.getElementById("chart-severity");
  const colors = { critical: "#f85149", high: "#ffa657", medium: "#d29922", low: "#3fb950" };
  charts.severity = new Chart(ctx, {
    type: "doughnut",
    data: {
      labels: stats.by_severity.map((r) => r.severity),
      datasets: [{
        data: stats.by_severity.map((r) => r.c),
        backgroundColor: stats.by_severity.map((r) => colors[r.severity] || "#8b949e"),
        borderWidth: 0,
      }],
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      plugins: { legend: { position: "bottom", labels: { color: "#e6edf3" } } },
    },
  });
}

function renderTypes(stats) {
  destroyIfExists("types");
  const ctx = document.getElementById("chart-types");
  const top = stats.by_type.slice(0, 6);
  charts.types = new Chart(ctx, {
    type: "bar",
    data: {
      labels: top.map((r) => r.event_type),
      datasets: [{ data: top.map((r) => r.c), backgroundColor: "#58a6ff" }],
    },
    options: {
      indexAxis: "y",
      responsive: true, maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        x: { ticks: { color: "#8b949e" }, grid: { color: "#30363d" } },
        y: { ticks: { color: "#8b949e" }, grid: { display: false } },
      },
    },
  });
}

function renderIps(stats) {
  destroyIfExists("ips");
  const ctx = document.getElementById("chart-ips");
  charts.ips = new Chart(ctx, {
    type: "bar",
    data: {
      labels: stats.top_src_ips.map((r) => r.src_ip),
      datasets: [{ data: stats.top_src_ips.map((r) => r.c), backgroundColor: "#f85149" }],
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        x: { ticks: { color: "#8b949e", maxRotation: 45, minRotation: 45 }, grid: { display: false } },
        y: { ticks: { color: "#8b949e" }, grid: { color: "#30363d" } },
      },
    },
  });
}

function renderTable(events) {
  const tbody = document.getElementById("events-tbody");
  if (events.length === 0) {
    tbody.innerHTML = `<tr><td colspan="8" style="color:#8b949e; text-align:center; padding:20px;">No alerts match this filter</td></tr>`;
    return;
  }
  tbody.innerHTML = events.map((e) => `
    <tr class="clickable-row" data-id="${e.id}">
      <td>${e.timestamp}</td>
      <td>${e.event_type}</td>
      <td>${badge(e.severity)}</td>
      <td>${e.src_ip}</td>
      <td>${e.dst_ip}</td>
      <td>${e.user}</td>
      <td>${e.country}</td>
      <td>${badge(e.status)}</td>
    </tr>
  `).join("");

  tbody.querySelectorAll(".clickable-row").forEach((row) => {
    row.addEventListener("click", () => openInvestigate(row.dataset.id));
  });
}

// ---------- Investigation panel ----------

async function openInvestigate(id) {
  try {
    const { event, related } = await apiFetch(`/api/events/${id}`);
    currentEventId = event.id;

    document.getElementById("inv-id").textContent = event.id;
    document.getElementById("inv-event_type").value = event.event_type;
    document.getElementById("inv-severity").value = event.severity;
    document.getElementById("inv-status").value = event.status;
    document.getElementById("inv-src_ip").value = event.src_ip;
    document.getElementById("inv-dst_ip").value = event.dst_ip;
    document.getElementById("inv-user").value = event.user;
    document.getElementById("inv-country").value = event.country;
    document.getElementById("inv-timestamp").value = event.timestamp;
    document.getElementById("inv-notes").value = event.notes || "";

    const saveStatusEl = document.getElementById("inv-save-status");
    saveStatusEl.textContent = "";
    saveStatusEl.classList.remove("error");

    const relBody = document.getElementById("inv-related-tbody");
    if (related.length === 0) {
      relBody.innerHTML = `<tr><td colspan="3" style="color:#8b949e">No other alerts from this IP</td></tr>`;
    } else {
      relBody.innerHTML = related.map((r) => `
        <tr><td>${r.timestamp}</td><td>${r.event_type}</td><td>${badge(r.severity)}</td></tr>
      `).join("");
    }

    document.getElementById("investigate-overlay").classList.remove("hidden");
  } catch (err) {
    showError("Could not load alert details: " + err.message);
  }
}

function closeInvestigate() {
  document.getElementById("investigate-overlay").classList.add("hidden");
  currentEventId = null;
}

document.getElementById("inv-close").addEventListener("click", closeInvestigate);
document.getElementById("investigate-overlay").addEventListener("click", (e) => {
  if (e.target.id === "investigate-overlay") closeInvestigate();
});

document.getElementById("inv-save").addEventListener("click", async () => {
  if (!currentEventId) return;
  const saveStatusEl = document.getElementById("inv-save-status");
  const payload = {
    event_type: document.getElementById("inv-event_type").value,
    severity: document.getElementById("inv-severity").value,
    status: document.getElementById("inv-status").value,
    src_ip: document.getElementById("inv-src_ip").value,
    dst_ip: document.getElementById("inv-dst_ip").value,
    user: document.getElementById("inv-user").value,
    country: document.getElementById("inv-country").value,
    notes: document.getElementById("inv-notes").value,
  };
  try {
    await apiFetch(`/api/events/${currentEventId}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    saveStatusEl.textContent = "Saved ✓";
    saveStatusEl.classList.remove("error");
    clearError();
    await loadAll();
  } catch (err) {
    saveStatusEl.textContent = "Save failed";
    saveStatusEl.classList.add("error");
    showError("Could not save changes: " + err.message);
  }
});

// ---------- Main load ----------

async function loadAll() {
  const severity = document.getElementById("filter-severity").value;
  const search = document.getElementById("search-box").value.trim();
  const sortBy = document.getElementById("sort-by").value;

  const params = new URLSearchParams();
  if (severity) params.set("severity", severity);
  if (search) params.set("search", search);
  if (sortBy) params.set("sort_by", sortBy);

  try {
    const [stats, events] = await Promise.all([
      apiFetch("/api/stats"),
      apiFetch(`/api/events?${params.toString()}`),
    ]);

    // Render the essentials first - these should never be blocked by a chart failure.
    renderCards(stats);
    renderTable(events);

    // Each chart is isolated: if Chart.js failed to load or one chart errors,
    // the rest of the dashboard still works instead of the whole page breaking.
    const chartRenderers = [renderTimeline, renderSeverity, renderTypes, renderIps];
    for (const render of chartRenderers) {
      try {
        render(stats);
      } catch (chartErr) {
        console.error("Chart render failed:", chartErr);
      }
    }

    clearError();
    document.getElementById("last-updated").textContent =
      "Updated " + new Date().toLocaleTimeString();
  } catch (err) {
    showError("Could not reach the server: " + err.message);
  }
}

document.getElementById("refresh-btn").addEventListener("click", loadAll);
document.getElementById("filter-severity").addEventListener("change", loadAll);
document.getElementById("sort-by").addEventListener("change", loadAll);

let searchDebounce;
document.getElementById("search-box").addEventListener("input", () => {
  clearTimeout(searchDebounce);
  searchDebounce = setTimeout(loadAll, 300);
});
document.getElementById("ingest-btn").addEventListener("click", async () => {
  try {
    await apiFetch("/api/ingest", { method: "POST" });
    await loadAll();
  } catch (err) {
    showError("Re-ingest failed: " + err.message);
  }
});

loadAll();
setInterval(loadAll, 15000); // auto-refresh every 15s
