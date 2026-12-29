// Shared UI utilities for CampusFind

function showToast(message, type = "info") {
  let container = document.getElementById("toast-container");
  if (!container) {
    container = document.createElement("div");
    container.id = "toast-container";
    container.className = "toast-container";
    document.body.appendChild(container);
  }
  const el = document.createElement("div");
  el.className = `toast ${type}`;
  el.textContent = message;
  container.appendChild(el);
  setTimeout(() => {
    el.style.opacity = "0";
    el.style.transition = "opacity 0.25s";
    setTimeout(() => el.remove(), 260);
  }, 3600);
}

async function apiFetch(url, options = {}) {
  const headers = Object.assign(
    { "Content-Type": "application/json" },
    options.headers || {}
  );
  const res = await fetch(url, Object.assign({}, options, { headers }));
  let data = {};
  try {
    data = await res.json();
  } catch (_) {
    data = { ok: false, error: `HTTP ${res.status}` };
  }
  return { status: res.status, ok: res.ok, data };
}

function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text == null ? "" : String(text);
  return div.innerHTML;
}

function toggleSidebar() {
  const sb = document.getElementById("sidebar");
  if (sb) sb.classList.toggle("open");
}

function openModal(id) {
  const m = document.getElementById(id);
  if (m) m.classList.add("open");
}

function closeModal(id) {
  const m = document.getElementById(id);
  if (m) m.classList.remove("open");
}

// Simple grouped bar chart renderer on HTML5 Canvas (no external CDN needed)
function drawGroupedBarChart(canvasId, labels, seriesList, yUnit = "") {
  const canvas = document.getElementById(canvasId);
  if (!canvas) return;
  const dpr = window.devicePixelRatio || 1;
  const rect = canvas.getBoundingClientRect();
  const width = Math.max(300, rect.width || 560);
  const height = 240;
  canvas.width = width * dpr;
  canvas.height = height * dpr;
  const ctx = canvas.getContext("2d");
  ctx.scale(dpr, dpr);

  ctx.clearRect(0, 0, width, height);
  const padL = 58, padR = 16, padT = 28, padB = 38;
  const plotW = width - padL - padR;
  const plotH = height - padT - padB;

  let maxVal = 0;
  seriesList.forEach(s => s.values.forEach(v => { if (v > maxVal) maxVal = v; }));
  if (maxVal === 0) maxVal = 1;
  const niceMax = maxVal * 1.18;

  // Grid lines & y labels
  ctx.font = "11px ui-monospace, Consolas, monospace";
  ctx.textAlign = "right";
  ctx.textBaseline = "middle";
  const ticks = 4;
  for (let i = 0; i <= ticks; i++) {
    const val = (niceMax / ticks) * i;
    const y = padT + plotH - (val / niceMax) * plotH;
    ctx.strokeStyle = "#e6eaf4";
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(padL, y);
    ctx.lineTo(width - padR, y);
    ctx.stroke();

    ctx.fillStyle = "#647087";
    const lbl = val >= 100 ? Math.round(val).toString() : val >= 1 ? val.toFixed(1) : val.toFixed(3);
    ctx.fillText(lbl, padL - 7, y);
  }

  // Bars
  const groupW = plotW / labels.length;
  const barCount = seriesList.length;
  const barGap = 6;
  const usableW = Math.min(groupW * 0.68, barCount * 36);
  const barW = Math.max(10, (usableW - barGap * (barCount - 1)) / barCount);

  labels.forEach((label, gIdx) => {
    const groupCenter = padL + groupW * (gIdx + 0.5);
    const startX = groupCenter - (barCount * barW + (barCount - 1) * barGap) / 2;

    seriesList.forEach((series, sIdx) => {
      const val = series.values[gIdx] || 0;
      const barH = Math.max(2, (val / niceMax) * plotH);
      const x = startX + sIdx * (barW + barGap);
      const y = padT + plotH - barH;

      ctx.fillStyle = series.color;
      ctx.beginPath();
      ctx.roundRect ? ctx.roundRect(x, y, barW, barH, [4, 4, 0, 0]) : ctx.rect(x, y, barW, barH);
      ctx.fill();

      // Value above bar
      ctx.fillStyle = "#2b324c";
      ctx.font = "10px ui-monospace, Consolas, monospace";
      ctx.textAlign = "center";
      ctx.textBaseline = "bottom";
      const textVal = val >= 100 ? Math.round(val).toString() : val >= 1 ? val.toFixed(1) : val.toFixed(3);
      ctx.fillText(textVal, x + barW / 2, y - 3);
    });

    // X label
    ctx.fillStyle = "#1a1f36";
    ctx.font = "bold 11.5px 'Segoe UI', system-ui, sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "top";
    ctx.fillText(label, groupCenter, padT + plotH + 10);
  });

  // Legend
  let lx = padL;
  ctx.font = "11px 'Segoe UI', system-ui, sans-serif";
  ctx.textBaseline = "middle";
  ctx.textAlign = "left";
  seriesList.forEach(series => {
    ctx.fillStyle = series.color;
    ctx.fillRect(lx, 8, 10, 10);
    ctx.fillStyle = "#39415c";
    const text = yUnit ? `${series.name} (${yUnit})` : series.name;
    ctx.fillText(text, lx + 14, 13);
    lx += ctx.measureText(text).width + 28;
  });
}

// Close open modals on backdrop click
document.addEventListener("click", (e) => {
  if (e.target && e.target.classList && e.target.classList.contains("modal-backdrop")) {
    e.target.classList.remove("open");
  }
});
