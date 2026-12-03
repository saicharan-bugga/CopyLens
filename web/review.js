"use strict";
/* The reviewer's own decision and note for each pair, remembered in this browser. */

const DECISIONS = {
  concern: "Concern confirmed",
  discuss: "Talk to students",
  cleared: "Cleared",
};
const STORE = "copylens-decisions";

// Includes the text lengths, so an edited submission does not inherit an old decision.
function pairKey(pair) {
  return JSON.stringify([pair.a, pair.b, report.texts[pair.a].length, report.texts[pair.b].length]);
}

let memory = {};
try { memory = JSON.parse(localStorage.getItem(STORE)) || {}; } catch { /* start empty */ }

const reviewOf = pair => memory[pairKey(pair)] || { decision: "", note: "" };

function saveReview(pair, changes) {
  const entry = { ...reviewOf(pair), ...changes };
  if (entry.decision || entry.note) memory[pairKey(pair)] = entry;
  else delete memory[pairKey(pair)];
  try { localStorage.setItem(STORE, JSON.stringify(memory)); } catch { /* storage unavailable */ }
}

function showDecision(pair, onChange) {
  const buttons = Object.entries(DECISIONS).map(([value, label]) => {
    const button = el("button", label);
    button.type = "button";
    button.setAttribute("aria-pressed", reviewOf(pair).decision === value);
    button.addEventListener("click", () => {
      // pressing the chosen decision again removes it
      saveReview(pair, { decision: reviewOf(pair).decision === value ? "" : value });
      showDecision(pair, onChange);
      $("decisions").children[Object.keys(DECISIONS).indexOf(value)].focus();
      onChange();
    });
    return button;
  });
  $("decisions").replaceChildren(...buttons);
  $("note").value = reviewOf(pair).note;
  $("note").oninput = () => { saveReview(pair, { note: $("note").value }); onChange(); };
}
