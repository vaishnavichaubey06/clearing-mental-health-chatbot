document.addEventListener("DOMContentLoaded", () => {
  const dateElement = document.getElementById("current-date");

  if (dateElement) {
    const today = new Date();

    dateElement.textContent = today.toLocaleDateString("en-IN", {
      day: "numeric",
      month: "short",
      year: "numeric"
    });
  }

  const initialElement = document.getElementById("nav-user-initial");

  if (initialElement) {
    const name =
      localStorage.getItem("userName") ||
      localStorage.getItem("name");

    if (name) {
      initialElement.textContent = name.trim().charAt(0).toUpperCase();
    }
  }
});