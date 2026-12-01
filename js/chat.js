
/* ==========================================================================
   Clearing — chat.js
   ========================================================================== */

const SUGGESTED_PROMPTS = [
  "I'm feeling anxious.",
  "I had a difficult day.",
  "I don't know what I'm feeling.",
  "I just want to talk.",
  "Help me organize my thoughts.",
];

let activeConversationId = null;
let isSending = false;
let showDetectedEmotions = true;

document.addEventListener("DOMContentLoaded", async () => {
  const user = await App.initShell("Talk");
  if (!user) return;

  activeConversationId = new URLSearchParams(window.location.search).get("c");

  await loadEmotionVisibility();

  await renderHistoryList();
  await renderActiveConversation();

  bindEmotionToggle();
  bindComposer();

  Utils.qs("#new-conversation-btn").addEventListener(
    "click",
    startNewConversation
  );

  Utils.qs("#delete-conversation-btn").addEventListener(
    "click",
    handleDeleteConversation
  );
});

/* ---------- Emotion visibility ---------- */

async function loadEmotionVisibility() {
  const toggle = Utils.qs("#emotion-visibility-toggle");

  try {
    const settings = await Api.getEmotionVisibility();

    showDetectedEmotions = settings.emotion_detection_enabled;
    toggle.checked = showDetectedEmotions;

    // Remove all emotion information if visibility is OFF.
    if (!showDetectedEmotions) {
      removeAllEmotionResults();
    }
  } catch (error) {
    console.error("Could not load emotion visibility:", error);

    // Keep the existing preference state if the request fails.
    toggle.checked = showDetectedEmotions;
  }
}

function bindEmotionToggle() {
  const toggle = Utils.qs("#emotion-visibility-toggle");

  toggle.addEventListener("change", async () => {
    const requestedValue = toggle.checked;
    toggle.disabled = true;

    try {
      const settings = await Api.updateEmotionVisibility(requestedValue);

      showDetectedEmotions = settings.emotion_detection_enabled;
      toggle.checked = showDetectedEmotions;

      if (!showDetectedEmotions) {
        removeAllEmotionResults();
      }

      Utils.toast(
        showDetectedEmotions
          ? "Detected emotions are now visible."
          : "Detected emotions are now hidden."
      );
    } catch (error) {
      console.error("Could not update emotion visibility:", error);

      toggle.checked = showDetectedEmotions;
      Utils.toast("Could not update emotion visibility.", "error");
    } finally {
      toggle.disabled = false;
    }
  });
}

function removeAllEmotionResults() {
  document.querySelectorAll(".emotion-result").forEach((element) => {
    element.remove();
  });
}

/* ---------- History sidebar ---------- */

async function renderHistoryList() {
  const list = Utils.qs("#chat-history-list");
  const conversations = await Api.getConversations();

  list.innerHTML = "";

  if (!conversations.length) {
    list.appendChild(
      Utils.el(
        "p",
        {
          style:
            "font-size: var(--text-sm); color: var(--text-tertiary); padding: var(--space-3);",
        },
        "Your conversations will appear here."
      )
    );
    return;
  }

  conversations.forEach((conversation) => {
    const lastMessage =
      conversation.messages[conversation.messages.length - 1];

    const item = Utils.el(
      "button",
      {
        class: `chat-history-item ${
          conversation.id === activeConversationId ? "active" : ""
        }`,
        type: "button",
      },
      [
        Utils.el(
          "span",
          { class: "chat-history-item-title" },
          conversation.title || "Conversation"
        ),
        Utils.el(
          "span",
          { class: "chat-history-item-preview" },
          lastMessage ? lastMessage.text : ""
        ),
        Utils.el(
          "span",
          { class: "chat-history-item-date" },
          Utils.relativeDay(Utils.isoDate(conversation.updatedAt))
        ),
      ]
    );

    item.addEventListener("click", () => {
      activeConversationId = conversation.id;

      history.replaceState(null, "", `chat.html?c=${conversation.id}`);

      renderHistoryList();
      renderActiveConversation();

      Utils.qs("#chat-history-panel").classList.remove("open");
    });

    list.appendChild(item);
  });
}

