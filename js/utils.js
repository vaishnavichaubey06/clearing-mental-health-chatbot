/* ==========================================================================
   Clearing — utils.js
   Small, dependency-free helpers shared across every page.
   Everything lives under the global `Utils` namespace so plain <script>
   tags can use it without a build step or ES modules.
   ========================================================================== */

const Utils = (() => {

  /* ---------- DOM shorthand ---------- */
  function qs(selector, scope = document) {
    return scope.querySelector(selector);
  }
  function qsa(selector, scope = document) {
    return Array.from(scope.querySelectorAll(selector));
  }

function el(tag, attrs = {}, children = []) {
  const node = document.createElement(tag);

  Object.entries(attrs).forEach(([key, value]) => {
    if (key === "class") {
      node.className = value;
    } else if (key === "html") {
      node.innerHTML = value;
    } else if (key.startsWith("on") && typeof value === "function") {
      node.addEventListener(key.slice(2).toLowerCase(), value);
    } else if (typeof value === "boolean" && key in node) {
      node[key] = value;
    } else if (value === null || value === undefined) {
      node.removeAttribute(key);
    } else {
      node.setAttribute(key, value);
    }
  });

  (Array.isArray(children) ? children : [children]).forEach((child) => {
    if (child == null) return;
    node.append(child.nodeType ? child : document.createTextNode(child));
  });

  return node;
}



  /* ---------- Local storage (mock persistence layer only) ---------- */
  const STORAGE_PREFIX = "clearing:";
  function storageGet(key, fallback = null) {
    try {
      const raw = localStorage.getItem(STORAGE_PREFIX + key);
      return raw ? JSON.parse(raw) : fallback;
    } catch (err) {
      console.error("storageGet failed", err);
      return fallback;
    }
  }
  function storageSet(key, value) {
    try {
      localStorage.setItem(STORAGE_PREFIX + key, JSON.stringify(value));
    } catch (err) {
      console.error("storageSet failed", err);
    }
  }
  function storageRemove(key) {
  try {
    localStorage.removeItem(STORAGE_PREFIX + key);
  } catch (err) {
    console.error("storageRemove failed", err);
  }
}

  /* ---------- Dates ---------- */
  function isoDate(date = new Date()) {
    const d = new Date(date);
    d.setMinutes(d.getMinutes() - d.getTimezoneOffset());
    return d.toISOString().slice(0, 10);
  }
  function friendlyDate(isoStr) {
    const date = new Date(isoStr + "T00:00:00");
    return date.toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" });
  }
  function friendlyTime(isoStr) {
    return new Date(isoStr).toLocaleTimeString(undefined, { hour: "numeric", minute: "2-digit" });
  }
  function relativeDay(isoStr) {
    const today = isoDate();
    const yesterday = isoDate(new Date(Date.now() - 86400000));
    if (isoStr === today) return "Today";
    if (isoStr === yesterday) return "Yesterday";
    return friendlyDate(isoStr);
  }
  function greetingForNow() {
    const hour = new Date().getHours();
    if (hour < 12) return "Good morning";
    if (hour < 18) return "Good afternoon";
    return "Good evening";
  }
  function daysAgo(n) {
    const d = new Date();
    d.setDate(d.getDate() - n);
    return isoDate(d);
  }

  /* ---------- Toasts ---------- */
  function ensureToastStack() {
    let stack = qs(".toast-stack");
    if (!stack) {
      stack = el("div", { class: "toast-stack", role: "status", "aria-live": "polite" });
      document.body.appendChild(stack);
    }
    return stack;
  }
  function toast(message, type = "success", duration = 3200) {
    const stack = ensureToastStack();
    const node = el("div", { class: `toast ${type === "error" ? "error" : ""}` }, message);
    stack.appendChild(node);
    setTimeout(() => {
      node.style.transition = "opacity 200ms ease";
      node.style.opacity = "0";
      setTimeout(() => node.remove(), 200);
    }, duration);
  }

  /* ---------- Simple form validation ---------- */
  function isEmail(value) {
    return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value);
  }
  function setFieldError(fieldEl, message) {
    fieldEl.classList.toggle("has-error", Boolean(message));
    const errorNode = qs(".field-error", fieldEl);
    if (errorNode && message) errorNode.textContent = message;
  }

  /* ---------- Mood metadata (single source of truth for emoji/labels) ---------- */
  const MOODS = [
    { id: "great", emoji: "😊", label: "Great", color: "var(--mood-great)" },
    { id: "good", emoji: "🙂", label: "Good", color: "var(--mood-good)" },
    { id: "okay", emoji: "😐", label: "Okay", color: "var(--mood-okay)" },
    { id: "low", emoji: "😔", label: "Low", color: "var(--mood-low)" },
    { id: "verylow", emoji: "😞", label: "Very low", color: "var(--mood-verylow)" },
  ];
  function moodById(id) {
    return MOODS.find((m) => m.id === id);
  }

  /* ---------- Debounce ---------- */
  function debounce(fn, wait = 250) {
    let timer;
    return (...args) => {
      clearTimeout(timer);
      timer = setTimeout(() => fn(...args), wait);
    };
  }

  /* ---------- Simple id generator (mock data only, not for production) ---------- */
  function uid(prefix = "id") {
    return `${prefix}_${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 7)}`;
  }

  return {
    qs, qsa, el,
    storageGet, storageSet, storageRemove,
    isoDate, friendlyDate, friendlyTime, relativeDay, greetingForNow, daysAgo,
    toast,
    isEmail, setFieldError,
    MOODS, moodById,
    debounce, uid,
  };
})();
