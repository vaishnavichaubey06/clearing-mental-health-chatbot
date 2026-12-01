
/* ==========================================================================
   CLEARING — INSIGHTS
   Weekly insights, wellbeing reports, PDF downloads,
   AI wellbeing assessment and visual assessment breakdown.
   ========================================================================== */

const MOOD_VALUE = {
  great: 5,
  good: 4,
  okay: 3,
  low: 2,
  verylow: 1
};

let generatedReport = null;
let generatedReportRange = null;

const assessmentCharts = {};


/* ==========================================================================
   INITIALIZATION
   ========================================================================== */

document.addEventListener("DOMContentLoaded", async () => {
  const user = await App.initShell("Insights");

  if (!user) return;

  try {
    const [insights, moodHistory] = await Promise.all([
      Api.getInsights(),
      Api.getMoodHistory()
    ]);

    const checkins = insights?.checkInsLast7Days ?? 0;
    const journals = insights?.journalEntriesLast7Days ?? 0;
    const activities = insights?.activitiesCompletedLast7Days ?? 0;

    setText("#stat-checkins", checkins);
    setText("#stat-journal", journals);
    setText("#stat-steps", activities);

    renderReflection({
      ...insights,
      checkInsLast7Days: checkins,
      journalEntriesLast7Days: journals
    });

    renderPatternChart(moodHistory || []);
    renderDistributionChart(insights?.distribution || {});
    renderRecentCheckIns(moodHistory || []);

  } catch (error) {
    console.error("Unable to load insights:", error);
    setText("#reflection-text", "Unable to load insights right now.");
  }

  initializeWellbeingReports();
  initializeRiskAssessment();
});


function setText(selector, value) {
  const element = document.querySelector(selector);

  if (element) {
    element.textContent = value ?? "";
  }
}


/* ==========================================================================
   REFLECTION
   ========================================================================== */

function renderReflection(insights) {
  const node = document.getElementById("reflection-text");

  if (!node) return;

  if (!insights.checkInsLast7Days) {
    node.textContent =
      "You haven't logged a mood check-in in the last 7 days. " +
      "Checking in — even briefly — can make patterns easier to see over time.";
    return;
  }

  node.textContent =
    `You recorded a mood check-in on ${insights.checkInsLast7Days} ` +
    `of the last 7 days, and wrote ${insights.journalEntriesLast7Days} ` +
    `journal ${insights.journalEntriesLast7Days === 1 ? "entry" : "entries"} in that time.`;
}


/* ==========================================================================
   MOOD PATTERN CHART
   ========================================================================== */

function renderPatternChart(moodHistory) {
  const canvas = document.getElementById("pattern-chart");

  if (!canvas || typeof Chart === "undefined") return;

  if (canvas.chartInstance) {
    canvas.chartInstance.destroy();
  }

  const dates = Array.from({ length: 14 }, (_, i) =>
    Utils.daysAgo(13 - i)
  );

  const values = dates.map(date => {
    const entry = moodHistory.find(
      mood => String(mood.date).slice(0, 10) === date
    );

    return entry && MOOD_VALUE[entry.moodId] !== undefined
      ? MOOD_VALUE[entry.moodId]
      : null;
  });

  canvas.chartInstance = new Chart(canvas, {
    type: "line",

    data: {
      labels: dates.map(date =>
        Utils.friendlyDate(date).slice(0, 6)
      ),

      datasets: [{
        label: "Mood",
        data: values,
        borderColor: "#35D6A5",
        backgroundColor: "rgba(53,214,165,0.1)",
        spanGaps: true,
        tension: 0.3,
        fill: true,
        pointRadius: 3,
        pointHoverRadius: 5
      }]
    },

    options: {
      responsive: true,
      maintainAspectRatio: false,

      plugins: {
        legend: { display: false }
      },

      scales: {
        y: {
          min: 0,
          max: 5,

          ticks: {
            stepSize: 1,
            color: "#6C7C79"
          },

          grid: {
            color: "#253034"
          }
        },

        x: {
          ticks: {
            color: "#6C7C79",
            maxTicksLimit: 7,
            font: { size: 10 }
          },

          grid: { display: false }
        }
      }
    }
  });
}


/* ==========================================================================
   MOOD DISTRIBUTION CHART
   ========================================================================== */

function renderDistributionChart(distribution) {
  const canvas = document.getElementById("distribution-chart");

  if (!canvas || typeof Chart === "undefined") return;

  if (canvas.chartInstance) {
    canvas.chartInstance.destroy();
  }

  canvas.chartInstance = new Chart(canvas, {
    type: "doughnut",

    data: {
      labels: Utils.MOODS.map(mood => mood.label),

      datasets: [{
        data: Utils.MOODS.map(mood =>
          Number(distribution?.[mood.id] ?? 0)
        ),

        backgroundColor: [
          "#4FCB9B",
          "#8FCB8A",
          "#D8C27E",
          "#D89B6E",
          "#C97D7D"
        ],

        borderWidth: 0
      }]
    },

    options: {
      responsive: true,
      maintainAspectRatio: false,

      plugins: {
        legend: {
          position: "bottom",

          labels: {
            color: "#9FB0AC",
            boxWidth: 10,
            font: { size: 11 }
          }
        }
      }
    }
  });
}


