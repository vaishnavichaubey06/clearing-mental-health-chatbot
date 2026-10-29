/* ==========================================================================
   Clearing — journal.js
   ========================================================================== */

let journalEntriesCache = [];
let editingEntryId = null;
let activeEntryId = null;

document.addEventListener("DOMContentLoaded", async () => {
  const user = await App.initShell("Journal");
  if (!user) return;

  buildMoodSelector();
  await loadEntries();
  renderEntries(journalEntriesCache);
  bindEditor();
  bindModal();

  Utils.qs("#journal-search").addEventListener(
    "input",
    Utils.debounce((event) => {
      const term = event.target.value.trim().toLowerCase();
      const filtered = term
        ? journalEntriesCache.filter((e) => e.body.toLowerCase().includes(term))
        : journalEntriesCache;
      renderEntries(filtered, term);
    }, 200)
  );
});

async function loadEntries() {
  journalEntriesCache = await Api.getJournalEntries();
}

function buildMoodSelector() {
  const wrap = Utils.qs("#journal-mood-selector");
  Utils.MOODS.forEach((mood) => {
    const option = Utils.el("button", { type: "button", class: "mood-option", "data-mood-id": mood.id, title: mood.label }, Utils.el("span", { class: "mood-emoji" }, mood.emoji));
    option.addEventListener("click", () => {
      Utils.qsa(".mood-option", wrap).forEach((o) => o.classList.toggle("selected", o === option));
    });
    wrap.appendChild(option);
  });
}

/* ---------- List rendering ---------- */
function renderEntries(entries, searchTerm) {
  const wrap = Utils.qs("#journal-entries-wrap");
  wrap.innerHTML = "";

  if (!journalEntriesCache.length) {
    wrap.appendChild(
      Utils.el("div", { class: "state-block" }, [
        Utils.el("h4", {}, "No journal entries yet"),
        Utils.el("p", {}, "Whenever you're ready, write a few lines above — even a short entry counts."),
      ])
    );
    return;
  }

  if (!entries.length) {
    wrap.appendChild(
      Utils.el("div", { class: "state-block" }, [
        Utils.el("h4", {}, "No entries match your search"),
        Utils.el("p", {}, searchTerm ? `Nothing found for "${searchTerm}".` : "Try a different search term."),
      ])
    );
    return;
  }

  const grid = Utils.el("div", { class: "journal-entries-grid" });
  entries.forEach((entry) => {
    const mood = Utils.moodById(entry.moodId);
    const card = Utils.el("div", { class: "card card-tight journal-card" }, [
      Utils.el("div", { class: "journal-card-meta" }, `${Utils.relativeDay(entry.date)}${mood ? " · " + mood.emoji + " " + mood.label : ""}`),
      Utils.el("p", { class: "journal-card-preview" }, entry.body),
    ]);
    card.addEventListener("click", () => openEntryModal(entry.id));
    grid.appendChild(card);
  });
  wrap.appendChild(grid);
}

/* ---------- Editor (create / edit) ---------- */
function bindEditor() {
  Utils.qs("#save-entry-btn").addEventListener("click", handleSaveEntry);
  Utils.qs("#cancel-edit-btn").addEventListener("click", resetEditor);
}

function resetEditor() {
  editingEntryId = null;
  Utils.qs("#journal-body").value = "";
  Utils.qsa(".mood-option", Utils.qs("#journal-mood-selector")).forEach((o) => o.classList.remove("selected"));
  Utils.qs("#save-entry-btn").textContent = "Save Entry";
  Utils.qs("#cancel-edit-btn").style.display = "none";
}

async function handleSaveEntry() {
  const body = Utils.qs("#journal-body").value.trim();
  if (!body) {
    Utils.toast("Write something before saving.", "error");
    return;
  }
  const selected = Utils.qs(".mood-option.selected", Utils.qs("#journal-mood-selector"));
  const moodId = selected ? selected.dataset.moodId : null;

  await Api.saveJournalEntry({
    id: editingEntryId,
    date: editingEntryId ? journalEntriesCache.find((e) => e.id === editingEntryId).date : Utils.isoDate(),
    moodId,
    body,
  });
  Utils.toast(editingEntryId ? "Entry updated." : "Entry saved.");
  resetEditor();
  await loadEntries();
  renderEntries(journalEntriesCache);
}

function loadEntryIntoEditor(entry) {
  editingEntryId = entry.id;
  Utils.qs("#journal-body").value = entry.body;
  Utils.qsa(".mood-option", Utils.qs("#journal-mood-selector")).forEach((o) => o.classList.toggle("selected", o.dataset.moodId === entry.moodId));
  Utils.qs("#save-entry-btn").textContent = "Update Entry";
  Utils.qs("#cancel-edit-btn").style.display = "inline-flex";
  Utils.qs("#editor-card").scrollIntoView({ behavior: "smooth", block: "start" });
}

/* ---------- Read / expand modal ---------- */
function bindModal() {
  const overlay = Utils.qs("#entry-modal-overlay");
  Utils.qs("#close-entry-modal").addEventListener("click", closeEntryModal);
  overlay.addEventListener("click", (event) => {
    if (event.target === overlay) closeEntryModal();
  });
  Utils.qs("#edit-entry-btn").addEventListener("click", () => {
    const entry = journalEntriesCache.find((e) => e.id === activeEntryId);
    closeEntryModal();
    loadEntryIntoEditor(entry);
  });
  Utils.qs("#delete-entry-btn").addEventListener("click", handleDeleteEntry);
}

function openEntryModal(entryId) {
  activeEntryId = entryId;
  const entry = journalEntriesCache.find((e) => e.id === entryId);
  const mood = Utils.moodById(entry.moodId);

  Utils.qs("#entry-modal-date").textContent = Utils.friendlyDate(entry.date);
  const moodBadge = Utils.qs("#entry-modal-mood");
  moodBadge.textContent = mood ? `${mood.emoji} ${mood.label}` : "";
  moodBadge.style.display = mood ? "inline-flex" : "none";
  Utils.qs("#entry-modal-body").textContent = entry.body;
  Utils.qs("#entry-modal-overlay").style.display = "flex";
}

function closeEntryModal() {
  Utils.qs("#entry-modal-overlay").style.display = "none";
  activeEntryId = null;
}

async function handleDeleteEntry() {
  if (!window.confirm("Delete this journal entry? This can't be undone.")) return;
  await Api.deleteJournalEntry(activeEntryId);
  Utils.toast("Entry deleted.");
  closeEntryModal();
  await loadEntries();
  renderEntries(journalEntriesCache);
}
