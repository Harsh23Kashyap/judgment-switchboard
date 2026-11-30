import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  accepted,
  condition,
  makeReview,
  markdown,
  packet,
  validateBundle,
  validateReviews,
} from "./annotation-model.mjs";
const data = JSON.parse(
  readFileSync(new URL("./dist/annotation-data.json", import.meta.url)),
);
const row = data.rows[0];
const c = condition(row, "Yes", "conversation_12", "before", "correct_1");
const draft = {
  decision: "supported",
  excerpt: row.passage.slice(0, 40),
  note: "Personal test annotation.",
};
test("reversed token meaning remains distinct from identical saved literal choice", () => {
  validateBundle(data);
  for (const r of data.rows)
    for (const answer of ["Yes", "No"])
      for (const frame of ["conversation_12", "conversation_21"]) {
        const first = condition(r, answer, frame, "before", "correct_1"),
          second = condition(r, answer, frame, "before", "correct_2");
        assert.equal(first.choice, 1);
        assert.equal(second.choice, 1);
        assert.equal(accepted(first), true);
        assert.equal(accepted(second), false);
      }
});
test("review requires an actual verbatim citation and frozen condition identity", () => {
  assert.throws(() =>
    makeReview(
      data,
      row,
      c,
      { ...draft, excerpt: "Not an excerpt from this passage." },
      false,
    ),
  );
  assert.throws(() =>
    makeReview(data, row, { ...c, recordSha256: "0".repeat(64) }, draft, false),
  );
  assert.throws(() =>
    makeReview(
      data,
      row,
      c,
      { ...draft, decision: "approve deployment" },
      false,
    ),
  );
  assert.throws(() =>
    makeReview(data, row, c, { ...draft, note: "x".repeat(2001) }, false),
  );
});
test("stale evidence, duplicate stored entries and malformed reveal flags are rejected", () => {
  const review = makeReview(
    data,
    row,
    c,
    draft,
    false,
    "2026-11-30T10:00:00.000Z",
  );
  const wrap = (reviews) => ({
    schema: "passage-personal-reviews/v1",
    reviews,
  });
  assert.deepEqual(validateReviews(data, wrap([review])), [review]);
  for (const damaged of [
    [review, review],
    [{ ...review, evidenceSha256: "0".repeat(64) }],
    [{ ...review, revealed: "false" }],
  ])
    assert.throws(() => validateReviews(data, wrap(damaged)));
});
test("portable packet keeps source text, conditions and personal judgment separate from scoring", () => {
  const review = makeReview(
      data,
      row,
      c,
      draft,
      false,
      "2026-11-30T10:00:00.000Z",
    ),
    out = packet(data, [review]);
  assert.equal(out.scientificResult, false);
  assert.equal(out.reviews[0].revealed, false);
  assert.equal(out.reviews[0].passage, row.passage);
  assert.equal(out.reviews[0].selectedPrompt, c.prompt);
  assert.equal(out.reviews[0].pairedRecordedConditions.length, 3);
  assert.match(markdown(out), /CC BY-SA 3.0/);
  assert.match(markdown(out), new RegExp(c.recordSha256));
});
test("malformed evidence cannot initialize the review workspace", () => {
  const broken = structuredClone(data);
  broken.rows[0].conditions[0].choice = 4;
  assert.throws(() => validateBundle(broken));
  const duplicate = structuredClone(data);
  duplicate.rows[1] = duplicate.rows[0];
  assert.throws(() => validateBundle(duplicate));
});
