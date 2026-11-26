
/* ==========================================================================
   Clearing — mood.js
   Daily Emotional Assessment + Advanced Mood Analytics
   Professional interface: no mood emojis
   ========================================================================== */

let calendarCursor = new Date();
let selectedDate = null;
let moodHistoryCache = [];
let analyticsCache = null;
let charts = {};

const MOOD_VALUE = {
  great: 5,
  good: 4,
  okay: 3,
  low: 2,
  verylow: 1
};

const MOOD_COLORS = {
  great: "#173D32",
  good: "#4E8068",
  okay: "#A9B8A1",
  low: "#D8B75E",
  verylow: "#C97D7D"
};

const ASSESSMENT_FIELDS = [
  { id: "stress-score", key: "stressScore" },
  { id: "anxiety-score", key: "anxietyScore" },
  { id: "energy-score", key: "energyScore" },
  { id: "sleep-score", key: "sleepQuality" },
  { id: "motivation-score", key: "motivationScore" }
];

const ANALYTICS_FIELDS = [
  { id: "average-stress", keys: ["stress", "stressScore", "stress_score"] },
  { id: "average-anxiety", keys: ["anxiety", "anxietyScore", "anxiety_score"] },
  { id: "average-energy", keys: ["energy", "energyScore", "energy_score"] },
  { id: "average-sleep", keys: ["sleep", "sleepQuality", "sleep_score", "sleepQualityAverage"] },
  { id: "average-motivation", keys: ["motivation", "motivationScore", "motivation_score"] }
];

const MOOD_TRIGGERS = [
  "Academic pressure",
  "Workload",
  "Relationships",
  "Family",
  "Friendship",
  "Loneliness",
  "Health",
  "Financial concerns",
  "Sleep problems",
  "Physical activity",
  "Yoga or meditation",
  "Personal achievement",
  "Positive experience",
  "Other"
];

/* ---------- Initialization ---------- */

document.addEventListener("DOMContentLoaded", async () => {
  try {
    const user = await App.initShell("Mood");
    if (!user) return;

    await loadMoodHistory();
    await loadMoodAnalytics();

    renderCalendar();
    renderWeekSummary();
    renderDistributionChart();
    renderWeeklyChart();
    renderMonthlyChart();

    renderAnalyticsOverview();
    renderAssessmentAverages();
    renderTriggerAnalytics();
    renderAnalyticsTimeline();
    renderPatternInsights();

    bindModal();
    bindCalendarNavigation();

  } catch (error) {
    console.error("Mood page initialization failed:", error);
    Utils.toast("Unable to load Mood. Please refresh the page.", "error");
  }
});

/* ---------- Backend Data ---------- */

async function loadMoodHistory() {
  const result = await Api.getMoodHistory();

  if (!Array.isArray(result)) {
    throw new Error("Mood history response is not an array.");
  }

  moodHistoryCache = result;
}

async function loadMoodAnalytics() {
  try {
    analyticsCache = await apiRequest("/api/moods/analytics?days=30");

    if (!analyticsCache || typeof analyticsCache !== "object") {
      throw new Error("Invalid analytics response.");
    }

  } catch (error) {
    console.error("Mood analytics API failed:", error);
    analyticsCache = null;
  }
}

/* ---------- Utility Functions ---------- */

function setText(id, value) {
  const element = Utils.qs(`#${id}`);
  if (element) element.textContent = value;
}

function getFirstValue(object, keys) {
  if (!object) return null;

  for (const key of keys) {
    if (object[key] !== undefined && object[key] !== null) {
      return object[key];
    }
  }

  return null;
}

function formatScore(value) {
  if (value === null || value === undefined || value === "") {
    return "–";
  }

  const number = Number(value);

  return Number.isFinite(number)
    ? `${number.toFixed(1).replace(/\.0$/, "")}/10`
    : "–";
}

function getMoodId(entry) {
  return String(entry?.moodId || entry?.mood || entry?.mood_id || "")
    .toLowerCase()
    .replace(/\s+/g, "");
}

function getMoodLabel(id) {
  const mood = Utils.moodById(id);
  return mood ? mood.label : "Not recorded";
}

