"use strict";
/* Removes the logo intro when it has finished, or at once on a click or key press. */
(() => {
  const intro = document.getElementById("intro");
  const page = document.documentElement;
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (calm || location.hash === "#demo") {
    intro.remove();
    return;
  }
  page.classList.add("intro-on");

  function enter() {
    page.classList.remove("intro-on");
    intro.remove();
    removeEventListener("keydown", enter);
  }
  intro.addEventListener("click", enter);
  addEventListener("keydown", enter);
  intro.addEventListener("animationstart", e => {
    if (e.animationName === "intro-leave") page.classList.remove("intro-on");
  });
  intro.addEventListener("animationend", e => {
    if (e.animationName === "intro-leave") enter();
  });
})();