/* ---------- Active conversation ---------- */

async function renderActiveConversation() {
  const messagesWrap = Utils.qs("#chat-messages");
  const deleteBtn = Utils.qs("#delete-conversation-btn");

  if (!activeConversationId) {
    Utils.qs("#conversation-title").textContent = "New conversation";
    deleteBtn.style.display = "none";
    renderEmptyState();
    return;
  }

  const conversation = await Api.getConversation(activeConversationId);

  if (!conversation) {
    activeConversationId = null;
    return renderActiveConversation();
  }

  deleteBtn.style.display = "inline-flex";
  Utils.qs("#conversation-title").textContent = conversation.title;

  messagesWrap.innerHTML = "";

  if (!conversation.messages.length) {
    renderEmptyState();
    return;
  }

  conversation.messages.forEach((message) => {
    appendMessageBubble(message);
  });

  scrollToBottom();
}

function renderEmptyState() {
  const messagesWrap = Utils.qs("#chat-messages");

  messagesWrap.innerHTML = "";

  const empty = Utils.el("div", { class: "chat-empty" }, [
    Utils.el("h2", {}, "What's on your mind?"),
    Utils.el(
      "p",
      {},
      "Start with a feeling, a moment from your day, or just say hello."
    ),
    Utils.el(
      "div",
      { class: "suggested-prompts" },
      SUGGESTED_PROMPTS.map((prompt) => {
        const chip = Utils.el(
          "button",
          { class: "suggested-prompt", type: "button" },
          prompt
        );

        chip.addEventListener("click", () => {
          sendCurrentMessage(prompt);
        });

        return chip;
      })
    ),
  ]);

  messagesWrap.appendChild(empty);
}

/* ---------- Message bubbles ---------- */

function appendMessageBubble(message, emotion = null) {
  const messagesWrap = Utils.qs("#chat-messages");

  const content = Utils.el("div", {}, [
    Utils.el("div", { class: "chat-bubble" }, message.text),
    Utils.el(
      "div",
      { class: "chat-timestamp" },
      Utils.friendlyTime(message.createdAt)
    ),
  ]);

  if (
    message.role === "user" &&
    emotion &&
    showDetectedEmotions
  ) {
    const emotionElement = createEmotionElement(emotion);
    content.appendChild(emotionElement);
  }

  const row = Utils.el(
    "div",
    {
      class: `chat-bubble-row ${
        message.role === "user" ? "user" : "ai"
      }`,
    },
    [content]
  );

  messagesWrap.appendChild(row);

  return row;
}




