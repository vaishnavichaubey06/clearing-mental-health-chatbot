
/* ==========================================================================
   Clearing — auth.js
   Login and signup handling
   ========================================================================== */

document.addEventListener("DOMContentLoaded", () => {
  if (USE_MOCK_DATA && !USE_REAL_AUTH_AND_CHAT) {
    MockData.seedIfEmpty();
  }

  // Redirect only when an existing session is present.
  if (Api.getSession()) {
    window.location.replace("dashboard.html");
    return;
  }

  bindPasswordToggles();
  bindLoginForm();
  bindSignupForm();
});

/* ---------- Password visibility ---------- */

function bindPasswordToggles() {
  Utils.qsa("[data-toggle-password]").forEach(button => {
    button.addEventListener("click", () => {
      const input = document.getElementById(
        button.getAttribute("data-toggle-password")
      );

      if (!input) return;

      const showPassword = input.type === "password";
      input.type = showPassword ? "text" : "password";
      button.textContent = showPassword ? "Hide" : "Show";
    });
  });
}

/* ---------- Loading state ---------- */

function setLoading(button, loading, normalLabel) {
  if (!button) return;

  button.disabled = loading;
  button.setAttribute("aria-busy", String(loading));

  const label = button.querySelector(".btn-label");

  if (label) {
    label.textContent = loading ? "Please wait..." : normalLabel;
  } else {
    button.textContent = loading ? "Please wait..." : normalLabel;
  }

  const spinner = button.querySelector(".spinner");

  if (loading && !spinner) {
    button.prepend(Utils.el("span", { class: "spinner" }));
  }

  if (!loading && spinner) {
    spinner.remove();
  }
}

/* ---------- Error display ---------- */

function showFormError(message) {
  const box = document.getElementById("form-error");

  if (!box) {
    if (message) alert(message);
    return;
  }

  box.textContent = message || "";
  box.style.display = message ? "block" : "none";
}

/* ---------- Request timeout ---------- */

function withTimeout(promise, milliseconds = 20000) {
  let timeoutId;

  const timeoutPromise = new Promise((_, reject) => {
    timeoutId = setTimeout(() => {
      reject(
        new Error(
          "The server is taking too long to respond. Please check that the backend is running and try again."
        )
      );
    }, milliseconds);
  });

  return Promise.race([promise, timeoutPromise])
    .finally(() => clearTimeout(timeoutId));
}

/* ---------- Login ---------- */

function bindLoginForm() {
  const form = document.getElementById("login-form");
  if (!form) return;

  form.addEventListener("submit", async event => {
    event.preventDefault();
    showFormError("");

    const emailInput = document.getElementById("email");
    const passwordInput = document.getElementById("password");

    if (!emailInput || !passwordInput) {
      showFormError("Login form fields could not be found.");
      return;
    }

    const email = emailInput.value.trim();
    const password = passwordInput.value;

    let valid = true;

    Utils.setFieldError(
      document.getElementById("field-email"),
      Utils.isEmail(email) ? "" : "invalid"
    );

    if (!Utils.isEmail(email)) valid = false;

    Utils.setFieldError(
      document.getElementById("field-password"),
      password ? "" : "required"
    );

    if (!password) valid = false;

    if (!valid) return;

    const submitButton = document.getElementById("login-submit");

    if (!submitButton) {
      showFormError("Login button could not be found.");
      return;
    }

    setLoading(submitButton, true, "Log in");

    try {
      await withTimeout(Api.login(email, password));

      window.location.replace("dashboard.html");

    } catch (error) {
      console.error("Login failed:", error);

      showFormError(
        error.message || "Unable to log in. Please try again."
      );

    } finally {
      setLoading(submitButton, false, "Log in");
    }
  });
}

/* ---------- Signup ---------- */

function bindSignupForm() {
  const form = document.getElementById("signup-form");
  if (!form) return;

  form.addEventListener("submit", async event => {
    event.preventDefault();
    showFormError("");

    const nameInput = document.getElementById("name");
    const emailInput = document.getElementById("email");
    const passwordInput = document.getElementById("password");
    const confirmInput = document.getElementById("confirm");
    const termsInput = document.getElementById("terms");

    if (
      !nameInput ||
      !emailInput ||
      !passwordInput ||
      !confirmInput ||
      !termsInput
    ) {
      showFormError("Some signup form fields could not be found.");
      return;
    }

    const name = nameInput.value.trim();
    const email = emailInput.value.trim();
    const password = passwordInput.value;
    const confirm = confirmInput.value;
    const terms = termsInput.checked;

    let valid = true;

    const checks = [
      ["field-name", name.length > 0, "required"],
      ["field-email", Utils.isEmail(email), "invalid"],
      ["field-password", password.length >= 6, "short"],
      ["field-confirm", password === confirm, "mismatch"],
      ["field-terms", terms, "required"]
    ];

    checks.forEach(([id, passed, error]) => {
      Utils.setFieldError(
        document.getElementById(id),
        passed ? "" : error
      );

      if (!passed) valid = false;
    });

    if (!valid) return;

    const submitButton = document.getElementById("signup-submit");

    if (!submitButton) {
      showFormError("Signup button could not be found.");
      return;
    }

    setLoading(submitButton, true, "Create account");

    try {
      await withTimeout(
        Api.signup(name, email, password)
      );

      window.location.replace("dashboard.html");

    } catch (error) {
      console.error("Signup failed:", error);

      showFormError(
        error.message || "Unable to create your account."
      );

    } finally {
      setLoading(submitButton, false, "Create account");
    }
  });
}