/* ==========================================================================
   RECENT CHECK-INS
   ========================================================================== */

function renderRecentCheckIns(moodHistory) {
  const wrap = document.getElementById("recent-checkins");

  if (!wrap) return;

  const recent = [...moodHistory]
    .sort((a, b) =>
      String(a.date).localeCompare(String(b.date)) * -1
    )
    .slice(0, 6);

  wrap.replaceChildren();

  if (!recent.length) {
    wrap.appendChild(
      Utils.el(
        "p",
        { style: "font-size:var(--text-sm);margin:0;" },
        "No check-ins recorded yet."
      )
    );

    return;
  }

  recent.forEach(entry => {
    const mood = Utils.moodById(entry.moodId);

    if (!mood) return;

    const children = [
      Utils.el(
        "span",
        {
          class: "mood-emoji",
          style: "font-size:1.2rem;"
        },
        mood.emoji
      ),

      Utils.el(
        "span",
        { class: "task-label" },
        `${mood.label} — ${Utils.relativeDay(entry.date)}`
      )
    ];

    if (entry.note) {
      children.push(
        Utils.el(
          "span",
          {
            style:
              "font-size:var(--text-xs);color:var(--text-tertiary);"
          },
          entry.note
        )
      );
    }

    wrap.appendChild(
      Utils.el("div", { class: "task-row" }, children)
    );
  });
}


/* ==========================================================================
   WELLBEING REPORTS — DATE HELPERS
   ========================================================================== */

function localDateString(date) {
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");

  return `${year}-${month}-${day}`;
}


function addDays(dateString, numberOfDays) {
  const [year, month, day] = dateString.split("-").map(Number);

  const date = new Date(year, month - 1, day);

  date.setDate(date.getDate() + numberOfDays);

  return localDateString(date);
}


function setReportStatus(message, type = "") {
  const node = document.getElementById("report-status");

  if (!node) return;

  node.textContent = message;
  node.className = `report-status ${type}`.trim();
}


/* ==========================================================================
   WELLBEING REPORTS — INITIALIZATION
   ========================================================================== */

function initializeWellbeingReports() {
  const preset = document.getElementById("report-preset");
  const startInput = document.getElementById("report-start-date");
  const endInput = document.getElementById("report-end-date");
  const generateButton = document.getElementById("generate-report-btn");
  const downloadButton = document.getElementById("download-report-btn");

  if (
    !preset ||
    !startInput ||
    !endInput ||
    !generateButton ||
    !downloadButton
  ) {
    return;
  }

  const today = localDateString(new Date());

  startInput.max = today;
  endInput.max = today;

  applyReportPreset(preset.value || "weekly");

  preset.addEventListener("change", () => {
    if (preset.value !== "custom") {
      applyReportPreset(preset.value);
    } else {
      invalidateGeneratedReport();
    }
  });

  startInput.addEventListener("change", () => {
    preset.value = "custom";
    invalidateGeneratedReport();
  });

  endInput.addEventListener("change", () => {
    preset.value = "custom";
    invalidateGeneratedReport();
  });

  generateButton.addEventListener("click", generateSelectedReport);

  downloadButton.addEventListener("click", downloadSelectedReport);
}


function applyReportPreset(presetValue) {
  const today = localDateString(new Date());

  const startInput = document.getElementById("report-start-date");
  const endInput = document.getElementById("report-end-date");

  if (!startInput || !endInput) return;

  let startDate = today;

  if (presetValue === "weekly") {
    startDate = addDays(today, -6);
  } else if (presetValue === "monthly") {
    startDate = addDays(today, -29);
  }

  startInput.value = startDate;
  endInput.value = today;

  invalidateGeneratedReport();
}


function invalidateGeneratedReport() {
  generatedReport = null;
  generatedReportRange = null;

  const preview = document.getElementById("report-preview");
  const downloadButton = document.getElementById("download-report-btn");

  if (preview) preview.hidden = true;

  if (downloadButton) downloadButton.disabled = true;

  setReportStatus("Generate a report to see your selected period.");
}


function validateSelectedDates(startDate, endDate) {
  if (!startDate || !endDate) {
    throw new Error("Please select both report dates.");
  }

  if (endDate < startDate) {
    throw new Error("End date cannot be earlier than start date.");
  }

  const [sy, sm, sd] = startDate.split("-").map(Number);
  const [ey, em, ed] = endDate.split("-").map(Number);

  const difference =
    (
      Date.UTC(ey, em - 1, ed) -
      Date.UTC(sy, sm - 1, sd)
    ) / 86400000;

  if (difference > 365) {
    throw new Error("Please select a date range of no more than 366 days.");
  }

  if (endDate > localDateString(new Date())) {
    throw new Error("Future dates cannot be selected.");
  }
}


/* ==========================================================================
   WELLBEING REPORTS — GENERATION
   ========================================================================== */

