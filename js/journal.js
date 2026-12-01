
/* ==========================================================================
   Clearing — Journal
   ========================================================================== */

let journalEntriesCache = [];
let journalEmotionsCache = [];
let editingEntryId = null;
let activeEntryId = null;

document.addEventListener("DOMContentLoaded", async () => {
  try {
    const user = await App.initShell("Journal");
    if (!user) return;

    buildMoodSelector();
    bindEditor();
    bindModal();
    bindSearch();

    await loadEntries();
    renderEntries(journalEntriesCache);
  } catch (error) {
    console.error("Journal initialization failed:", error);
    Utils.toast("Unable to load your journal. Please refresh the page.", "error");
  }
});

/* ---------- Data ---------- */

async function loadEntries() {
  const entries = await Api.getJournalEntries();
  journalEntriesCache = Array.isArray(entries) ? entries : [];

  try {
    const emotions = await Api.getJournalEmotions();
    journalEmotionsCache = Array.isArray(emotions) ? emotions : [];
  } catch (error) {
    console.warn("Unable to load journal emotions:", error);
    journalEmotionsCache = [];
  }
}

/* ---------- Mood selector ---------- */

function buildMoodSelector() {
  const wrap = Utils.qs("#journal-mood-selector");
  wrap.innerHTML = "";

  Utils.MOODS.forEach((mood) => {
    const option = Utils.el(
      "button",
      {
        type: "button",
        class: "mood-option",
        "data-mood-id": mood.id,
        title: mood.label,
        "aria-label": mood.label
      },
      [
        Utils.el("span", { class: "mood-emoji" }, mood.emoji),
        Utils.el("span", { class: "mood-label" }, mood.label)
      ]
    );

    option.addEventListener("click", () => {
      Utils.qsa(".mood-option", wrap).forEach((item) => {
        item.classList.toggle("selected", item === option);
        item.setAttribute("aria-pressed", item === option ? "true" : "false");
      });
    });

    option.setAttribute("aria-pressed", "false");
    wrap.appendChild(option);
  });
}

/* ---------- Search ---------- */

function bindSearch() {
  const search = Utils.qs("#journal-search");

  search.addEventListener(
    "input",
    Utils.debounce(() => {
      const term = search.value.trim().toLowerCase();

      const filtered = term
        ? journalEntriesCache.filter((entry) => {
            const body = (entry.body || "").toLowerCase();
            const mood = Utils.moodById(entry.moodId);
            const moodLabel = mood ? mood.label.toLowerCase() : "";

            return body.includes(term) || moodLabel.includes(term);
          })
        : journalEntriesCache;

      renderEntries(filtered, term);
    }, 200)
  );
}

/* ---------- Entry cards ---------- */

function renderEntries(entries, searchTerm = "") {
  const wrap = Utils.qs("#journal-entries-wrap");
  wrap.innerHTML = "";

  if (!journalEntriesCache.length) {
    wrap.appendChild(
      Utils.el("div", { class: "journal-empty-state" }, [
        Utils.el("div", { class: "journal-empty-icon" }, "✎"),
        Utils.el("h3", {}, "Your journal starts here"),
        Utils.el(
          "p",
          {},
          "Whenever you're ready, write a few lines above. Even a small reflection matters."
        )
      ])
    );
    return;
  }

  if (!entries.length) {
    wrap.appendChild(
      Utils.el("div", { class: "journal-empty-state" }, [
        Utils.el("div", { class: "journal-empty-icon" }, "⌕"),
        Utils.el("h3", {}, "No entries found"),
        Utils.el(
          "p",
          {},
          searchTerm
            ? `We couldn't find an entry matching "${searchTerm}".`
            : "Try a different search."
        )
      ])
    );
    return;
  }

  const sortedEntries = [...entries].sort((a, b) =>
    (b.date || "").localeCompare(a.date || "")
  );

  const grid = Utils.el("div", { class: "journal-entries-grid" });

  sortedEntries.forEach((entry) => {
    const mood = Utils.moodById(entry.moodId);

    const metaItems = [
      Utils.el("span", { class: "journal-entry-date" }, Utils.relativeDay(entry.date))
    ];

    if (mood) {
      metaItems.push(
        Utils.el("span", { class: "journal-entry-mood" }, [
          Utils.el("span", {}, mood.emoji),
          Utils.el("span", {}, mood.label)
        ])
      );
    }

    const preview = (entry.body || "").trim();

    const card = Utils.el("button", {
      type: "button",
      class: "journal-entry-card",
      "aria-label": `Read journal entry from ${Utils.friendlyDate(entry.date)}`
    }, [
      Utils.el("div", { class: "journal-entry-card-top" }, [
        Utils.el("div", { class: "journal-entry-meta" }, metaItems),
        Utils.el("span", { class: "journal-entry-arrow", "aria-hidden": "true" }, "↗")
      ]),
      Utils.el("p", { class: "journal-entry-preview" }, preview),
      Utils.el("span", { class: "journal-entry-read" }, "Read reflection")
    ]);

    card.addEventListener("click", () => openEntryModal(entry.id));
    grid.appendChild(card);
  });

  wrap.appendChild(grid);
}

