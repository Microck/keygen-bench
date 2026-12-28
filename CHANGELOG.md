# Changelog

## Unreleased

- Add HY4 Flash and HY4.1 Flash INT4 benchmark results and recorded usage.

- Add DeepSeek V4.1 Flash 1214 results and Fireworks usage, retaining the earlier quota failure.

- Scroll Tracker channels sideways by touch, trackpad, mouse or keyboard, with fixed row numbers. The channel arrow buttons and range remain on wider screens and are hidden on phones.

- Document sparse worktrees and cleanup so result work no longer copies the full run archive.

- Add Claude Opus 5.6 and Sonnet 5.6 benchmark results, with recorded subscription OAuth usage bounded at Anthropic API list prices.

- Add Mistral 5 Flash and Nano benchmark results, with recorded usage priced at Mistral API rates; release dates remain unknown.

- Add a fourth media repository to keep existing track URLs available as the archive grows.

- Add GPT-6.3 Astra benchmark results and recorded API list-price usage.

- Add Muse Ember 1.1 benchmark results and recorded API list-price usage.

- Keep the newest released models first in the model picker and check release metadata in CI.

- Show company logos for Amazon and Zhipu (Z.ai) results.

- Add MiniMax M4 results and recorded API usage, including three original attempts.
- Add Inkling 2 Mini results and recorded API usage, including three original attempts.
- Add Qwen4 35B A3B results and recorded API usage, including three linked infrastructure retries.

- Add Nemotron 3.5 Super VL benchmark attempts and recorded API usage.

- Add Muse Ember 1.0 benchmark attempts and recorded API usage.

- Add Muse Wonder 1.0 benchmark attempts and recorded API usage.

- Add Qwen4 Max benchmark attempts and recorded API usage.

- Add Inkling 2 Small and Muse Spark Open benchmark attempts and recorded API usage.

- Price recorded GLM-5.4 usage at the newly published official API list rates, separate from the unknown Coding Plan charge.

- Show SWE-2.1 estimated costs using Cognition’s published list rates.

- Rank the three original Devin SWE 2.1 attempts submitted by felipebasurto after trusted rendering and scoring.

- Allow reviewed contributor runs to enter the official rankings under the same evidence and trusted evaluation requirements as maintainer campaigns.

- Add GLM-5.4 benchmark results and retain the quota-interrupted attempt.

- Recover bounded or exact cost estimates from reconciled Anthropic-format usage receipts.

- Add three GPT-6.2 Astra Pro benchmark attempts and recorded API usage.
- Add three GPT-6.2 Sol Pro benchmark attempts and recorded API usage.

- Widen the tracker model picker so names and scores fit.

- Label the older DeepSeek V4.1 Flash run as the confirmed 0910 release.
- Add Vibe runs for DeepSeek V4.1 Flash 1017, Mistral Small 4, Ministral 3 (3B, 8B, 14B) and Codestral 2508, including failures and retained retries.
- Report unrecognized XM effect bytes without aborting evaluation.
- Bound costs when Chat Completions receipts omit cached-token details.

- Preserve and verify linked queue continuations of unstarted benchmark slots.

- Validate new and changed community bundles without rejecting unchanged historical runs.

- Rename GPT-6 Pro to GPT-6 Astra Pro in published labels.
- Centralize approved route destinations, protocols, SDK prefixes and runner request policies in explicit native adapter declarations without changing frozen controls.
- Show the recorded lower-bound cost when an interrupted response leaves usage incomplete.

- Show bounded cost estimates in benchmark video footers.

### Added

- Add three Gemini 4 Neon XHIGH benchmark attempts and their recorded usage.

- Retain successful GPT-6.2 Astra retries for the two infrastructure-failed attempts.

- Add GPT-6.2 Astra and Sol benchmark attempts, including retained infrastructure failures and retries.

- Add GPT-6.1 Terra Pro benchmark results and the separate infrastructure retry for its third attempt.

- Predict tracker selections from pointer movement with self-hosted ForesightJS, warming the existing XM and playback-trace caches before activation. Hover, keyboard and touch fallbacks share the cache; speculative loading respects offline, Data Saver and slow connections.

- Add three Gemini 4 Hydrogen benchmark attempts.

- Add three GPT-6.1 Sol Pro benchmark attempts.
- Add three GPT-6 Sol Pro benchmark attempts.
- Add three GPT-6 Luna Pro benchmark attempts.