async function generateSelectedReport() {
  const startInput = document.getElementById("report-start-date");
  const endInput = document.getElementById("report-end-date");
  const button = document.getElementById("generate-report-btn");
  const downloadButton = document.getElementById("download-report-btn");
  const preview = document.getElementById("report-preview");

  if (!startInput || !endInput || !button || !downloadButton || !preview) {
    return;
  }

  const startDate = startInput.value;
  const endDate = endInput.value;

  try {
    validateSelectedDates(startDate, endDate);

    button.disabled = true;
    button.textContent = "Generating...";

    downloadButton.disabled = true;

    generatedReport = null;
    generatedReportRange = null;

    preview.hidden = true;

    setReportStatus("Collecting your wellbeing records...");

    const report = await Api.getWellbeingReport(startDate, endDate);

    if (!report || typeof report !== "object") {
      throw new Error("The server returned an invalid report.");
    }

    generatedReport = report;

    generatedReportRange = {
      startDate,
      endDate
    };

    renderWellbeingReport(report, generatedReportRange);

    downloadButton.disabled = false;

    setReportStatus("Your wellbeing report is ready.", "success");

  } catch (error) {
    console.error("Report generation failed:", error);

    setReportStatus(
      error.message || "Unable to generate your report.",
      "error"
    );

  } finally {
    button.disabled = false;
    button.textContent = "Generate report";
  }
}


/* ==========================================================================
   WELLBEING REPORTS — PREVIEW HELPERS
   ========================================================================== */

function appendReportMetric(container, value, label) {
  if (!container) return;

  const card = document.createElement("div");
  card.className = "report-metric";

  const strong = document.createElement("strong");
  strong.textContent = value ?? "—";

  const span = document.createElement("span");
  span.textContent = label;

  card.append(strong, span);

  container.appendChild(card);
}


function appendReportRow(container, label, value) {
  if (!container) return;

  const row = document.createElement("div");
  row.className = "report-data-row";

  const name = document.createElement("span");
  name.textContent = label;

  const result = document.createElement("strong");
  result.textContent = value ?? "—";

  row.append(name, result);

  container.appendChild(row);
}


function renderDistribution(container, distribution) {
  if (!container) return;

  container.replaceChildren();

  const entries = Object.entries(distribution || {});

  if (!entries.length) {
    appendReportRow(container, "Status", "No records");
    return;
  }

  entries.forEach(([name, count]) => {
    appendReportRow(container, name, count);
  });
}


/* ==========================================================================
   WELLBEING REPORTS — PREVIEW RENDERING
   ========================================================================== */

function renderWellbeingReport(report, selectedRange = {}) {
  const preview = document.getElementById("report-preview");

  if (!preview) return;

  const profile = report.profile || {};
  const period = report.period || {};
  const summary = report.summary || {};
  const wellbeing = report.wellbeing_summary || {};

  setText(
    "#preview-name",
    profile.name || "Your wellbeing overview"
  );

  const startDate =
    period.start_date || selectedRange.startDate || "—";

  const endDate =
    period.end_date || selectedRange.endDate || "—";

  const totalDays =
    period.total_days ??
    (
      selectedRange.startDate && selectedRange.endDate
        ? Math.round(
            (
              Date.parse(`${endDate}T00:00:00`) -
              Date.parse(`${startDate}T00:00:00`)
            ) / 86400000
          ) + 1
        : "—"
    );

  setText(
    "#preview-period",
    `${startDate} to ${endDate} · ${totalDays} days`
  );

  setText(
    "#preview-overview",
    wellbeing.overview || "No overview is available."
  );

  const metrics = document.getElementById("preview-metrics");

  if (metrics) {
    metrics.replaceChildren();

    appendReportMetric(metrics, summary.mood_checkins ?? 0, "Mood check-ins");
    appendReportMetric(metrics, summary.emotion_records ?? 0, "Emotion records");
    appendReportMetric(metrics, summary.journal_entries ?? 0, "Journal entries");
    appendReportMetric(metrics, summary.activities_completed ?? 0, "Small Steps completed");
    appendReportMetric(metrics, summary.conversations ?? 0, "Conversations");
    appendReportMetric(metrics, summary.yoga_sessions ?? 0, "Yoga sessions");
  }

  renderDistribution(
    document.getElementById("preview-moods"),
    report.mood?.distribution
  );

  renderDistribution(
    document.getElementById("preview-emotions"),
    report.emotion?.distribution
  );

  const observations = document.getElementById("preview-observations");

  if (observations) {
    observations.replaceChildren();

    (wellbeing.observations || []).forEach(text => {
      const item = document.createElement("li");
      item.textContent = text;
      observations.appendChild(item);
    });

    if (!observations.children.length) {
      const item = document.createElement("li");

      item.textContent =
        "No additional observations are available.";

      observations.appendChild(item);
    }
  }

  setText(
    "#preview-disclaimer",
    wellbeing.disclaimer ||
      "This report summarizes recorded wellbeing-related activity. It is not a medical diagnosis."
  );

  preview.hidden = false;

  preview.scrollIntoView({
    behavior: "smooth",
    block: "nearest"
  });
}