/* ---------- Editor ---------- */

function bindEditor() {
  Utils.qs("#save-entry-btn").addEventListener("click", handleSaveEntry);
  Utils.qs("#cancel-edit-btn").addEventListener("click", resetEditor);
}

function resetEditor() {
  editingEntryId = null;

  Utils.qs("#journal-body").value = "";

  Utils.qsa(
    ".mood-option",
    Utils.qs("#journal-mood-selector")
  ).forEach((option) => {
    option.classList.remove("selected");
    option.setAttribute("aria-pressed", "false");
  });

  Utils.qs("#save-entry-btn").innerHTML = 'Save entry <span aria-hidden="true">→</span>';
  Utils.qs("#cancel-edit-btn").style.display = "none";
}

async function handleSaveEntry() {
  const body = Utils.qs("#journal-body").value.trim();

  if (!body) {
    Utils.toast("Write something before saving.", "error");
    Utils.qs("#journal-body").focus();
    return;
  }

  const selected = Utils.qs(
    ".mood-option.selected",
    Utils.qs("#journal-mood-selector")
  );

  const moodId = selected ? selected.dataset.moodId : null;

  const existingEntry = editingEntryId
    ? journalEntriesCache.find((entry) => entry.id === editingEntryId)
    : null;

  if (editingEntryId && !existingEntry) {
    Utils.toast("This entry could not be found. Please refresh and try again.", "error");
    resetEditor();
    return;
  }

  const saveButton = Utils.qs("#save-entry-btn");
  saveButton.disabled = true;
  saveButton.textContent = "Saving...";

  try {
    await Api.saveJournalEntry({
      id: editingEntryId,
      date: existingEntry ? existingEntry.date : Utils.isoDate(),
      moodId,
      body
    });

    Utils.toast(editingEntryId ? "Entry updated." : "Entry saved.");

    resetEditor();
    await loadEntries();

    const term = Utils.qs("#journal-search").value.trim().toLowerCase();
    const filtered = term
      ? journalEntriesCache.filter((entry) =>
          (entry.body || "").toLowerCase().includes(term)
        )
      : journalEntriesCache;

    renderEntries(filtered, term);
  } catch (error) {
    console.error("Journal save failed:", error);
    Utils.toast(error.message || "Unable to save your entry.", "error");
  } finally {
    saveButton.disabled = false;

    if (!editingEntryId) {
      saveButton.innerHTML = 'Save entry <span aria-hidden="true">→</span>';
    } else {
      saveButton.textContent = "Update Entry";
    }
  }
}

function loadEntryIntoEditor(entry) {
  if (!entry) return;

  editingEntryId = entry.id;
  Utils.qs("#journal-body").value = entry.body || "";

  Utils.qsa(
    ".mood-option",
    Utils.qs("#journal-mood-selector")
  ).forEach((option) => {
    const selected = option.dataset.moodId === entry.moodId;

    option.classList.toggle("selected", selected);
    option.setAttribute("aria-pressed", selected ? "true" : "false");
  });

  Utils.qs("#save-entry-btn").textContent = "Update Entry";
  Utils.qs("#cancel-edit-btn").style.display = "inline-flex";

  Utils.qs("#editor-card").scrollIntoView({
    behavior: "smooth",
    block: "start"
  });

  Utils.qs("#journal-body").focus();
}


/* ---------- Journal emotion display ---------- */

