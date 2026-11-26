
/* ==========================================================================
   Clearing — activities.js
   Small Steps — Backend-connected activity management
   ========================================================================== */

let activitiesCache = [];
let activityBusy = false;

document.addEventListener("DOMContentLoaded", async () => {
  try {
    const user = await App.initShell("Small Steps");
    if (!user) return;

    populateSuggestions();
    bindActivityEvents();
    await refreshActivities();

  } catch (error) {
    console.error("Small Steps initialization failed:", error);
    Utils.toast("Unable to load Small Steps. Please refresh.", "error");
  }
});

/* ---------- Suggestions ---------- */

function populateSuggestions() {
  const list = Utils.qs("#activity-suggestions");
  if (!list) return;

  list.replaceChildren();

  MockData.activityLibrary().forEach(label => {
    list.appendChild(
      Utils.el("option", { value: label })
    );
  });
}

/* ---------- Event bindings ---------- */

function bindActivityEvents() {
  const addButton = Utils.qs("#add-activity-btn");
  const input = Utils.qs("#new-activity-input");

  if (addButton) {
    addButton.addEventListener("click", handleAddActivity);
  }

  if (input) {
    input.addEventListener("keydown", event => {
      if (event.key === "Enter") {
        event.preventDefault();
        handleAddActivity();
      }
    });
  }
}

/* ---------- Load activities ---------- */

async function refreshActivities() {
  try {
    activitiesCache = await Api.getActivities();

    if (!Array.isArray(activitiesCache)) {
      throw new Error("Invalid activities response.");
    }

    renderActivities();

  } catch (error) {
    console.error("Activity loading failed:", error);
    Utils.toast("Unable to load activities.", "error");
    throw error;
  }
}

/* ---------- Render ---------- */

function renderActivities() {
  const today = Utils.isoDate();

  const todays = activitiesCache.filter(
    activity => activity.date === today && !activity.completed
  );

  const completed = activitiesCache.filter(
    activity => activity.completed
  );

  renderList(
    Utils.qs("#today-activities"),
    todays,
    "No Small Steps for today yet. Add one whenever you're ready."
  );

  renderList(
    Utils.qs("#completed-activities"),
    completed,
    "Nothing completed yet. That's alright."
  );
}

function renderList(wrap, activities, emptyText) {
  if (!wrap) return;

  wrap.replaceChildren();

  if (!activities.length) {
    wrap.appendChild(
      Utils.el("p", {
        style: "font-size:var(--text-sm);margin:0;"
      }, emptyText)
    );
    return;
  }

  activities.forEach(activity => {
    const row = Utils.el("div", {
      class: `task-row ${activity.completed ? "completed" : ""}`
    });

    const checkButton = Utils.el("button", {
      type: "button",
      class: "task-check",
      "aria-label": activity.completed
        ? "Mark incomplete"
        : "Mark complete",
      disabled: activityBusy
    }, activity.completed ? "✓" : "");

    const label = Utils.el("span", {
      class: "task-label"
    }, activity.label);

    if (activity.recurring) {
      label.appendChild(
        Utils.el("small", {
          style: "display:block;opacity:.7;"
        }, "Repeats daily")
      );
    }

    const deleteButton = Utils.el("button", {
      type: "button",
      class: "btn-icon",
      "aria-label": "Delete activity",
      disabled: activityBusy
    }, "×");

    checkButton.addEventListener("click", () =>
      handleToggleActivity(activity.id)
    );

    deleteButton.addEventListener("click", () =>
      handleDeleteActivity(activity.id)
    );

    row.append(checkButton, label, deleteButton);
    wrap.appendChild(row);
  });
}

/* ---------- Add activity ---------- */

async function handleAddActivity() {
  if (activityBusy) return;

  const input = Utils.qs("#new-activity-input");
  const recurringInput = Utils.qs("#new-activity-recurring");

  if (!input) return;

  const label = input.value.trim();

  if (!label) {
    Utils.toast("Add a short description first.", "error");
    return;
  }

  activityBusy = true;

  try {
    await Api.addActivity(
      label,
      recurringInput?.checked || false
    );

    input.value = "";

    if (recurringInput) {
      recurringInput.checked = false;
    }

    await refreshActivities();

    Utils.toast("Added to today's Small Steps.");

  } catch (error) {
    console.error("Adding activity failed:", error);
    Utils.toast(error.message || "Unable to add activity.", "error");

  } finally {
    activityBusy = false;
    renderActivities();
  }
}

/* ---------- Toggle completion ---------- */

async function handleToggleActivity(id) {
  if (activityBusy) return;

  activityBusy = true;

  try {
    await Api.toggleActivity(id);
    await refreshActivities();

  } catch (error) {
    console.error("Updating activity failed:", error);
    Utils.toast(error.message || "Unable to update activity.", "error");

  } finally {
    activityBusy = false;
    renderActivities();
  }
}

/* ---------- Delete activity ---------- */

async function handleDeleteActivity(id) {
  if (activityBusy) return;

  if (!window.confirm("Delete this Small Step?")) return;

  activityBusy = true;

  try {
    await Api.deleteActivity(id);
    await refreshActivities();

    Utils.toast("Activity removed.");

  } catch (error) {
    console.error("Deleting activity failed:", error);
    Utils.toast(error.message || "Unable to delete activity.", "error");

  } finally {
    activityBusy = false;
    renderActivities();
  }
}
