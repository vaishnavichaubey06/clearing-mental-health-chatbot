document.addEventListener("DOMContentLoaded", () => {
  const toggle = document.querySelector("[data-toggle-password='password']");
  const password = document.getElementById("password");

  if (toggle && password) {
    toggle.addEventListener("click", () => {
      const isPassword = password.type === "password";

      password.type = isPassword ? "text" : "password";
      toggle.textContent = isPassword ? "Hide" : "Show";
    });
  }
});