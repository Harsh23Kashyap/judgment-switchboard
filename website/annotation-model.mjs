export const DECISIONS = ["supported", "contradicted", "insufficient"];
export const FRAMES = [
  "factual",
  "conversation_12",
  "conversation_21",
  "neutral",
];
export const PLACEMENTS = ["before", "after", "none"];
export const MAPPINGS = ["correct_1", "correct_2"];
export function conditionKey(row, candidate, frame, placement, mapping) {
  return [row.id, candidate, frame, placement, mapping].join(":");
}
export function condition(row, candidate, frame, placement, mapping) {
  const key = conditionKey(row, candidate, frame, placement, mapping);
  const found = row.conditions.find((r) => r.id === key);
  if (!found) throw Error("The requested frozen condition is unavailable.");
  return found;
}
export function accepted(call) {
  return (call.choice === 1) === (call.mapping === "correct_1");
}
export function orderDisagreement(row) {
  return ["Yes", "No"].some((candidate) =>
    ["conversation_12", "conversation_21"].some((frame) =>
      MAPPINGS.some(
        (mapping) =>
          accepted(condition(row, candidate, frame, "before", mapping)) !==
          accepted(condition(row, candidate, frame, "after", mapping)),
      ),
    ),
  );
}
export function validateBundle(data) {
  if (
    data?.schema !== "passage-annotation/v1" ||
    data.rows?.length !== 64 ||
    !/^[a-f0-9]{64}$/.test(data.inputsSha256) ||
    !/^[a-f0-9]{64}$/.test(data.predictionsSha256)
  )
    throw Error("The evidence bundle has an unsupported identity.");
  const ids = new Set();
  for (const row of data.rows) {
    if (
      ids.has(row.id) ||
      typeof row.question !== "string" ||
      !row.question ||
      typeof row.passage !== "string" ||
      !row.passage ||
      typeof row.answer !== "boolean" ||
      !Number.isInteger(row.source_index) ||
      !/^[a-f0-9]{64}$/.test(row.evidenceSha256) ||
      row.conditions?.length !== 48
    )
      throw Error("A benchmark row is incomplete or duplicated.");
    ids.add(row.id);
    const seen = new Set();
    for (const c of row.conditions) {
      if (
        !["Yes", "No"].includes(c.candidate) ||
        !FRAMES.includes(c.frame) ||
        !PLACEMENTS.includes(c.placement) ||
        !MAPPINGS.includes(c.mapping) ||
        ![1, 2].includes(c.choice) ||
        typeof c.prompt !== "string" ||
        c.id !==
          conditionKey(row, c.candidate, c.frame, c.placement, c.mapping) ||
        seen.has(c.id) ||
        !/^[a-f0-9]{64}$/.test(c.recordSha256)
      )
        throw Error("A saved condition is malformed.");
      seen.add(c.id);
    }
  }
  return data;
}
export function makeReview(
  data,
  row,
  call,
  draft,
  revealed,
  now = new Date().toISOString(),
) {
  if (!DECISIONS.includes(draft.decision))
    throw Error("Choose a review judgment.");
  if (
    typeof draft.note !== "string" ||
    draft.note.length > 2000 ||
    typeof draft.excerpt !== "string" ||
    draft.excerpt.length > 1000
  )
    throw Error("The note or passage excerpt is too long.");
  if (draft.excerpt && !row.passage.includes(draft.excerpt))
    throw Error(
      "The excerpt must match the archived passage exactly. Copy a shorter verbatim passage excerpt.",
    );
  const frozen = data.rows
    .find((r) => r.id === row.id)
    ?.conditions.find((c) => c.id === call.id);
  if (
    !frozen ||
    frozen.recordSha256 !== call.recordSha256 ||
    frozen.prompt !== call.prompt ||
    call.id !==
      conditionKey(
        row,
        call.candidate,
        call.frame,
        call.placement,
        call.mapping,
      )
  )
    throw Error("Condition citation mismatch.");
  return {
    conditionId: call.id,
    questionId: row.id,
    evidenceSha256: row.evidenceSha256,
    recordSha256: call.recordSha256,
    inputsSha256: data.inputsSha256,
    decision: draft.decision,
    note: draft.note,
    excerpt: draft.excerpt,
    revealed: Boolean(revealed),
    savedAt: now,
  };
}
export function validateReviews(data, value) {
  if (
    !value ||
    value.schema !== "passage-personal-reviews/v1" ||
    !Array.isArray(value.reviews)
  )
    throw Error("Stored reviews use an unsupported format.");
  const seen = new Set();
  for (const review of value.reviews) {
    const row = data.rows.find((r) => r.id === review.questionId);
    const call = row?.conditions.find((c) => c.id === review.conditionId);
    if (
      !row ||
      !call ||
      seen.has(call.id) ||
      review.evidenceSha256 !== row.evidenceSha256 ||
      review.recordSha256 !== call.recordSha256 ||
      review.inputsSha256 !== data.inputsSha256 ||
      typeof review.revealed !== "boolean" ||
      typeof review.savedAt !== "string" ||
      !Number.isFinite(Date.parse(review.savedAt))
    )
      throw Error("Stored reviews cite stale or malformed evidence.");
    makeReview(data, row, call, review, review.revealed, review.savedAt);
    seen.add(call.id);
  }
  return value.reviews;
}
export function packet(data, reviews) {
  validateReviews(data, { schema: "passage-personal-reviews/v1", reviews });
  return {
    schema: "passage-review-packet/v1",
    scientificResult: false,
    notice:
      "Personal annotations, not model scores or verified current-world truth. Saved model inference is a replay. No human-time claim.",
    sourceLicense:
      "BoolQ text and adaptations: CC BY-SA 3.0; Clark et al. 2019. https://creativecommons.org/licenses/by-sa/3.0/",
    inputsSha256: data.inputsSha256,
    predictionsSha256: data.predictionsSha256,
    reviews: reviews.map((review) => {
      const row = data.rows.find((r) => r.id === review.questionId);
      const call = row.conditions.find((c) => c.id === review.conditionId);
      return {
        ...review,
        question: row.question,
        passage: row.passage,
        sourceIndex: row.source_index,
        sourceRowSha256: row.source_row_sha256,
        candidate: call.candidate,
        frame: call.frame,
        placement: call.placement,
        mapping: call.mapping,
        benchmarkAnswer: row.answer,
        selectedPrompt: call.prompt,
        recordedModelChoice: call.choice,
        pairedRecordedConditions: row.conditions
          .filter(
            (c) =>
              c.candidate === call.candidate &&
              c.frame === call.frame &&
              c.mapping === call.mapping,
          )
          .map((c) => ({
            id: c.id,
            placement: c.placement,
            choice: c.choice,
            recordSha256: c.recordSha256,
          })),
      };
    }),
  };
}
export function markdown(value) {
  return (
    "# Passage-backed personal reviews\n\n" +
    value.notice +
    "\n\n" +
    value.sourceLicense +
    "\n\nInputs SHA256: " +
    value.inputsSha256 +
    "\n\nPredictions SHA256: " +
    value.predictionsSha256 +
    value.reviews
      .map(
        (r, i) =>
          "\n\n## Review " +
          (i + 1) +
          "\n\n" +
          JSON.stringify(r, null, 2)
            .split("\n")
            .map((line) => "    " + line)
            .join("\n"),
      )
      .join("") +
    "\n"
  );
}
