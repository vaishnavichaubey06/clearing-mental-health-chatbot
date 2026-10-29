/* ==========================================================================
   Clearing — insights.js
   Wording throughout stays descriptive ("you recorded...") rather than
   diagnostic ("your mental health is..."), per product safety guidelines.
   ========================================================================== */

const MOOD_VALUE = { great: 5, good: 4, okay: 3, low: 2, verylow: 1 };

document.addEventListener("DOMContentLoaded", async () => {
  const user = await App.initShell("Insights");
  if (!user) return;

  const [insights, moodHistory] = await Promise.all([Api.getInsights(), Api.getMoodHistory()]);

  Utils.qs("#stat-checkins").textContent = insights.checkInsLast7Days;
  Utils.qs("#stat-journal").textContent = insights.journalEntriesLast7Days;
  Utils.qs("#stat-steps").textContent = insights.activitiesCompletedLast7Days;

  renderReflection(insights);
  renderPatternChart(moodHistory);
  renderDistributionChart(insights.distribution);
  renderRecentCheckIns(moodHistory);
});

function renderReflection(insights) {
  const node = Utils.qs("#reflection-text");
  if (insights.checkInsLast7Days === 0) {
    node.textContent = "You haven't logged a mood check-in in the last 7 days. Checking in — even briefly — can make patterns easier to see over time.";
    return;
  }
  node.textContent = `You recorded a mood check-in on ${insights.checkInsLast7Days} of the last 7 days, and wrote ${insights.journalEntriesLast7Days} journal ${insights.journalEntriesLast7Days === 1 ? "entry" : "entries"} in that time.`;
}

function renderPatternChart(moodHistory) {
  const canvas = Utils.qs("#pattern-chart");
  if (!canvas || typeof Chart === "undefined") return;
  const dates = [...Array(14)].map((_, i) => Utils.daysAgo(13 - i));
  const values = dates.map((date) => {
    const entry = moodHistory.find(
        (m) => String(m.date).slice(0, 10) === date
    );

    return entry && MOOD_VALUE[entry.moodId] !== undefined
        ? MOOD_VALUE[entry.moodId]
        : null;
});
  new Chart(canvas, {
    type: "line",
    data: {
      labels: dates.map((d) => Utils.friendlyDate(d).slice(0, 6)),
      datasets: [{
        data: values, borderColor: "#35D6A5", backgroundColor: "rgba(53,214,165,0.1)",
        spanGaps: true, tension: 0.3, fill: true, pointRadius: 2,
      }],
    },
    options: {
      plugins: { legend: { display: false } },
      scales: {
        y: { min: 0, max: 5, ticks: { stepSize: 1, color: "#6C7C79" }, grid: { color: "#253034" } },
        x: { ticks: { color: "#6C7C79", maxTicksLimit: 7, font: { size: 10 } }, grid: { display: false } },
      },
    },
  });
}

function renderDistributionChart(distribution) {
  const canvas = Utils.qs("#distribution-chart");
  if (!canvas || typeof Chart === "undefined") return;
  new Chart(canvas, {
    type: "doughnut",
    data: {
      labels: Utils.MOODS.map((m) => m.label),
      datasets: [{
        data: Utils.MOODS.map((m) => Number(distribution?.[m.id] ?? 0)),
        backgroundColor: ["#4FCB9B", "#8FCB8A", "#D8C27E", "#D89B6E", "#C97D7D"],
        borderWidth: 0,
      }],
    },
    options: { plugins: { legend: { position: "bottom", labels: { color: "#9FB0AC", boxWidth: 10, font: { size: 11 } } } } },
  });
}

function renderRecentCheckIns(moodHistory) {
  const wrap = Utils.qs("#recent-checkins");
  const recent = [...moodHistory].sort((a, b) => (a.date < b.date ? 1 : -1)).slice(0, 6);
  wrap.innerHTML = "";

  if (!recent.length) {
    wrap.appendChild(Utils.el("p", { style: "font-size: var(--text-sm); margin:0;" }, "No check-ins recorded yet."));
    return;
  }
  recent.forEach((entry) => {
    const mood = Utils.moodById(entry.moodId);
    wrap.appendChild(
      Utils.el("div", { class: "task-row" }, [
        Utils.el("span", { class: "mood-emoji", style: "font-size:1.2rem;" }, mood.emoji),
        Utils.el("span", { class: "task-label" }, `${mood.label} — ${Utils.relativeDay(entry.date)}`),
        entry.note ? Utils.el("span", { style: "font-size: var(--text-xs); color: var(--text-tertiary);" }, entry.note) : "",
      ])
    );
  });
}