function renderJournalEmotion(entryId) {
  const modal = Utils.qs(".journal-reading-modal");

  if (!modal) return;

  let emotionElement = modal.querySelector("#entry-modal-emotion");

  if (!emotionElement) {
    emotionElement = Utils.el("div", {
      id: "entry-modal-emotion",
      class: "journal-entry-emotion"
    });

    const bodyElement = Utils.qs("#entry-modal-body");

    bodyElement.insertAdjacentElement("beforebegin", emotionElement);
  }

  const emotionRecord = journalEmotionsCache.find(
    record => String(record.entry_id) === String(entryId)
  );

  if (
    !emotionRecord ||
    !emotionRecord.emotion ||
    !Number.isFinite(Number(emotionRecord.confidence))
  ) {
    emotionElement.style.display = "none";
    return;
  }

  const emotionLabel =
    emotionRecord.emotion.charAt(0).toUpperCase() +
    emotionRecord.emotion.slice(1);

  const confidence =
    (Number(emotionRecord.confidence) * 100).toFixed(1);

  emotionElement.textContent =
    `AI Emotion Analysis: ${emotionLabel} (${confidence}% confidence)`;
    emotionElement.style.display = "block";
emotionElement.style.margin = "12px 0";
emotionElement.style.padding = "12px 16px";
emotionElement.style.borderRadius = "10px";
emotionElement.style.background = "rgba(128, 128, 128, 0.12)";
emotionElement.style.fontSize = "14px";
emotionElement.style.fontWeight = "500";

  emotionElement.style.display = "block";
}




/* ---------- Reading modal ---------- */

function bindModal() {
  const overlay = Utils.qs("#entry-modal-overlay");

  Utils.qs("#close-entry-modal").addEventListener("click", closeEntryModal);

  overlay.addEventListener("click", (event) => {
    if (event.target === overlay) closeEntryModal();
  });

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && overlay.style.display === "flex") {
      closeEntryModal();
    }
  });

  Utils.qs("#edit-entry-btn").addEventListener("click", () => {
    const entry = journalEntriesCache.find(
      (item) => item.id === activeEntryId
    );

    if (!entry) {
      closeEntryModal();
      return;
    }

    closeEntryModal();
    loadEntryIntoEditor(entry);
  });

  Utils.qs("#delete-entry-btn").addEventListener("click", handleDeleteEntry);
}

function openEntryModal(entryId) {
  const entry = journalEntriesCache.find(
    (item) => item.id === entryId
  );

  if (!entry) return;

  activeEntryId = entryId;

  const mood = Utils.moodById(entry.moodId);

  Utils.qs("#entry-modal-date").textContent =
    Utils.friendlyDate(entry.date);

  const moodBadge = Utils.qs("#entry-modal-mood");

  moodBadge.textContent = mood
    ? `${mood.emoji} ${mood.label}`
    : "";

  moodBadge.style.display = mood ? "inline-flex" : "none";

  Utils.qs("#entry-modal-body").textContent = entry.body || "";
  renderJournalEmotion(entryId);

  const overlay = Utils.qs("#entry-modal-overlay");
  overlay.style.display = "flex";

  document.body.classList.add("journal-modal-open");
  Utils.qs("#close-entry-modal").focus();
}

function closeEntryModal() {
  Utils.qs("#entry-modal-overlay").style.display = "none";
  document.body.classList.remove("journal-modal-open");
  activeEntryId = null;
}

/* ---------- Delete ---------- */

async function handleDeleteEntry() {
  if (!activeEntryId) return;

  const confirmed = window.confirm(
    "Delete this journal entry? This action cannot be undone."
  );

  if (!confirmed) return;

  const deleteButton = Utils.qs("#delete-entry-btn");
  deleteButton.disabled = true;
  deleteButton.textContent = "Deleting...";

  try {
    await Api.deleteJournalEntry(activeEntryId);

    Utils.toast("Entry deleted.");

    closeEntryModal();
    await loadEntries();

    const term = Utils.qs("#journal-search").value.trim().toLowerCase();
    const filtered = term
      ? journalEntriesCache.filter((entry) =>
          (entry.body || "").toLowerCase().includes(term)
        )
      : journalEntriesCache;

    renderEntries(filtered, term);
  } catch (error) {
    console.error("Journal delete failed:", error);
    Utils.toast(error.message || "Unable to delete this entry.", "error");
  } finally {
    deleteButton.disabled = false;
    deleteButton.textContent = "Delete entry";
  }
}
