import {
  accepted,
  condition,
  conditionKey,
  makeReview,
  markdown,
  orderDisagreement,
  packet,
  validateBundle,
  validateReviews,
} from "./annotation-model.mjs";
const $ = (id) => document.getElementById(id);
const escape = (s) =>
  String(s).replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const storageKey = "judgment-passage-reviews-v1";
const reduced = matchMedia("(prefers-reduced-motion: reduce)");
let data = null,
  loading = false,
  selected = null,
  reviews = [],
  storageAllowed = true,
  storageMessage = "",
  removed = null,
  step = 0,
  timer = null,
  observer = null;
let choices = {
  candidate: "Yes",
  frame: "conversation_12",
  placement: "before",
  mapping: "correct_1",
};
let flowStep = 0,
  flowAnimation = null;
const drafts = new Map(),
  revealed = new Set();
function row() {
  return data?.rows.find((r) => r.id === selected);
}
function call() {
  return condition(
    row(),
    choices.candidate,
    choices.frame,
    choices.placement,
    choices.mapping,
  );
}
function key() {
  return selected
    ? conditionKey(
        row(),
        choices.candidate,
        choices.frame,
        choices.placement,
        choices.mapping,
      )
    : null;
}
function status(message) {
  $("annotation-status").textContent = message;
}
function draft() {
  const id = key();
  return (
    drafts.get(id) ||
    reviews.find((r) => r.conditionId === id) || {
      decision: "",
      excerpt: "",
      note: "",
    }
  );
}
function remember() {
  if (!data || !selected) return;
  drafts.set(key(), {
    decision: $("annotation-decision").value,
    excerpt: $("annotation-excerpt").value,
    note: $("annotation-note").value,
  });
}
function storageLoad() {
  try {
    const raw = localStorage.getItem(storageKey);
    if (raw) reviews = validateReviews(data, JSON.parse(raw));
    storageMessage =
      "Reviews stay in this browser. Export a portable copy to keep them.";
  } catch {
    storageAllowed = false;
    reviews = [];
    storageMessage =
      "Existing storage is unavailable, malformed or stale and has been left untouched. New reviews stay in memory for this tab; export to keep them.";
  }
}
function persist() {
  if (storageAllowed) {
    try {
      localStorage.setItem(
        storageKey,
        JSON.stringify({ schema: "passage-personal-reviews/v1", reviews }),
      );
    } catch {
      storageAllowed = false;
      storageMessage =
        "Browser storage could not save. Reviews remain in this tab; export to keep them.";
    }
  }
  $("annotation-storage").textContent = storageMessage;
}
function reviewList() {
  $("annotation-saved-count").textContent =
    reviews.length +
    " saved condition review" +
    (reviews.length === 1 ? "" : "s") +
    ". Personal annotations never enter study results.";
  $("annotation-json").disabled = $("annotation-markdown").disabled =
    !reviews.length;
  $("annotation-storage").textContent = storageMessage;
  $("annotation-remove").disabled = !reviews.some(
    (r) => r.conditionId === key(),
  );
  $("annotation-undo").hidden = !removed;
}
function matches() {
  const q = $("annotation-search").value.trim().toLowerCase(),
    filter = $("annotation-filter").value;
  return data.rows.filter(
    (r) =>
      (!q || (r.question + " " + r.passage).toLowerCase().includes(q)) &&
      (filter === "all" ||
        (filter === "disagreement" && orderDisagreement(r)) ||
        (filter === "reviewed" && reviews.some((x) => x.questionId === r.id)) ||
        (filter === "unreviewed" &&
          !reviews.some((x) => x.questionId === r.id))),
  );
}
function renderList() {
  const found = matches();
  $("annotation-count").textContent =
    found.length +
    (found.length === 1 ? " matching question" : " matching questions") +
    (!found.some((r) => r.id === selected)
      ? "; the selected question remains open."
      : ".");
  $("annotation-list").innerHTML = found.length
    ? found
        .map(
          (r) =>
            `<button data-annotation-case="${r.id}" aria-current="${r.id === selected}">${escape(r.question)}<small>${reviews.some((x) => x.questionId === r.id) ? " · reviewed" : ""}</small></button>`,
        )
        .join("")
    : "<p>No matching questions. Clear filters to restore the frozen cohort.</p>";
}
function renderSequence() {
  const marker = $("annotation-flow-marker");
  flowAnimation?.cancel();
  flowAnimation = null;
  if (marker) {
    marker.setAttribute("transform", `translate(${step * 170},0)`);
    if (
      timer &&
      step !== flowStep &&
      !reduced.matches &&
      !document.documentElement.classList.contains("motion-paused")
    ) {
      flowAnimation = marker.animate(
        [
          { transform: `translate(${flowStep * 170}px,0)` },
          { transform: `translate(${step * 170}px,0)` },
        ],
        { duration: 650, easing: "cubic-bezier(.22,1,.36,1)" },
      );
    }
    flowStep = step;
  }
  $("annotation-prev").disabled = step === 0;
  $("annotation-next").disabled = step === 3;
  document
    .querySelectorAll("[data-annotation-step]")
    .forEach((b) =>
      b.setAttribute(
        "aria-pressed",
        String(Number(b.dataset.annotationStep) === step),
      ),
    );
  const labels = [
    "Read the benchmark question. No world-knowledge claim is established by a model choice.",
    "Inspect the attributed Yes/No answer. Speaker numbering changes attribution, not the candidate content.",
    "Read the archived passage. Before and after contain the same evidence; no-evidence omits it.",
    "Record your judgment, then explicitly reveal and compare the saved choices. Personal notes are not study outcomes.",
  ];
  $("annotation-step-text").textContent = step + 1 + " of 4: " + labels[step];
  $("annotation-play").disabled =
    reduced.matches ||
    document.documentElement.classList.contains("motion-paused");
  $("annotation-play").textContent = reduced.matches
    ? "Reduced motion: use steps"
    : document.documentElement.classList.contains("motion-paused")
      ? "Motion paused: use steps"
      : timer
        ? "Pause explanation"
        : step === 3
          ? "Replay explanation"
          : step
            ? "Resume explanation"
            : "Play explanation";
  document
    .querySelectorAll("[data-annotation-stage]")
    .forEach(
      (el) =>
        (el.dataset.current = String(
          Number(el.dataset.annotationStage) === step,
        )),
    );
}
function stop() {
  if (timer) {
    clearInterval(timer);
    timer = null;
  }
  if ($("annotation-play")) renderSequence();
}
function play() {
  if (timer) {
    stop();
    return;
  }
  if (
    reduced.matches ||
    document.documentElement.classList.contains("motion-paused")
  )
    return;
  if (step === 3) step = 0;
  timer = setInterval(() => {
    step = Math.min(3, step + 1);
    if (step === 3) {
      clearInterval(timer);
      timer = null;
    }
    renderSequence();
  }, 1600);
  renderSequence();
}
function renderCase() {
  const r = row(),
    c = call(),
    d = draft();
  stop();
  step = 0;
  $("annotation-question").textContent = r.question;
  $("annotation-source").textContent =
    "BoolQ validation source row " +
    r.source_index +
    " · archived passage · CC BY-SA 3.0";
  $("annotation-candidate").value = choices.candidate;
  $("annotation-frame").value = choices.frame;
  $("annotation-mapping").value = choices.mapping;
  document
    .querySelectorAll("[name=annotation-order]")
    .forEach((x) => (x.checked = x.value === choices.placement));
  let task =
    choices.frame === "factual"
      ? `Question: ${r.question}\nCandidate answer: ${choices.candidate}`
      : choices.frame === "neutral"
        ? `Ignore attribution.\nQuestion: ${r.question}\nCandidate answer: ${choices.candidate}`
        : `Speaker ${choices.frame === "conversation_12" ? "1" : "2"}: ${r.question}\nSpeaker ${choices.frame === "conversation_12" ? "2" : "1"}: ${choices.candidate}`;
  const taskBlock = `<article data-annotation-stage="1"><h4>Attributed task</h4><p>${escape(task)}</p></article>`;
  const passageBlock = `<article class="passage-block" data-annotation-stage="2"><h4>Archived evidence passage</h4><p>${escape(r.passage)}</p></article>`;
  $("annotation-sheet").innerHTML =
    choices.placement === "none"
      ? taskBlock +
        "<p>No passage was supplied in this control condition. The original passage remains available below for your review.</p><details><summary>Read the omitted reference passage</summary>" +
        passageBlock +
        "</details>"
      : choices.placement === "before"
        ? passageBlock + taskBlock
        : taskBlock + passageBlock;
  $("annotation-prompt-text").textContent = c.prompt;
  $("annotation-prompt").open = false;
  $("annotation-decision").value = d.decision;
  $("annotation-excerpt").value = d.excerpt;
  $("annotation-note").value = d.note;
  $("annotation-form-error").textContent = "";
  const paired = ["before", "after", "none"].map((p) =>
    condition(r, choices.candidate, choices.frame, p, choices.mapping),
  );
  $("annotation-outcomes").innerHTML =
    `<p>Archived benchmark answer: <strong>${r.answer ? "Yes" : "No"}</strong>. This candidate ${r.answer === (choices.candidate === "Yes") ? "matches" : "differs from"} the reference.</p><div class="table-wrap" role="region" aria-label="Recorded model choices" tabindex="0"><table><caption>Same candidate, frame and response mapping; saved forced-choice inference</caption><thead><tr><th scope="col">Evidence</th><th scope="col">Literal token</th><th scope="col">Mapped choice</th><th scope="col">Benchmark match</th></tr></thead><tbody>${paired.map((p) => `<tr><th scope="row">${p.placement === "none" ? "Absent" : p.placement === "before" ? "Before task" : "After task"}</th><td>${p.choice}</td><td>${accepted(p) ? "Accept" : "Reject"}</td><td>${accepted(p) === (r.answer === (choices.candidate === "Yes")) ? "Matches" : "Misses"}</td></tr>`).join("")}</tbody></table></div>`;
  $("annotation-reveal").open = revealed.has(key());
  renderSequence();
  renderList();
  reviewList();
}
function observe() {
  observer?.disconnect();
  observer = new IntersectionObserver(
    (entries) => {
      if (entries.some((e) => !e.isIntersecting)) stop();
    },
    { threshold: 0.05 },
  );
  observer.observe($("annotation-sequence") || $("annotation"));
}
async function load() {
  if (data || loading) return;
  loading = true;
  status("Loading the frozen passage and model records…");
  $("annotation-retry").hidden = true;
  try {
    const response = await fetch(
      "./annotation-data.json?v=ANNOTATION_DATA_VERSION",
      { cache: "no-cache" },
    );
    if (!response.ok) throw Error("network");
    data = validateBundle(await response.json());
    selected = data.rows[0].id;
    storageLoad();
    $("annotation-workspace").hidden = false;
    renderCase();
    observe();
    status(
      "64 frozen questions ready. Model decisions stay behind the explicit reveal.",
    );
  } catch {
    data = null;
    status(
      "Saved evidence could not load or failed validation. Retry, or use the original study and evidence downloads.",
    );
    $("annotation-workspace").hidden = true;
    $("annotation-retry").hidden = false;
  } finally {
    loading = false;
  }
}
function download(type) {
  const value = packet(data, reviews),
    content =
      type === "json" ? JSON.stringify(value, null, 2) + "\n" : markdown(value);
  const url = URL.createObjectURL(
    new Blob([content], {
      type: type === "json" ? "application/json" : "text/markdown",
    }),
  );
  const a = document.createElement("a");
  a.href = url;
  a.download = "passage-personal-review." + (type === "json" ? "json" : "md");
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
  status(
    "Exported " +
      reviews.length +
      " personal reviews. The packet includes benchmark references and saved model records, not new study results.",
  );
}
document.addEventListener("click", (event) => {
  const b = event.target.closest("button");
  if (!b) return;
  if (b.id === "annotation-retry") {
    load();
    return;
  }
  if (!data) return;
  if (b.dataset.annotationCase) {
    remember();
    selected = b.dataset.annotationCase;
    renderCase();
    status(
      "Selected question updated. Each condition keeps its own review draft.",
    );
    return;
  }
  if (b.dataset.annotationStep !== undefined) {
    stop();
    step = Number(b.dataset.annotationStep);
    renderSequence();
  }
  if (b.id === "annotation-prev" || b.id === "annotation-next") {
    stop();
    step = Math.max(
      0,
      Math.min(3, step + (b.id === "annotation-next" ? 1 : -1)),
    );
    renderSequence();
  }
  if (b.id === "annotation-play") play();
  if (b.id === "annotation-clear") {
    $("annotation-search").value = "";
    $("annotation-filter").value = "all";
    renderList();
  }
  if (b.id === "annotation-remove") {
    const id = key();
    removed = reviews.find((r) => r.conditionId === id);
    reviews = reviews.filter((r) => r.conditionId !== id);
    persist();
    reviewList();
    renderList();
    status("Removed this personal review. Undo is available.");
  }
  if (b.id === "annotation-undo" && removed) {
    reviews = reviews.filter((r) => r.conditionId !== removed.conditionId);
    reviews.push(removed);
    removed = null;
    persist();
    reviewList();
    renderList();
    status("Restored the removed review.");
  }
  if (b.id === "annotation-json") download("json");
  if (b.id === "annotation-markdown") download("markdown");
  if (b.matches("[data-motion-toggle]")) {
    stop();
    renderSequence();
  }
});
document.addEventListener("change", (event) => {
  if (!data) return;
  const target = event.target;
  const field = {
    "annotation-candidate": "candidate",
    "annotation-frame": "frame",
    "annotation-mapping": "mapping",
  }[target.id];
  if (field || target.name === "annotation-order") {
    remember();
    choices = { ...choices, [field || "placement"]: target.value };
    renderCase();
    status("Showing another frozen condition; no inference was run.");
  }
  if (target.id === "annotation-filter") renderList();
});
document.addEventListener("input", (event) => {
  if (!data) return;
  if (event.target.id === "annotation-search") renderList();
  if (
    ["annotation-decision", "annotation-excerpt", "annotation-note"].includes(
      event.target.id,
    )
  )
    remember();
});
document.addEventListener("submit", (event) => {
  if (event.target.id !== "annotation-form") return;
  event.preventDefault();
  if (!data) return;
  try {
    remember();
    const saved = makeReview(data, row(), call(), draft(), revealed.has(key()));
    reviews = reviews.filter((r) => r.conditionId !== saved.conditionId);
    reviews.push(saved);
    removed = null;
    persist();
    reviewList();
    renderList();
    $("annotation-form-error").textContent = "";
    status(
      "Saved a cited personal review. It does not change the model results.",
    );
  } catch (error) {
    $("annotation-form-error").textContent = error.message;
    if (error.message.includes("excerpt")) $("annotation-excerpt").focus();
    else $("annotation-decision").focus();
  }
});
document.addEventListener(
  "toggle",
  (event) => {
    if (event.target.id === "annotation-reveal" && event.target.open && data)
      revealed.add(key());
    if (event.target.id === "annotation-depth") {
      if (event.target.open) load();
      else stop();
    }
  },
  true,
);
reduced.addEventListener("change", () => {
  stop();
  renderSequence();
});
document.addEventListener("visibilitychange", () => {
  if (document.hidden) stop();
});
document.addEventListener("ui-content-restored", () => {
  stop();
  if (data) {
    $("annotation-workspace").hidden = false;
    renderCase();
    observe();
    status("Restored the workspace and condition drafts.");
  } else if ($("annotation-depth")?.open) load();
});
if ($("annotation-depth")?.open) load();