function createEmotionElement(emotion) {
  const detectedEmotions = Array.isArray(emotion.detected_emotions)
    ? emotion.detected_emotions
    : [{
        label: emotion.label,
        confidence: emotion.confidence,
      }];

  const validEmotions = detectedEmotions.filter((item) =>
    item &&
    typeof item.label === "string" &&
    Number.isFinite(Number(item.confidence)) &&
    Number(item.confidence) >= 0 &&
    Number(item.confidence) <= 1
  );

  const container = Utils.el("div", {
    class: "emotion-result",
    style: `
      margin-top: 9px;
      padding: 14px;
      border-radius: 12px;
      background: var(--surface-secondary);
      color: var(--text-primary);
      display: inline-flex;
      flex-direction: column;
      gap: 12px;
      max-width: 100%;
      min-width: 220px;
      border: 1px solid var(--border-subtle);
    `,
  });

  if (!validEmotions.length) return container;

  const headingStyle = `
    font-size: 15px;
    font-weight: 700;
    color: var(--text-primary);
    line-height: 1.5;
  `;

  const bodyStyle = `
    font-size: 15px;
    color: var(--text-primary);
    line-height: 1.6;
  `;

  container.appendChild(
    Utils.el("div", { style: headingStyle }, "Detected Emotions")
  );

  validEmotions.forEach((item) => {
    const confidence = Number(item.confidence);
    const percentage = (confidence * 100).toFixed(1);

    const emotionRow = Utils.el("div", {
      style: `
        display: flex;
        flex-direction: column;
        gap: 7px;
      `,
    });

    const details = Utils.el("div", {
      style: `
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 12px;
        font-size: 15px;
        color: var(--text-primary);
      `,
    });

    details.appendChild(
      Utils.el("span", {
        style: `
          color: var(--text-primary);
          font-weight: 650;
          text-transform: capitalize;
        `,
      }, item.label)
    );

    details.appendChild(
      Utils.el("span", {
        style: `
          color: var(--text-primary);
          font-weight: 600;
          white-space: nowrap;
        `,
      }, `${percentage}%`)
    );

    const track = Utils.el("div", {
      style: `
        height: 7px;
        width: 100%;
        overflow: hidden;
        border-radius: 999px;
        background: var(--border-subtle);
      `,
    });

    const fill = Utils.el("div", {
      style: `
        height: 100%;
        width: ${percentage}%;
        border-radius: 999px;
        background: var(--accent);
      `,
    });

    track.appendChild(fill);
    emotionRow.appendChild(details);
    emotionRow.appendChild(track);
    container.appendChild(emotionRow);
  });

  const risk = emotion.risk;

  if (
    risk &&
    ["low", "moderate", "elevated", "high"].includes(risk.risk_level)
  ) {
    const riskSection = Utils.el("div", {
      style: `
        border-top: 1px solid var(--border-subtle);
        padding-top: 12px;
        display: flex;
        flex-direction: column;
        gap: 9px;
      `,
    });

    riskSection.appendChild(
      Utils.el("div", { style: headingStyle }, "Distress Indicator")
    );

    const riskLevel = risk.risk_level;

    riskSection.appendChild(
      Utils.el("div", {
        style: `
          font-size: 16px;
          font-weight: 700;
          color: var(--text-primary);
          text-transform: capitalize;
        `,
      }, `${riskLevel} Risk`)
    );

    const distressEmotions = [
      ...(Array.isArray(risk.high_distress_emotions)
        ? risk.high_distress_emotions
        : []),
      ...(Array.isArray(risk.moderate_distress_emotions)
        ? risk.moderate_distress_emotions
        : []),
    ];

    const uniqueDistressEmotions = [...new Set(distressEmotions)];

    if (uniqueDistressEmotions.length) {
      riskSection.appendChild(
        Utils.el("div", {
          style: bodyStyle,
        }, `Associated emotions: ${uniqueDistressEmotions.join(", ")}`)
      );
    }

    riskSection.appendChild(
      Utils.el("p", {
        style: `
          margin: 2px 0 0;
          font-size: 13px;
          line-height: 1.6;
          color: var(--text-primary);
          opacity: 0.85;
        `,
      },
      "This is an automated text-based distress indicator, not a clinical diagnosis or a measure of immediate danger.")
    );

    container.appendChild(riskSection);
  }

  return container;
}



/* ---------- Typing indicator ---------- */

function showTypingIndicator() {
  const messagesWrap = Utils.qs("#chat-messages");

  const row = Utils.el(
    "div",
    { class: "chat-bubble-row ai", id: "typing-row" },
    [
      Utils.el("div", { class: "typing-indicator" }, [
        Utils.el("span"),
        Utils.el("span"),
        Utils.el("span"),
      ]),
    ]
  );

  messagesWrap.appendChild(row);
  scrollToBottom();
}

function hideTypingIndicator() {
  Utils.qs("#typing-row")?.remove();
}

function scrollToBottom() {
  const wrap = Utils.qs("#chat-messages");
  wrap.scrollTop = wrap.scrollHeight;
}

/* ---------- Composer ---------- */