/* ==========================================================================
   WELLBEING REPORTS — PDF DOWNLOAD
   ========================================================================== */

async function downloadSelectedReport() {
  if (!generatedReport || !generatedReportRange) {
    setReportStatus(
      "Please generate a report before downloading.",
      "error"
    );

    return;
  }

  const startInput = document.getElementById("report-start-date");
  const endInput = document.getElementById("report-end-date");
  const button = document.getElementById("download-report-btn");

  if (!startInput || !endInput || !button) return;

  if (
    startInput.value !== generatedReportRange.startDate ||
    endInput.value !== generatedReportRange.endDate
  ) {
    setReportStatus(
      "Your selected dates have changed. Generate the report again.",
      "error"
    );

    return;
  }

  try {
    button.disabled = true;
    button.textContent = "Preparing PDF...";

    await Api.downloadWellbeingReportPdf(
      generatedReportRange.startDate,
      generatedReportRange.endDate
    );

    setReportStatus(
      "Your PDF report has been downloaded.",
      "success"
    );

  } catch (error) {
    console.error("PDF download failed:", error);

    setReportStatus(
      error.message || "Unable to download the PDF.",
      "error"
    );

  } finally {
    button.disabled = false;
    button.textContent = "↓ Download PDF";
  }
}


/* ==========================================================================
   AI WELLBEING ASSESSMENT
   ========================================================================== */

function initializeRiskAssessment() {
  const button = document.getElementById("generate-assessment-btn");

  if (!button) {
    console.warn("Risk assessment button not found.");
    return;
  }

  button.addEventListener("click", generateRiskAssessment);
}


function setAssessmentStatus(message, type = "") {
  const status = document.getElementById("assessment-status");

  if (!status) return;

  status.textContent = message;
  status.className = `report-status ${type}`.trim();
}


/* ==========================================================================
   WELLBEING SIGNAL METER
   ========================================================================== */

const WELLBEING_METER_LEVELS = {
  insufficient_data: {
    label: "Not enough information",
    description:
      "We need more wellbeing records before we can identify a meaningful pattern.",
    position: null,
    activeSegments: 0,
    colors: []
  },

  no_clear_concerning_pattern: {
    label: "No major warning signs",
    description:
      "Your recorded information does not currently show a clear pattern that needs attention.",
    position: 12.5,
    activeSegments: 1,
    colors: ["#75B99A"]
  },

  signals_to_review: {
    label: "Some things to look at",
    description:
      "A few things in your records may be worth paying attention to. Take a moment to reflect on how you have been feeling.",
    position: 37.5,
    activeSegments: 2,
    colors: ["#D8C66D", "#D8C66D"]
  },

  elevated_signals: {
    label: "Support may be helpful",
    description:
      "Your records show patterns in more than one area. Consider talking to someone you trust or a mental health professional.",
    position: 87.5,
    activeSegments: 4,
    colors: [
      "#75B99A",
      "#D8C66D",
      "#E9A45F",
      "#D97757"
    ]
  }
};


function formatRiskLevel(riskLevel) {
  return WELLBEING_METER_LEVELS[riskLevel]?.label ||
    "Your wellbeing overview";
}


function updateWellbeingMeter(riskLevel) {
  const meter = document.getElementById("wellbeing-meter");
  const label = document.getElementById("wellbeing-meter-label");
  const description = document.querySelector(".meter-description");

  if (!meter || !label) return;

  const config =
    WELLBEING_METER_LEVELS[riskLevel] ||
    WELLBEING_METER_LEVELS.insufficient_data;

  label.textContent = config.label;

  if (description) {
    description.textContent = config.description;
  }

  meter.querySelectorAll(".meter-segment").forEach((segment, index) => {
    const active = index < config.activeSegments;

    segment.classList.toggle("active", active);

    segment.style.backgroundColor = active
      ? config.colors[index]
      : "#E5E8DF";
  });

  const track = meter.parentElement?.querySelector(
    ".meter-pointer-track"
  );

  const pointer = document.getElementById(
    "wellbeing-meter-pointer"
  );

  if (!track || !pointer) return;

  pointer.style.left =
    config.position === null ? "0%" : `${config.position}%`;

  pointer.style.display =
    config.position === null ? "none" : "flex";

  pointer.style.transform =
    config.position === 0
      ? "translateX(0)"
      : config.position === 100
        ? "translateX(-100%)"
        : "translateX(-50%)";
}


/* ==========================================================================
   ASSESSMENT FINDINGS AND RECOMMENDATIONS
   ========================================================================== */

function appendAssessmentItems(container, items, emptyMessage) {
  if (!container) return;

  container.replaceChildren();

  if (!Array.isArray(items) || items.length === 0) {
    const item = document.createElement("li");
    item.textContent = emptyMessage;
    container.appendChild(item);
    return;
  }

  items.forEach(value => {
    const item = document.createElement("li");

    if (typeof value === "string" || typeof value === "number") {
      item.textContent = String(value);

    } else if (value && typeof value === "object") {
      const title =
        value.factor || value.title || value.name || "";

      const observation =
        value.observation ||
        value.description ||
        value.message ||
        "";

      const sourceLabel = value.source
        ? ` (Based on ${String(value.source).replace(/_/g, " ")})`
        : "";

      item.textContent =
        [title, observation].filter(Boolean).join(" — ") + sourceLabel;

      if (!item.textContent.trim()) {
        item.textContent = "A wellbeing pattern was recorded.";
      }

    } else {
      item.textContent = String(value);
    }

    container.appendChild(item);
  });
}


