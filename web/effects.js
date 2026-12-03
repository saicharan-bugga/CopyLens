"use strict";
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
  document.querySelectorAll("#how .steps li, #visuals, #pairs").forEach((node, i) => {
    node.classList.add("reveal");
    node.style.transitionDelay = (node.tagName === "LI" ? (i % 5) * 90 : 0) + "ms";
    node.addEventListener("transitionend", () => node.style.transitionDelay = "", { once: true });
    watcher.observe(node);
  });

  const TILT = ".stat, .steps li, .note";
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
