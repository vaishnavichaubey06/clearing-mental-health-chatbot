/* ==========================================================================
   Clearing — api.js

   Every network call in the app goes through this file. No other JS file
   should call fetch() directly for chat/mood/journal/activity/insight data.
   That keeps the swap to a real backend a one-file change.

   ============================================================================
   BACKEND INTEGRATION: read this before wiring up the real API
   ============================================================================
   1. Set API_BASE_URL below to the real backend origin.
   2. Set USE_MOCK_DATA to false.
   3. Fill in each function's "REAL API CALL" branch — the shape of the
      request/response is written next to it as a comment. The actual
      backend contract (field names, auth headers, error format) will be
      confirmed by the backend team; see README.md → BACKEND INTEGRATION
      CHECKLIST for the full list of open questions.
   ========================================================================== */

const API_BASE_URL = "http://127.0.0.1:8000";
const USE_MOCK_DATA = true;
const USE_REAL_AUTH_AND_CHAT = true;
const MOCK_LATENCY_MS = 450;

/* ---------- Low-level request helper (used once USE_MOCK_DATA is false) ---------- */
async function apiRequest(endpoint, options = {}) {
  const token = Utils.storageGet("session")?.token;
  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(options.headers || {}),
    },
  });

  let body = null;
  try {
    body = await response.json();
  } catch (err) {
    /* empty body is fine for some endpoints */
  }

  if (!response.ok) {
    const message = body?.error?.message || body?.message || "Something went wrong. Please try again.";
    throw new Error(message);
  }
  return body;
}

function mockDelay(value) {
  return new Promise((resolve) => setTimeout(() => resolve(value), MOCK_LATENCY_MS));
}