/* ==========================================================================
   VISUAL BREAKDOWN — GENERAL HELPERS
   ========================================================================== */

function getBreakdownElement(id) {
  return document.getElementById(id);
}


function setBreakdownText(id, value) {
  const element = getBreakdownElement(id);

  if (element) {
    element.textContent = value;
  }
}


function setBreakdownVisibility(id, visible) {
  const element = getBreakdownElement(id);

  if (element) {
    element.hidden = !visible;
  }
}


function formatRecordCount(value, suffix = "records") {
  const count = Number(value);

  if (!Number.isFinite(count) || count < 0) {
    return `0 ${suffix}`;
  }

  return `${count} ${suffix}`;
}


function formatAverage(value) {
  if (value === null || value === undefined || value === "") {
    return "–";
  }

  const number = Number(value);

  return Number.isFinite(number)
    ? number.toFixed(2)
    : "–";
}


/* ==========================================================================
   VISUAL BREAKDOWN — CHART MANAGEMENT
   ========================================================================== */

function destroyAssessmentChart(chartId) {
  if (assessmentCharts[chartId]) {
    assessmentCharts[chartId].destroy();
    delete assessmentCharts[chartId];
  }
}


function createAssessmentChart(chartId, config) {
  const canvas = document.getElementById(chartId);

  if (!canvas || typeof Chart === "undefined") {
    console.warn("Chart unavailable:", chartId);
    return null;
  }

  destroyAssessmentChart(chartId);

  const chart = new Chart(canvas, config);

  assessmentCharts[chartId] = chart;

  return chart;
}


function showChartEmptyState(canvasId, emptyId, available) {
  const canvas = getBreakdownElement(canvasId);
  const empty = getBreakdownElement(emptyId);

  if (canvas) {
    canvas.hidden = !available;
  }

  if (empty) {
    empty.hidden = available;
  }
}


/* ==========================================================================
   VISUAL BREAKDOWN — MOOD DISTRIBUTION
   ========================================================================== */

function renderAssessmentMoodChart(mood) {
  const count = Number(mood?.records_count || 0);

  setBreakdownText(
    "breakdown-mood-count",
    formatRecordCount(count)
  );

  const distribution = Array.isArray(mood?.distribution)
    ? mood.distribution
    : [];

  const validItems = distribution.filter(item =>
    item &&
    item.label !== undefined &&
    Number(item.count) > 0
  );

  const available =
    mood?.available === true &&
    count > 0 &&
    validItems.length > 0;

  showChartEmptyState(
    "assessment-mood-chart",
    "assessment-mood-empty",
    available
  );

  if (!available) {
    destroyAssessmentChart("assessment-mood-chart");
    return;
  }

  createAssessmentChart("assessment-mood-chart", {
    type: "doughnut",

    data: {
      labels: validItems.map(item => item.label),

      datasets: [{
        data: validItems.map(item => Number(item.count)),

        backgroundColor: [
          "#5D9E7D",
          "#9CBA87",
          "#D6C37C",
          "#D79A72",
          "#BE7C80",
          "#8D88B9"
        ],

        borderWidth: 2,
        borderColor: "#F5F0E6",
        hoverOffset: 5
      }]
    },

    options: {
      responsive: true,
      maintainAspectRatio: false,

      plugins: {
        legend: {
          position: "bottom",

          labels: {
            color: "#53665D",
            padding: 16,
            usePointStyle: true
          }
        },

        tooltip: {
          callbacks: {
            label(context) {
              return `${context.label}: ${context.raw} records`;
            }
          }
        }
      }
    }
  });
}


/* ==========================================================================
   VISUAL BREAKDOWN — SCORE CARDS
   ========================================================================== */

function renderScoreCard(
  score,
  averageId,
  countId,
  countType
) {
  const available =
    score &&
    score.available === true &&
    score.records_count > 0;

  setBreakdownText(
    averageId,
    available ? formatAverage(score.average) : "–"
  );

  const count = available
    ? Number(
        countType === "high"
          ? score.high_score_records
          : score.low_score_records
      ) || 0
    : 0;

  const label = countType === "high"
    ? "high-score records"
    : "low-score records";

  setBreakdownText(
    countId,
    available
      ? formatRecordCount(count, label)
      : "Not enough records"
  );

  return available;
}


