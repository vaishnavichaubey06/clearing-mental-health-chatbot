
/* ==========================================================================
   Clearing — dashboard.js
   ========================================================================== */

const MOOD_VALUE = {
  great: 5,
  good: 4,
  okay: 3,
  low: 2,
  "very-low": 1,
  verylow: 1
};

document.addEventListener("DOMContentLoaded", async () => {
  const user = await App.initShell("Home");
  if (!user) return;

  // Greeting: only one greeting phrase and one user name.
  const now = new Date();
  const hour = now.getHours();

  const greetingTime =
    hour < 12 ? "Good morning," :
    hour < 17 ? "Good afternoon," :
    "Good evening,";

  const timeElement = Utils.qs("#greeting-time");
  const nameElement = Utils.qs("#greeting");

  if (timeElement) timeElement.textContent = greetingTime;
  if (nameElement) {
    nameElement.textContent = user.name || "there";
  }

  // Profile initial
  const initialElement = Utils.qs("#nav-user-initial");
  if (initialElement) {
    initialElement.textContent =
      (user.name || "U").trim().charAt(0).toUpperCase();
  }

  // Current date
  const dateElement = Utils.qs("#current-date");
  if (dateElement) {
    dateElement.textContent = now.toLocaleDateString("en-IN", {
      day: "numeric",
      month: "short",
      year: "numeric"
    });
  }

  await Promise.all([
    renderMoodCheckIn(),
    renderContinueChat(),
    renderTodaysSteps(),
    renderMoodStats(),
    renderJournalPreview()
  ]);

  const addButton = Utils.qs("#quick-add-activity-button");
  if (addButton) {
    addButton.addEventListener("click", handleQuickAdd);
  }
});


/* ---------- Mood check-in ---------- */

async function renderMoodCheckIn() {
  const wrap = Utils.qs("#mood-selector");
  const today = Utils.isoDate();

  const history = await Api.getMoodHistory();
  const todaysEntry = history.find((m) => m.date === today);

  wrap.innerHTML = "";

  Utils.MOODS.forEach((mood) => {
    const selected = todaysEntry?.moodId === mood.id;

    const option = Utils.el(
      "button",
      {
        type: "button",
        class: `mood-option ${selected ? "selected" : ""}`,
        "data-mood-id": mood.id
      },
      [
        Utils.el("span", { class: "mood-emoji" }, mood.emoji),
        mood.label
      ]
    );

    option.addEventListener("click", () => selectMood(mood.id));
    wrap.appendChild(option);
  });

  if (todaysEntry) {
    Utils.qs("#mood-saved-note").style.display = "block";

    if (todaysEntry.note) {
      Utils.qs("#mood-note-wrap").style.display = "block";
      Utils.qs("#mood-note").value = todaysEntry.note;
    }
  }
}


async function selectMood(moodId) {
  Utils.qsa(".mood-option", Utils.qs("#mood-selector"))
    .forEach((btn) => {
      btn.classList.toggle(
        "selected",
        btn.dataset.moodId === moodId
      );
    });

  Utils.qs("#mood-note-wrap").style.display = "block";

  const note = Utils.qs("#mood-note").value;

  try {
    await Api.saveMood({
      date: Utils.isoDate(),
      moodId,
      note
    });

    Utils.qs("#mood-saved-note").textContent =
      "Your check-in has been saved.";

    Utils.qs("#mood-saved-note").style.display = "block";

    Utils.toast("Mood saved.");
    await renderMoodStats();

  } catch (err) {
    Utils.toast(err.message, "error");
  }
}


/* ---------- Continue conversation ---------- */

async function renderContinueChat() {
  const wrap = Utils.qs("#continue-chat-content");
  if (!wrap) return;

  const conversations = await Api.getConversations();
  wrap.innerHTML = "";

  if (!conversations.length) {
    wrap.appendChild(
      Utils.el("p", { class: "journal-card-preview" },
        "You haven't started a conversation yet."
      )
    );
    return;
  }

  const latest = conversations[0];
  const lastMessage =
    latest.messages?.[latest.messages.length - 1];

  const previewText = lastMessage?.text
    ? lastMessage.text.replace(/\s+/g, " ").trim()
    : "Continue your conversation whenever you're ready.";

  const shortPreview = previewText.length > 140
    ? previewText.slice(0, 140).trimEnd() + "…"
    : previewText;

  wrap.appendChild(
    Utils.el(
      "p",
      {
        class: "journal-card-preview",
        style: "margin-top:12px; overflow-wrap:anywhere;"
      },
      shortPreview
    )
  );
}


