# Form Experience Patterns

**Product identity:** **Form Experience Patterns** is the public display name of the existing **Form Experience Kit** open-source reference. It demonstrates a fictional three-step form with validation, back navigation, keyboard focus, final review and local JSON draft export/restore.

**For:** UX engineers, frontend developers and product teams seeking inspectable interaction examples for multi-step forms. **Output:** a working browser demonstration and deterministic model tests. This is not a hosted form builder, real customer data collection service, complete accessibility certification or production CRM integration. The existing repository slug, package, source API and demo URL remain unchanged.


**See the pattern in context:** [Explore Sigma Code's fictional service-request UX case study](https://esheenj.github.io/compound-intelligence-starter/#ux-case-study). It illustrates how form validation, local draft recovery and review steps could contribute to a dependable service-request intake, alongside separate workflow and dashboard examples. The linked tools are independent, not an end-to-end customer implementation.

**Support this open-source project (optional):** [Esheen Labs crypto support](https://esheenj.github.io/compound-intelligence-starter/support.html) accepts maintainer-supplied BTC on Bitcoin and USDT on Solana, Ethereum/ERC-20 or Tron/TRC-20. The destination addresses are **custodial Pionex exchange deposits** and may change; check the exact network, current address and minimum before sending. Contributions do not buy priority, access or execution authority. All demos and source remain free.

**Explore more open-source tools:** [Browse the live Esheen Labs AI and developer playgrounds](https://esheenj.github.io/compound-intelligence-starter/) for agent trust, prompt evaluation, dataset quality, UX patterns, design systems and engineering utilities. Each featured project links to its public source and interactive demo. Additional browser tools may live within an existing repository; demo-page totals should not be mistaken for separate GitHub repositories. All examples use fictional data and have documented limitations.

**Who this is for:** Experience multi-step forms, helpful errors and local draft recovery.

**[Open the GitHub-deployed fictional multistep form](https://esheenj.github.io/form-experience-kit-oss/)** — [GitHub Pages deployment](https://github.com/esheenj/form-experience-kit-oss/actions/runs/42476107802) succeeded on **9 November 2026**. The seven-project collection separately passed a bounded independent public HTTPS Chrome check on 11 November 2026 ([acceptance evidence](https://github.com/esheenj/compound-intelligence-starter/actions/runs/43064815195)); physical-device and assistive-technology acceptance are not claimed.

An original, **offline educational three-step form** showing validation, back navigation, progress, a final review and versioned JSON draft export/restore. Built around a wholly fictional picnic checklist, not a real application or client form.

## Use it

Requires Node.js 20+ and a local Python 3 web server (or any static-file server) to open ES modules in a browser:

```sh
npm test
npm run demo
python3 -m http.server 8000 --bind 127.0.0.1
```

Visit `http://127.0.0.1:8000` and try proceeding with an empty activity, correcting it, entering a fictional supply and quantity, returning to edit, reviewing and finishing. **Export draft** returns a versioned JSON string in the page, and **Restore draft** loads it back locally. You can also **Download JSON file** and restore from a local `.json` file (maximum 2,048 bytes, inclusive). Files above that byte limit receive a specific smaller-file instruction; malformed or unsupported drafts receive a format error. Rejections preserve the current checklist and reset the file selector for retry. All file handling stays in the browser; no data is uploaded. If the checklist changes while a file is being read, the pending import is skipped without overwriting the newer work or moving focus; select the file again to restore it. A later file selection, editing the pasted draft or using Restore draft supersedes an earlier pending import.

## Modules

- `src/checklist.mjs`: deterministic model functions `newChecklist`, `editChecklist`, `continueChecklist`, `backChecklist`, `serializeChecklist` and `restoreChecklist`.
- `src/app.mjs`: event handlers and safe text rendering; no raw user-supplied HTML insertion.
- `index.html`: responsive form, labelled inputs, keyboard navigation, error summary, live progress and buttons.
- `tests/checklist.test.mjs`: empty fields, malformed inputs, invalid quantities, forged draft formats, immutability and restore paths.

## Browser regression

With Python 3.10+ and an installed Chrome or Chromium, run:

```sh
python3 -m pip install -r tests/browser-requirements.txt
python3 tests/browser_form.py
```

Set `BROWSER_EXECUTABLE` if the browser is outside PATH. The pinned MIT-licensed
Playwright package is test-only; the application still has no runtime packages.
The test starts a temporary loopback server and an isolated headless browser,
prints the observed browser version and fails on unexpected external requests
or page errors. It covers actual Tab/Enter input, error-summary focus, hidden
steps, invalid quantities, back navigation, JSON restore, rejected/inert markup,
completion and layout at 320/375/812/1440px. Synthetic UTF-8 file fixtures cover valid 2,048-byte JSON, 2,049-byte rejection, malformed exact-limit JSON, unchanged progress and successful retry. The browser regression also exercises maximum valid unbroken activity/supply values on review and completion at those widths, preserving exact text without clipping or ellipsis. The existing PR workflow runs both
the Node model tests and this browser regression.

Alternative hypothesis being checked: a passing model can still hide a broken
browser journey, lose focus or mishandle draft restore. Browser assertions test
those independently. Headless viewport checks do not establish physical-device,
200% browser zoom, screen-reader, forced-colors or WCAG conformance; those remain
open for independent QA in issue #2.

## Developer contributions and deployment readiness

This repo has a [five-minute contributor guide](CONTRIBUTING.md), [scoped fictional starter tasks](docs/GOOD_FIRST_ISSUES.md), a reproducible bug form and a focused pull request checklist. For behavior changes, include invalid input and repeatable browser/model evidence.

The browser demo was successfully deployed by GitHub Pages on 9 November 2026; independent browser QA remains pending. Its source bundle is generated by: `node scripts/stage-pages.mjs dist/pages` builds a minimal, source-allowlisted artifact, and GitHub CI tests the **staged artifact** using real Chrome. [One-time Pages setup and live acceptance](docs/PAGES_RELEASE.md) explains how to enable GitHub Actions as the Pages source and confirm the actual HTTPS deployment. Do not use a guessed Pages URL or confuse green CI with live hosting.

## Limitations

This is a teaching example, **not** production submission, accessibility certification or a persistent form service. Browser/screen-reader and physical device QA remain separate from the deterministic Node tests. The JSON draft is not encrypted and must not contain personal or confidential information. No telemetry, third-party packages, account APIs, payment flow or employer/customer material is included.

MIT-licensed educational source. The package is `private: true` to prevent accidental npm publication. Contributions should be original and synthetic.


## Additional offline browser tool: Onboarding Friction Lab

The reusable model requires a dense array of own step entries. Missing or inherited entries are rejected with `INVALID_STEP_SHAPE`, so omitted steps cannot silently count as zero-time work. JSON input cannot represent array holes; this guard also protects direct JavaScript callers.

Try the [fictional Onboarding Friction Lab](https://esheenj.github.io/form-experience-kit-oss/onboarding.html), a standalone original educational simulator hosted in this existing repository. It examines at most eight synthetic steps, estimated duration, early account gates and optional steps without skip paths. The immutable model lives in `src/onboarding.mjs` with explicit invalid input and misleading-policy tests. Its numerical thresholds and test suggestions are **heuristics, not measured conversion, genuine user research or accessibility certification**.

The timing breakdown separates `nonSkippableSeconds` and `skippableSeconds`; their sum equals the existing `estimatedSeconds` across all listed steps. Only an explicit valid skip path contributes to skippable time: the default optional preferences step has no skip path, so all 210 estimated seconds remain non-skippable. Setting its `skippable` flag to `true` yields 150 non-skippable + 60 skippable seconds, with the same 210 total. The browser lists every step's estimate and policy as literal text, and hides old results when input changes until Review is selected again. Restore example returns to the original estimates. This is sequence arithmetic on fictional estimates, not a measured fastest path, conversion uplift or recommendation to remove steps; it excludes branching and retry behavior.

`npm test` includes the pure model; exact source is staged into a static Pages allowlist, and real Chrome tests cover the hosted add-on. No new runtime dependencies, telemetry, accounts or online service. External hosted acceptance is a separate check from passing GitHub Actions.

## Additional hosted tool: Consent Patterns Lab

[Open the fictional Consent Patterns Lab](https://esheenj.github.io/form-experience-kit-oss/consent.html) to compare optional-by-default analytics/personalization choices, granular selection, decline and withdrawal in a deterministic local state machine. `src/consent.mjs` enforces an essential simulation field and bounded revisions, tested with forged states and unexpected action values; `src/consent-ui.mjs` uses native controls and renders status safely. Exact HTML/ESM files are allowlisted in the existing GitHub Pages stage and checked through real Chrome.

**Not a consent-management product or legal compliance assessment.** No real tracking, cookies, persistence, customer records, upload, analytics, third-party scripts or runtime packages. This is an additional original tool inside the existing MIT public repo, not an additional independent repository.


