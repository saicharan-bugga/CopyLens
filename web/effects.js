"use strict";
/* The ranked list shows five pairs at a time; the rest are reached by scrolling inside it. */
(() => {
  const SHOWN = 5;
  const list = document.getElementById("list");
  const hint = document.createElement("p");
  hint.className = "hint slide-hint";
  list.after(hint);
  let queued = 0;
  const fit = () => {
    queued = 0;
    const rows = list.querySelectorAll(".pair");
    const height = rows.length > SHOWN ? rows[SHOWN].offsetTop - rows[0].offsetTop : 0;   // 0 while hidden
    const wanted = height ? height + "px" : "";
    if (list.style.maxHeight !== wanted) list.style.maxHeight = wanted;
    hint.hidden = rows.length <= SHOWN;
    hint.textContent = `Showing ${SHOWN} at a time. Scroll the list to see all ${rows.length} pairs ↓`;
  };
  const later = () => { queued = queued || requestAnimationFrame(fit); };
  new MutationObserver(later).observe(list, { childList: true });
  new ResizeObserver(later).observe(list);
  const top = () => list.scrollTop = 0;
  document.getElementById("filters").addEventListener("click", top);
  document.getElementById("search").addEventListener("input", top);
  fit();
})();

/* The "How it works" tabs. */
(() => {
  const tabs = [...document.querySelectorAll(".steps [role=tab]")];
  const show = chosen => tabs.forEach(tab => {
    const on = tab === chosen;
    tab.setAttribute("aria-selected", on);
    tab.tabIndex = on ? 0 : -1;
    document.getElementById(tab.getAttribute("aria-controls")).hidden = !on;
  });
  tabs.forEach((tab, i) => {
    tab.addEventListener("click", () => show(tab));
    tab.addEventListener("keydown", event => {
      const move = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
      if (!move) return;
      const next = tabs[(i + move + tabs.length) % tabs.length];
      show(next);
      next.focus();
    });
  });
  if (tabs.length) show(tabs[0]);
})();

/* Small motion touches: sections rise into view, cards tilt towards the pointer. */
(() => {
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;

  const watcher = new IntersectionObserver(entries => {
    for (const entry of entries) {
      if (!entry.isIntersecting) continue;
      entry.target.classList.add("in");
      watcher.unobserve(entry.target);
    }
  }, { threshold: 0.08 });
  document.querySelectorAll(".cards li, .figures, #visuals, #pairs").forEach((node, i) => {
    node.classList.add("reveal");
    node.style.transitionDelay = (node.tagName === "LI" ? (i % 5) * 90 : 0) + "ms";
    node.addEventListener("transitionend", () => node.style.transitionDelay = "", { once: true });
    watcher.observe(node);
  });

  const TILT = ".stat, .cards li, .note";
  let last = null;
  const rest = () => {
    if (last) last.style.transform = "";
    last = null;
  };
  document.addEventListener("pointermove", event => {
    const card = event.target.closest ? event.target.closest(TILT) : null;
    if (card !== last) rest();
    if (!card || event.pointerType === "touch") return;
    const box = card.getBoundingClientRect();
    const x = (event.clientX - box.left) / box.width, y = (event.clientY - box.top) / box.height;
    card.style.setProperty("--mx", x * 100 + "%");
    card.style.setProperty("--my", y * 100 + "%");
    card.style.transform = `perspective(700px) rotateX(${(0.5 - y) * 7}deg) rotateY(${(x - 0.5) * 9}deg) translateY(-3px)`;
    last = card;
  }, { passive: true });
  document.addEventListener("pointerleave", rest);
})();
