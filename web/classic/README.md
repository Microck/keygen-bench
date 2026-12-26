# FT2 website

This is the canonical frontend. It keeps the FT2 tracker, audio playback and looping, rankings with best/first/all-attempt views, scoring explanation, model changelog, and support page. There is no JavaScript build step and no checked-in result dataset.

Company badges use the pixel-art marks in `core/logos.js`. Published company name variants must resolve to the same mark.

The Changelog lists models in the loaded publication. Dates in `core/changelog.js`
record source PR merges, snapshots, or repository archive evidence. Snapshot and
archive dates establish presence, not first website addition. Unknown models
remain in the undated group. Keep evidence and tests current when editing history.

Reviewed historical community bundles use source hashes pinned in `publication-policy.json` by their approved manifest hash. Only source hashes may differ from the current intake contract. The bundle inventory and all other validation remain required; new submissions use the current contract.

## Design and historical results

The hosted FT2 interface is the main design. Maintain it here; updating campaign data does not authorize a redesign. Legacy and current results should use this same frontend with distinct cohort labels and provenance.

### Predictive tracker loading

The site uses [ForesightJS](https://foresightjs.com/) to predict pointer movement
toward tracker selections: model/company options, ranking rows and attempts,
podium buttons, scoring examples, changelog models, and the Tracker tab.
`core/prefetch.js` registers controls marked with the `h()` helper's `onintent`
callback and unregisters removed or hidden controls. Transition ghosts carry no
callbacks. Hover, keyboard focus/highlighting and touch remain fallback triggers.

Prediction warms only the existing parsed XM and playback-trace caches at low
fetch priority. It does not navigate, start playback or preload MP3/FLAC audio.
Actual selection reuses in-flight/completed loads and retries failed preloads.
Trace cache hits populate each requesting run, including the canonical tracker
run after an Average-ranking row has warmed the same slug.
All speculative paths, including neighboring-run warming, skip offline,
Save-Data and `slow-2g`/`2g` connections when the browser exposes that information;
explicit selection still loads normally. Scroll and tab-ahead prediction are
disabled so browsing a long results list does not preload every visible run.
The page code is already loaded, so this targets tracker data rather than adding
a route framework. The saved wait depends on pointer behavior, cache and network.

The optional predictor loads asynchronously from the checked-in
`core/vendor/foresight.js`; no CDN request or JavaScript build is needed to serve
the site. To update it, change the pinned npm dependencies and lockfile, then run:

```sh
npm ci
npm run vendor:foresight
npm run test:web
npm run test:e2e
```

Commit the regenerated bundle and `core/vendor/foresight-LICENSE.txt` together.
The publication builder copies both files. The bundle includes MIT-licensed
`js.foresight`, `position-observer` and `tabbable`; see [NOTICE.md](../../NOTICE.md).
The vendor build patches `position-observer@1.0.3` to release its per-element
map entry and ResizeObserver registration on `unobserve`. It fails if the patch
no longer matches. Remove the patch when a pinned upstream release includes
both cleanup operations; the browser regression checks partial cleanup while
another control remains observed.

An archived `dist/` directory holds a generated dataset and media, not the frontend implementation. Older frontend revisions belong in a separate private archive or retained history, not a second active source tree. Preserve their associated run evidence before removing an operational checkout. Neither this source repository nor a published results snapshot is a complete backup of all attempts.

All commands below run from the repository root. Use your own local campaign and dedicated output directories. The tools do not contact a private host, discover campaigns, or fetch results from remote storage.

## Requirements

- Python 3.11 or newer.
- A completed local campaign with its frozen `campaign.lock.json`, statuses, profiles, original XM files, canonical WAV files, and any playback traces pinned by the profiles. Export verifies these files against their hashes; missing or changed files stop the export.
- `ffmpeg` with the `libmp3lame` encoder for `collect_public.py`. MP3 is a listening derivative, not an evaluation input.
- For Open Graph images or font regeneration, install the optional Python dependencies:

  ```sh
  python3 -m pip install -r web/classic/requirements.txt
  ```

`build.py`, `build_spend.py`, and `serve.py` use the Python standard library and repository modules. The browser fonts and bitmap assets are already included. `build_og.py` requires Pillow and FontTools with WOFF2 support. It decodes the bundled WOFF2 fonts before rendering them with Pillow; it does not rely on installed system fonts.

## Build from repository runs

The deployment builder reads `runs/<model>/attempt-1/` through
`attempt-3/`. A slot stopped by a non-model infrastructure failure may use a
verified retry retained in `other/`, linked by its immutable retry record. An
unstarted reserved slot may similarly use a verified queue continuation. For a
linked campaign, the builder also checks the frozen origin status hash,
campaign identity and unchanged model condition. Later failures within that same
queue can use full runner retry records when their campaign, ordinal, model and
predecessor match; model failures and already-scored results remain ineligible.
When older same-campaign runners attach multiple retries directly to one origin,
the builder accepts them only if timestamps prove that each retry started after
the previous one finished and all but the last are non-model infrastructure
failures. Missing or overlapping times and retries after a scored result fail
closed. All earlier attempts remain in the final result provenance.
The original stays in its slot
and in provenance; a scored result is never replaced. It verifies frozen campaign identities, retained
profiles, submitted XM checksums, playback traces and byte-exact decoded
canonical WAVs. Model-generated invalid intermediate WAVs remain byte-exact in the submission;
canonical WAVs still require verified lossless FLAC. Standalone contribution
attempts use their sealed `spec.json` configuration when no campaign envelope exists.

```sh
python3 web/classic/build_from_runs.py --runs runs --out /absolute/publication
```

Install the website requirements plus NumPy, `ffmpeg` with `libmp3lame`, and
`flac`. The builder copies the canonical frontend, produces MP3/XM/full-render
FLAC media, writes per-attempt evaluation summaries and builds OG cards.
Only one canonical WAV is decoded at a time. FLAC loop sources contain the
full canonical audio, not the short evaluator loop preview.

For Responses runs with a declared nonstandard reasoning mode, the frozen model ID is the public identity; the provider model remains unchanged in the run provenance. This keeps distinct modes separate from their underlying model.

`data/site/` contains the reviewed release dates, price catalog, historical
spend ledger, reviewed publication exclusions and XM/ordinal-keyed
published-link registry. Every playable published model needs a release date.
The registry preserves established public slugs; new attempts
receive model/ordinal/XM-hash slugs. Raw provider IDs stay in the retained runs,
while display names drop route namespaces, free-endpoint suffixes and the
Muse contributor suffix.
[MiniMax confirmed the former Space Bunny identity as MiniMax M3.1 Flash](https://www.minimax.io/blog/minimax-m31f). Its older OpenCode Go attempts
stay under `other/`, while the newer OpenRouter `:free` attempts are ranked.

Committed `data/listener-v1-runs.json` binds listener ratings and caps to both
XM and canonical WAV hashes. Missing eligible evidence fails with the complete
attempt list unless `KEYGEN_LISTENER_PYTHON` points to the isolated listener
environment. In that case the builder invokes the benchmark's listener and
artifact-cap functions without modifying retained runs or calling providers.

Use `--model MODEL` repeatedly for a local subset. `--no-media` still decodes
and verifies canonical inputs, but omits media derivatives. It is intended for
pull-request metadata/integrity validation, not deployment.

```sh
python3 web/classic/build_from_runs.py --runs runs --out /absolute/check --no-media
python3 web/classic/check_runs_parity.py \
  --data /absolute/check/dist/data.json \
  --live /absolute/reviewed-live-data.json \
  --listener-preview /absolute/reviewed-listener-data.json \
  --report /absolute/parity-report.json
python3 -m unittest discover -s tests -p test_build_from_runs.py
```

The parity check rejects changed XM membership, changed slugs, changed model
membership or different listener best scores. It lists every other compared
field difference. Campaign and repetition summaries now describe only the
ranked slots. Superseded infrastructure attempts, outside-condition attempts,
and campaign-wide roster/count history cannot be reconstructed without
reading `other/`, so the builder does not claim to reproduce those histories.
The spend ledger retains reviewed historical totals independently of this
ranked-only export.

SWE-2.1 uses Cognition’s standard Devin list rates for a comparable estimate. The contributor used a subscription bridge, so the estimate is not a provider bill and may differ from promotional or account-specific charges.

The Fable 5.2 campaign used Claude subscription OAuth through CLIProxyAPI 8.0.62 with a temporary Claude Code version-header override (2.1.293). Captured controller-to-bridge settings and model identity do not establish the exact prompt or settings received upstream. Historical OAuth runs also lack complete upstream prompt evidence, so differences in bridge-added instructions cannot be ruled out; this is not proof that they differed.

The metadata catalog can provide a display name without changing a retained model identity or public route.
The GPT-6.1 Sol Pro addition records the three attempts and readiness pilot at OpenAI API list prices; these estimates are not a provider bill.
The GPT-6 Sol Pro addition records the three attempts and readiness pilot at OpenAI API list prices; these estimates are not a provider bill.
The GPT-6 Luna Pro ledger includes three attempts and its readiness pilot. One interrupted response has unknown usage, so its recorded per-response cost is a lower bound, not a complete charge.

The Gemini 4 Neon addition uses `data/site/neon-spend-usage.json` for three XHIGH attempts, the readiness pilot and a Vertex global probe. Per-response counts reconcile with attempt totals; each route uses its documented standard list price.

The Fable 5.2 addition uses `data/site/fable52-spend-usage.json` for the three attempts and readiness pilot. Cache-write TTL is unavailable in the receipts, so the builder retains conservative bounds. Subscription usage is not an API bill.

The GPT-5 Pro and GPT-6 Pro additions in `data/site/spend.json` use the
per-request records in `data/site/gpt-pro-spend-usage.json`, priced with
`data/site/prices.json`. They include readiness pilots and the interrupted
GPT-5 Pro attempt as distinct started runs. The interrupted request has
unknown usage. The earlier aggregate remains the reviewed snapshot from
commit `547ddb3f`; its original per-attempt input is not included here.
Rebuild the additions with `build_spend.py` and add their recorded bounds to
the historical bounds, without treating the snapshot as raw attempt records.

GLM-5.4 uses the official API list rates published on 2026-12-02 to estimate recorded usage. The Coding Plan subscription charge remains unknown. The quota-interrupted response remains missing usage and is not treated as free.

The Inkling 2 Small and Muse Spark Open additions include their three attempts and readiness pilots. Inkling receipts omit some cache-read splits, so recorded costs use conservative bounds rather than assuming zero cached tokens.

The GPT-6.3 Astra addition uses `data/site/gpt-6.3-astra-spend-usage.json` for three attempts, one readiness pilot, two successful availability probes and one GPT-6.2 Astra login-control probe. The probes have unknown usage. The API list estimate is not an OAuth subscription charge.

DeepSeek V4.1 Flash 1214 includes three completed attempts, the earlier quota failure, two readiness pilots and one direct probe. The quota-failed request has unknown usage. Fireworks Standard list estimates are not account charges. The two artifact roots reuse campaign and first-attempt IDs; see the run provenance note.

The Claude Opus 5.6 and Sonnet 5.6 addition uses `data/site/claude56-spend-usage.json` for three attempts and one readiness pilot per model. Cache-write TTL is unavailable in the receipts, so the builder retains conservative bounds. Subscription usage is not an API bill. The provider appends a timing sentence to these models' system prompts; that is a provider difference, not a prompt change, and `provider_received_settings_verified` stays false as for the earlier Claude runs.

The Vibe addition uses `data/site/vibe-spend-usage.json` for the 19 physical attempts, eight readiness pilots and three queue probes. Missing response usage and cache splits stay unknown or bounded, not free. These are hosted list estimates, not subscription charges.

Pricing uses the canonical builder's cache-write and context-tier rules. Complete
Responses, Chat Completions and Anthropic-format transport receipts are reconciled with request/input/output totals
before using their cache counts and per-request context tiers. These take
precedence over lossy controller cache aggregates. A missing cache split or cache-write TTL is unknown, not zero, and produces a conservative cost range. Where
the recorded aggregate usage cannot establish an exact amount, the publication
shows a bounded estimate or an unknown cost instead of the legacy prototype's
guessed exact amount. Partly recorded usage with a known estimate is explicitly
marked as a lower bound.

## Reviewed community publication

Merging `submissions/` retains evidence; it does not publish a result. A maintainer
must validate, re-render and re-score the sealed bundle with a trusted image.
The rescore command writes canonical attempt slots, a sealed specification from
the bundle contract, and per-attempt publication receipts. Set `--publication-note`
to disclose route limits and `--source-url` to the reviewed submission. Keep this
output separate from the sealed bundle. Pass
`--publication-out runs/<model>/community/<submission directory>` to retain the
slots with lossless compressed WAVs and public evaluator labels. The command
refuses any other target and any existing directory, so it works for a model that
already has maintainer runs without touching `runs/<model>/attempt-N/` or `other/`.
Raw evaluation files stay in the private rescore output; publication receipts pin
their original profile hashes. Only absolute home prefixes in dependency labels
change, not artifact hashes, executable hashes, ratings or music.

```sh
python3 benchmark/contrib/validate_bundle.py submissions/MODEL/DATE-HANDLE \
  --rescore --trusted-agent-image keygen-ft2-benchmark:local \
  --rescore-out /absolute/private-review --publication-out runs/MODEL/community/DATE-HANDLE \
  --source-url https://github.com/OWNER/REPO/pull/NUMBER \
  --publication-note "Community-submitted; disclose any route limits here."
```

By default, the builder publishes a community result as an exhibition at
`/tracker/<model>-community-<date-handle>`. For a ranked result, add the model
slug and sealed manifest SHA-256 to `ranked_community_bundles` in
`data/site/publication-policy.json` after the [maintainer review](../../submissions/README.md#maintainer-verification).
The builder requires all three original attempt slots and a vacant ranked
position for the model. It uses the official model route and retains the
community receipt in each attempt's provenance. Receipts stay under
`community/` and are verified against the committed bundle.

A rescore does not certify unverified upstream
generation settings, model identity or the absence of undisclosed attempts. Do not
change the sealed bundle. Model metadata may explicitly use `release_date: null`
with `release_date_note` when no release date has been verified; do not substitute
the attempt date.

Maintainer slots are the highest-declared-tier condition. The organizer places only
such runs in `runs/<model>/attempt-N`; the builder labels them that way even when
their sealed campaign was named without the `next-max-tier-` prefix, as it already
does for standalone `spec.json` runs. The campaign file itself is never rewritten.

## Export, build, and serve

Choose paths outside the campaign directory. The publication path must be new or empty.

```sh
python3 web/classic/collect_public.py \
  --campaign-root /absolute/campaign \
  --output /absolute/public-snapshot

python3 web/classic/build.py \
  --snapshot /absolute/public-snapshot \
  --publish-root /absolute/publication

python3 web/classic/build_og.py --dist /absolute/publication/dist

python3 web/classic/serve.py \
  --root /absolute/publication --bind 127.0.0.1 --port 8780
```

Open <http://127.0.0.1:8780/>. The publication contains only the frontend, its fonts/icons, sanitized `dist/data.json`, verified media, and per-run evaluation summaries. Support links to `CONTRIBUTING-RUNS.md` on the GitHub repository's `main` branch. It does not contain campaign configurations, trajectories, credentials, source code for the Python tools, or the input pricing/usage files.

The exporter uses `benchmark.report` to select eligible results without rescoring. The default `--scope main` exports the campaign's first eligible success per model. For a campaign configured with independent repetitions or an infrastructure rerun queue, use `--scope repetitions`. If it links other campaigns, supply each root and frozen lock explicitly:

```sh
python3 web/classic/collect_public.py \
  --campaign-root /absolute/repetitions \
  --scope repetitions \
  --linked /absolute/campaign /absolute/campaign/campaign.lock.json \
  --output /absolute/repetitions-snapshot

python3 web/classic/build.py \
  --snapshot /absolute/public-snapshot \
  --snapshot /absolute/repetitions-snapshot \
  --publish-root /absolute/new-publication
```

Repeat `--linked ROOT COHORT` for every required linked campaign and `--snapshot` for every snapshot you intend to publish. `--cohort` selects a frozen lock when it is not at the default path. `--scope pilot` labels an exhibition separately; `--scope continuation` labels a separately frozen continuation. The builder checks cohort membership, attempt links, media paths, hashes, and unique result slugs. It rejects snapshots without cohort labels rather than searching old runs to reconstruct them.

The frontend groups playable attempts by model, opens the best attempt by default, and offers first/all-attempt views. Publication metadata retains the frozen campaign selection and attempt provenance. These display choices do not alter the evaluator's scores.

The score display shows the AI listener's four ratings. Content enjoyment
times 10 is the score; production quality, content usefulness and production
complexity are shown as unscored context. Publication scores and
their evaluator provenance must match the supplied evaluation evidence.
The campaign exporter rejects evaluations from a different scorer version.
Run `benchmark/score.py profile --force --out /absolute/campaign` before exporting
to create a matching evaluation generation without changing submitted music.

Public snapshots use `keygen-public-snapshot-2`, which includes listener ratings. The builder rejects earlier snapshot schemas; re-export their source campaigns with the current exporter before building.

`core/intro.js` is the preloader. It is a classic script, so it paints before
the module graph loads, and it draws with its own 5x7 font rather than waiting
for the FT2 fonts. `app.js` reports the results and font loads through
`bootIntro.track()`, then calls `done()` after mounting the site underneath, or
`fail()` to reveal the error message. Locked serial characters show completed
steps only: each settled load, and the mount, locks its share of the serial,
staggered over a fraction of a second. The first load in a browser session plays for at
least 1.3 seconds; a click or key press ends that minimum, and later loads in
the session last only as long as loading. With reduced motion, the scene holds
still and fades out in 200 ms.

The Rankings **Best / Average** buttons sit at the right of the toolbar,
replacing the ranked count. They change ranking order without changing the
columns, attempt-view filter, selected attempt or sidebar layout. Displayed
scores, output tokens and duration remain the individual attempt's values in
both modes. Ranking Cost and podium costs total the model's ordinal attempts.
Known failed-attempt costs are included. Bounded costs display their upper
estimate, rounded up to cents, and Cost sorts by that estimate. Missing costs
are excluded and described in tooltips, not marked with a visible `+`.
The sidebar remains the selected attempt's cost, with no cost-range paragraph.
Average uses the arithmetic mean of scored, predetermined ordinal slots;
infrastructure reruns replace their original slot rather than adding a sample.
Failed and unscored slots do not become zero scores. Incomplete models sort
after complete models and do not receive average ranks or podium places.
Share `/rankings?mode=average` to open Average directly.

The `Attempt` column shows the individual attempt score in both modes.
Its tooltip and podium tooltips explain the ordering metric; Average tooltips
include the mean and scored-slot coverage. Sidebar `Best rank` is the model's
best-attempt rank, not its Average position. Tab reaches model and podium
selection buttons; Enter or Space selects a result without starting playback.

Below 600 CSS pixels, Tracker, Rankings and Support stack their panels and
scroll vertically. Rankings keeps a minimum-width Model column and horizontal
table scrolling. Tracker download and playback controls remain above its sidebar;
the channel buttons and range are hidden, so the seek bar gets their space.
Support donation controls wrap and spend rows keep names and amounts separate.

When a tune has more channels than fit, the pattern editor scrolls sideways:
swipe, use a trackpad, Shift+wheel or drag with a mouse, or focus it and use the
Left and Right keys. From 600 CSS pixels up, the `<` and `>` buttons also move
one channel at a time, next to the range of whole channels in view. The row
numbers stay fixed at both edges. Changing tunes returns to channel 1.

The playback slider supports Home, End and all four arrow keys. Arrows seek
five seconds, clamped to the track bounds; paused seeking stays paused.
Accessible slider values follow playback, seeking and Stop. Scoring and Support
retain the selected model and ordinal in browser history, including reloads
and Back/Forward navigation.

Tracker instrument and order entries are native buttons. Tab reaches each
entry; Enter or Space selects an instrument or seeks to an order without
starting paused playback. The highlighted order and its pressed state follow
the playback trace, including media-clock rounding at sample boundaries.

Scoring distribution markers are also native buttons. Focus names the model
and measure in the readout; Enter or Space opens its Tracker result.
Example names and controls wrap into content-sized rows on narrow screens.

Tracker dropdown labels and score-card headings show only the model name.
The Model popup keeps its original width. Company counts are distinct models,
not attempt counts. The picker lists each model once, opening its best attempt
by default and retaining the current attempt when another ordinal was opened
from Rankings.

To order the picker by model release, put reviewed public release metadata in
`dist/model-metadata.json`. It is an object keyed by the exact public `model_key`;
each entry contains a sourced `release_date` in `YYYY-MM-DD` format, or an
explicit null date with a `release_date_note` when no date is verified. Models
sort newest first within their company. Unknown dates sort last, with model-name
ties deterministic. Campaign and attempt timestamps are not release dates.
The web test suite checks both the metadata and the picker order.

The Rankings `Cons.` column sorts by best score minus worst score across at
least two scored attempts. Its first activation puts the smallest spread first;
activate it again for the largest spread first. Models with fewer than two
scored attempts stay last in both directions. The visible sort note and marker
tooltips explain the metric. A consistently low-scoring model can have a small
spread; marker colors indicate individual scores, not consistency ranks.

## Pricing and spend

No price catalog or historical spend ledger is bundled. Omit `--prices` during export to leave cost estimates unknown. To publish estimates, pass a local pricing JSON file to `collect_public.py --prices /absolute/prices.json`.

The pricing file has a top-level `models` array. Each entry contains:

| Field | Meaning |
| --- | --- |
| `id` | Exact public model ID used by the export |
| `maker` | Display name of the model's maker |
| `input_usd_per_m` | USD per million input tokens, or `null` |
| `cached_input_usd_per_m` | USD per million cached input tokens, or `null` to use the input rate |
| `output_usd_per_m` | USD per million output tokens, or `null` |
| `cache_write_usd_per_m` | Optional USD per million default/5-minute cache-write tokens |
| `cache_write_1h_usd_per_m` | Optional USD per million 1-hour cache-write tokens |
| `tiers` | Optional rate rows with an inclusive `min_prompt_tokens` threshold |
| `source_url` | Maker's public pricing page |

Input and output rates must both be known or both be `null`. The `PUBLIC_PRICE_HOSTS` allowlist in `build.py` accepts reviewed maker pricing pages and explicitly supported provider catalogs, not arbitrary proxy prices. Add a maker's domain there when supporting a new pricing source. Keep rate dates and source notes in your input file if needed; these notes are not published. Review prices before every publication.

For tiered pricing, supply per-response usage so each request selects its own
context tier before costs are summed. A large cumulative input-token total does
not establish the size of any one request. Positive cache-write prices require
an explicit token breakdown for an exact cost, including zero counts when no
writes occurred. Where recorded usage and documented prices support finite
bounds but not an exact amount, `cost_range_usd` contains `min`, `max`, and a
readable `reason`. The website displays that range, not a guessed exact price.
Use the model maker's published API rates for the estimate even if a run used a
free provider route. For MiniMax M3.1 Flash, OpenRouter's `:free` responses
reported zero cost, but the displayed amount is the equivalent value at
[MiniMax's published API rates](https://www.minimax.io/blog/minimax-m31f), not
an OpenRouter bill. Do not use arbitrary proxy catalogs or guessed prices.

Without a separate ledger, the support page totals only the published attempts and labels that scope. Missing usage or prices remain unknown; a partial total has a `+` and reports incomplete coverage. The site never claims this is a provider bill.

To include other attempts, including failed or unpublished ones, prepare a local JSON file with a top-level `attempts` array. Each entry needs:

- `id`: a nonempty attempt ID unique across all supplied files. Use a campaign-qualified ID if ordinals repeat. Duplicate IDs are rejected rather than guessed to be copies.
- `model`: the public model ID matching the pricing table.
- `totals`: an object with nonnegative integer `prompt_tokens` and `completion_tokens`, and an optional nonnegative integer `cached_tokens`, or `null` when usage is unknown. Omit `cached_tokens` when the cache-read split is unknown; never substitute zero. For per-request usage, the aggregate cache count must be omitted if any recorded request lacks it. Prompt tokens include fresh input, cached reads and cache writes; completion tokens include billed reasoning output. Optional `cache_write_tokens` and `cache_write_1h_tokens` distinguish write durations. Cached reads and writes together cannot exceed prompt tokens.
- `requests`: an optional nonempty array of per-response usage objects or `null` entries for responses with missing usage. Its recorded counts must sum exactly to `totals`.
- `usage_complete`: an optional boolean. Set it to `false` if the totals describe only the observed portion of an attempt; missing response usage also makes the attempt incomplete.

```sh
python3 web/classic/build_spend.py \
  --input /absolute/attempt-usage.json \
  --prices /absolute/prices.json \
  --output /absolute/publication/dist/spend.json
```

Repeat `--input` to combine files. The tool reads only these files; it does not search logs, infer attempts from equal token counts, or use SSH. The output contains model aggregates and counts, not attempt IDs, filesystem paths, or account details. Include every attempt you want counted, even when its usage is unknown. An empty input is an empty ledger, not a substitute for missing usage evidence.

Deduplicate observations by exact physical attempt identity before supplying the
ledger. Equal token totals are not evidence that two attempts are the same.
Include started qualification checks, failed requests, superseded runs, pilots
and older experiments when their records are available; do not count unstarted
planned ordinal slots as paid attempts.

The known total includes recorded, priceable portions of incomplete attempts.
Such attempts remain in `unpriced_runs`, and `partial_priced_runs` counts those
with known contributions. `unknown_usage_runs` counts incomplete usage records.
Unknown costs are not zero. The Support tooltip states the attempt scope and
missing-cost coverage; missing historical records prevent a claim that every
past request or the actual provider bill is represented.

The ledger can also include `recorded_usage_cost_range_usd`, bounded over the
recorded usage only. It includes supported exact contributions and supported
intervals once each. It is not an upper bound on lifetime spending: unknown
usage and unavailable prices remain outside it. Support displays one
recorded-usage estimate in its heading and model rows, using the upper value
rounded up to cents where a range exists. The compact tooltip lists attempt
counts, missing-cost coverage and the list-price caveat without raw ledger
field names or a visible cost-range warning.

## Update a publication

1. Finish and evaluate the local runs through the benchmark workflow.
2. Export into a new snapshot directory with the desired local pricing table.
3. Build into a new empty publication directory. Do not build over a served release.
4. Generate the optional spend summary and rerun `build_og.py` against the new `dist/` directory.
5. Serve the new directory locally and check playback, seeking, looping, downloads, rankings, scoring, support, and direct model links before publishing it.

The source of support links, wanted-model estimates, and manually recorded fundraising amounts is `core/content.js`. Review them before deploying a fork or changing a fundraising goal. Those planning estimates are separate from measured attempt usage and the optional spend ledger. GPT Pro estimates use GPT-5 Pro run sizes as planning scenarios, not a prediction of another model's token usage.

The Support page pairs a combined funding panel with a contributor-run panel.
Keep provider and cost caveats in `SUPPORT.contribution`, and the guide URL in
`SITE.contributorGuide`. The guide currently points to the contributor-workflow
commit so it works before that PR merges. A private repository requires GitHub
access to open it; do not advertise the link as public until the repository is
public.

Open Graph generation writes `dist/og/home.png` without a snapshot date label, one image per model, and `dist/og/meta.json`. The server uses that metadata to inject route-specific titles and preview tags. Without OG generation, the site still works but has no generated link-preview cards. Rerun OG generation whenever the results change.

The server supports `/tracker`, `/rankings`, `/scoring`, `/support`, and model/attempt URLs, plus byte ranges for audio seeking and downloads. JSON, JavaScript, CSS and XM files are sent gzip-compressed to browsers that accept it (a pretty-printed 6.3 MB `data.json` becomes about 0.76 MB); range requests and audio are always sent uncompressed. It rejects dotfiles, symlinks, and directory listings. Serve only the dedicated publication directory, never the repository or a campaign directory. For public deployment, put this local server behind a proxy with HTTPS; configure the proxy to set trustworthy `Host` or `X-Forwarded-Host` and `X-Forwarded-Proto` headers for preview URLs. No deployment-specific service files are included.

### Static hosting (GitHub Pages or Netlify)

`export_static.py` turns a publication into a static site for a CDN host, without `dist/media/`:

```sh
python3 web/classic/export_static.py --publication /absolute/publication --out /absolute/static \
  --site-url https://keygen.micr.dev --media-map /absolute/media-map.json \
  --redirect-from keygen-bench.netlify.app
netlify deploy --prod --dir /absolute/static
```

The live site is published with `--host github-pages` to the public repository `Microck/keygen-bench-site` (GitHub Pages, custom domain `keygen.micr.dev`, HTTPS enforced): the exporter writes `404.html` (the app shell, so unlisted app routes such as attempt URLs still render), `CNAME` and `.nojekyll` instead of `netlify.toml`. GitHub Pages has no deploy credits or bandwidth meter (soft limits: 1 GB per site, about 100 GB a month), but response headers cannot be configured. Push the output as the repository's `main` branch to deploy.

`--media-map` maps every media file name to its absolute URL. The live site serves MP3 renders, XM modules and one lossless FLAC loop source per WAV (`ffmpeg -c:a flac`, same name with `.flac`) from public GitHub Pages repositories (`Microck/keygen-bench-media`, `Microck/keygen-bench-media-2`, `Microck/keygen-bench-media-3`, `Microck/keygen-bench-media-4`; each published site must stay under 1 GB, so the files are split by size). GitHub Pages sends `Access-Control-Allow-Origin: *` and honours byte ranges, which the player's `fetch` of modules and loop sources and MP3 seeking need. The exporter rewrites `data.json` media paths to those URLs (the frontend's `mediaUrl` accepts absolute URLs), writes one HTML file per route in `dist/og/meta.json` with that route's preview tags (a static host cannot inject them per request), writes `netlify.toml` falling back to `index.html` for other app routes and redirecting `--redirect-from` hosts to the site URL, drops `dist/evaluations/` (not read by the site) and moves each run's playback trace to `dist/traces/<slug>.json`, which the tracker loads when it opens the run (`data.json` drops from 2.8 MB to 0.95 MB, about 130 kB with Brotli). Cross-origin `.XM`/`.MP3` buttons open the file instead of forcing a download, because browsers ignore `download` across origins.

## Share a run as a video

`make_demo.py` turns one run into a video for posting: the site's Tracker playing the tune, with a branded footer (model, score, rank, cost and the site URL), an end card and the run's own MP3 as the soundtrack. For bounded costs, the footer shows the upper estimate rounded up to cents, matching the site. It also writes a draft post text. Output goes to `~/keygen-demos/` and is never part of the repository.

```sh
python3 web/classic/make_demo.py --model qwen3.5-397b-a17b                 # 4:3, full loop (default)
python3 web/classic/make_demo.py --model hermes-4-405b --attempt 2 --aspect 4:3,1:1 --clip catchy --seconds 40
```

- `--aspect`: `4:3`, `1:1`, or both. Default `4:3`.
- `--scale`: device pixels per site pixel. `4` (default) gives 2880x2160 / 2400x2400, where every FT2 font pixel is a 4x4 block and stays sharp after a player's chroma subsampling (X accepts 4K uploads on Premium and downsizes otherwise); `2` gives 1440x1080 / 1200x1200.
- `--clip full` plays the whole loop, capped at the 2:20 post limit; `--clip catchy` picks the window with the most loudness and note activity. Default `full`.
- `--attempt` defaults to the model's best attempt. `--site` defaults to the public site; for a run that is not published, serve a local publication and pass its URL.

It needs `ffmpeg`, numpy and Playwright with Chromium (`python3 -m pip install -r web/classic/requirements.txt && python3 -m playwright install chromium`, or pass `--chrome` with an existing Chromium). The page is captured losslessly with the Chrome screencast; the audio start is taken from the moment the Tracker clock ticks over a whole second, so sound and picture line up within one frame.

## Regenerate fonts

Only regenerate fonts when changing their source bitmaps or metrics:

```sh
python3 web/classic/build_fonts.py
```

The command reads `core/ft2gfx/` and writes `core/fonts/ft2-font{1,2,3}.woff2`. Rebuild the publication and OG images afterward. Preserve `core/ft2gfx/LICENSE-gfx.txt` and the attribution in the repository's `NOTICE.md`; the FT2 graphics and derived fonts have their own license.

## Deterministic browser regression suite

From the repository root, run `npm ci`, `npx e2e-web install chromium`, and
`npm run test:e2e`. The pinned tester-army/e2e suite makes no model calls.
Its Python fixture assembles only canonical frontend files and synthetic
ranking data, an empty-pattern XM, and a generated tone in a temporary directory.
It never serves the repository, retained runs, private configuration or credentials.

Coverage includes desktop/mobile navigation, Best/Average URL state, synthetic
local audio play/pause and literal bootstrap-error rendering. Existing offline
player/ranking/export tests remain separate. These tests do not validate paid
providers, submitted music quality, native FT2 rendering or production publication.

## Access-only model requests

`SUPPORT.wanted` entries with `accessOnly: true` omit numeric cost estimates and monetary
progress values, but retain the same row and sunken progress-track styling. Their
track describes the access blocker, not a fabricated $0 goal.
They are access requests, not free or funded runs.
See [Muse Wonder Full access](../../docs/muse-wonder-full-access.md) for the current
SDK/MCP route and its unverified fairness constraints.

The GPT-6.1 Terra Pro ledger includes the readiness pilot, three original attempts, and a separate retry after credits ran out. Two original responses lack usage. Cache-write retention is unknown, so the known-cost range is not a complete bill.
