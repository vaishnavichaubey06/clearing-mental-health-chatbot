/* ==========================================================================
   Clearing â€” auth.js
   Handles login.html and signup.html. Each form is optional on this page
   (only one will exist), so every lookup is null-checked.
   ========================================================================== */

document.addEventListener("DOMContentLoaded", () => {
  if (USE_MOCK_DATA && !USE_REAL_AUTH_AND_CHAT) MockData.seedIfEmpty();

  // If already logged in, skip straight to the app.
  if (Api.getSession()) {
    window.location.href = "dashboard.html";
    return;
  }

  bindPasswordToggles();
  bindLoginForm();
  bindSignupForm();
});

function bindPasswordToggles() {
  Utils.qsa("[data-toggle-password]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const input = document.getElementById(btn.getAttribute("data-toggle-password"));
      const isHidden = input.type === "password";
      input.type = isHidden ? "text" : "password";
      btn.textContent = isHidden ? "Hide" : "Show";
    });
  });
}

function setLoading(button, loading, label) {
  button.disabled = loading;
  button.querySelector(".btn-label").textContent = loading ? "Please waitâ€¦" : label;
  const existingSpinner = button.querySelector(".spinner");
  if (loading && !existingSpinner) button.prepend(Utils.el("span", { class: "spinner" }));
  if (!loading && existingSpinner) existingSpinner.remove();
}

function showFormError(message) {
  const box = document.getElementById("form-error");
  if (!box) return;
  box.textContent = message;
  box.style.display = message ? "block" : "none";
}

function bindLoginForm() {
  const form = document.getElementById("login-form");
  if (!form) return;

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    showFormError("");

    const email = document.getElementById("email").value.trim();
    const password = document.getElementById("password").value;
    let valid = true;

    Utils.setFieldError(document.getElementById("field-email"), Utils.isEmail(email) ? "" : "invalid");
    if (!Utils.isEmail(email)) valid = false;
    Utils.setFieldError(document.getElementById("field-password"), password ? "" : "required");
    if (!password) valid = false;
    if (!valid) return;

    const submitBtn = document.getElementById("login-submit");
    setLoading(submitBtn, true, "Log in");
    try {
      await Api.login(email, password);
      window.location.href = "dashboard.html";
    } catch (err) {
      showFormError(err.message);
      setLoading(submitBtn, false, "Log in");
    }
  });
}

function bindSignupForm() {
  const form = document.getElementById("signup-form");
  if (!form) return;

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    showFormError("");

    const name = document.getElementById("name").value.trim();
    const email = document.getElementById("email").value.trim();
    const password = document.getElementById("password").value;
    const confirm = document.getElementById("confirm").value;
    const terms = document.getElementById("terms").checked;
    let valid = true;

    Utils.setFieldError(document.getElementById("field-name"), name ? "" : "required");
    if (!name) valid = false;
    Utils.setFieldError(document.getElementById("field-email"), Utils.isEmail(email) ? "" : "invalid");
    if (!Utils.isEmail(email)) valid = false;
    Utils.setFieldError(document.getElementById("field-password"), password.length >= 6 ? "" : "short");
    if (password.length < 6) valid = false;
    Utils.setFieldError(document.getElementById("field-confirm"), password === confirm ? "" : "mismatch");
    if (password !== confirm) valid = false;
    Utils.setFieldError(document.getElementById("field-terms"), terms ? "" : "required");
    if (!terms) valid = false;
    if (!valid) return;

    const submitBtn = document.getElementById("signup-submit");
    setLoading(submitBtn, true, "Create account");
    try {
      await Api.signup(name, email, password);
      window.location.href = "dashboard.html";
    } catch (err) {
      showFormError(err.message);
      setLoading(submitBtn, false, "Create account");
    }
  });
}