/* ---------- Today's Small Steps ---------- */

async function renderTodaysSteps() {
  const wrap = Utils.qs("#dashboard-activities-content");
  if (!wrap) return;

  const activities = await Api.getActivities();
  const today = Utils.isoDate();

  const todays = activities.filter((a) => a.date === today);

  wrap.innerHTML = "";

  if (!todays.length) {
    wrap.appendChild(
      Utils.el(
        "p",
        { class: "journal-card-preview" },
        "No Small Steps added for today yet. You can add one whenever you're ready."
      )
    );
    return;
  }

  todays.forEach((activity) => {
    const row = Utils.el(
      "div",
      {
        class: `task-row ${activity.completed ? "completed" : ""}`
      },
      [
        Utils.el(
          "button",
          {
            type: "button",
            class: "task-check",
            "aria-label": "Toggle complete"
          },
          activity.completed ? "✓" : ""
        ),
        Utils.el(
          "span",
          { class: "task-label" },
          activity.label
        )
      ]
    );

    row.querySelector(".task-check")
      .addEventListener("click", async () => {
        try {
          await Api.toggleActivity(activity.id);
          await renderTodaysSteps();
        } catch (err) {
          Utils.toast(err.message, "error");
        }
      });

    wrap.appendChild(row);
  });
}


async function handleQuickAdd() {
  const label = window.prompt(
    "What's a small step you'd like to take today?"
  );

  if (!label || !label.trim()) return;

  try {
    await Api.addActivity(label.trim(), false);
    Utils.toast("Added to today's Small Steps.");
    await renderTodaysSteps();
  } catch (err) {
    Utils.toast(err.message, "error");
  }
}


/* ---------- Mood statistics and chart ---------- */

let miniChart;

async function renderMoodStats() {
  const insights = await Api.getInsights();

  Utils.qs("#stat-checkins").textContent =
    insights.checkInsLast7Days;

  Utils.qs("#stat-total").textContent =
    insights.totalMoodEntries;

  const last7 = [...Array(7)].map((_, i) =>
    Utils.daysAgo(6 - i)
  );

  const history = await Api.getMoodHistory();

  const values = last7.map((date) => {
    const entry = history.find((m) => m.date === date);
    return entry ? MOOD_VALUE[entry.moodId] ?? null : null;
  });

  const canvas = Utils.qs("#mood-mini-chart");
  if (!canvas) return;

  if (typeof Chart === "undefined") {
    console.warn("Chart.js is not loaded.");
    return;
  }

  if (miniChart) miniChart.destroy();

  miniChart = new Chart(canvas, {
    type: "line",
    data: {
      labels: last7.map((d) =>
        Utils.friendlyDate(d).slice(0, 6)
      ),
      datasets: [{
        label: "Mood",
        data: values,
        borderColor: "#173d32",
        backgroundColor: "rgba(169, 184, 161, 0.22)",
        spanGaps: true,
        tension: 0.35,
        fill: true,
        pointRadius: 3,
        pointBackgroundColor: "#173d32"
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
          min: 1,
          max: 5,
          ticks: { display: false },
          grid: {
            color: "rgba(23, 61, 50, 0.10)"
          }
        },
        x: {
          ticks: {
            color: "#6C7C79",
            font: { size: 10 }
          },
          grid: { display: false }
        }
      }
    }
  });
}


/* ---------- Journal preview ---------- */

async function renderJournalPreview() {
  const wrap = Utils.qs("#journal-preview");
  const entries = await Api.getJournalEntries();

  wrap.innerHTML = "";

  if (!entries.length) {
    wrap.appendChild(
      Utils.el(
        "p",
        { class: "journal-card-preview" },
        "No journal entries yet. Writing even a few lines can help."
      )
    );
    return;
  }

  const latest = entries[0];
  const mood = Utils.moodById(latest.moodId);

  const preview = latest.body || "";

  const shortPreview = preview.length > 350
    ? preview.slice(0, 350).trimEnd() + "…"
    : preview;

  wrap.appendChild(
    Utils.el(
      "a",
      {
        href: "journal.html",
        class: "journal-card",
        style: "display:block; color:inherit;"
      },
      [
        Utils.el(
          "div",
          { class: "journal-card-meta" },
          `${Utils.relativeDay(latest.date)}${
            mood ? " · " + mood.emoji + " " + mood.label : ""
          }`
        ),
        Utils.el(
          "p",
          { class: "journal-card-preview", style: "margin:0;" },
          shortPreview
        ),
        Utils.el(
          "span",
          { class: "text-link" },
          "Read journal entry →"
        )
      ]
    )
  );
}
