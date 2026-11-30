# Native upgrade QA — 30 November 2026

The new annotation workspace was exercised in Chrome using native CUA input. The private same-origin QA harness renders the actual built app in1200/768/390px frames and keeps a separately rebuilt a7b891d baseline for reading-length comparison. Its scripts, failure server and stored QA notes are not shipped.

Verified: initial64-question load; source passage and exact saved prompt; Yes/No candidate; conversational speaker swap, factual and neutral frames; both response mappings; before/after/absent evidence; zero search matches preserving the selected question; reviewed filter; condition-specific drafts; required native decision selector; invalid verbatim excerpt rejected with field focus; save/reload; reversible removal/Undo; actualJSON/Markdown exports with hashes, passage excerpt and revealed=false when saved before reveal. The first fusion example visibly maps literal1 toAccept under one mapping andReject under the reverse. Actual export bytes were checked separately.

Finite explanation: Play, Pause atstep3, Resume tostep4, Replay endpoint and disabled Next observed. Page pause disables animated playback while direct static step4 works. OS reduced-motion preference and separately timed offscreen stopping remain unverified; source paths are present. A spoken screen-reader session has not been performed.

Editor: Content and Styles source tabs opened, unchanged Styles applied, then Cancel. Workspace controls returned enabled and restored condition/drafts. The preserved original explorer now reattaches its lazy-load observer when editor content is restored; that correction still needs a dedicated final native regression. Original GPT/Gemma/Llama snapshot loads, candidate/outcome/search/empty/Reset were exercised after the new hierarchy. Mistral was selected, but its completed-load receipt still needs a separate final capture.

## Layout and audit history

Default reading length1200px:4086→1616;390px:6778→2679,about60% less. Primary action ends aty511/550 respectively in648px frames. This is geometry, not measured professor attention.

First phone overview:zero axe violations;five contrast nodes and one skip-link check incomplete. First expanded390px/dark/200% audit:one nested complementary-landmark violation and408px document width. The question chooser was changed from aside to an explicitly named group. The overflow diagnostic isolated the original scope label, then revealed the harness had changed the font variable without dispatching the app's ui-font-scale event. Including that real toolbar event activates existing large-type layout:390px document width,no uncontained overflow. First failed report is retained.

Corrected expanded390px/dark/200% audit:zero violations,61 contrast incompletes and two aria-label role incompletes. Expanded768px/light:zero violations,16 contrast incompletes and the same two role incompletes. Both new generic divs have since received group roles; final audits after that change remain pending. Automated contrast incompletes are not a WCAG certification. Actual200% toolbar use, visual screenshots and final keyboard skip focus still need final capture.

## Failure and storage fixtures

A private localhost server returned one503 for the actual evidence request; Retry loaded64 questions. A malformed-record fixture initially reused a cached valid response; the first misleading fixture observation is retained. The app now revalidates its versioned data request with cache:no-cache. Repeating the malformed fixture then left the new workspace inert with Retry and original-study/download routes still available.

A separate QA origin preserved its prior storage before introducing authored malformedJSON. The app reported the untouched stale/malformed store and allowed an in-memory review/export. Restoring the exact QA backup returned normal persistence with zero reviews. The first actual app origin retains its authored single review; it was not deleted.

## Outstanding gates

Final visual/responsive/source-editor regressions, remaining selectors/keyboard/contrast checks, public-scope review, exact-head CI/deployment, all-file actual artifact equality and first official hosted mobile/desktop performance remain pending. Human utility remains unrun. No outreach was sent.

## Final local checks

Tab/Enter on the skip link opens the review disclosure and focuses its region. Remaining unreviewed/disagreement filters show63/54 questions respectively; selecting the base-runner question changes the source row and passage. After editor Cancel before the original model had loaded, the original CTA loads1578 GPT judgments; switching Mistral loads its1578 rows. The actual toolbar reaches200% and was restored to100%.

Final expanded390px/dark/200% audit:zero violations,390px document width,61 contrast incompletes. Final expanded768px/light audit:zero violations,768px document width,16 contrast incompletes. No role incompletes remain. The final default phone overview height is2658px versus6778 baseline; desktop1616 versus4086. Main CTA ends at550/511 respectively in648px frames. Desktop and phone openings were visually inspected and captured natively. New-workspace visible text/background sampling found no pair below4.5:1 (minimum4.651light/6.081dark); this limited computation excludes SVG, gradients, ancestor opacity and disabled controls. It does not resolve all whole-document incompletes.

OS reduced-motion preference, separate offscreen timing, spoken-reader speech, print and every formatting command remain unverified. Human usefulness and the proposed next study remain unrun. Public release and hosted checks are recorded separately after deployment.

## SVG sequence follow-up

After the first published upgrade (5ebfe2c,successfulCI46399826434,all30 artifact/local/hosted files equal), an explicit authored SVG sequence was added to the review explanation. It represents the reader's question→candidate→passage→review sequence, not model prompt order or experimental causality. Play moves one marker through four finite stages; pause, direct static stepping, page pause, reduced-motion, hidden-page and offscreen cancellation share the existing controls. The diagram yields to those semantic controls at phone/enlarged text sizes.

A native-started playback was sampled read-only by the private QA harness for8 seconds:80 samples,12 running-animation samples with12 distinct computed transforms, ending attranslate(510,0) and Replay. A separate native Play→Show opening sequence moved the diagram offscreen;80 samples across8.002 seconds stayed attranslate(0,0), with no active animation. These receipts verify finite SVG travel and separately timed offscreen stopping. OS reduced-motion preference and spoken-reader speech remain unverified.
