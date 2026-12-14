# 4. Errors, fit-response fields, and quick self-checks

Complete the [P34 Applicability Assessment](10-applicability-assessment.md)
before submission. Record PASS, FAIL, or UNVERIFIED with evidence and remedies;
resolve applicable required gaps first. API acceptance and a `done` response
are separate from business applicability and demonstrated profitability.

## Fit response fields

`POST /fit` returns immediately after grounding and enqueueing:

> Under the default [`business_led` grounding
> mode](02-endpoints.md#grounding-modes) grounding happens **after** the
> response, so `/fit` answers `"status": "grounding"` and the row-count
> fields below (`labeled_rows`, `unlabeled_rows`) arrive later — poll
> `/result` for them. Everything else on this page applies to both modes.

- `session_id` — use it to poll `/result`.
- `labeled_rows` / `unlabeled_rows` — sizes of the grounded context. A group
  counts as **labeled** when a known `profit` marks it — on its
  `historically_chosen` row where you sent the flag, on any row where you did
  not (the value itself is replayed from Sales). Groups with no known profit
  are the **unlabeled** context. If `labeled_rows` is 0, no historical group
  had a known outcome — check that the rows you know the outcome for carry
  `profit` values. An `unlabeled_rows` of 0 is fine: every group you sent is
  observed, and current models fit the history as fully observed. No share of
  unlabeled context is required — see [how much unlabeled context is
  enough](03-data-format.md#how-much-unlabeled-context-is-enough).
  Under [`client_grounded`](02-endpoints.md#bringing-your-own-labels-client_grounded)
  this counts **rows, not groups**, and the value *is* trusted: every
  historical row you sent a finite `profit` on is labeled, every other row is
  unlabeled context.
- `task_menu_rows` — how many T=0 option rows were received.
- `parse_report` — per-rule counts of dropped/ignored rows, and the only place
  the shrinkage is visible. It also records how the business's previous
  policy was read: `historically_chosen` is `"provided"` or `"absent"`, and
  `menus_groups_without_choice` counts the (menu, key) groups that carried no
  flag and receive the default business choice when the datasets are formed —
  nothing is dropped for a missing flag (`menus_rows_dropped_no_choice` is
  always `0`); see [your previous business
  policy](03-data-format.md#your-previous-business-policy-what-historically_chosen-marks).
  An unexpected `"absent"` means your column flagged nothing (a
  `TRUE`/`FALSE` export, a locale that wrote `1,0`). Each counter's exact
  granularity — row, cell, or whole group — is tabulated in
  [what intake drops](03-data-format.md#what-intake-drops-and-what-it-reports).
  Sales rows kept on the tape but outside every line item's window are counted
  apart from the drops (`sales_rows_not_counted_before_menu`,
  `sales_rows_not_counted_after_horizon`), and `sales_rows_received` lets you
  check that the whole tape arrived. A key in historical menus at several `T`
  is counted (`menus_keys_in_several_menus`), and so are the sales inside two
  or more of its windows (`sales_rows_counted_in_several_windows`). A Sales row
  with no `T` is dropped and counted (`sales_rows_dropped_blank_t`).
- `model` — the model version this fit will run on.
- `business_description_source` — where the fit's
  [business description](02-endpoints.md#business-description) came from:
  `request`, `account_profile` (console Business profile), or `last_sent`
  (reused from the account's previous fit).
- `grounding_mode` — the applied
  [grounding mode](02-endpoints.md#grounding-modes): `business_led` (what an
  omitted field means) or `client_grounded`. Always a concrete mode, so this is where you confirm
  what an omitted field or a `default`/`auto` alias resolved to.
- `parse_report.client_labeled_rows` — under
  [`client_grounded`](02-endpoints.md#bringing-your-own-labels-client_grounded),
  how many of your own labels were accepted and published verbatim. `0` in
  the derived modes, which recompute instead.
- `parse_report.checks` — `on` or `off`, recording whether the
  [plausibility checks](02-endpoints.md#turning-the-plausibility-checks-off)
  ran. A fit submitted with `"checks": "off"` always says so here and in the
  published task's metadata.
- `parse_report.label_signs` — your labels counted by sign: `labelled`,
  `losses` (below zero), `break_even` (exactly zero), `profits` and
  `smallest`. A history with 30 or more labels and no loss is refused
  ([A history with no losing deal](#a-history-with-no-losing-deal)).

## Common 422 errors

| message contains | fix |
| --- | --- |
| `menu 0 is reserved for the task` | move historical rows off menu 0. |
| `T=0 task rows must use the reserved menu id 0` | set `menu = 0` on the task rows. |
| `no menu-0 (T=0) task rows` | include the current menu you want predicted. |
| `dated after now (T > 0)` | your Sales contain rows dated after now — remove those rows, and keep every row dated at or before it. A sale outside a line item's window is not an error: it stays on the tape and is never counted ([The tape and the window](03-data-format.md#the-tape-and-the-window)). |
| `labelled outcomes in this history is a loss` | 30 or more of your outcomes are labelled and none is below zero (a break-even 0 is not a loss): the losses were left out. Label each losing deal with what it really made — see [A history with no losing deal](#a-history-with-no-losing-deal). `"checks": "off"` does not lift it. |
| `unit_fee differs between rows of one key` | `unit_fee` is one value per key, charged on every unit **ordered**. Send the same value on every Sales row of the key, or on one `qty = 0` placeholder row — see [per-position charges](03-data-format.md#per-position-charges-unit_fee-is-charged-on-ordered-units). |
| `unit_fee given for keys whose menus rows lack a positive unit_cost` | the fee is applied as a fraction of the key's cost basis, so the key's historical Menus rows need a positive `unit_cost`. |
| `carry a historically_chosen row in more than one menu on the same T` | a key on one date is one order: flag the option the business took in one of those menus, or send them as one menu. |
| `within the declared write-off horizon of now` | every historical menu is still selling (`T > −horizon`), so no outcome is final yet: send older menus as well, or check the horizon you declared ([The tape and the window](03-data-format.md#the-tape-and-the-window)). |
| `sit in several historical menus, and each menu counts its own window` | declare `market_type.parameters.inventory_holding_weeks_before_writeoff` so each menu's window ends, or send fewer historical menus of those keys. |
| `T=0 keys do not quote their full order range` | on a market whose answer may only use the quantities your T=0 rows quote (t5market.com), default business-led grounding considers every order size from 1 to a key's `max_qty`, so each key must quote that range. Add a T=0 row for every quantity you can order for each key, from 1 to its `max_qty`, with the key's `unit_price` and `unit_cost` — or at least its smallest and largest order. Without a `max_qty` column, quote at least two quantities per key. The detail names how many keys fall short and gives examples; nothing was charged. |
| `carries a single quantity row` | every historical key carries only the quantity that was ordered, on a fit whose rows are used as sent (`client_grounded`, or a business-led fit pinned to a non-default `grounding_executor`). Send the alternative quantity rows the business could have ordered (`profit` blank) — see [The Menus table](03-data-format.md#the-menus-table) — or submit it `business_led` on the default grounding, which adds them. A plausibility check: `checks: "off"` skips it, and the fit then fails on the cluster (below). |
| `grounding failed: ...` | economics couldn't replay — the message names the failing constraint (e.g. non-integer sales qty). |
| unknown `model` version | check `GET /` for the versions this server offers. |
| `client_grounded: no historical row carries a profit` | use `business_led` for standard member/agent workflows. `client_grounded` is reserved for enterprise use after consultation with HyperC; in an agreed integration, supply the validated historical labels your pipeline produced. See [enterprise grounding](02-endpoints.md#bringing-your-own-labels-client_grounded). |
| `unknown checks value ...; expected 'on' or 'off'` | the [`checks`](02-endpoints.md#turning-the-plausibility-checks-off) switch takes only `"on"` and `"off"`. |
| `business_description could not be resolved` | none of the three sources exists: send `business_description` in the request (the business **and** its unit economics — fees, accumulated/holding costs, approximations OK), or save one in the console's Business profile — see [Business description](02-endpoints.md#business-description). |

Other statuses you may meet: **401/403** — missing/invalid API key, or a
feature your account isn't flagged for; **413** — request over your plan's
size cap. Reduce the payload by dropping whole older menus — the Sales tape of every key you still send stays whole — and retry; **501** — you asked for `business_led`
[grounding](02-endpoints.md#grounding-modes) on a deployment that does not
run that pipeline (`default` and `auto` also resolve to `business_led`; they do not bypass this refusal); **429** — no active subscription (subscribe in the console), or
the plan's compute budget is exhausted for the current weekly or monthly
window (see utilization in the
[management console](https://api.hyperc.com/app/)).

A real free-key request for a market outside the supported set returns HTTP
**403** with `detail.code: "free_markets_only"` and the exact message
`free tier only supports select markets, including t5market.com.` The request
is not accepted and has no `session_id`. See [Free workspace fits](02-endpoints.md#free-workspace-fits)
for the canonical eligibility contract. A separate `mock: true` input test can validate the
same input, but it does not change eligibility for an actual fit.

### `workspace_context` refusals

A `/fit` that carried a
[`workspace_context`](02-endpoints.md#binding-a-fit-to-a-workspace-project) the
service could not bind is refused with 422 before the request is spooled or
billed — nothing is charged and no `session_id` exists. The `detail` is
`workspace_context: <reason>`:

| reason | fix |
| --- | --- |
| `must be an object {project_id, run_id}` | send the field as an object. A value of the wrong JSON type is usually caught earlier still, by request validation, and comes back as the framework's standard field-validation error rather than this string. |
| `missing project_id` | the object has no non-empty `project_id`. |
| `missing run_id` | the object has no non-empty `run_id`. |
| `bad id` | an id contains characters the service does not accept (`A-Z a-z 0-9 _ . : -`, up to 80 characters). Send the ids exactly as your workspace issued them. |
| `this account has no live workspace to bind to` | this key has no workspace to resolve the ids against — submit without `workspace_context`, and the feedback stays scoped to the API session. |
| `project_id is not registered in your workspace` | your workspace does not hold a project with that id (an id from another account's workspace reads the same way). Create the project there first, or correct the id. |
| `run_id is not a run of that project` | the project exists but has no such run. Mint the run in that project before submitting. |
| `your workspace could not be reached to verify project_id (...)` | the workspace did not answer, so the binding could not be checked — an unverifiable binding is never assumed. Retry, or submit without `workspace_context`. |

## Fit-time failures

`POST /fit` validates shape, not statistics: a request can pass intake and
still fail while it grounds or when the calculation runs on the cluster. These
surface as `status: "failed"` on `GET /result/{session_id}`, with the class of
failure in `error_code` and `error`
([the codes](02-endpoints.md#failure-codes)) and — for a grounding failure —
the diagnosis written for you in `feedback`, with the technical report in
`feedback_report` ([the fields](02-endpoints.md#when-a-fit-fails)). The raw
cluster messages stay with our operators; the conditions behind the common
ones are:

| condition | you see | fix |
| --- | --- | --- |
| the history contains only observed outcomes and the fit runs a legacy model version — `rc015`, `rc016` or `r003-alpha-ray` — which needs groups without an outcome. Current models, the default included, fit such a history as [fully observed](01-overview.md#observed-and-unobserved-outcomes-the-load-bearing-requirement) | refused at `/fit` with a 422 volume finding; with `checks: "off"` it reaches the cluster and fails as `model_fit_failed` | fit with a current model — omit `model` for the default — or include groups whose outcome is genuinely unknown, with blank `profit`. Never blank or mask a known outcome to get past it |
| too little observed history — the model needs at least ~100 observed groups sharing a qty option | `insufficient_historical_data` | send more history: more observed keys/menus per qty option |
| the history spans too few decision moments (the floor is 10) | `insufficient_historical_data` | spread the history over more menus — at least ~10 decision moments, 50+ recommended |
| every internal fit candidate was skipped — too few observed (outcome-carrying) deals per menu | `insufficient_historical_data` | send more observed deals per decision moment — aim for 20+ per menu |
| each historical key carries only the quantity that was ordered — the model calibrates along the quantity axis and skips a key with a single quantity point | `insufficient_historical_data` | send the alternative quantity rows the business could have ordered (`profit` blank), or let business-led automatic grounding add them — see [The Menus table](03-data-format.md#the-menus-table) |
| in every completed deal the smallest order earns the most — typically Sales rows that carry only the first unit of a deal that could sell several, so a larger order can only add written-off units | `quantity_not_identified` | send every unit each deal sold in Sales (several rows per key, or a qty above one) — see [Multiple observed quantities for one historical offer](03-data-format.md#multiple-observed-quantities-for-one-historical-offer). More history counted the same way does not help. `POST /validate` warns `menus.quantity_not_identified` before you send the fit |
| the outcomes the model would learn from hold no loss: 30 or more, every one a profit or break-even. For a business-led fit these are the outcomes P34 grounded for every option, checked after grounding | `one_sided_outcomes`, with the counts in `feedback` | label each losing deal with what it really made: write-offs, liquidations and expired listings, and a Sales tape that holds the sales that lost as well as those that made money. More history labelled the same way does not help — see [A history with no losing deal](#a-history-with-no-losing-deal) |
| the fit finished, but its answer uses order quantities your T=0 menu did not quote, on a market whose answer may only use quoted quantities (t5market.com) | `result_outside_quoted_options` — terminal, the answer is never issued | list every quantity you can order for each key as its own T=0 row, from 1 to its `max_qty`, then submit a new fit. `/fit` refuses most such menus up front (see [Common 422 errors](#common-422-errors)) |
| replaying your Sales tape did not reproduce the `profit` you reported. Either the economics in your business description are wrong, **or** the tape and the profit were computed from different quantities (a rounded/aggregated/re-derived export), **or** a charge never reached the tape | a grounding failure: `grounding_input_needs_review` with the diagnosis in `feedback` — or, when our automatic repair could not settle it, `grounding_service_failed` whose `feedback` says which data change usually gets through | read the diagnosis before changing anything — see [reading a reconciliation failure](#reading-a-reconciliation-failure) below |

### Reading a reconciliation failure

The `feedback` of a reconciliation failure (and its `feedback_report`) carries
the whole diagnosis; read it before touching your model. It is usually prose
that names the positions that disagree and the charge or quantity behind the
gap; a fit grounded by the fixed staged chain quotes the gate statistics:

```
reconciliation failed: {'n_rows': 2526, 'n_excluded_nan': 0, 'n_compared': 2526,
 'n_within_zero_band': 2387, 'p80': 0.2449, 'p98': 1.0, 'median_signed': 0.0492}
```

- `n_within_zero_band` — rows that matched **exactly** (within 1% of the menu's
  mean `|profit|`). Here 2,387 of 2,526.
- `p80`/`p98` are percentiles of the relative difference over the **remaining**
  rows only — 139 of them above, not all 2,526. Gate: `p80 ≤ 0.10` and the
  tail `≤ 0.30`, where the tail is `p98` when at least 100 rows disagree and
  `p95` below that (the message says which), so that a single row cannot veto
  a fit. `p98 = 1.0` means at least one row has the opposite sign.
- `median_signed` is likewise over those remaining rows only. Positive = the
  replay reports **more** profit than your books.

So a small `p80` failure with a large `n_within_zero_band` does **not** mean
"the model is 24% wrong". It means most rows are perfect and a minority are not
— and *which* minority is the question worth answering. Group the disagreeing
rows by key, quantity and any regime flag you have: if they fall into an
identifiable subset and the errors run in both directions, suspect the tape,
not the formula — see
[The tape and the profit must agree](03-data-format.md#the-tape-and-the-profit-must-agree).
If instead the bias is one-signed across the board, a cost component is missing
or double-counted; `median_signed` gives you its sign and rough size.

Two shapes have one specific cause each, and the diagnosis names them when the
arithmetic matches:

- **one-signed, confined to keys that carry a `unit_fee` and sold less than
  they ordered, each gap equal to `unit_fee × (ordered − sold)`** — the fee was
  spread over the units that sold; the contract charges it on every unit
  ordered. Resend `unit_fee = charge / qty ordered`, the same value on every
  row of the key — see
  [per-position charges](03-data-format.md#per-position-charges-unit_fee-is-charged-on-ordered-units).
- **loss positions with no sales on the tape that the replay shows as gains or
  as smaller losses, everything else exact** — a per-position charge never
  reached the tape (it sits in a feature column, or only in the description).
  Put it on a `qty = 0` placeholder row of the key as `unit_fee`.

Do not tune a fact-grounded component to make the gate pass. Undercharging one
term can partially cancel an unrelated error and *improve* the number while
making the model wrong — which then trains on the wrong economics.

A fit that fails on the cluster is metered but **charged nothing**, so these
cost you time rather than tokens. A fit that fails while grounding is charged
for the grounding work it metered when the failure is a verdict on your input
(`billing.failure_kind: "input"`), and not at all when it is ours (`"infra"`).
Both still cost you a full wait, so catching the volume conditions client-side
before submitting (count your observed groups per qty) is worth the few lines
of pandas.

## A history with no losing deal

P34 learns which few options pay from the many that do not. A history whose
outcomes hold no loss cannot teach that: a model that never sees a losing deal
forecasts a profit for every option. Such a history almost always means the
losses were left out — write-offs, liquidations or expired listings left blank
or never labelled, or a Sales tape that holds only the sales that made money.

So P34 refuses a history with **at least 30 labelled outcomes and none below
zero**. A break-even outcome (exactly 0) is not a loss: a history of profits
and break-evens is refused too. A history with fewer labels is never refused
for this.

- `POST /validate` reports it as the error `labels.one_sided`.
- `POST /fit` refuses it with a 422 before anything is queued or charged. A
  mock fit is not refused: the same sentence is in
  `parse_report.volume_warnings`.
- `"checks": "off"` does not lift it.
- A business-led fit is checked twice: at intake, on the outcomes you sent for
  the deals you took, and after grounding, on the outcomes the model would
  train on, which P34 grounded for every option. If those hold no loss, the
  fit fails before any model runs, with `error_code: "one_sided_outcomes"` and
  `failure_kind: "input"`; `feedback` gives the counts.

Every `/validate` and `/fit` response counts your labels in
`parse_report.label_signs`. Fix it in your data: label each losing deal with
what it really made (a write-off made minus what it cost), keep every known
outcome, and send the fit again. More history labelled the same way does not
help.

## Quick self-checks before you file a support request

1. `GET https://api.hyperc.com/v1/health` — is the service up?
2. `POST /predict` with your `session_id` and your T=0 menu — the instant
   reference model checks that your payload parses and your columns make
   sense, without waiting for the cluster.
3. Re-read `parse_report` — most "why is my context so small" questions are
   answered by its drop counters.
4. Session looks stuck in `processing`? Large fits can legitimately run tens
   of minutes; the console's session view shows live progress. Cancel from
   the console if needed.
5. The pytest workflow in
   [`examples/pytest/`](../examples/pytest/) automates 1–3; run it with your
   key in CI so integration regressions surface before your traders do.

## Current-market freshness and limits

If result feedback says the market moved to a newer state, fetch its latest
current-menu data and resubmit `/fit`. Reordering old rows does not refresh
quotes. Use `T=0` and `menu=0` for the current options; there is no public
top-level `tick` request field. Historical `T` values remain relative periods.

On the sponsored free markets (such as t5market.com), a request may carry at
most 100,000 menu rows, current and historical rows together; a larger request
is refused at submission with the size feedback. This is those markets' limit,
not a rule for other fits. The history you send is labeled and expanded by the
market within a fixed row budget: when every quantity of every settled deal
does not fit, each deal receives the same evenly spaced subset of quantities
instead, so more history is served more coarsely rather than refused. If
`/result` feedback still names the payload size, drop whole older menus —
never rows from the tape of a key you still send — and submit a fresh current
menu.
The plan's HTTP request cap and downstream preparation limits are separate; an
initial HTTP 200 does not guarantee the latter was satisfied.

Free-market fits currently default to 4 requests per hour and 100 per day.
These are configurable limits; follow the API's returned rate-limit feedback.
Input-test mode does not grant eligibility for an actual free-market fit.