function renderAssessmentScores(scores) {
  const available = scores && typeof scores === "object";

  const stressAvailable = renderScoreCard(
    scores?.stress,
    "breakdown-stress-average",
    "breakdown-stress-high",
    "high"
  );

  const anxietyAvailable = renderScoreCard(
    scores?.anxiety,
    "breakdown-anxiety-average",
    "breakdown-anxiety-high",
    "high"
  );

  setBreakdownVisibility(
    "assessment-stress-empty",
    !stressAvailable && !anxietyAvailable
  );


  const sleepAvailable = renderScoreCard(
    scores?.sleep,
    "breakdown-sleep-average",
    "breakdown-sleep-low",
    "low"
  );

  const energyAvailable = renderScoreCard(
    scores?.energy,
    "breakdown-energy-average",
    "breakdown-energy-low",
    "low"
  );

  const motivationAvailable = renderScoreCard(
    scores?.motivation,
    "breakdown-motivation-average",
    "breakdown-motivation-low",
    "low"
  );

  setBreakdownVisibility(
    "assessment-daily-empty",
    !sleepAvailable && !energyAvailable && !motivationAvailable
  );

  if (!available) {
    console.warn("Score breakdown is unavailable.");
  }
}


/* ==========================================================================
   VISUAL BREAKDOWN — EMOTION DISTRIBUTION
   ========================================================================== */

function renderAssessmentEmotionChart(emotions) {
  const count = Number(emotions?.records_count || 0);

  setBreakdownText(
    "breakdown-emotion-count",
    formatRecordCount(count)
  );

  const distribution = Array.isArray(emotions?.distribution)
    ? emotions.distribution
    : [];

  const validItems = distribution.filter(item =>
    item &&
    item.label !== undefined &&
    Number(item.count) > 0
  );

  const available =
    emotions?.available === true &&
    count > 0 &&
    validItems.length > 0;

  showChartEmptyState(
    "assessment-emotion-chart",
    "assessment-emotion-empty",
    available
  );

  if (!available) {
    destroyAssessmentChart("assessment-emotion-chart");
    return;
  }

  createAssessmentChart("assessment-emotion-chart", {
    type: "bar",

    data: {
      labels: validItems.map(item => item.label),

      datasets: [{
        label: "Emotion records",

        data: validItems.map(item => Number(item.count)),

        backgroundColor: "#85A98F",
        borderRadius: 7,
        maxBarThickness: 42
      }]
    },

    options: {
      responsive: true,
      maintainAspectRatio: false,

      plugins: {
        legend: { display: false }
      },

      scales: {
        y: {
          beginAtZero: true,

          ticks: {
            precision: 0,
            color: "#53665D"
          }
        },

        x: {
          ticks: {
            color: "#53665D"
          },

          grid: {
            display: false
          }
        }
      }
    }
  });
}


/* ==========================================================================
   VISUAL BREAKDOWN — SENTIMENT CHARTS
   ========================================================================== */

function renderSentimentChart(
  source,
  canvasId,
  emptyId,
  countId
) {
  const count = Number(source?.records_count || 0);

  setBreakdownText(
    countId,
    formatRecordCount(count, "analysed")
  );

  const distribution = source?.distribution || {};

  const labels = ["Positive", "Neutral", "Negative"];

  const values = [
    Number(distribution.positive || 0),
    Number(distribution.neutral || 0),
    Number(distribution.negative || 0)
  ];

  const total = values.reduce((sum, value) => sum + value, 0);

  const available =
    source?.available === true &&
    count > 0 &&
    total > 0;

  showChartEmptyState(canvasId, emptyId, available);

  if (!available) {
    destroyAssessmentChart(canvasId);
    return;
  }

  createAssessmentChart(canvasId, {
    type: "bar",

    data: {
      labels: labels,

      datasets: [{
        label: "Analysed records",

        data: values,

        backgroundColor: [
          "#77A88A",
          "#D6BD76",
          "#C98282"
        ],

        borderRadius: 7,
        maxBarThickness: 48
      }]
    },

    options: {
      responsive: true,
      maintainAspectRatio: false,

      plugins: {
        legend: { display: false },

        tooltip: {
          callbacks: {
            label(context) {
              const percentage =
                source.percentages?.[
                  context.label.toLowerCase()
                ];

              const percentageText =
                Number.isFinite(Number(percentage))
                  ? ` (${Number(percentage).toFixed(1)}%)`
                  : "";

              return `${context.raw} records${percentageText}`;
            }
          }
        }
      },

      scales: {
        y: {
          beginAtZero: true,

          ticks: {
            precision: 0,
            color: "#53665D"
          }
        },

        x: {
          ticks: {
            color: "#53665D"
          },

          grid: {
            display: false
          }
        }
      }
    }
  });
}


/* ==========================================================================
   VISUAL BREAKDOWN — MAIN RENDERER
   ========================================================================== */

