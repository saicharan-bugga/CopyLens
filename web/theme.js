"use strict";
/* Chooses the colour theme before the page is drawn, and remembers the choice. */
(() => {
  const KEY = "copylens-theme";
  const PAGE = { sapphire: "#03070f", crimson: "#080304" };
  const root = document.documentElement;
  let chosen = new URLSearchParams(location.search).get("theme");
  try { chosen = chosen || localStorage.getItem(KEY); } catch { /* storage unavailable */ }

  function apply(name) {
    const theme = PAGE[name] ? name : "sapphire";
    root.dataset.theme = theme;
    document.querySelector('meta[name="theme-color"]').content = PAGE[theme];
    document.querySelectorAll("[data-set]").forEach(b => b.setAttribute("aria-pressed", b.dataset.set === theme));
    dispatchEvent(new Event("themechange"));
    return theme;
  }

  apply(chosen);
  document.addEventListener("DOMContentLoaded", () => {
    apply(root.dataset.theme);
    document.querySelectorAll("[data-set]").forEach(button => button.addEventListener("click", () => {
      const theme = apply(button.dataset.set);
      try { localStorage.setItem(KEY, theme); } catch { /* storage unavailable */ }
    }));
  });
})();