const Api = (() => {

  /* ============================== AUTH ============================== */

  async function login(email, password) {
    if (USE_MOCK_DATA && !USE_REAL_AUTH_AND_CHAT) {
      const user = Utils.storageGet("user");
      if (!user || email.trim() === "") throw new Error("We couldn't find an account with that email.");
      if (password.length < 6) throw new Error("That password doesn't look right.");
      const session = { token: "mock-token", userId: user.id };
      Utils.storageSet("session", session);
      return mockDelay({ user, token: session.token });
    }
    // REAL API CALL
    // POST /api/auth/login  { email, password }
    // -> { user: {...}, token: "..." }
    const result = await apiRequest("/api/auth/login", {
  method: "POST",
  body: JSON.stringify({ email, password }),
});

Utils.storageSet("user", result.user);
Utils.storageSet("session", {
  token: result.token,
  userId: result.user.id,
});

return result;
  }

  async function signup(name, email, password) {
    if (USE_MOCK_DATA && !USE_REAL_AUTH_AND_CHAT) {
      const user = {
        id: Utils.uid("u"),
        name,
        email,
        avatarInitials: name.trim().charAt(0).toUpperCase() || "U",
        theme: "dark",
        notifications: { dailyCheckIn: true, weeklySummary: true },
        createdAt: Utils.isoDate(),
      };
      Utils.storageSet("user", user);
      Utils.storageSet("conversations", []);
      Utils.storageSet("moods", []);
      Utils.storageSet("journalEntries", []);
      Utils.storageSet("activities", []);
      const session = { token: "mock-token", userId: user.id };
      Utils.storageSet("session", session);
      return mockDelay({ user, token: session.token });
    }
    // REAL API CALL
    // POST /api/auth/signup { name, email, password }
    // -> { user: {...}, token: "..." }
    const result = await apiRequest("/api/auth/signup", {
  method: "POST",
  body: JSON.stringify({ name, email, password }),
});

Utils.storageSet("user", result.user);
Utils.storageSet("session", {
  token: result.token,
  userId: result.user.id,
});

return result;
  }

  function logout() {
    Utils.storageSet("session", null);
  }

  function getSession() {
    return Utils.storageGet("session");
  }

  async function getCurrentUser() {
  if (USE_MOCK_DATA && !USE_REAL_AUTH_AND_CHAT) {
    return mockDelay(Utils.storageGet("user"));
  }

  const result = await apiRequest("/api/auth/me");
  Utils.storageSet("user", result.user);
  return result.user;
}

  async function updateProfile(patch) {
    if (USE_MOCK_DATA) {
      const user = { ...Utils.storageGet("user"), ...patch };
      Utils.storageSet("user", user);
      return mockDelay(user);
    }
    // REAL API CALL: PATCH /api/me { ...fields } -> { user: {...} }
    return apiRequest("/api/me", { method: "PATCH", body: JSON.stringify(patch) });
  }

  /* ============================== CHAT ============================== */

  async function getConversations() {
    if (USE_MOCK_DATA && !USE_REAL_AUTH_AND_CHAT) {
      const list = Utils.storageGet("conversations", []);
      return mockDelay([...list].sort((a, b) => (a.updatedAt < b.updatedAt ? 1 : -1)));
    }
    const result = await apiRequest("/api/conversations");
    return result.conversations;
  }

  async function getConversation(conversationId) {
    if (USE_MOCK_DATA && !USE_REAL_AUTH_AND_CHAT) {
      const list = Utils.storageGet("conversations", []);
      return mockDelay(list.find((c) => c.id === conversationId) || null);
    }
    const result = await apiRequest(
  `/api/conversations/${encodeURIComponent(conversationId)}`
);
return result.conversation;
  }
  async function createConversation(firstMessageText) {
    if (USE_MOCK_DATA && !USE_REAL_AUTH_AND_CHAT) {
      const list = Utils.storageGet("conversations", []);
      const conversation = {
        id: Utils.uid("c"),
        title: firstMessageText.slice(0, 48),
        updatedAt: new Date().toISOString(),
        messages: [],
      };
      list.push(conversation);
      Utils.storageSet("conversations", list);
      return mockDelay(conversation);
    }
    const result = await apiRequest("/api/conversations", {
  method: "POST",
});
return result.conversation;
  }
  async function deleteConversation(conversationId) {
    if (USE_MOCK_DATA && !USE_REAL_AUTH_AND_CHAT) {
      const list = Utils.storageGet("conversations", []).filter((c) => c.id !== conversationId);
      Utils.storageSet("conversations", list);
      return mockDelay({ success: true });
    }
    return apiRequest(
  `/api/conversations/${encodeURIComponent(conversationId)}`,
  { method: "DELETE" }
);
  }
  async function sendMessage(message, conversationId) {
    if (USE_MOCK_DATA && !USE_REAL_AUTH_AND_CHAT) {
      const list = Utils.storageGet("conversations", []);
      let conversation = list.find((c) => c.id === conversationId);
      if (!conversation) {
        conversation = { id: conversationId || Utils.uid("c"), title: message.slice(0, 48), updatedAt: new Date().toISOString(), messages: [] };
        list.push(conversation);
      }
      conversation.messages.push({ id: Utils.uid("m"), role: "user", text: message, createdAt: new Date().toISOString() });
      const replyText = MockData.generateAiReply(message);
      const reply = { id: Utils.uid("m"), role: "ai", text: replyText, createdAt: new Date().toISOString() };
      conversation.messages.push(reply);
      conversation.updatedAt = new Date().toISOString();
      Utils.storageSet("conversations", list);
      return mockDelay({ response: replyText, conversation_id: conversation.id, message: reply });
    }
    return apiRequest("/api/chat", {
  method: "POST",
  body: JSON.stringify({
    message,
    conversation_id: conversationId || null,
  }),
});
  }
  
  /* ============================== EMOTION ANALYSIS ============================== */

  async function analyzeEmotion(text) {
    return apiRequest("/api/emotion/analyze", {
      method: "POST",
      body: JSON.stringify({ text }),
    });
  }


  /* ============================== MOOD ============================== */

  async function getMoodHistory() {
    if (USE_MOCK_DATA) return mockDelay(Utils.storageGet("moods", []));
    // REAL API CALL: GET /api/moods -> { moods: [...] }
    return apiRequest("/api/moods");
  }

  async function saveMood({ date, moodId, note }) {
    if (USE_MOCK_DATA) {
      const list = Utils.storageGet("moods", []);
      const existingIndex = list.findIndex((m) => m.date === date);
      const entry = { id: existingIndex >= 0 ? list[existingIndex].id : Utils.uid("mood"), date, moodId, note: note || "" };
      if (existingIndex >= 0) list[existingIndex] = entry; else list.push(entry);
      Utils.storageSet("moods", list);
      return mockDelay(entry);
    }
    // REAL API CALL: POST /api/moods { date, mood, note } -> { mood: {...} }
    return apiRequest("/api/moods", { method: "POST", body: JSON.stringify({ date, mood: moodId, note }) });
  }

  async function deleteMood(date) {
    if (USE_MOCK_DATA) {
      const list = Utils.storageGet("moods", []).filter((m) => m.date !== date);
      Utils.storageSet("moods", list);
      return mockDelay({ success: true });
    }
    // REAL API CALL: DELETE /api/moods/:date -> { success: true }
    return apiRequest(`/api/moods/${date}`, { method: "DELETE" });
  }

  /* ============================== JOURNAL ============================== */

  async function getJournalEntries() {
    if (USE_MOCK_DATA) {
      const list = Utils.storageGet("journalEntries", []);
      return mockDelay([...list].sort((a, b) => (a.date < b.date ? 1 : -1)));
    }
    // REAL API CALL: GET /api/journal -> { entries: [...] }
    return apiRequest("/api/journal");
  }

  async function saveJournalEntry({ id, date, moodId, body, tags }) {
    if (USE_MOCK_DATA) {
      const list = Utils.storageGet("journalEntries", []);
      if (id) {
        const idx = list.findIndex((e) => e.id === id);
        if (idx >= 0) list[idx] = { ...list[idx], date, moodId, body, tags };
      } else {
        list.push({ id: Utils.uid("j"), date, moodId, body, tags: tags || [] });
      }
      Utils.storageSet("journalEntries", list);
      return mockDelay({ success: true });
    }
    // REAL API CALL: POST /api/journal (create) or PATCH /api/journal/:id (edit)
    return id
      ? apiRequest(`/api/journal/${id}`, { method: "PATCH", body: JSON.stringify({ date, moodId, body, tags }) })
      : apiRequest("/api/journal", { method: "POST", body: JSON.stringify({ date, moodId, body, tags }) });
  }

  async function deleteJournalEntry(id) {
    if (USE_MOCK_DATA) {
      const list = Utils.storageGet("journalEntries", []).filter((e) => e.id !== id);
      Utils.storageSet("journalEntries", list);
      return mockDelay({ success: true });
    }
    // REAL API CALL: DELETE /api/journal/:id -> { success: true }
    return apiRequest(`/api/journal/${id}`, { method: "DELETE" });
  }

  /* ============================== ACTIVITIES (Small Steps) ============================== */

  async function getActivities() {
    if (USE_MOCK_DATA) return mockDelay(Utils.storageGet("activities", []));
    // REAL API CALL: GET /api/activities -> { activities: [...] }
    return apiRequest("/api/activities");
  }

  async function addActivity(label, recurring = false) {
    if (USE_MOCK_DATA) {
      const list = Utils.storageGet("activities", []);
      const activity = { id: Utils.uid("act"), label, date: Utils.isoDate(), completed: false, recurring };
      list.push(activity);
      Utils.storageSet("activities", list);
      return mockDelay(activity);
    }
    // REAL API CALL: POST /api/activities { label, recurring } -> { activity: {...} }
    return apiRequest("/api/activities", { method: "POST", body: JSON.stringify({ label, recurring }) });
  }

  async function toggleActivity(id) {
    if (USE_MOCK_DATA) {
      const list = Utils.storageGet("activities", []);
      const activity = list.find((a) => a.id === id);
      if (activity) activity.completed = !activity.completed;
      Utils.storageSet("activities", list);
      return mockDelay(activity);
    }
    // REAL API CALL: PATCH /api/activities/:id { completed } -> { activity: {...} }
    return apiRequest(`/api/activities/${id}`, { method: "PATCH" });
  }

  async function deleteActivity(id) {
    if (USE_MOCK_DATA) {
      const list = Utils.storageGet("activities", []).filter((a) => a.id !== id);
      Utils.storageSet("activities", list);
      return mockDelay({ success: true });
    }
    // REAL API CALL: DELETE /api/activities/:id -> { success: true }
    return apiRequest(`/api/activities/${id}`, { method: "DELETE" });
  }

  /* ============================== INSIGHTS ============================== */

  async function getInsights() {
    if (USE_MOCK_DATA) {
      const moods = Utils.storageGet("moods", []);
      const journalEntries = Utils.storageGet("journalEntries", []);
      const activities = Utils.storageGet("activities", []);
      const last7 = moods.filter((m) => m.date >= Utils.daysAgo(6));
      const distribution = Utils.MOODS.reduce((acc, m) => {
        acc[m.id] = moods.filter((entry) => entry.moodId === m.id).length;
        return acc;
      }, {});
      return mockDelay({
        checkInsLast7Days: last7.length,
        totalMoodEntries: moods.length,
        distribution,
        journalEntriesLast7Days: journalEntries.filter((e) => e.date >= Utils.daysAgo(6)).length,
        activitiesCompletedLast7Days: activities.filter((a) => a.completed && a.date >= Utils.daysAgo(6)).length,
        moodTimeline: moods.slice(-14),
      });
    }
    // REAL API CALL: GET /api/insights -> { checkInsLast7Days, distribution, ... }
    return apiRequest("/api/insights");
  }


return {
  login, signup, logout, getSession, getCurrentUser, updateProfile,
  getConversations, getConversation, createConversation, deleteConversation, sendMessage,
  analyzeEmotion,
  getMoodHistory, saveMood, deleteMood,
  getJournalEntries, saveJournalEntry, deleteJournalEntry,
  getActivities, addActivity, toggleActivity, deleteActivity,
getInsights,
};
})();