function getAssessmentValue(entry, field) {
  const keys = {
    stress: ["stressScore", "stress_score", "stress"],
    anxiety: ["anxietyScore", "anxiety_score", "anxiety"],
    energy: ["energyScore", "energy_score", "energy"],
    sleep: ["sleepQuality", "sleep_score", "sleepScore", "sleep"],
    motivation: ["motivationScore", "motivation_score", "motivation"]
  };

  return getFirstValue(entry, keys[field] || []);
}

function clearElement(element) {
  if (element) element.replaceChildren();
}

function createMoodIndicator(moodId, extraClass = "") {
  return Utils.el("span", {
    class: `mood-indicator mood-${moodId} ${extraClass}`.trim(),
    "aria-label": getMoodLabel(moodId),
    title: getMoodLabel(moodId)
  });
}

/* ---------- Calendar ---------- */

function bindCalendarNavigation() {
  Utils.qs("#prev-month").addEventListener("click", () => {
    calendarCursor.setMonth(calendarCursor.getMonth() - 1);
    renderCalendar();
  });

  Utils.qs("#next-month").addEventListener("click", () => {
    calendarCursor.setMonth(calendarCursor.getMonth() + 1);
    renderCalendar();
  });
}

function renderCalendar() {
  const label = Utils.qs("#calendar-month-label");
  const grid = Utils.qs("#calendar-days");

  if (!label || !grid) return;

  label.textContent = calendarCursor.toLocaleDateString(undefined, {
    month: "long",
    year: "numeric"
  });

  const year = calendarCursor.getFullYear();
  const month = calendarCursor.getMonth();
  const startOffset = (new Date(year, month, 1).getDay() + 6) % 7;
  const daysInMonth = new Date(year, month + 1, 0).getDate();
  const today = Utils.isoDate();

  grid.innerHTML = "";

  for (let i = 0; i < startOffset; i++) {
    grid.appendChild(Utils.el("div", {
      class: "calendar-day empty",
      "aria-hidden": "true"
    }));
  }

  for (let day = 1; day <= daysInMonth; day++) {
    const iso = Utils.isoDate(new Date(year, month, day));
    const entry = moodHistoryCache.find(item => item.date === iso);
    const moodId = entry ? getMoodId(entry) : "";
    const mood = moodId ? Utils.moodById(moodId) : null;

    const children = [];

    if (mood) {
      children.push(createMoodIndicator(moodId));
    }

    children.push(
      Utils.el("span", {
        class: "calendar-day-num"
      }, String(day))
    );

    const cell = Utils.el("button", {
      type: "button",
      class: [
        "calendar-day",
        iso === today ? "today" : "",
        entry ? "has-mood" : ""
      ].filter(Boolean).join(" "),
      "aria-label": `${iso}${mood ? ", " + mood.label : ""}`
    }, children);

    cell.addEventListener("click", () => openMoodModal(iso));
    grid.appendChild(cell);
  }
}

/* ---------- Modal Setup ---------- */

function bindModal() {
  const overlay = Utils.qs("#mood-modal-overlay");
  const selector = Utils.qs("#modal-mood-selector");

  if (!overlay || !selector) return;

  selector.innerHTML = "";

  Utils.MOODS.forEach(mood => {
    const option = Utils.el("button", {
      type: "button",
      class: "mood-option",
      "data-mood-id": mood.id
    }, [
      createMoodIndicator(mood.id),
      Utils.el("span", {}, mood.label)
    ]);

    option.addEventListener("click", () => {
      Utils.qsa(".mood-option", selector).forEach(item => {
        item.classList.toggle("selected", item === option);
      });
    });

    selector.appendChild(option);
  });

  renderTriggerOptions();

  Utils.qs("#close-mood-modal").addEventListener("click", closeMoodModal);
  Utils.qs("#cancel-mood-btn").addEventListener("click", closeMoodModal);

  overlay.addEventListener("click", event => {
    if (event.target === overlay) closeMoodModal();
  });

  Utils.qs("#save-mood-btn").addEventListener("click", handleSaveMood);
  Utils.qs("#remove-mood-btn").addEventListener("click", handleRemoveMood);
}