function renderVisualBreakdown(breakdown) {
  if (!breakdown || typeof breakdown !== "object") {
    console.warn("Assessment visual breakdown is missing.");

    renderAssessmentMoodChart({});
    renderAssessmentScores({});
    renderAssessmentEmotionChart({});

    renderSentimentChart(
      {},
      "assessment-journal-chart",
      "assessment-journal-empty",
      "breakdown-journal-count"
    );

    renderSentimentChart(
      {},
      "assessment-chat-chart",
      "assessment-chat-empty",
      "breakdown-chat-count"
    );

    return;
  }

  renderAssessmentMoodChart(breakdown.mood);

  renderAssessmentScores(breakdown.scores);

  renderAssessmentEmotionChart(breakdown.emotions);

  const sentiment = breakdown.sentiment || {};

  if (sentiment.consent_enabled !== true) {
    renderSentimentChart(
      {},
      "assessment-journal-chart",
      "assessment-journal-empty",
      "breakdown-journal-count"
    );

    renderSentimentChart(
      {},
      "assessment-chat-chart",
      "assessment-chat-empty",
      "breakdown-chat-count"
    );

    setText(
      "#assessment-journal-empty",
      "Text analysis is disabled. Enable wellbeing analysis in settings to include journal sentiment."
    );

    setText(
      "#assessment-chat-empty",
      "Text analysis is disabled. Enable wellbeing analysis in settings to include chat sentiment."
    );

    return;
  }

  renderSentimentChart(
    sentiment.journal,
    "assessment-journal-chart",
    "assessment-journal-empty",
    "breakdown-journal-count"
  );

  renderSentimentChart(
    sentiment.chat,
    "assessment-chat-chart",
    "assessment-chat-empty",
    "breakdown-chat-count"
  );
}


/* ==========================================================================
   RENDER COMPLETE ASSESSMENT
   ========================================================================== */