- Add Gemini 4 Carbon benchmark attempts and the separately retained infrastructure retry.

- Add o3 benchmark attempts and their recorded usage.
- Add three Claude Fable 5.2 subscription OAuth benchmark attempts and their reviewed usage estimates.
- Add gpt-5 benchmark attempts and their recorded usage.
- Add gpt-5-mini benchmark attempts and their recorded usage.
- Add gpt-5-nano benchmark attempts and their recorded usage.

- Add GPT-5 Pro benchmark attempts and preserve the rate-limited attempt and separate retry.

- Add three GPT-6 Astra Pro mode runs at max reasoning as a separate ranked GPT-6 Pro entry.
- Support explicit OpenAI Responses reasoning mode alongside effort, preserving both in route validation and audit evidence.

- Add a model changelog tab showing source-backed history dates and an undated group for models without historical evidence.

### Fixed

- Retry transient HTTP 502 responses within the existing bounded transport policy.

- Treat Devin as a bridge provider in contributor provenance so configuration requires the authorized bridge executable and public bundles carry its digest without the private loopback endpoint.
- Preserve tracker playback traces when an Average-ranking row prefetches them before the tracker opens.
- Release removed predictive controls from position and resize observation without waiting for all controls to disappear.

- Group model changelog entries by date and update untested GPT Pro estimates using recorded GPT-5 Pro usage.

- Retry transient LiteLLM connection errors within the existing bounded policy.

- Verify linked-campaign infrastructure retries before publishing their original ordinals.
- Preserve malformed model-generated intermediate WAVs unchanged in submission archives.

- Include verified retry artifacts in the site deployment checkout.

- Include recorded GPT-5 Pro and GPT-6 Pro run and readiness usage in estimated spend.

- Publish verified infrastructure retries as their original ordinal without hiding the failed attempt.

- Add a third media repository so new audio fits within GitHub Pages limits.

- Keep separately named Responses reasoning modes distinct in published model identities.

- Use native Responses streaming while retaining the complete response, tool history and usage evidence.
- Space transient transport retries and stop on recognized quota failures. Preserve failed sends in readiness audits.
- Validate gateway request and native response inventory identities independently for every provider.

- Add the maintainer organizer, `scripts/organize_runs.py`, which writes a finished private campaign into `runs/<model>/` slots without overwriting attempts; AGENTS.md now names it.
- Restore GPT-6.1 Terra as the maintainer's Codex OAuth run from its original campaign, ranked in the highest-declared-tier condition like earlier Codex runs. Attempts, scores, music, hashes and public slugs are unchanged; the requested 128k output cap stays unverified upstream, as on those runs. The contributor bundle stays in `submissions/` as evidence and is no longer published as a separate exhibition.
- Publish reviewed community runs under `runs/<model>/community/<date>-<handle>/`, beside maintainer slots, so a model that already has maintainer runs can receive contributions without overwriting attempts, ordinals or URLs. Receipts in maintainer slots are rejected.
- Label maintainer slots as the highest-declared-tier condition even when their sealed campaign was named without the `next-max-tier-` prefix, as standalone slots already were.
- Describe merged community submissions as retained evidence, published after maintainer review only as unranked `community-submitted` exhibitions, without claiming validation proves model provenance or settings delivery.
- Have contributors fill in the run-submission PR description in a private file outside the checkout before opening a ready-for-review PR.
- Replace links to the deleted public-launch checklist with a publication review guide that keeps its still-applicable history, secret-scan and privacy checks.
- Correct contributor CLI help: login defaults to OAuth for Codex/OpenAI, Anthropic and xAI. bridge-serve no longer accepts ignored `--method`/`--base-url` options.

- Put Terra in release-date order, add official API prices, and calculate complete Responses usage from per-request cache receipts.
- Keep detailed publication disclosures in provenance rather than the score sidebar.

- Keep code-only CI checkouts free of retained run and submission artifacts, avoiding checkout timeouts before tests start.

- Keep the pinned FT2 build script in the deployment checkout so reviewed community bundle verification can run.

- Publish maintainer-verified community bundles through the canonical site pipeline, with playable attempts, source receipts and route disclosures, without comparative ranks.

- Keep Support button-link labels black and simplify the Muse Full access request.

### Added

- Opt-in experimental Cursor SDK bridge and mini model adapter with held Bash callbacks, strict transcript/control validation, credential-redacted diagnostics and offline integration tests. No frozen-provider eligibility or live fairness claim.