/* ---------- Trigger Selection ---------- */

function renderTriggerOptions() {
  const container = Utils.qs("#mood-triggers");
  if (!container) return;

  container.innerHTML = "";

  MOOD_TRIGGERS.forEach((trigger, index) => {
    const id = `mood-trigger-${index}`;

    const label = Utils.el("label", {
      class: "trigger-option",
      for: id
    });

    const checkbox = Utils.el("input", {
      type: "checkbox",
      id,
      value: trigger
    });

    label.appendChild(checkbox);
    label.appendChild(Utils.el("span", {}, trigger));
    container.appendChild(label);
  });
}

function getSelectedTriggers() {
  return Utils.qsa("#mood-triggers input[type='checkbox']:checked")
    .map(checkbox => checkbox.value);
}

function setSelectedTriggers(triggers = []) {
  const selected = new Set(triggers || []);

  Utils.qsa("#mood-triggers input[type='checkbox']").forEach(checkbox => {
    checkbox.checked = selected.has(checkbox.value);
  });
}

/* ---------- Open and Close Modal ---------- */

function openMoodModal(iso) {
  selectedDate = iso;

  const entry = moodHistoryCache.find(item => item.date === iso);

  Utils.qs("#mood-modal-date").textContent = Utils.friendlyDate(iso);

  Utils.qsa(".mood-option", Utils.qs("#modal-mood-selector"))
    .forEach(option => {
      option.classList.toggle(
        "selected",
        getMoodId(entry) === option.dataset.moodId
      );
    });

  Utils.qs("#modal-mood-note").value = entry?.note || "";

  ASSESSMENT_FIELDS.forEach(({ id, key }) => {
    const field = Utils.qs(`#${id}`);
    if (!field) return;

    const value = entry?.[key];
    field.value = value == null ? "" : String(value);
  });

  setSelectedTriggers(entry?.triggers || []);

  Utils.qs("#remove-mood-btn").style.display =
    entry ? "inline-flex" : "none";

  Utils.qs("#mood-modal-overlay").style.display = "flex";
}

function closeMoodModal() {
  Utils.qs("#mood-modal-overlay").style.display = "none";
  selectedDate = null;
}

/* ---------- Assessment Values ---------- */

function getAssessmentValues() {
  const values = {};

  ASSESSMENT_FIELDS.forEach(({ id, key }) => {
    const field = Utils.qs(`#${id}`);
    const raw = field ? field.value : "";

    values[key] = raw === "" ? null : Number(raw);
  });

  return values;
}

/* ---------- Save Mood ---------- */

async function handleSaveMood() {
  if (!selectedDate) return;

  const saveButton = Utils.qs("#save-mood-btn");

  const selected = Utils.qs(
    ".mood-option.selected",
    Utils.qs("#modal-mood-selector")
  );

  if (!selected) {
    Utils.toast("Choose an overall mood to save.", "error");
    return;
  }

  saveButton.disabled = true;
  saveButton.textContent = "Saving...";

  try {
    await Api.saveMood({
      date: selectedDate,
      moodId: selected.dataset.moodId,
      note: Utils.qs("#modal-mood-note").value.trim(),
      ...getAssessmentValues(),
      triggers: getSelectedTriggers()
    });

    Utils.toast("Daily emotional assessment saved.");
    closeMoodModal();

    await refreshAll();

  } catch (error) {
    console.error("Mood save failed:", error);
    Utils.toast("Unable to save mood. Please try again.", "error");

  } finally {
    saveButton.disabled = false;
    saveButton.textContent = "Save Assessment";
  }
}

/* ---------- Delete Mood ---------- */

async function handleRemoveMood() {
  if (!selectedDate) return;

  const removeButton = Utils.qs("#remove-mood-btn");
  removeButton.disabled = true;

  try {
    await Api.deleteMood(selectedDate);

    Utils.toast("Mood entry removed.");
    closeMoodModal();

    await refreshAll();

  } catch (error) {
    console.error("Mood deletion failed:", error);
    Utils.toast("Unable to remove mood.", "error");

  } finally {
    removeButton.disabled = false;
  }
}

