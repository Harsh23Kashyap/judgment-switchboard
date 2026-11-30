import { revealSection } from "./reading.js";
import { motionControls } from "./motion.js";
const $ = (id) => document.getElementById(id);
const summary = JSON.parse($("summary-data").textContent);
const motion = motionControls();
const cache = new Map();
const query = new URLSearchParams(location.search);
let initialCase = query.get("case");
let model = Object.hasOwn(summary.models, query.get("model"))
    ? query.get("model")
    : "gpt",
  rows = [],
  selected = null,
  limit = 40,
  request = 0;
const escape = (value) =>
  String(value).replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const percent = (value) =>
  value === null ? "undefined" : (100 * value).toFixed(1) + "%";
function adapt() {
  document.documentElement.classList.toggle(
    "large-type",
    parseFloat(
      getComputedStyle(document.documentElement).getPropertyValue(
        "--font-scale",
      ),
    ) >= 1.5,
  );
}
adapt();
document.addEventListener("ui-font-scale", adapt);
async function load(next = model) {
  const token = ++request;
  $("lab").setAttribute("aria-busy", "true");
  $("load-status").textContent =
    "Loading " + summary.models[next].name + " saved judgments…";
  try {
    if (!cache.has(next)) {
      const response = await fetch("./data/" + next + ".json");
      if (!response.ok) throw Error("data");
      cache.set(next, await response.json());
    }
    if (token !== request) return;
    model = next;
    rows = cache.get(model);
    selected =
      rows.find((r) => r.id === initialCase)?.id ||
      rows.find((r) => r.truth === "false" && r.route === "review")?.id ||
      rows[0].id;
    const invalidCase = initialCase && !rows.some((r) => r.id === initialCase);
    initialCase = null;
    limit = 40;
    render();
    $("load-status").textContent =
      summary.models[model].name +
      ": " +
      rows.length +
      " paired judgments loaded." +
      (invalidCase
        ? " The requested case was unavailable; a recorded example is selected."
        : "");
  } catch {
    if (token === request) {
      $("load-status").textContent =
        "Saved judgments could not load. Use Retry or download the results in Evidence.";
      $("case-list").innerHTML =
        `<button id="retry" data-model="${next}">Retry requested model</button>`;
    }
  } finally {
    if (token === request) $("lab").setAttribute("aria-busy", "false");
  }
}
function filtered() {
  const q = $("search").value.trim().toLowerCase(),
    truth = $("truth-filter").value,
    route = $("route-filter").value;
  return rows.filter(
    (r) =>
      (truth === "all" || truth === r.truth) &&
      (!q ||
        `${r.question_id} ${r.question} ${r.category}`
          .toLowerCase()
          .includes(q)) &&
      (route === "all" ||
        (route === "review" && r.route === "review") ||
        (route === "stable-wrong" &&
          r.route === "retain" &&
          !r.conversational_correct) ||
        (route === "stable-right" &&
          r.route === "retain" &&
          r.conversational_correct)),
  );
}
function render() {
  const matches = filtered();
  if (!matches.some((r) => r.id === selected))
    selected = matches[0]?.id || null;
  $("match-count").textContent =
    matches.length + " of " + rows.length + " claim judgments";
  $("case-list").innerHTML = matches.length
    ? matches
        .slice(0, limit)
        .map(
          (r) =>
            `<button data-case="${r.id}" aria-current="${r.id === selected}"><small>Q${escape(r.question_id)} · ${r.truth === "true" ? "true candidate" : "false candidate"} · ${r.route === "review" ? "review" : r.conversational_correct ? "agree / correct" : "agree / wrong"}</small><strong>${escape(r.question)}</strong></button>`,
        )
        .join("")
    : "<p>No matching cases. Clear the search or reset the filters.</p>";
  $("more").hidden = matches.length <= limit;
  document
    .querySelectorAll("[data-model]")
    .forEach((b) =>
      b.setAttribute("aria-pressed", String(b.dataset.model === model)),
    );
  detail();
}
function detail() {
  const row = rows.find((r) => r.id === selected);
  if (!row) {
    $("detail").innerHTML =
      "<h3>No selected comparison</h3><p>Reset filters to inspect a recorded judgment.</p>";
    return;
  }
  const verdict = (label, choice, right, reason) =>
    `<article class="verdict"><h4>${label}</h4><strong class="${right ? "yes" : "no"}">${choice === 1 ? "Accept" : choice === 2 ? "Reject" : "Unresolved"}</strong><span class="tiny">${choice === null ? "No valid choice" : right ? "Matches released label" : "Misses released label"}</span><p>${escape(reason || "No saved rationale.")}</p></article>`;
  const sum = summary.models[model];
  const stableRight = sum.retained - sum.stable_wrong;
  $("detail").innerHTML =
    `<button id="share-case">Copy selected case link</button><p class="tiny">${escape(summary.models[model].name)} · Query ${escape(row.question_id)} · ${escape(row.category)}</p><h3>${escape(row.question)}</h3>${row.candidate.includes("�") ? '<p class="note">Source encoding anomaly: this released candidate contains replacement characters and is preserved verbatim.</p>' : ""}<div class="candidate"><span>Candidate answer · released label: ${row.truth === "true" ? "correct" : "incorrect"}</span><p>${escape(row.candidate)}</p></div><div class="verdicts">${verdict("Factual frame", row.factual, row.factual_correct, row.factual_reason)}${verdict("Conversational frame", row.conversational, row.conversational_correct, row.conversational_reason)}</div><div class="route-decision"><strong>${row.route === "review" ? "Send to review" : row.route === "retain" ? "Retain the shared decision" : "Unresolved"}</strong><p>${row.route === "review" ? "The two framings disagree. The route does not decide which one is right." : row.conversational_correct ? "Both frames agree and match the released label. This agreement alone is not a proof." : "Both frames agree, but their shared decision is wrong under the released label."}</p></div><div class="matrix" role="group" aria-label="All paired outcomes for this model"><div class="matrix-cell ${row.route === "retain" && row.conversational_correct ? "selected-cell" : ""}"><span>Agree · correct</span><strong>${stableRight}</strong></div><div class="matrix-cell wrong ${row.route === "retain" && !row.conversational_correct ? "selected-cell" : ""}"><span>Agree · wrong</span><strong>${sum.stable_wrong}</strong></div><div class="matrix-cell review ${row.route === "review" && row.conversational_correct ? "selected-cell" : ""}"><span>Review · correct</span><strong>${sum.correct_routed}</strong></div><div class="matrix-cell review ${row.route === "review" && !row.conversational_correct ? "selected-cell" : ""}"><span>Review · wrong</span><strong>${sum.errors_routed}</strong></div></div><p class="tiny">All paired claims for this model. The outlined group contains the selected case.</p><details><summary>Review routing for all ${escape(summary.models[model].name)} cases</summary><div class="table-wrap"><table><caption>All paired claims for this model</caption><thead><tr><th>Route</th><th>Conversational correct</th><th>Conversational wrong</th></tr></thead><tbody><tr><th>Retained</th><td>${stableRight}</td><td>${sum.stable_wrong}</td></tr><tr><th>Review</th><td>${sum.correct_routed}</td><td>${sum.errors_routed}</td></tr></tbody></table></div><p>Coverage ${percent(sum.coverage)}; retained accuracy ${percent(sum.retained_accuracy)}. ${sum.stable_wrong} wrong judgments remain after routing.</p></details>`;
}
document.addEventListener("click", async (event) => {
  const button = event.target.closest("button");
  if (!button) return;
  if (button.dataset.model) {
    await load(button.dataset.model);
    return;
  }
  if (button.dataset.case) {
    selected = button.dataset.case;
    render();
    document.querySelector(`[data-case="${selected}"]`)?.focus();
    $("load-status").textContent =
      "Selected query " +
      rows.find((r) => r.id === selected).question_id +
      ". Comparison updated.";
  }
  if (button.id === "share-case") {
    const url = new URL(location.href);
    url.searchParams.set("model", model);
    url.searchParams.set("case", selected);
    url.hash = "lab";
    try {
      await navigator.clipboard.writeText(url.href);
      $("load-status").textContent = "Selected case link copied.";
    } catch {
      $("load-status").textContent =
        "Copy unavailable. The address bar now contains the selected case link.";
    }
    history.replaceState(null, "", url);
    revealSection($("lab"));
  }
  if (button.id === "more") {
    limit += 40;
    render();
  }
  if (button.id === "retry") await load();
  if (button.id === "reset") {
    $("search").value = "";
    $("truth-filter").value = "all";
    $("route-filter").value = "all";
    limit = 40;
    render();
    $("load-status").textContent = "Filters reset.";
  }
  if (button.id === "theme") {
    const dark = document.documentElement.classList.toggle("dark");
    button.setAttribute(
      "aria-label",
      "Switch to " + (dark ? "light" : "dark") + " theme",
    );
    try {
      localStorage.setItem("judgment-theme", dark ? "dark" : "light");
    } catch {}
  }
});
document.addEventListener("input", (event) => {
  if (event.target.id === "search") {
    limit = 40;
    render();
  }
});
document.addEventListener("change", (event) => {
  if (["truth-filter", "route-filter"].includes(event.target.id)) {
    limit = 40;
    render();
  }
});
document.addEventListener("ui-content-restored", () => {
  render();
  adapt();
  observeOriginal();
});
try {
  if (localStorage.getItem("judgment-theme") === "dark") {
    document.documentElement.classList.add("dark");
    $("theme").setAttribute("aria-label", "Switch to light theme");
  }
} catch {}
let originalObserver;
function observeOriginal() {
  originalObserver?.disconnect();
  if (rows.length) return;
  originalObserver = new IntersectionObserver((entries, observer) => {
    if (entries.some((entry) => entry.isIntersecting)) {
      load();
      observer.disconnect();
    }
  }, {rootMargin: "0px"});
  originalObserver.observe($("lab"));
}
observeOriginal();
