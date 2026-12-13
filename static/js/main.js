/* Shared UI Interactions for MenuCraft */
document.addEventListener("DOMContentLoaded", () => {
  // Light / Dark theme toggle
  function syncThemeButtons(theme) {
    const isDark = theme === "dark";
    document.querySelectorAll("[data-theme-toggle]").forEach((btn) => {
      btn.setAttribute("aria-pressed", isDark ? "true" : "false");
      btn.setAttribute("aria-label", isDark ? "Switch to light mode" : "Switch to dark mode");
    });
  }

  const initialTheme = document.documentElement.getAttribute("data-theme") || "light";
  syncThemeButtons(initialTheme);

  document.addEventListener("click", (event) => {
    const toggleBtn = event.target.closest("[data-theme-toggle]");
    if (!toggleBtn) return;
    const current = document.documentElement.getAttribute("data-theme") === "dark" ? "dark" : "light";
    const next = current === "dark" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", next);
    try {
      localStorage.setItem("menucraft_theme", next);
    } catch {
      // Ignore storage errors
    }
    syncThemeButtons(next);
  });

  // Mobile navbar toggle on landing page
  const siteHeader = document.getElementById("siteHeader");
  const navToggle = document.getElementById("navToggle");
  if (siteHeader && navToggle) {
    navToggle.addEventListener("click", () => {
      siteHeader.classList.toggle("menu-open");
    });
  }

  // Dismiss flash messages
  document.querySelectorAll(".flash-close").forEach((btn) => {
    btn.addEventListener("click", () => {
      const banner = btn.closest(".flash-banner");
      if (banner) {
        banner.remove();
      }
    });
  });

  // Landing page FAQ accordion
  document.querySelectorAll(".faq-question").forEach((btn) => {
    btn.addEventListener("click", () => {
      const item = btn.closest(".faq-item");
      if (!item) return;
      const wasOpen = item.classList.contains("open");
      document.querySelectorAll(".faq-item").forEach((el) => el.classList.remove("open"));
      if (!wasOpen) {
        item.classList.add("open");
      }
    });
  });
});