- Opt-in Muse Code SDK/MCP transport for mini-owned Bash execution, with pinned host/catalog checks, explicit non-frozen provenance, separate Contributor consent and offline round-trip tests.

- Request Muse Wonder Full without a budget or fundraising target, with access-only support-page rendering and a documented SDK/MCP feasibility investigation.

- Copy-paste contributor-agent prompt and stepwise authentication, frozen-contract, spending and publication checkpoints.

- Add deterministic browser regression tests using synthetic local data and audio, without model calls or retained-run publication.

- MIT License for original code and documentation; third-party assets keep their own licenses.
- Community-run guide, three-attempt runner, bundle validator, submission templates and trusted-base validation workflow.
- FT2-style results site with per-model routes, attempt selection, loop playback, scoring explanations and generated Open Graph cards.
- Public-launch checklist covering Git history, personal data, credentials, licenses and release verification.
- Repository agent instructions linking the maintained guides and defining local execution, privacy, provenance and verification boundaries.
- Guided contributor CLI for setup, private configuration, offline preflight, bounded model smoke runs and spending-authorized official submissions.
- OAuth-first contributor login orchestration for Codex, Anthropic and xAI through an explicitly selected local CLIProxyAPI binary, with isolated no-cloak profiles and foreground bridge startup; never treat process completion as verified authentication.
- Explicit API-key login, local status/logout, private-storage consent and endpoint-bound credential reuse, including custom OpenAI-compatible endpoints, Gemini and other major APIs.
- Explicit subscription-OAuth qualification limits and rejection of new Anthropic/Codex bridge contributor runs that cannot preserve frozen settings; retain historical evidence and catalog diagnostics without claiming upstream equivalence.
- Same-route native readiness pilots before community smoke and full runs, with proof retained in private work directories.
- Direct OpenAI and Anthropic API-key routes and public HTTPS custom endpoints for supported native protocols.
- Every attempt of the maintainer max-tier prompt-v2 campaigns and earlier runs under `runs/<model>/`: the three ranked attempts plus all other attempts in `other/`, with trajectories, transport logs, modules, lossless FLAC audio and evaluations (no videos).
- MiniMax M3.1 Flash OpenRouter `:free` results with listener-v1 scores; keep the former Space Bunny Go attempts under `other/`.
- Google AI Studio and Devin native routes.
- xAI OAuth Responses route through OMP's loopback auth-gateway, with an authenticated pre-inference model-catalog identity check.
- Best/Average ordering toggle at the right of the ranking toolbar with shareable URL state and final-ordinal means, preserving the same columns, attempt views and sidebar.
- Native Mistral and Cohere routes; per-account request pacing for Cohere trial keys, OpenRouter `:free` endpoints and Cerebras; Cerebras history-key removal.
- Independent repetitions follow explicit `run.py retry` chains: a rerun of an unstarted slot or non-model failure becomes the ordinal's sample, and superseded attempts stay listed.
- Static export for GitHub Pages (`--host github-pages`) with media served from public GitHub Pages repositories.
- Automatic GitHub Actions site builds from ranked `runs/` inputs, dry-run static artifacts, and changed-only deployment to the site and two size-bounded media repositories with stable media URLs.
- Crypto donation page (`/crypto`) with per-network addresses, QR codes and copy buttons, linked from Support.
- Cracktro-style preloader replacing the "Loading..." text: starfield and a chrome keygen-style logo, with load progress shown as a decoding serial and a dithered raster reveal of the mounted page.
- Repository-ranked site builder with verified listener evidence, byte-exact FLAC decoding, stable published slugs, reviewed site metadata and an offline parity checker.

### Changed

- Remove the snapshot date label from the home Open Graph image.
- Add private full three-attempt Cursor/mini music experiments with canonical FT2 collection/rendering/scoring, explicit non-ranked results, fresh per-attempt sessions and offline pipeline regression coverage. The existing probe remains a diagnostic only.

- Fetch independent optional website metadata in parallel while preserving missing-file defaults and failure reporting.