/* ---------- Refresh ---------- */

async function refreshAll() {
  await loadMoodHistory();
  await loadMoodAnalytics();

  renderCalendar();
  renderWeekSummary();
  renderDistributionChart();
  renderWeeklyChart();
  renderMonthlyChart();

  renderAnalyticsOverview();
  renderAssessmentAverages();
  renderTriggerAnalytics();
  renderAnalyticsTimeline();
  renderPatternInsights();
}

/* ---------- Weekly Summary ---------- */

function renderWeekSummary() {
  const dates = [...Array(7)].map((_, i) => Utils.daysAgo(6 - i));
  const last7 = moodHistoryCache.filter(item => dates.includes(item.date));

  setText("stat-week-checkins", last7.length);

  const counts = {};

  last7.forEach(entry => {
    const id = getMoodId(entry);
    if (id) counts[id] = (counts[id] || 0) + 1;
  });

  const topId = Object.keys(counts).sort(
    (a, b) => counts[b] - counts[a]
  )[0];

  const summary = Utils.qs("#stat-most-frequent");

  if (summary) {
    summary.replaceChildren();

    if (topId) {
      summary.appendChild(createMoodIndicator(topId));
      summary.appendChild(document.createTextNode(` ${getMoodLabel(topId)}`));
    } else {
      summary.textContent = "–";
    }
  }
}

/* ---------- Chart Utilities ---------- */

function destroyChart(key) {
  if (charts[key]) {
    charts[key].destroy();
    charts[key] = null;
  }
}

function getChartFont(size = 12) {
  return {
    family: "Arial, sans-serif",
    size,
    weight: "500"
  };
}

/* ---------- Mood Distribution Chart ---------- */

