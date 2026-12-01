
/* ==========================================================================
   Clearing — api.js
   Central API layer for the Clearing application.
   ========================================================================== */

const API_BASE_URL = "http://127.0.0.1:8000";
const USE_MOCK_DATA = true;
const USE_REAL_AUTH_AND_CHAT = true;
const MOCK_LATENCY_MS = 450;

/* ---------- Request helper ---------- */

async function apiRequest(endpoint, options = {}) {
  const token = Utils.storageGet("session")?.token;

  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(options.headers || {})
    }
  });

  let body = null;

  try {
    body = await response.json();
  } catch (error) {
    // Some endpoints may return an empty response.
  }

  if (!response.ok) {
    const message =
      body?.detail ||
      body?.error?.message ||
      body?.message ||
      "Something went wrong. Please try again.";

    throw new Error(
      typeof message === "string"
        ? message
        : "Something went wrong. Please try again."
    );
  }

  return body;
}

function mockDelay(value) {
  return new Promise(resolve =>
    setTimeout(() => resolve(value), MOCK_LATENCY_MS)
  );
}

const Api = (() => {

  /* ============================== AUTH ============================== */

  async function login(email, password) {
    if (USE_MOCK_DATA && !USE_REAL_AUTH_AND_CHAT) {
      const user = Utils.storageGet("user");

      if (!user || !email.trim()) {
        throw new Error("We couldn't find an account with that email.");
      }

      if (password.length < 6) {
        throw new Error("That password doesn't look right.");
      }

      const session = { token: "mock-token", userId: user.id };
      Utils.storageSet("session", session);

      return mockDelay({ user, token: session.token });
    }

    const result = await apiRequest("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password })
    });

    Utils.storageSet("user", result.user);
    Utils.storageSet("session", {
      token: result.token,
      userId: result.user.id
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
        notifications: {
          dailyCheckIn: true,
          weeklySummary: true
        },
        createdAt: Utils.isoDate()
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

    const result = await apiRequest("/api/auth/signup", {
      method: "POST",
      body: JSON.stringify({ name, email, password })
    });

    Utils.storageSet("user", result.user);
    Utils.storageSet("session", {
      token: result.token,
      userId: result.user.id
    });

    return result;
  }

  function logout() {
    Utils.storageRemove("session");
    Utils.storageRemove("user");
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
  const result = await apiRequest("/api/auth/me", {
    method: "PATCH",
    body: JSON.stringify(patch)
  });

  Utils.storageSet("user", result.user);

  return result.user;
}

  /* ============================== CHAT ============================== */

  async function getConversations() {
    if (USE_MOCK_DATA && !USE_REAL_AUTH_AND_CHAT) {
      const list = Utils.storageGet("conversations", []);

      return mockDelay(
        [...list].sort((a, b) =>
          a.updatedAt < b.updatedAt ? 1 : -1
        )
      );
    }

    const result = await apiRequest("/api/conversations");
    return result.conversations;
  }

  async function getConversation(conversationId) {
    if (USE_MOCK_DATA && !USE_REAL_AUTH_AND_CHAT) {
      const list = Utils.storageGet("conversations", []);

      return mockDelay(
        list.find(c => c.id === conversationId) || null
      );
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
        messages: []
      };

      list.push(conversation);
      Utils.storageSet("conversations", list);

      return mockDelay(conversation);
    }

    const result = await apiRequest("/api/conversations", {
      method: "POST"
    });

    return result.conversation;
  }

  async function deleteConversation(conversationId) {
    if (USE_MOCK_DATA && !USE_REAL_AUTH_AND_CHAT) {
      const list = Utils.storageGet("conversations", [])
        .filter(c => c.id !== conversationId);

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

      let conversation = list.find(c => c.id === conversationId);

      if (!conversation) {
        conversation = {
          id: conversationId || Utils.uid("c"),
          title: message.slice(0, 48),
          updatedAt: new Date().toISOString(),
          messages: []
        };

        list.push(conversation);
      }

      conversation.messages.push({
        id: Utils.uid("m"),
        role: "user",
        text: message,
        createdAt: new Date().toISOString()
      });

      const replyText = MockData.generateAiReply(message);

      const reply = {
        id: Utils.uid("m"),
        role: "ai",
        text: replyText,
        createdAt: new Date().toISOString()
      };

      conversation.messages.push(reply);
      conversation.updatedAt = new Date().toISOString();

      Utils.storageSet("conversations", list);

      return mockDelay({
        response: replyText,
        conversation_id: conversation.id,
        message: reply
      });
    }

    return apiRequest("/api/chat", {
      method: "POST",
      body: JSON.stringify({
        message,
        conversation_id: conversationId || null
      })
    });
  }

  /* ============================== EMOTION SETTINGS ============================== */

  async function getEmotionVisibility() {
    return apiRequest("/api/settings/emotion-visibility");
  }

  async function updateEmotionVisibility(enabled) {
    return apiRequest("/api/settings/emotion-visibility", {
      method: "PATCH",
      body: JSON.stringify({
        emotion_detection_enabled: enabled
      })
    });
  }


async function getWellbeingAnalysisSetting() {
  return apiRequest("/api/settings/wellbeing-analysis");
}

async function updateWellbeingAnalysisSetting(enabled) {
  return apiRequest("/api/settings/wellbeing-analysis", {
    method: "PATCH",
    body: JSON.stringify({
      wellbeing_analysis_enabled: enabled
    })
  });
}


  /* ============================== SUPPORT ============================== */

  async function getNearbySupport(category, location) {
    const params = new URLSearchParams();

    params.set("category", category);

    if (location?.pincode) {
      params.set("pincode", location.pincode);
    } else if (
      location &&
      Number.isFinite(location.latitude) &&
      Number.isFinite(location.longitude)
    ) {
      params.set("latitude", String(location.latitude));
      params.set("longitude", String(location.longitude));
    } else {
      throw new Error("Please provide a valid PIN code or location.");
    }

    return apiRequest(`/api/support/nearby?${params.toString()}`);
  }

  async function resolveSupportPincode(pincode) {
    const params = new URLSearchParams({ pincode });

    return apiRequest(`/api/support/location?${params.toString()}`);
  }

  /* ============================== EMOTION ANALYSIS ============================== */

  async function analyzeEmotion(text) {
    return apiRequest("/api/emotion/analyze", {
      method: "POST",
      body: JSON.stringify({ text })
    });
  }



    async function getJournalEmotions() {
    const result = await apiRequest("/api/emotion/journal");
    return result.emotions || [];
  }

  /* ============================== MOOD ============================== */

  async function migrateLegacyMoodHistory() {
    const session = Utils.storageGet("session");
    const oldMoods = Utils.storageGet("moods", []);

    if (!session?.token || !session?.userId || !oldMoods.length) {
      return null;
    }

    const migrationKey = `moodMigrationCompleted_${session.userId}`;

    if (Utils.storageGet(migrationKey, false)) {
      return null;
    }

    const moods = oldMoods.map(entry => ({
      date: entry.date,
      moodId: entry.moodId,
      note: entry.note || ""
    }));

    const result = await apiRequest("/api/moods/migrate", {
      method: "POST",
      body: JSON.stringify({ moods })
    });

    Utils.storageSet(migrationKey, true);

    console.log("Legacy mood migration:", result);

    return result;
  }

  async function getMoodHistory() {
    await migrateLegacyMoodHistory();

    const result = await apiRequest("/api/moods");
    return result.moods || [];
  }

  async function getMoodAnalytics(days = 30) {
    return apiRequest(
      `/api/moods/analytics?days=${encodeURIComponent(days)}`
    );
  }

  async function saveMood({
    date,
    moodId,
    note = "",
    stressScore = null,
    anxietyScore = null,
    energyScore = null,
    sleepQuality = null,
    motivationScore = null,
    triggers = [],
    reflection = ""
  }) {
    const result = await apiRequest("/api/moods", {
      method: "POST",
      body: JSON.stringify({
        date,
        mood: moodId,
        note,
        stressScore,
        anxietyScore,
        energyScore,
        sleepQuality,
        motivationScore,
        triggers,
        reflection
      })
    });

    return result.mood;
  }

  async function deleteMood(date) {
    return apiRequest(
      `/api/moods/${encodeURIComponent(date)}`,
      { method: "DELETE" }
    );
  }

  /* ============================== JOURNAL ============================== */

  async function migrateLegacyJournalEntries() {
    const session = Utils.storageGet("session");
    const oldEntries = Utils.storageGet("journalEntries", []);

    if (!session?.token || !session?.userId || !oldEntries.length) {
      return null;
    }

    const migrationKey = `journalMigrationCompleted_${session.userId}`;

    if (Utils.storageGet(migrationKey, false)) {
      return null;
    }

    const entries = oldEntries
      .filter(entry =>
        entry &&
        entry.date &&
        typeof entry.body === "string" &&
        entry.body.trim()
      )
      .map(entry => ({
        date: entry.date,
        body: entry.body.trim(),
        moodId: entry.moodId || null,
        category: entry.category || null,
        tags: Array.isArray(entry.tags) ? entry.tags : []
      }));

    if (!entries.length) {
      Utils.storageSet(migrationKey, true);
      return null;
    }

    const result = await apiRequest("/api/journal/migrate", {
      method: "POST",
      body: JSON.stringify({ entries })
    });

    Utils.storageSet(migrationKey, true);

    console.log("Legacy Journal migration:", result);

    return result;
  }

  async function getJournalEntries() {
    await migrateLegacyJournalEntries();

    const result = await apiRequest("/api/journal");

    return result.entries || [];
  }

  async function saveJournalEntry({
    id,
    date,
    moodId,
    body,
    category = null,
    tags = []
  }) {
    const payload = {
      date,
      moodId: moodId || null,
      body,
      category,
      tags: Array.isArray(tags) ? tags : []
    };

    if (id) {
      const result = await apiRequest(
        `/api/journal/${encodeURIComponent(id)}`,
        {
          method: "PATCH",
          body: JSON.stringify(payload)
        }
      );

      return result.entry;
    }

    const result = await apiRequest("/api/journal", {
      method: "POST",
      body: JSON.stringify(payload)
    });

    return result.entry;
  }

  async function deleteJournalEntry(id) {
    return apiRequest(
      `/api/journal/${encodeURIComponent(id)}`,
      { method: "DELETE" }
    );
  }

  /* ============================== ACTIVITIES ============================== */

  async function getActivities() {
    const result = await apiRequest("/api/activities");
    return result.activities || [];
  }

  async function addActivity(label, recurring = false) {
    const result = await apiRequest("/api/activities", {
      method: "POST",
      body: JSON.stringify({
        label: label.trim(),
        recurring
      })
    });

    return result.activity;
  }

  async function toggleActivity(id) {
    const result = await apiRequest(
      `/api/activities/${encodeURIComponent(id)}`,
      { method: "PATCH" }
    );

    return result.activity;
  }

  async function deleteActivity(id) {
    return apiRequest(
      `/api/activities/${encodeURIComponent(id)}`,
      { method: "DELETE" }
    );
  }

  /* ============================== RISK ASSESSMENT ============================== */

  async function createRiskAssessment(startDate = null, endDate = null) {
    const params = new URLSearchParams();

    if (startDate) {
      params.set("start_date", startDate);
    }

    if (endDate) {
      params.set("end_date", endDate);
    }

    const query = params.toString();

    return apiRequest(
      `/api/assessments${query ? `?${query}` : ""}`,
      {
        method: "POST"
      }
    );
  }

  async function getRiskAssessmentHistory() {
    const result = await apiRequest("/api/assessments");

    return result.assessments || [];
  }

  async function getRiskAssessment(assessmentId) {
    if (!assessmentId) {
      throw new Error("Assessment ID is required.");
    }

    return apiRequest(
      `/api/assessments/${encodeURIComponent(assessmentId)}`
    );
  }

  /* ============================== WELLBEING REPORTS ============================== */

  async function getWellbeingReport(startDate, endDate) {
    const params = new URLSearchParams({
      start_date: startDate,
      end_date: endDate
    });

    return apiRequest(
      `/api/reports/wellbeing?${params.toString()}`
    );
  }

  async function downloadWellbeingReportPdf(startDate, endDate) {
    const session = Utils.storageGet("session");

    if (!session?.token) {
      throw new Error("Please log in again to download your report.");
    }

    const params = new URLSearchParams({
      start_date: startDate,
      end_date: endDate
    });

    const response = await fetch(
      `${API_BASE_URL}/api/reports/wellbeing/pdf?${params.toString()}`,
      {
        method: "GET",
        headers: {
          Authorization: `Bearer ${session.token}`
        }
      }
    );

    if (!response.ok) {
      let message = "Unable to download the report.";

      try {
        const body = await response.json();
        message = body.detail || message;
      } catch (error) {
        // Keep the default error message.
      }

      throw new Error(message);
    }

    const blob = await response.blob();

    if (blob.type !== "application/pdf") {
      throw new Error("The server did not return a valid PDF file.");
    }

    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");

    link.href = url;
    link.download =
      `clearing_wellbeing_report_${startDate}_to_${endDate}.pdf`;

    document.body.appendChild(link);
    link.click();
    link.remove();

    setTimeout(() => URL.revokeObjectURL(url), 1000);

    return true;
  }

  /* ============================== YOGA ============================== */

  // Creates a real backend Yoga session and saves its pre-assessment.
  // The backend returns the session ID and weighted exercise durations.
  async function createYogaSession({
    practiceMode,
    totalDurationSeconds,
    exercises,
    preAssessment
  }) {
    if (!["automated", "manual"].includes(practiceMode)) {
      throw new Error("Please select a valid Yoga practice mode.");
    }

    if (
      !Number.isInteger(totalDurationSeconds) ||
      totalDurationSeconds < 60
    ) {
      throw new Error("Yoga session duration must be at least 1 minute.");
    }

    if (!Array.isArray(exercises) || exercises.length === 0) {
      throw new Error("Please select at least one Yoga exercise.");
    }

    if (!preAssessment || typeof preAssessment !== "object") {
      throw new Error("Please complete the pre-session assessment.");
    }

    return apiRequest("/api/yoga/sessions", {
      method: "POST",
      body: JSON.stringify({
        practice_mode: practiceMode,
        total_duration_seconds: totalDurationSeconds,
        exercises,
        pre_assessment: {
          stress_score: Number(preAssessment.stress_score),
          anxiety_score: Number(preAssessment.anxiety_score),
          energy_score: Number(preAssessment.energy_score),
          sleep_score: Number(preAssessment.sleep_score),
          motivation_score: Number(preAssessment.motivation_score),
          mood_score: Number(preAssessment.mood_score)
        }
      })
    });
  }

  // Retrieves one Yoga session belonging to the authenticated user.
  async function getYogaSession(sessionId) {
    if (!sessionId) {
      throw new Error("Yoga session ID is required.");
    }

    return apiRequest(
      `/api/yoga/sessions/${encodeURIComponent(sessionId)}`
    );
  }

  // Saves the post-session assessment to the existing Yoga session.
  async function saveYogaPostAssessment(sessionId, assessment) {
    if (!sessionId) {
      throw new Error("Yoga session ID is required.");
    }

    if (!assessment || typeof assessment !== "object") {
      throw new Error("Please complete the post-session assessment.");
    }

    return apiRequest(
      `/api/yoga/sessions/${encodeURIComponent(sessionId)}/post-assessment`,
      {
        method: "POST",
        body: JSON.stringify({
          stress_score: Number(assessment.stress_score),
          anxiety_score: Number(assessment.anxiety_score),
          energy_score: Number(assessment.energy_score),
          sleep_score: Number(assessment.sleep_score),
          motivation_score: Number(assessment.motivation_score),
          mood_score: Number(assessment.mood_score)
        })
      }
    );
  }

  // Retrieves the stored pre/post assessment comparison.
  async function getYogaComparison(sessionId) {
    if (!sessionId) {
      throw new Error("Yoga session ID is required.");
    }

    return apiRequest(
      `/api/yoga/sessions/${encodeURIComponent(sessionId)}/comparison`
    );
  }

  /* ============================== INSIGHTS ============================== */
async function getInsights() {
  return apiRequest("/api/insights");
}

  /* ============================== PUBLIC API ============================== */

  return {
    login,
    signup,
    logout,
    getSession,
    getCurrentUser,
    updateProfile,

    getConversations,
    getConversation,
    createConversation,
    deleteConversation,
    sendMessage,

    analyzeEmotion,
    getJournalEmotions,
    getEmotionVisibility,
    updateEmotionVisibility,

    getWellbeingAnalysisSetting,
    updateWellbeingAnalysisSetting,

    getNearbySupport,
    resolveSupportPincode,

    migrateLegacyMoodHistory,
    getMoodHistory,
    getMoodAnalytics,
    saveMood,
    deleteMood,

    migrateLegacyJournalEntries,
    getJournalEntries,
    saveJournalEntry,
    deleteJournalEntry,

    getActivities,
    addActivity,
    toggleActivity,
    deleteActivity,

    getWellbeingReport,
    downloadWellbeingReportPdf,

    createRiskAssessment,
    getRiskAssessmentHistory,
    getRiskAssessment,

    createYogaSession,
    getYogaSession,
    saveYogaPostAssessment,
    getYogaComparison,

    getInsights
  };

})();
