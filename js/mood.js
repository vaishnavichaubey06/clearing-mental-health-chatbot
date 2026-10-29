/* ==========================================================================
   Clearing — mood.js
   ========================================================================== */

let calendarCursor = new Date();
let selectedDate = null;
let moodHistoryCache = [];
let charts = {};

document.addEventListener("DOMContentLoaded", async () => {
  const user = await App.initShell("Mood");
  if (!user) return;

  await loadMoodHistory();
  renderCalendar();
  renderWeekSummary();
  renderDistributionChart();
  renderWeeklyChart();
  renderMonthlyChart();
  bindModal();

  Utils.qs("#prev-month").addEventListener("click", () => {
    calendarCursor.setMonth(calendarCursor.getMonth() - 1);
    renderCalendar();
  });
  Utils.qs("#next-month").addEventListener("click", () => {
    calendarCursor.setMonth(calendarCursor.getMonth() + 1);
    renderCalendar();
  });
});

async function loadMoodHistory() {
  moodHistoryCache = await Api.getMoodHistory();
}

/* ---------- Calendar ---------- */
function renderCalendar() {
  const label = Utils.qs("#calendar-month-label");
  const grid = Utils.qs("#calendar-days");
  label.textContent = calendarCursor.toLocaleDateString(undefined, { month: "long", year: "numeric" });

  const year = calendarCursor.getFullYear();
  const month = calendarCursor.getMonth();
  const firstDay = new Date(year, month, 1);
  const startOffset = (firstDay.getDay() + 6) % 7; // convert Sun=0 to Mon-first
  const daysInMonth = new Date(year, month + 1, 0).getDate();
  const today = Utils.isoDate();

  grid.innerHTML = "";
  for (let i = 0; i < startOffset; i++) {
    grid.appendChild(Utils.el("div", { class: "calendar-day empty" }));
  }
  for (let day = 1; day <= daysInMonth; day++) {
    const dateObj = new Date(year, month, day);
    const iso = Utils.isoDate(dateObj);
    const entry = moodHistoryCache.find((m) => m.date === iso);
    const mood = entry ? Utils.moodById(entry.moodId) : null;

    const cell = Utils.el("button", { type: "button", class: `calendar-day ${iso === today ? "today" : ""}` }, [
      mood ? Utils.el("span", { class: "mood-emoji" }, mood.emoji) : "",
      Utils.el("span", { class: "calendar-day-num" }, String(day)),
    ]);
    cell.addEventListener("click", () => openMoodModal(iso));
    grid.appendChild(cell);
  }
}

/* ---------- Modal ---------- */
function bindModal() {
  const overlay = Utils.qs("#mood-modal-overlay");
  const selector = Utils.qs("#modal-mood-selector");

  Utils.MOODS.forEach((mood) => {
    const option = Utils.el("button", { type: "button", class: "mood-option", "data-mood-id": mood.id }, [
      Utils.el("span", { class: "mood-emoji" }, mood.emoji),
      mood.label,
    ]);
    option.addEventListener("click", () => {
      Utils.qsa(".mood-option", selector).forEach((o) => o.classList.toggle("selected", o === option));
    });
    selector.appendChild(option);
  });

  Utils.qs("#close-mood-modal").addEventListener("click", closeMoodModal);
  Utils.qs("#cancel-mood-btn").addEventListener("click", closeMoodModal);
  overlay.addEventListener("click", (event) => {
    if (event.target === overlay) closeMoodModal();
  });
  Utils.qs("#save-mood-btn").addEventListener("click", handleSaveMood);
  Utils.qs("#remove-mood-btn").addEventListener("click", handleRemoveMood);
}

function openMoodModal(iso) {
  selectedDate = iso;
  const entry = moodHistoryCache.find((m) => m.date === iso);

  Utils.qs("#mood-modal-date").textContent = Utils.friendlyDate(iso);
  Utils.qsa(".mood-option", Utils.qs("#modal-mood-selector")).forEach((option) => {
    option.classList.toggle("selected", entry?.moodId === option.dataset.moodId);
  });
  Utils.qs("#modal-mood-note").value = entry?.note || "";
  Utils.qs("#remove-mood-btn").style.display = entry ? "inline-flex" : "none";
  Utils.qs("#mood-modal-overlay").style.display = "flex";
}

function closeMoodModal() {
  Utils.qs("#mood-modal-overlay").style.display = "none";
  selectedDate = null;
}

async function handleSaveMood() {
  const selected = Utils.qs(".mood-option.selected", Utils.qs("#modal-mood-selector"));
  if (!selected) {
    Utils.toast("Choose a mood to save.", "error");
    return;
  }
  const moodId = selected.dataset.moodId;
  const note = Utils.qs("#modal-mood-note").value;
  await Api.saveMood({ date: selectedDate, moodId, note });
  Utils.toast("Mood saved.");
  closeMoodModal();
  await refreshAll();
}

async function handleRemoveMood() {
  await Api.deleteMood(selectedDate);
  Utils.toast("Mood entry removed.");
  closeMoodModal();
  await refreshAll();
}

async function refreshAll() {
  await loadMoodHistory();
  renderCalendar();
  renderWeekSummary();
  renderDistributionChart();
  renderWeeklyChart();
  renderMonthlyChart();
}