function renderDistributionChart() {
  const canvas = Utils.qs("#distribution-chart");
  if (!canvas || typeof Chart === "undefined") return;

  const counts = Utils.MOODS.map(mood =>
    moodHistoryCache.filter(item => getMoodId(item) === mood.id).length
  );

  destroyChart("distribution");

  const total = counts.reduce((sum, value) => sum + value, 0);

  charts.distribution = new Chart(canvas, {
    type: "doughnut",
    data: {
      labels: Utils.MOODS.map(mood => mood.label),
      datasets: [{
        data: counts,
        backgroundColor: Utils.MOODS.map(mood => MOOD_COLORS[mood.id]),
        borderColor: "#F5F0E7",
        borderWidth: 3,
        hoverOffset: 7
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: "68%",
      plugins: {
        legend: {
          position: "bottom",
          labels: {
            color: "#344E43",
            padding: 18,
            usePointStyle: true,
            pointStyle: "circle",
            font: getChartFont(12)
          }
        },
        tooltip: {
          bodyFont: getChartFont(13),
          titleFont: getChartFont(13),
          callbacks: {
            label: context => {
              const count = context.raw;
              const percentage = total
                ? Math.round(count / total * 100)
                : 0;
              return `${context.label}: ${count} (${percentage}%)`;
            }
          }
        }
      }
    }
  });
}

/* ---------- Weekly Chart ---------- */

function renderWeeklyChart() {
  const canvas = Utils.qs("#weekly-chart");
  if (!canvas || typeof Chart === "undefined") return;

  const dates = [...Array(7)].map((_, i) => Utils.daysAgo(6 - i));

  const values = dates.map(date => {
    const entry = moodHistoryCache.find(item => item.date === date);
    return entry ? MOOD_VALUE[getMoodId(entry)] ?? null : null;
  });

  destroyChart("weekly");

  charts.weekly = new Chart(canvas, {
    type: "bar",
    data: {
      labels: dates.map(date => Utils.friendlyDate(date).slice(0, 6)),
      datasets: [{
        label: "Mood score",
        data: values,
        backgroundColor: "#4E8068",
        borderRadius: 7,
        maxBarThickness: 32
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          bodyFont: getChartFont(13),
          callbacks: {
            label: context => {
              const labels = {
                1: "Very low",
                2: "Low",
                3: "Okay",
                4: "Good",
                5: "Great"
              };
              return context.parsed.y == null
                ? "No mood entry"
                : `${labels[context.parsed.y]} (${context.parsed.y}/5)`;
            }
          }
        }
      },
      scales: {
        y: {
          min: 0,
          max: 5,
          ticks: {
            stepSize: 1,
            color: "#40594E",
            font: getChartFont(12),
            callback: value => ({
              1: "Very low",
              2: "Low",
              3: "Okay",
              4: "Good",
              5: "Great"
            })[value] || ""
          },
          grid: { color: "rgba(23, 61, 50, 0.12)" }
        },
        x: {
          ticks: {
            color: "#40594E",
            font: getChartFont(12)
          },
          grid: { display: false }
        }
      }
    }
  });
}

/* ---------- Monthly Chart ---------- */

function renderMonthlyChart() {
  const canvas = Utils.qs("#monthly-chart");
  if (!canvas || typeof Chart === "undefined") return;

  const dates = [...Array(30)].map((_, i) => Utils.daysAgo(29 - i));

  const values = dates.map(date => {
    const entry = moodHistoryCache.find(item => item.date === date);
    return entry ? MOOD_VALUE[getMoodId(entry)] ?? null : null;
  });

  destroyChart("monthly");

  charts.monthly = new Chart(canvas, {
    type: "line",
    data: {
      labels: dates.map(date => Utils.friendlyDate(date).slice(0, 6)),
      datasets: [{
        label: "Mood score",
        data: values,
        borderColor: "#278B70",
        backgroundColor: "rgba(78,128,104,0.14)",
        spanGaps: true,
        tension: 0.3,
        fill: true,
        pointRadius: 3,
        pointHoverRadius: 6,
        pointBackgroundColor: "#278B70"
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          bodyFont: getChartFont(13)
        }
      },
      scales: {
        y: {
          min: 0,
          max: 5,
          ticks: {
            stepSize: 1,
            color: "#40594E",
            font: getChartFont(12)
          },
          grid: { color: "rgba(23, 61, 50, 0.12)" }
        },
        x: {
          ticks: {
            color: "#40594E",
            maxTicksLimit: 6,
            font: getChartFont(12)
          },
          grid: { display: false }
        }
      }
    }
  });
}

/* ---------- Analytics Overview ---------- */

function renderAnalyticsOverview() {
  if (!analyticsCache) {
    setText("analytics-total-entries", "–");
    setText("analytics-assessment-entries", "–");
    setText("analytics-start-date", "–");
    setText("analytics-end-date", "–");
    return;
  }

  setText("analytics-total-entries", analyticsCache.totalEntries ?? "–");
  setText("analytics-assessment-entries", analyticsCache.assessmentEntries ?? "–");
  setText("analytics-start-date", analyticsCache.startDate || "–");
  setText("analytics-end-date", analyticsCache.endDate || "–");

  setText(
    "analytics-period",
    `Last ${analyticsCache.periodDays || 30} days`
  );
}

/* ---------- Assessment Averages ---------- */

function renderAssessmentAverages() {
  if (!analyticsCache) {
    ANALYTICS_FIELDS.forEach(field => setText(field.id, "–"));
    return;
  }

  const averages = analyticsCache.assessmentAverages || {};

  ANALYTICS_FIELDS.forEach(field => {
    const value = getFirstValue(averages, field.keys);
    setText(field.id, formatScore(value));
  });
}

/* ---------- Trigger Frequency ---------- */

function renderTriggerAnalytics() {
  const container = Utils.qs("#trigger-analytics");
  if (!container) return;

  clearElement(container);

  const triggers = analyticsCache?.triggerFrequency || [];

  if (!triggers.length) {
    container.appendChild(
      Utils.el("p", {
        class: "assessment-help"
      }, "No recorded trigger data is available for this period.")
    );
    return;
  }

  const list = Utils.el("div", {
    class: "trigger-analytics-list"
  });

  const sorted = [...triggers].sort((a, b) => {
    const countA = Number(a.count ?? a.frequency ?? a.total ?? 0);
    const countB = Number(b.count ?? b.frequency ?? b.total ?? 0);
    return countB - countA;
  });

  sorted.forEach(item => {
    const name = item.trigger || item.name || item.label || "Other";
    const count = Number(item.count ?? item.frequency ?? item.total ?? 0);

    const row = Utils.el("div", {
      class: "trigger-analytics-row"
    }, [
      Utils.el("span", {}, name),
      Utils.el("strong", {}, `${count} ${count === 1 ? "selection" : "selections"}`)
    ]);

    list.appendChild(row);
  });

  container.appendChild(list);
}

/* ---------- Detailed Timeline ---------- */

function renderAnalyticsTimeline() {
  const tbody = Utils.qs("#analytics-timeline");
  if (!tbody) return;

  clearElement(tbody);

  const timeline = analyticsCache?.timeline || [];

  if (!timeline.length) {
    tbody.appendChild(Utils.el("tr", {}, [
      Utils.el("td", {
        colspan: "7",
        class: "analytics-empty-cell"
      }, "No mood records available for this period.")
    ]));
    return;
  }

  timeline.forEach(entry => {
    const moodId = getMoodId(entry);

    const row = Utils.el("tr", {});

    row.appendChild(Utils.el("td", {}, entry.date || "–"));

    const moodCell = Utils.el("td", {
      class: "analytics-mood-cell"
    });

    if (moodId) {
      moodCell.appendChild(createMoodIndicator(moodId));
      moodCell.appendChild(document.createTextNode(getMoodLabel(moodId)));
    } else {
      moodCell.textContent = "Not recorded";
    }

    row.appendChild(moodCell);

    [
      formatScore(getAssessmentValue(entry, "stress")),
      formatScore(getAssessmentValue(entry, "anxiety")),
      formatScore(getAssessmentValue(entry, "energy")),
      formatScore(getAssessmentValue(entry, "sleep")),
      formatScore(getAssessmentValue(entry, "motivation"))
    ].forEach(value => {
      row.appendChild(Utils.el("td", {}, value));
    });

    tbody.appendChild(row);
  });
}

/* ---------- Descriptive Pattern Observations ---------- */

function renderPatternInsights() {
  const container = Utils.qs("#mood-pattern-insights");
  if (!container) return;

  clearElement(container);

  const timeline = analyticsCache?.timeline || [];
  const averages = analyticsCache?.assessmentAverages || {};
  const observations = [];

  if (!timeline.length) {
    container.appendChild(Utils.el("p", {
      class: "assessment-help"
    }, "More check-ins are needed before patterns can be summarized."));
    return;
  }

  const moodCounts = {};

  timeline.forEach(entry => {
    const mood = getMoodId(entry);
    if (mood) moodCounts[mood] = (moodCounts[mood] || 0) + 1;
  });

  const topMood = Object.keys(moodCounts).sort(
    (a, b) => moodCounts[b] - moodCounts[a]
  )[0];

  if (topMood) {
    observations.push(
      `Your most frequently recorded mood in this period was ${getMoodLabel(topMood)}.`
    );
  }

  const stress = getFirstValue(averages, ANALYTICS_FIELDS[0].keys);
  const energy = getFirstValue(averages, ANALYTICS_FIELDS[2].keys);
  const sleep = getFirstValue(averages, ANALYTICS_FIELDS[3].keys);
  const motivation = getFirstValue(averages, ANALYTICS_FIELDS[4].keys);

  if (stress !== null) {
    observations.push(`Your average recorded stress score was ${formatScore(stress)}.`);
  }

  if (energy !== null) {
    observations.push(`Your average recorded energy score was ${formatScore(energy)}.`);
  }

  if (sleep !== null) {
    observations.push(`Your average recorded sleep-quality score was ${formatScore(sleep)}.`);
  }

  if (motivation !== null) {
    observations.push(`Your average recorded motivation score was ${formatScore(motivation)}.`);
  }

  observations.forEach(observation => {
    container.appendChild(Utils.el("p", {
      class: "mood-observation"
    }, observation));
  });

  container.appendChild(Utils.el("p", {
    class: "assessment-help mood-observation-disclaimer"
  }, "These observations summarize self-reported information. They do not establish causes, predict mental health conditions, or replace professional assessment."));
}
