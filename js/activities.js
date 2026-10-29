/* ==========================================================================
   Clearing — activities.js
   ========================================================================== */

document.addEventListener("DOMContentLoaded", async () => {
  const user = await App.initShell("Small Steps");
  if (!user) return;

  populateSuggestions();
  await refreshActivities();

  Utils.qs("#add-activity-btn").addEventListener("click", handleAddActivity);
  Utils.qs("#new-activity-input").addEventListener("keydown", (event) => {
    if (event.key === "Enter") handleAddActivity();
  });
});

function populateSuggestions() {
  const list = Utils.qs("#activity-suggestions");
  MockData.activityLibrary().forEach((label) => list.appendChild(Utils.el("option", { value: label })));
}

async function refreshActivities() {
  const activities = await Api.getActivities();
  const today = Utils.isoDate();
  const todays = activities.filter((a) => a.date === today && !a.completed);
  const completed = activities.filter((a) => a.completed);

  renderList(Utils.qs("#today-activities"), todays, "No Small Steps for today yet. Add one above whenever you're ready.");
  renderList(Utils.qs("#completed-activities"), completed, "Nothing completed yet — that's alright.");
}

function renderList(wrap, activities, emptyText) {
  wrap.innerHTML = "";
  if (!activities.length) {
    wrap.appendChild(Utils.el("p", { style: "font-size: var(--text-sm); margin:0;" }, emptyText));
    return;
  }
  activities.forEach((activity) => {
    const row = Utils.el("div", { class: `task-row ${activity.completed ? "completed" : ""}` }, [
      Utils.el("button", { class: "task-check", "aria-label": "Toggle complete" }, activity.completed ? "✓" : ""),
      Utils.el("span", { class: "task-label" }, activity.label + (activity.recurring ? " · repeats daily" : "")),
      Utils.el("button", { class: "btn-icon", "aria-label": "Delete activity" }, "✕"),
    ]);
    row.querySelector(".task-check").addEventListener("click", async () => {
      await Api.toggleActivity(activity.id);
      refreshActivities();
    });
    row.querySelector("button[aria-label='Delete activity']").addEventListener("click", async () => {
      await Api.deleteActivity(activity.id);
      Utils.toast("Removed.");
      refreshActivities();
    });
    wrap.appendChild(row);
  });
}

async function handleAddActivity() {
  const input = Utils.qs("#new-activity-input");
  const label = input.value.trim();
  if (!label) {
    Utils.toast("Add a short description first.", "error");
    return;
  }
  const recurring = Utils.qs("#new-activity-recurring").checked;
  await Api.addActivity(label, recurring);
  input.value = "";
  Utils.qs("#new-activity-recurring").checked = false;
  Utils.toast("Added to today's Small Steps.");
  refreshActivities();
}
