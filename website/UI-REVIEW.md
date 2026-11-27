# Judgment Switchboard UI review

Reviewed 28 November 2026 against the current UI skill, its visual-audit rubric, Unslop, Clean Slop and Humanizer. The design is an annotation desk: plum ink, paper, a paired framing diagram and actual recorded judgments. Research limits remain visible; longer method explanations are expandable.

| Pillar | Score | Finding |
|---|---:|---|
| Copywriting | 3/4 | Concrete actions and measured outcomes; the research needs more explanation than a general landing page. |
| Visuals | 4/4 | Original paired-gate SVG, selected-case outcome matrix, five model comparisons and fresh local-result charts use actual counts. |
| Color | 4/4 | Restrained paper/ink palette and measured text contrast in both themes. |
| Typography | 3/4 | Clear editorial headline and readable controls; the research and editor utilities use a broader size scale than the main reading view. |
| Spacing | 3/4 | Consistent section rhythm and contained selectors; long source questions make row heights variable. |
| Experience design | 3/4 | Loading, retry, empty, shared-link recovery, keyboard semantics and text reflow are present. Spoken-reader and every-browser coverage remain untested. |

## Observed interactions and corrections

CUA browser checks covered all five model buttons, true/false and outcome selectors, search/empty/reset, pagination, selected-case comparison, the four outcome groups, exact tables and disclosures, replay/pause, theme switching and copying a case link. The clipboard contained the expected selected model/case URL. An invalid shared case recovered to an actual saved example with an explicit status notice.

The application was inspected at actual 1280/1440px desktop, 768px tablet and 390px phone widths. At 390px and 200% toolbar text size, document width remained 390px. The earlier large-type header/scope-strip overflow was corrected. The list scrolls independently, and case labels wrap rather than overlap the next row. Screenshots cover the opening, explorer, local results and large text.

The native source dialog initially needed explicit viewport sizing. Its Content/Styles/Apply/Back controls are now usable; applying unchanged source and cancelling edit mode preserves model selection and application listeners. Source line numbers are decorative to assistive technology, and inactive-tab contrast was increased. The full formatting infrastructure is present; every formatting command was not independently exercised.

Async model selection uses a request guard and commits the model only with its loaded cases, preventing mixed-model content after rapid selections. Data failure has a retry action. A released source encoding anomaly is displayed rather than silently repaired. A temporary broad text replacement that renamed the candidate filter was caught in browser inspection and corrected before publication.

## Accessibility evidence

Axe-core 4.10.3 with WCAG 2 A/AA, WCAG 2.1 AA and best-practice tags, without exclusions:

- Light and dark normal pages: zero violations, 42 passing checks each. Nine contrast nodes require manual inspection, primarily SVG text and a symbol-only replay control.
- Open source-editor dialog: zero violations, 19 passing checks, no incomplete checks.
- Measured body/secondary contrast: light 14.65:1 / 5.74:1; dark 14.82:1 / 9.76:1. Green and rust verdict text on light surfaces: 6.88:1 and 6.32:1. Scene labels: 13.85:1.

The browser accessibility tree exposes labelled model controls, status updates, selected judgments and exact chart tables. Main application keyboard controls use native buttons, selects, search, details and a modal dialog. These checks do not constitute a complete live VoiceOver session or general WCAG certification. Print and every assistive-technology combination were not tested.

## Motion, delivery and performance

Motion is confined to a finite framing diagram with replay/pause. Reduced-motion CSS and script paths are present; an OS preference change was not exercised. Per-model data loads separately; large downloads and the model weights are absent from the initial page.

The opening HTML is about 28 KB when gzip-compressed for an asset estimate; the body font is 29 KB and application script about 3.4 KB compressed. The full downloadable research/application bundle is larger and is not the initial transfer. Hosted laboratory measurements and deployment evidence are recorded separately after publication; these sizes are not Lighthouse scores or field Core Web Vitals.

## Code and writing pass

Reviewed authored scripts, templates, controls, README, source notes and findings. Removed redundant status commentary, corrected compressed word spacing and reduced repeated caveats. Kept the experimental limitations, attribution and negative local result. No artificial typos, irregular spacing or authorship claims were introduced.

Clean Slop editorial assessment: 44/50 (directness 9, rhythm 8, trust 9, authenticity 9, density 9). This is a subjective writing review, not an authorship detector. No gratuitous comment blocks or fake TODOs were found in the authored study code.

The fresh local section prominently reports the neutral prompt's all-accept collapse, includes a constant-label diagnostic, and shows the stronger factual baseline. A favorable paired statistic is confined to the exact-method disclosure with its limitation. No planned inference is displayed as a measured result.

## Hosted verification

Implementation `dfb26df` passed [GitHub Actions and Pages](https://github.com/Harsh23Kashyap/judgment-switchboard/actions/runs/46072364386). The hosted application loads its model files and saved local results; an independent Chrome CUA check also opened the inspector and loaded 1,578 GPT cases. The inspected working pages had no console warnings or errors.

[Official PageSpeed report](https://pagespeed.web.dev/analysis/https-harsh23kashyap-github-io-judgment-switchboard/9b1skx0fy6b1i9jrc3jhm0), 28 November 2026 03:21 IST: performance/accessibility/best-practices/SEO all 100 on mobile and desktop. Mobile FCP/LCP 1.0s, TBT 0ms, CLS 0 and Speed Index 2.5s; desktop FCP/LCP 0.3s, TBT 0ms, CLS 0 and Speed Index 0.4s. No field data is available.

The first mobile report scored 98 with CLS 0.083. Its shift culprit was the framing figure below the text. Preloading the body font with `font-display: optional` removed the late font swap in the subsequent measured report, reducing CLS to 0. This follows [the Chrome team's font-loading guidance](https://web.dev/articles/preload-optional-fonts). The remaining 32KiB cache-lifetime observation concerns GitHub Pages response headers.

The requested UI Skills CLI was run through npx at version 0.2.4. Its routing/category instructions, fixing-accessibility and fixing-motion-performance guidance were read and applied. The source-dialog labels, focus restoration and contrast were checked; motion uses finite transform/opacity effects and stops outside the visible scene or when the page is hidden. No animation library was added. Raw CLI output stays in private QA.

A later utility-only check at 390px and 200% text found that the source header clipped Back. Header/button groups now wrap; Back spans x=140.23–230.38 inside the 390px viewport and was clicked successfully. Font scale and viewport were restored after the test. This hidden-editor CSS change leaves the dated opening-page performance report separate from its newer publication commit.


## Shared editor repair, 28 November 2026

Source editing, rollback and HTML extraction now target the explicit `ui-page-styles` stylesheet. Toolbar and edit controls retain visible SVGs inside minimum 44px targets. At 390px and 200% text, the source header wraps and Back remains reachable. Applying a temporary outline through Styles changed the app; Cancel removed the rule. Application controls still responded afterward. See `results/editor-utility-audit.json`. Existing Lighthouse scores remain dated to their original implementation; no new spoken screen-reader session was performed.