- Score tunes with an AI listener (listener-v1): 10 x the content-enjoyment rating of Meta Audiobox Aesthetics on the canonical render, with the silent and baked-sample caps. The listener runs in its own pinned environment (`benchmark/requirements-listener.txt`, `KEYGEN_LISTENER_PYTHON`) on the CPU with verified weights; contributor setup installs it and doctor checks it. Pitched clarity, development, dynamics, signal integrity and loop continuity remain as craft diagnostics; a voice with one onset in a passage no longer counts as development there. The site shows the four listener ratings (enjoyment scored, the other three marked unscored), explains how the listener model works on the Scoring page, and no longer shows or exports the old craft measurements.
- Add a read-only, hash-verified rescorer for ranked attempts and the pinned reference corpus, with separate evaluation evidence and native reference return/stop boundaries.
- Derive the contributor contract's scorer identity from the evaluator and reject mismatched campaign evaluations at publication export.
- Include the donation page and its QR images in fresh website publications, and preserve existing external playback traces during static export.
- Keep one local Docker execution path and one website implementation. Publication tools take explicit local inputs rather than contacting private machines.
- Keep runtime outputs and private configuration out of source control. Export only reviewed, nonidentifying community provenance.
- Replace operator-specific setup documentation with contributor, runner and website guides.
- Show funding options beside a contributor-run guide in the Support tab, retaining the wanted-model list and spending ledger below.
- Show only model names in tracker dropdowns and score-card headings, keep the original popup width, order models by reviewed release dates, and count distinct models in company menus.
- Explain Rankings consistency as score spread, sort unknown spreads last in either direction, and remove the sidebar pricing-source link.
- Total ordinal attempt costs in model rankings and show single upper estimates in Support, rankings and attempt sidebars, keeping ranges and missing-cost coverage in tooltips instead of visible `+` suffixes or warning paragraphs.
- Use MiniMax's published API rates for the M3.1 Flash list-price estimate even when the recorded OpenRouter `:free` route reports zero cost.

### Fixed

- Render bootstrap errors as literal text rather than HTML.

- Move verified site inputs across filesystems when the temporary directory and publication output use different mounts.
- Record listener operating system, CPU architecture and Python version; distinguish its 120-second rating window from whole-render artifact caps, and reject pre-listener public snapshots with the version-2 schema.
- Preserve full listener-rating precision so serialized evidence reproduces its score; allow read-only rescores of listener-v1 profiles as well as the historical craft profiles, and describe the listener score in campaign reports.
- Match model release metadata across dot/dash keys and the public names without `-contributor`, so the model dropdown sorts by release date; keep dropdown logos inside their border.
- Restore the original page slide transition and the original spend tooltip wording.
- Show `$0` for models that are free on their maker's API instead of `<$0.01`.
- Price supported records per response with context tiers, cached reads and cache writes; preserve unknown amounts and count known portions of incomplete attempts without token-count deduplication.
- Show bounded cost estimates when recorded usage and documented pricing cannot establish an exact context tier or cache-write split.
- Keep mobile ranking identities, tracker downloads/channel controls and Support funding/spend rows readable through stacked layouts and scrolling.
- Add keyboard playback seeking and model/podium selection, with current slider values and visible keyboard focus.
- Distinguish attempt scores and best-attempt ranks from Average ordering; preserve the selected attempt through Scoring, Support and browser history.
- Link the contributor guide to its GitHub `main` page instead of an unavailable pinned commit.
- Make Scoring distribution markers and Tracker instrument/order entries keyboard-accessible native buttons with visible focus and selection state.
- Wrap narrow Scoring example rows without overlapping model names, values or Listen controls.
- Align tracker trace lookup to captured samples so rounded media-clock seeks highlight the requested order and row.
- Keep the spending tooltip compact, with attempt counts and short coverage caveats instead of raw ledger metadata.
- Switch the Tracker's Company and Model pickers, info and score card at once. While a module downloads the pattern editor shows the run's empty channels instead of a "Loading module..." message, and modules one click away (hovered picker entries, neighbouring models, the model's other attempts, the run selected in Rankings) are prefetched at low priority so they usually open already parsed.
- Serve JSON, JavaScript, CSS and XM files gzip-compressed when the browser accepts it, with `If-Modified-Since` revalidation; audio stays uncompressed for byte-range seeking.

- Omit absent attempt panels and download links instead of rendering literal `null` text.

### Removed

- Remote sandbox provisioning, private deployment and account inventories, campaign launch records, duplicate source trees and generated publication evidence.
- Historical operator notes and unrelated research drafts that are not required to run or evaluate the benchmark.

The cleanup changes the current source tree only. Earlier commits and pull requests still require review before the repository becomes public.