function bindComposer() {
  const form = Utils.qs("#chat-form");
  const textarea = Utils.qs("#chat-input");
  const sendBtn = Utils.qs("#chat-send-btn");

  textarea.addEventListener("input", () => {
    sendBtn.disabled = !textarea.value.trim() || isSending;

    textarea.style.height = "auto";
    textarea.style.height =
      Math.min(textarea.scrollHeight, 160) + "px";
  });

  textarea.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      form.requestSubmit();
    }
  });

  form.addEventListener("submit", (event) => {
    event.preventDefault();

    const text = textarea.value.trim();

    if (!text || isSending) return;

    textarea.value = "";
    textarea.style.height = "auto";

    sendCurrentMessage(text);
  });
}

/* ---------- Send message ---------- */

async function sendCurrentMessage(text) {
  if (isSending) return;

  isSending = true;

  const sendBtn = Utils.qs("#chat-send-btn");
  sendBtn.disabled = true;

  if (Utils.qs(".chat-empty")) {
    Utils.qs("#chat-messages").innerHTML = "";
  }

  const userMessageRow = appendMessageBubble({
    role: "user",
    text,
    createdAt: new Date().toISOString(),
  });

  scrollToBottom();
  showTypingIndicator();

  try {
    const result = await Api.sendMessage(text, activeConversationId);

    hideTypingIndicator();

    // Show emotion only when visibility is enabled.
    if (showDetectedEmotions && result.emotion) {
      userMessageRow.firstElementChild.appendChild(
        createEmotionElement(result.emotion)
      );
    }

    // Update conversation ID for a new conversation.
    if (!activeConversationId) {
      activeConversationId = result.conversation_id;

      history.replaceState(
        null,
        "",
        `chat.html?c=${activeConversationId}`
      );

      const conversation = await Api.getConversation(activeConversationId);

      Utils.qs("#conversation-title").textContent =
        conversation.title;

      Utils.qs("#delete-conversation-btn").style.display =
        "inline-flex";
    }

    appendMessageBubble({
      role: "ai",
      text: result.response,
      createdAt: new Date().toISOString(),
    });

    scrollToBottom();

    await renderHistoryList();

  } catch (err) {
    console.error("CHAT FRONTEND ERROR:", err);

    hideTypingIndicator();
    renderErrorBubble(text);

  } finally {
    isSending = false;

    sendBtn.disabled = !Utils.qs("#chat-input").value.trim();
  }
}

/* ---------- Error bubble ---------- */

function renderErrorBubble(originalText) {
  const messagesWrap = Utils.qs("#chat-messages");

  const row = Utils.el(
    "div",
    { class: "chat-bubble-row ai" },
    [
      Utils.el(
        "div",
        {
          class: "chat-bubble",
          style:
            "border-color: var(--danger-muted); color: var(--danger);",
        },
        [
          "Something went wrong sending that message. ",
          (() => {
            const retry = Utils.el(
              "button",
              {
                class: "btn btn-ghost btn-sm",
                style: "padding: 0.2rem 0.6rem; margin-left: 4px;",
              },
              "Retry"
            );

            retry.addEventListener("click", () => {
              row.remove();
              sendCurrentMessage(originalText);
            });

            return retry;
          })(),
        ]
      ),
    ]
  );

  messagesWrap.appendChild(row);
  scrollToBottom();
}

/* ---------- New / delete conversation ---------- */

function startNewConversation() {
  activeConversationId = null;

  history.replaceState(null, "", "chat.html");

  renderHistoryList();
  renderActiveConversation();

  Utils.qs("#chat-history-panel").classList.remove("open");
  Utils.qs("#chat-input").focus();
}

async function handleDeleteConversation() {
  if (!activeConversationId) return;

  if (!window.confirm("Delete this conversation? This can't be undone.")) {
    return;
  }

  await Api.deleteConversation(activeConversationId);

  Utils.toast("Conversation deleted.");

  startNewConversation();
}