/* ---------- Week summary ---------- */
function renderWeekSummary() {
  const last7Dates = [...Array(7)].map((_, i) => Utils.daysAgo(6 - i));
  const last7 = moodHistoryCache.filter((m) => last7Dates.includes(m.date));
  Utils.qs("#stat-week-checkins").textContent = last7.length;

  const counts = {};
  last7.forEach((m) => (counts[m.moodId] = (counts[m.moodId] || 0) + 1));
  const topId = Object.keys(counts).sort((a, b) => counts[b] - counts[a])[0];
  Utils.qs("#stat-most-frequent").textContent = topId ? `${Utils.moodById(topId).emoji} ${Utils.moodById(topId).label}` : "–";
}

/* ---------- Charts ---------- */
const MOOD_VALUE = { great: 5, good: 4, okay: 3, low: 2, verylow: 1 };

function destroyChart(key) {
  if (charts[key]) charts[key].destroy();
}

function renderDistributionChart() {
  const canvas = Utils.qs("#distribution-chart");
  if (!canvas || typeof Chart === "undefined") return;

  const counts = Utils.MOODS.map(
    (mood) =>
      moodHistoryCache.filter((entry) => entry.moodId === mood.id).length
  );

  destroyChart("distribution");

  const total = counts.reduce((sum, count) => sum + count, 0);

  charts.distribution = new Chart(canvas, {
    type: "doughnut",
    data: {
      labels: Utils.MOODS.map((mood) => mood.label),
      datasets: [{
        data: counts,
        backgroundColor: [
          "#173D32",
          "#4E8068",
          "#A9B8A1",
          "#D8C27E",
          "#C97D7D",
        ],
        borderColor: "#F5F0E7",
        borderWidth: 3,
        hoverOffset: 6,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: "68%",
      plugins: {
        legend: {
          position: "bottom",
          labels: {
            color: "#53675D",
            padding: 16,
            usePointStyle: true,
            pointStyle: "circle",
            font: { size: 11 },
          },
        },
        tooltip: {
          callbacks: {
            label: (context) => {
              const count = context.raw;
              const percentage = total
                ? Math.round((count / total) * 100)
                : 0;

              return `${context.label}: ${count} ${
                count === 1 ? "entry" : "entries"
              } (${percentage}%)`;
            },
          },
        },
      },
    },
  });
}

function renderWeeklyChart() {
  const canvas = Utils.qs("#weekly-chart");
  if (!canvas || typeof Chart === "undefined") return;
  const last7Dates = [...Array(7)].map((_, i) => Utils.daysAgo(6 - i));
  const values = last7Dates.map((date) => {
    const entry = moodHistoryCache.find((m) => m.date === date);
    return entry ? MOOD_VALUE[entry.moodId] : null;
  });
  destroyChart("weekly");
  charts.weekly = new Chart(canvas, {
    type: "bar",
    data: {
      labels: last7Dates.map((d) => Utils.friendlyDate(d).slice(0, 6)),
      datasets: [{ data: values, backgroundColor: "#35D6A5", borderRadius: 6, maxBarThickness: 28 }],
    },
    options: {
  responsive: true,
  maintainAspectRatio: false,
  plugins: {
    legend: { display: false },
    tooltip: {
      callbacks: {
        label: (context) => {
          const score = context.parsed.y;
          const labels = {
            5: "Great",
            4: "Good",
            3: "Okay",
            2: "Low",
            1: "Very Low",
          };
          return score == null
            ? "No mood entry"
            : `${labels[score] || "Mood"} (${score}/5)`;
        },
      },
    },
  },
  scales: {
    y: {
      min: 0,
      max: 5,
      ticks: {
        stepSize: 1,
        color: "#718078",
        callback: (value) => {
          const labels = {
            1: "Very Low",
            2: "Low",
            3: "Okay",
            4: "Good",
            5: "Great",
          };
          return labels[value] || "";
        },
      },
      grid: { color: "rgba(23, 61, 50, 0.10)" },
    },
    x: {
      ticks: { color: "#718078", font: { size: 10 } },
      grid: { display: false },
    },
  },
},
  });
}

function renderMonthlyChart() {
  const canvas = Utils.qs("#monthly-chart");
  if (!canvas || typeof Chart === "undefined") return;
  const last30Dates = [...Array(30)].map((_, i) => Utils.daysAgo(29 - i));
  const values = last30Dates.map((date) => {
    const entry = moodHistoryCache.find((m) => m.date === date);
    return entry ? MOOD_VALUE[entry.moodId] : null;
  });
  destroyChart("monthly");
  charts.monthly = new Chart(canvas, {
    type: "line",
    data: {
      labels: last30Dates.map((d) => Utils.friendlyDate(d).slice(0, 6)),
      datasets: [{
        data: values, borderColor: "#35D6A5", backgroundColor: "rgba(53,214,165,0.1)",
        spanGaps: true, tension: 0.3, fill: true, pointRadius: 0,
      }],
    },
    options: {
      plugins: { legend: { display: false } },
      scales: {
        y: { min: 0, max: 5, ticks: { stepSize: 1, color: "#6C7C79" }, grid: { color: "#253034" } },
        x: { ticks: { color: "#6C7C79", maxTicksLimit: 6, font: { size: 10 } }, grid: { display: false } },
      },
    },
  });
}
