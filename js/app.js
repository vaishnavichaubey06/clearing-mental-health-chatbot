/* ==========================================================================
   Clearing â€” app.js
   Runs on every authenticated page (dashboard, chat, mood, journal,
   activities, insights, profile). Handles the shared app shell: auth guard,
   sidebar user card, active nav link, mobile hamburger, logout.
   ========================================================================== */

const App = (() => {

  /* Single source of truth f
  or navigation â€” sidebar, bottom nav, and
     active-state highlighting are all generated from this list so a new
     page only needs to be added here once. */
  const NAV_ITEMS = [
    { page: "dashboard.html", label: "Home", icon: "M3 11.5 12 4l9 7.5M5 10v10h5v-6h4v6h5V10" },
    { page: "chat.html", label: "Talk", icon: "M21 12c0 4.4-4 8-9 8-1.1 0-2.2-.2-3.2-.5L3 21l1.6-4.4C3.6 15.3 3 13.7 3 12c0-4.4 4-8 9-8s9 3.6 9 8Z" },
    { page: "mood.html", label: "Mood", icon: "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18ZM8.5 10h.01M15.5 10h.01M8 14.5c1 1 2.5 1.5 4 1.5s3-.5 4-1.5" },
    { page: "journal.html", label: "Journal", icon: "M4 5.5A2.5 2.5 0 0 1 6.5 3H19a1 1 0 0 1 1 1v14.5a1 1 0 0 1-1 1H6.5A2.5 2.5 0 0 1 4 17V5.5ZM4 17a2.5 2.5 0 0 1 2.5-2.5H20" },
    { page: "activities.html", label: "Small Steps", icon: "M9 12.5 11 15l4.5-5.5M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18Z" },
    { page: "insights.html", label: "Insights", icon: "M4 20V10M11 20V4M18 20v-7" },
    { page: "support.html", label: "Support", icon: "M12 22s8-4 8-11V5l-8-3-8 3v6c0 7 8 11 8 11Z M9 12l2 2 4-4" },
    { page: "profile.html", label: "Profile", icon: "M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8ZM4.5 20a7.5 7.5 0 0 1 15 0" },
  ];

  function iconSvg(path) {
    // A single <path> can contain multiple "M" subpaths, so icons defined
    // with more than one M command still render correctly as one path.
    return `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="${path}"/></svg>`;
  }

  function currentPage() {
    return window.location.pathname.split("/").pop() || "dashboard.html";
  }

  function renderSidebar(user) {
    const sidebar = Utils.qs("#sidebar");
    if (!sidebar) return;
    const active = currentPage();
    sidebar.innerHTML = `
      <div class="sidebar-brand"><a href="dashboard.html" class="brand"><span class="brand-mark"></span>Clearing</a></div>
      <nav class="sidebar-nav">
        ${NAV_ITEMS.map((item) => `
          <a href="${item.page}" class="sidebar-link ${item.page === active ? "active" : ""}" data-nav-link>
            ${iconSvg(item.icon)}<span>${item.label}</span>
          </a>`).join("")}
      </nav>
      <div class="sidebar-footer">
        <a href="profile.html" class="sidebar-user" style="display:flex;">
          <span class="avatar" data-user-initial>${user ? user.avatarInitials : ""}</span>
          <span>
            <span class="sidebar-user-name" data-user-name style="display:block;">${user ? user.name : ""}</span>
            <span class="sidebar-user-email" data-user-email style="display:block;">${user ? user.email : ""}</span>
          </span>
        </a>
        <button class="btn btn-ghost btn-sm btn-block" style="margin-top: var(--space-3); justify-content:flex-start;" data-logout>
          Log out
        </button>
      </div>`;
  }

  function renderTopbar(user, pageTitle) {
    const topbar = Utils.qs("#topbar");
    if (!topbar) return;
    topbar.innerHTML = `
      <a href="dashboard.html" class="brand"><span class="brand-mark"></span>Clearing</a>
      <div style="display:flex; align-items:center; gap: var(--space-3);">
        <span style="font-size: var(--text-sm); color: var(--text-secondary);">${pageTitle || ""}</span>
        <a href="profile.html" class="avatar" data-user-initial style="text-decoration:none;">${user ? user.avatarInitials : ""}</a>
      </div>`;
  }

  function renderBottomNav() {
    const nav = Utils.qs("#bottom-nav");
    if (!nav) return;
    const active = currentPage();
    const items = NAV_ITEMS.filter((i) => i.page !== "profile.html").concat(NAV_ITEMS.find((i) => i.page === "profile.html"));
    nav.innerHTML = `<div class="bottom-nav-inner">
      ${items.map((item) => `
        <a href="${item.page}" class="bottom-nav-link ${item.page === active ? "active" : ""}" data-nav-link>
          ${iconSvg(item.icon)}<span>${item.label}</span>
        </a>`).join("")}
    </div>`;
  }

  function requireAuth() {
    const session = Api.getSession();
    if (!session) {
      window.location.href = "login.html";
      return false;
    }
    return true;
  }


function bindLogout() {
  document.body.addEventListener("click", (event) => {
    const btn = event.target.closest("[data-logout]");
    if (!btn) return;

    Utils.storageRemove("session");
    Utils.storageRemove("user");

    window.location.replace("login.html");
  });
}


  function bindMobileNav() {
    document.body.addEventListener("click", (event) => {
      const toggle = event.target.closest("[data-menu-toggle]");
      const historyPanel = Utils.qs(".chat-history");
      if (toggle && historyPanel) historyPanel.classList.toggle("open");
    });
  }


async function initShell(pageTitle) {
  if (!requireAuth()) return null;

  try {
    const user = await Api.getCurrentUser();

    renderSidebar(user);
    renderTopbar(user, pageTitle);
    renderBottomNav();
    bindLogout();
    bindMobileNav();

    return user;
  } catch (error) {
    console.error("Session validation failed:", error);

    Utils.storageRemove("session");
    Utils.storageRemove("user");

    window.location.replace("login.html");
    return null;
  }
}


  return { requireAuth, initShell };
})();

document.addEventListener("DOMContentLoaded", () => {
  if (USE_MOCK_DATA && !USE_REAL_AUTH_AND_CHAT) MockData.seedIfEmpty();
});