function renderRiskAssessment(response) {
  const resultContainer =
    document.getElementById("assessment-result");

  if (!resultContainer) return;

  const risk = response.risk_analysis || {};

  const riskLevel =
    risk.risk_level || "insufficient_data";

  const factors =
    risk.contributing_factors ||
    response.findings ||
    [];

  const recommendations =
    response.recommendations || [];

  const explanation =
    risk.explanation ||
    response.summary ||
    "Your wellbeing overview is ready.";

  const createdAt =
    response.created_at || risk.created_at;

  // Current API serializer uses a nested period object.
  const period =
    response.period || {};

  const periodStart =
    period.start_date || null;

  const periodEnd =
    period.end_date || null;


  // Assessment heading.

  setText(
    "#assessment-risk-level",
    formatRiskLevel(riskLevel)
  );

  updateWellbeingMeter(riskLevel);


  // Assessment date.

  const dateElement =
    document.getElementById("assessment-date");

  if (dateElement) {
    const parsedDate = createdAt
      ? new Date(createdAt)
      : null;

    const formattedDate =
      parsedDate && !Number.isNaN(parsedDate.getTime())
        ? parsedDate.toLocaleString()
        : "Date unavailable";

    const periodText =
      periodStart && periodEnd
        ? ` | Period analysed: ${periodStart} to ${periodEnd}`
        : "";

    dateElement.textContent =
      `Generated on ${formattedDate}${periodText}`;
  }


  // Explanation.

  setText(
    "#assessment-explanation",
    explanation
  );


  // Findings.

  appendAssessmentItems(
    document.getElementById("assessment-factors"),
    factors,
    "No specific contributing patterns were identified in the available records."
  );


  // Recommendations.

  appendAssessmentItems(
    document.getElementById("assessment-recommendations"),
    recommendations,
    "Keep checking in with yourself. Recording your mood regularly can help you notice changes over time."
  );


// Stored risk history.
const riskHistory = response.signals?.risk_history || {};
const riskDistribution = riskHistory.risk_distribution || {};
const sourceDistribution = riskHistory.source_distribution || {};

const riskHistoryElement = document.getElementById(
  "assessment-risk-history"
);

if (riskHistoryElement) {
  riskHistoryElement.textContent =
    `Total records: ${riskHistory.total_records || 0} | ` +
    `Chat: ${sourceDistribution.chat || 0} | ` +
    `Journal: ${sourceDistribution.journal || 0} | ` +
    `High-risk: ${riskDistribution.high || 0} | ` +
    `Elevated-indicator records: ${riskHistory.elevated_records || 0} | ` +
    `Moderate-risk: ${riskDistribution.moderate || 0} | ` +
    `Low-risk: ${riskDistribution.low || 0}`;
}


// Detected signals - human-readable descriptions.
const signalDescriptions = {
  distress_emotions_frequently_detected:
    "Distress-related emotions were detected frequently in recorded interactions.",

  stored_high_distress_risk:
    "High-risk indicators were found in stored chat and journal analyses.",

  stored_elevated_distress_risk:
    "Elevated distress indicators were found in stored records."
};

const detectedSignals = (risk.detected_signals || []).map(
  signal => signalDescriptions[signal] || signal.replaceAll("_", " ")
);

appendAssessmentItems(
  document.getElementById("assessment-detected-signals"),
  detectedSignals,
  "No specific signals were identified."
);




// Safety indicators - grouped human-readable descriptions.
const safetyFlagDescriptions = {
  elevated_distress_emotion_pattern:
    "A recurring pattern of distress-related emotions was identified.",

  "frequent_high_distress_emotion:anger":
    "Anger appeared frequently among high-distress emotions.",

  "frequent_high_distress_emotion:sadness":
    "Sadness appeared frequently among high-distress emotions.",

  "high_distress_emotion:nervousness":
    "Nervousness was identified as a high-distress emotion.",

  elevated_distress_risk:
    "Elevated distress indicators were recorded.",

  high_confidence_distress_signal:
    "One or more distress-related emotion signals had high model confidence.",

  "high_distress_emotion:sadness":
    "Sadness was identified as a high-distress emotion.",

  "high_distress_emotion:fear":
    "Fear was identified as a high-distress emotion.",

  multiple_distress_emotions_detected:
    "Multiple distress-related emotions were detected together."
};

const safetyFlags = risk.safety_flags || [];

const safetyGroups = [
  {
    title: "Emotion Patterns",
    flags: [
      "elevated_distress_emotion_pattern",
      "multiple_distress_emotions_detected"
    ]
  },
  {
    title: "Individual Distress Indicators",
    flags: [
      "frequent_high_distress_emotion:anger",
      "frequent_high_distress_emotion:sadness",
      "high_distress_emotion:nervousness",
      "high_distress_emotion:sadness",
      "high_distress_emotion:fear"
    ]
  },
  {
    title: "Risk Indicators",
    flags: [
      "elevated_distress_risk"
    ]
  },
  {
    title: "Model Confidence",
    flags: [
      "high_confidence_distress_signal"
    ]
  }
];

const safetyContainer = document.getElementById(
  "assessment-safety-flags"
);

if (safetyContainer) {
  safetyContainer.replaceChildren();

  const heading = document.createElement("div");
  heading.className = "safety-indicator-groups";

  safetyGroups.forEach(group => {
    const matchedFlags = group.flags.filter(
      flag => safetyFlags.includes(flag)
    );

    if (matchedFlags.length === 0) return;

    const section = document.createElement("div");
    section.className = "safety-indicator-group";

    const title = document.createElement("h6");
    title.textContent = group.title;
    section.appendChild(title);

    const list = document.createElement("ul");

    matchedFlags.forEach(flag => {
      const item = document.createElement("li");
      item.textContent =
        safetyFlagDescriptions[flag] || flag.replaceAll("_", " ");
      list.appendChild(item);
    });

    section.appendChild(list);
    heading.appendChild(section);
  });

  safetyContainer.appendChild(heading);

  if (safetyFlags.length === 0) {
    safetyContainer.textContent =
      "No safety indicators were recorded.";
  }
}



// Data source coverage - clear labels and accurate record counts.
const sourceCoverage =
  risk.source_coverage || response.source_coverage || {};

const sourceLabels = {
  mood: "Mood check-ins",
  emotion: "Emotion analysis",
  journal: "Journal entries",
  chat: "Chat messages",
  sentiment: "Sentiment analyses",
  risk_history: "Stored risk history"
};

const coverageItems = Object.entries(sourceCoverage).map(
  ([source, details]) => {
    const label = sourceLabels[source] || source.replaceAll("_", " ");

    const available = details.available
      ? "Available"
      : "Not available";

    const recordCount =
      details.records ?? details.records_analyzed ?? 0;

    return `${label}: ${available} (${recordCount} records)`;
  }
);

appendAssessmentItems(
  document.getElementById("assessment-source-coverage"),
  coverageItems,
  "No source coverage information available."
);

  appendAssessmentItems(
    document.getElementById("assessment-source-coverage"),
    coverageItems,
    "No source coverage information available."
  );



  // Visual breakdown.

  renderVisualBreakdown(
    response.visual_breakdown || {}
  );


  // Hide technical data coverage if present.

  const coverageContainer =
    document.getElementById("assessment-data-coverage");

  if (coverageContainer) {
    const coveragePanel =
      coverageContainer.closest(".risk-result-panel");

    if (coveragePanel) {
      coveragePanel.hidden = true;
    }
  }


  // Display result.

  resultContainer.hidden = false;

  resultContainer.scrollIntoView({
    behavior: "smooth",
    block: "nearest"
  });
}


/* ==========================================================================
   GENERATE ASSESSMENT THROUGH BACKEND API
   ========================================================================== */

async function generateRiskAssessment() {
  const button =
    document.getElementById("generate-assessment-btn");

  const resultContainer =
    document.getElementById("assessment-result");

  if (!button || !resultContainer) return;

  try {
    button.disabled = true;
    button.textContent = "Analysing...";

    resultContainer.hidden = true;

    setAssessmentStatus(
      "Reviewing your available mood, emotion and journal records..."
    );

    const response =
      await Api.createRiskAssessment();

    if (
      !response ||
      !response.risk_analysis
    ) {
      throw new Error(
        "The server returned an unexpected assessment response."
      );
    }

    renderRiskAssessment(response);

    setAssessmentStatus(
      "Your wellbeing assessment is ready.",
      "success"
    );

  } catch (error) {
    console.error("Risk assessment failed:", error);

    setAssessmentStatus(
      error.message || "Unable to generate your assessment.",
      "error"
    );

  } finally {
    button.disabled = false;
    button.textContent = "Generate assessment";
  }
}
