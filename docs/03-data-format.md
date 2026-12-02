# 3. Preparing your data — Menus, Sales, market_type

Reference sample with per-column notes:
[`examples/data/menu_api_sample.xlsx`](../examples/data/menu_api_sample.xlsx)
(the [PDF](../examples/data/menu_api_sample.pdf) is an older printout of the
same sheet: it still shows two retired columns, `qty_stock` and
`qty_outstanding_T+1` — do not send them, see [Stock you already
hold](#stock-you-already-hold)). Machine-readable variants of a complete tiny
request live next to it:
`menus_sample.csv`, `sales_sample.csv`, `market_type_sample.json`, and
`request_sample.json` (the exact `POST /fit` body those three combine into).
[`request_client_grounded_sample.json`](../examples/data/request_client_grounded_sample.json)
is an enterprise wire-format reference — a `profit` on every option row the
caller valued, published verbatim under
[`client_grounded` grounding](02-endpoints.md#bringing-your-own-labels-client_grounded).

**Do not use client-side grounding before consulting HyperC.** It is reserved
for enterprise clients preserving private knowledge and know-how and requires
vast compute resources. The sample demonstrates payload shape, not how to
build or validate such a pipeline. Use `business_led` for standard workflows.

Before preparing a fit, complete the
[P34 Applicability Assessment](10-applicability-assessment.md). It evaluates
menu coverage and genuine configuration counts separately from table row
counts, and requires natural quantities, complete sources, decision-time
features, and a predetermined horizon and terminal policy.

## The Menus table

One row per *(key, quantity option)* per decision moment.

**What a menu is.** A menu is the full list of trade options — the *variants* —
that the business faced at one decision moment. Each line item is one option
the business *may* have taken: every quantity/volume that could have been
ordered must be present as its own row, not just the one that was ordered.
One date may have multiple menus, meaning multiple portfolios could have been
assembled at that date; a key on one date is still one order (below). The model selects from menus the same
way your business did: one option per group — so representing the *whole*
option space, taken and untaken, is what makes the history usable.

| column | required | meaning |
| --- | --- | --- |
| `key` | yes | any kind of asset/ticker identifier — SKU, contract id, user id, etc. Strings like `A001` are fine (they are re-coded internally and mapped back in the response). |
| `menu` | yes | menu id. `0` = the task menu (T=0 rows only). History: any non-zero id; one menu is the full option list at one decision moment. One date may carry several menus (several portfolios assembled that date). |
| `T` | yes | time: `0` = now (the task), negative = past periods (a week number, a minute — any consistent unit). A key's sales are referenced to its menu's `T`. The sample sheet's note also mentions positive absolute time ids (e.g. unix timestamps); the REST service currently requires the relative convention — task at `T = 0`, history negative, sales `T ≤ 0`. |
| `T_lead` | no | lead time in the same T units: how much time typically passes before any sale can start. Helps reference records from the Sales table. May be blank or absent. |
| *features…* | strongly recommended | any number of feature columns (naïve predictors, signals). **More useful features is better** — see [Features](#features-more-useful-features-is-better). |
| `unit_cost` | **yes** | per-unit landed/acquisition cost — a special column the system interprets as the option's cost. Required and numeric on every row. Also participates in option exclusivity — see [One choice per key-date](#one-choice-per-key-date-qty-and-cost-are-mutually-exclusive). |
| `unit_price` | **yes** | current/historical per-unit selling price — a special column the system interprets as price. If more historical prices are available, add them as *unrolled* feature columns going back in history: `price_T-1`, `price_T-2`, …; a naming pattern like `price1_T-1`, `price2_T-1` distinguishes different price measures when relevant. |
| `qty` | **yes** | the deal-size option this row represents. Integer count-type values (1 apple, 2 apples) **or** floating-point values ($151.50, 38.566 kg) — but not both and not a mixture within one dataset. Required and numeric on every row. Options are **mutually exclusive** within a key-date — see [One choice per key-date](#one-choice-per-key-date-qty-and-cost-are-mutually-exclusive). |
| `historically_available` | no | 1/0 — was this option actually available as a trade option at decision time. `0` marks a **grounded option**: a row whose features and outcome you were able to pre-calculate, but that was not actually selectable in the deal — e.g. only certain quantity combinations were tradeable because of MOQ or pack-size increments. Grounding more outcomes than were selectable is an optional, useful enrichment. **The column is optional and narrow in scope**: omit it and the whole history reads as real offers, which is what every dataset predating the column meant. It exists to keep an invented quote from being mistaken for one that was made, so it matters only where an *outcome is being replayed* from it. On declined, rejected, and unlabeled rows it changes nothing — see [Availability is not required on unlabeled rows](#availability-is-not-required-on-unlabeled-rows). |
| `historically_chosen` | no | 1/0 — **your previous business policy**: the option your business actually took at that decision moment, out of the options that were on the table and whose outcome was known after the fact. Send it only when you have that record; **omit the column** when there is no previous business, or its decision data is not at hand when you fit. At most one flagged row per (menu, key), because `qty` is a mutex — see [One choice per key-date](#one-choice-per-key-date-qty-and-cost-are-mutually-exclusive); a group your business took nothing in carries no flag and stays in the history. Where the column is absent the service fills the model's reference row in when the datasets are formed — read [Your previous business policy](#your-previous-business-policy-what-historically_chosen-marks) before filling this column. |
| `profit` | no | realized total profit of the decision. With a `historically_chosen` flag it belongs on the flagged row; without one, follow [Multiple observed quantities for one historical offer](#multiple-observed-quantities-for-one-historical-offer) when supplying known results. A value here marks the group as an **observed outcome** (labeled context); the number itself is not trusted — the economics are replayed from Sales, so send the Sales rows that produced it. When the precise outcome is unknown, leave it blank and put any *approximate* values in feature columns instead — propagated to **all rows** of the dataset, not just the ones lacking a label. Keep profits as close to the real money as possible: the line item's own outcome over its [window](#the-tape-and-the-window), updated with the latest state of the sales process, never a FIFO share of a ledger. **Must be blank on all T=0 task rows** — the task is the prediction target, and the API refuses outcome values for it. **For agreed enterprise integrations using [`client_grounded` grounding](02-endpoints.md#bringing-your-own-labels-client_grounded) this row's rules invert**: send `profit` on *every* historical option row you have valued, and the number is taken verbatim rather than replayed. |

There is no column for stock you already hold or for orders still in
transit — see [Stock you already hold](#stock-you-already-hold).

Rules the server enforces (violations → HTTP 422 with a specific message):

- menu 0 ⟷ T=0 must agree (no history on menu 0, no task rows off menu 0);
- a fit request must contain T=0 task rows;
- **no ground truth for the task**: any non-blank `profit` on a T=0 row is
  rejected. The predict pipeline has no validation step and never holds
  "actual" values — results contain predictions only;
- a key may sit in several historical menus at different `T`: each (key, `T`)
  is a line item of its own and replays the key's one tape from its own `T`
  ([The tape and the window](#the-tape-and-the-window)). On one `T` it is one
  order: offered in several menus of that date, its rows are pooled into one
  line item, and a `historically_chosen` row for it in two of those menus is
  refused;
- `unit_cost`, `unit_price`, `qty` must be present and numeric.

Messy-but-harmless input is tolerated and *counted* rather than rejected —
blank rows, profits on the non-chosen rows of a flagged group (which
[`client_grounded`](02-endpoints.md#bringing-your-own-labels-client_grounded)
keeps rather than discards — there they are the point). "Tolerated"
is not "kept", though: some of those rows never reach the model. Exactly which,
at what granularity, and under which counter is set out in [What intake drops,
and what it reports](#what-intake-drops-and-what-it-reports) — read it before
you conclude a fit trained on everything you sent.

## One choice per key-date: qty and cost are mutually exclusive

The rows of a menu are not independent predictions — they are **mutually
exclusive choices**, and the exclusivity is configured by the *(key, date)*
unique key:

- The system may select at most one `qty` alternative per key-date. Each
  value is an executable size of the same instrument; two sizes cannot be
  selected together as additive positions. This grouping does not turn
  quantity into an arbitrary business exclusivity code.
- `cost` behaves the same way whenever it differs within a key-date group: two
  rows with different `unit_cost` under the same key-date are two mutually
  exclusive sourcing options (e.g. two supplier quotes), and the system will
  pick at most one of them.

**The system chooses one option per key-date.** If you need the
model to consider "200 units at $4.10" *and* "500 units at $3.80" as
alternatives, put both rows in the same key-date group; if two positions could
genuinely be taken together, they belong to different keys or different dates.

This grouping selects among alternative sizes and costs of one instrument.
Quantity itself must measure executable exposure, inventory, capacity, or deal
size, with stated increments, limits, resource use, and allocation rules.
Reducing quantity must constrain the corresponding executable volume under
those rules; distinguish that known constraint from uncertain fills and profit.
Do not encode arbitrary business mutexes or non-scalable categories as `qty`.
Shared-resource and cross-offer conflicts require external resolution, or
coherent alternative universes, as described in
[checklist items 9, 10, 15 and 16](10-applicability-assessment.md#checklist).

## Features: more useful features is better

The feature columns of the Menus table are where your market knowledge enters
the model, and the rule is simple: **more useful features is better**. The
input should contain **as many useful features as possible** — naïve
predictors, signals, rankings, velocities, margins, category indicators,
anything your business would glance at before deciding.

Two costs scale with that richness, deliberately: the number of line items in
the historical menus and the number of useful features **directly affect both
model accuracy and the compute time / effort / tokens** a calculation
consumes. Start smaller, measure, then grow the dataset where accuracy pays
for the compute (see [Start small, iterate](#start-small-iterate)).

### Ground ambiguous features into multiple columns

Some features are not facts but *interpretations*, and the interpretation has
free parameters. "Estimated sales velocity from sales rank" is a typical
case: a sales-rank **drop** is an *event*, and re-interpreting an event-like
signal into a per-row feature forces ambiguous decisions — over what time
frame do you measure, and how large must a change be to count as an event in
a noisy signal? There is no single right answer, and whichever translation
you pick silently becomes an assumption of the model.

The recommended practice is to provide **"grounded" versions of ambiguous
features as several columns with different translation settings** — e.g.
`velocity_rank_7d`, `velocity_rank_30d`, `velocity_rank_drop_gt10pct` — and
let the fit find which translation carries signal. This costs input cells but
removes a whole class of silent mis-specification.

### Pull in normalized market history

It is highly recommended to include additional **historical (normalized)
columns — exactly as you would engineer them for a boosting model** — pulled
from market historical data, both for the particular item/key and for the
general market conditions. A typical example: historical price aggregates
(means, minima, percentiles over trailing windows) computed from price data
acquired from an external source provider. These columns give the model the
market context that a single-snapshot menu row cannot carry.

### Set-encoder embeddings (advanced)

Where possible — and if the user permits advanced feature generation — an
agent preparing the input may additionally generate **set-encoder based
embeddings** of items, menus, or market states and attach them as feature
columns.

## Your previous business policy: what `historically_chosen` marks

`historically_chosen = 1` marks **the option your business actually took** at
that decision moment — out of the options that were on the table
(`historically_available = 1`) and whose outcome was known after the fact. It
records your previous policy and nothing else, and it is **optional**:

- **Send it when you have that record.** Flag the taken row, at most one per
  (menu, key) group; a group your business took nothing in carries **no flag**
  and stays in the history — it is the declined deal the model needs as
  context, not a defect, and nothing is dropped for a missing flag. Two flags
  in one group is a 422 (`qty` is a mutex: the business took one option).
- **Omit the column** when there is no previous business, or its decision data
  is not at hand when you fit. Do not invent a flag to satisfy the format: a
  flag is a claim about what the business did.

### Multiple observed quantities for one historical offer

If a historical offer in a menu has multiple observed quantities with known
results, the member must send the **maximum observed quantity**, together with
its known result, rather than the minimum observed quantity. This refers to
the quantity, not the highest profit or the largest unobserved option.

The Sales log accordingly carries the **entire known cashflow history for
that item** — its whole tape, as for every key ([The tape and the
window](#the-tape-and-the-window)) — never a subset corresponding to a smaller
quantity. The history is assumed known and must support the result supplied
for the maximum observed quantity.

P34 replays every quantity option of a key against that key's Sales rows: an
option of `q` units sells at most the units the Sales rows carry inside its
window, from its arrival to the horizon, and the units it does not sell are
written off under the market's write-off rule. A Sales log cut to the first
unit of each deal therefore turns every larger option into extra unsold units:
unless a larger order buys each unit cheaper, the smallest quantity earns the
most in every deal, and the history cannot show when a larger order pays. The deeper models are then
likely to refuse such a history with `quantity_not_identified` (likely, not
certain: what they learn also depends on which offers they would buy), and
`POST /validate` warns about it (`menus.quantity_not_identified`) before you
send the fit.

### What happens without it

The model itself needs one reference option per group. Where you sent no flag,
the service fills it in **after grounding, when the grounded datasets are
formed** — not at intake, and not inside the replay:

The service establishes the reference option from the group's available
information. For what the member must send when several quantities have known
results, follow [Multiple observed quantities for one historical offer](#multiple-observed-quantities-for-one-historical-offer),
including the requirement to provide the item's entire known cashflow history.

A history without the column therefore loses nothing structurally. What it
gives up is the calibration real policy data brings: the replay can use the
quantity you actually held (a sold-out batch censors demand above it), and the
fit calibrates to your risk appetite and selection behaviour. The one place the
column becomes required is when the market-specific rules documented for your
market say that its grounding depends on the quantity the business held.

The response says which way it went: `parse_report.historically_chosen` is
`"provided"` or `"absent"`, and `parse_report.menus_groups_without_choice`
counts the groups that received the default. A column that is present but
flags nothing on any historical row reads as absent.

### Where `profit` goes

- **With a flag**: the realized profit goes on the flagged row. A value on
  another row of that group is a counterfactual the derived modes are about to
  recompute — it is discarded and counted
  (`profit_values_ignored_on_non_chosen`); under
  [`client_grounded`](02-endpoints.md#bringing-your-own-labels-client_grounded)
  it is kept, because there it is your label.
- **Without a flag** (column absent, or a group with none): supply the known
  result according to [Multiple observed quantities for one historical offer](#multiple-observed-quantities-for-one-historical-offer).
  A known profit in the group marks it as observed; leave unknown results blank.

A `profit` value need not be realized cash — a safely calculated, predicted,
replayed or otherwise obtained outcome labels a row equally, and no fit
requires ground truth. What never stands in for unknown is `0`.

### Availability is not required on unlabeled rows

`historically_available` and `historically_chosen` answer different questions and
are not a pair. Availability exists so that a quote you *invented* is not
replayed as one that was *made*; it therefore matters only where an outcome is
being derived. On declined, rejected, and unlabeled rows there is no outcome to
derive, so:

- **you do not need to set it** on those rows, or send the column at all;
- **leaving it blank is not a defect** and does not shrink your context — a blank
  reads as `1`, and nothing downstream distinguishes the two on a row that
  carries no label;
- the only hard rule involving it is that `historically_available = 0` and
  `historically_chosen = 1` on the same row is a **422** — the business cannot
  have taken an offer you say was never on the table.

Where it does earn its keep: a *labeled* history that mixes real quotes with
rows you generated. Mark the generated ones `0` there, so the grounding knows
which economics are real — and so the default business choice, which prefers
available rows, lands on a real offer.

### You do not need an operating history

Because the flag records a policy and the policy is optional, **P34 applies to
a business that has never traded**. A history assembled entirely from market
research and data collection — menus reconstructed from past market state,
outcomes obtained by replaying or simulating each deal against what the market
went on to do — is a first-class input, sent without a `historically_chosen`
column. Nothing in the model requires a purchase order behind a labeled row.

Such a history can be fully observed, with every line item replayed or
simulated to a safe, trustworthy outcome, or partially observed, with some
line items left blank because of a genuine observation limit; P34 fits either.
Preserve known outcomes; do not hide labels or invent uncertainty. See
[Observed and unobserved
outcomes](01-overview.md#observed-and-unobserved-outcomes-the-load-bearing-requirement).

## Include the deals you did not take

P34 fits on the *whole* menu, not just the outcomes you hold. Two kinds of
historical group make up the context:

- **Observed** — groups with a known `profit` (on the flagged row where you
  sent `historically_chosen`, on any row where you did not). Their economics
  are replayed from Sales and they become the **labeled** context. A deal your
  process passed on belongs here too when its outcome is known: label it.
- **Unobserved** — groups whose outcome is genuinely unknown. For an operating
  business these are typically deals your process passed on that nobody can
  value; for a research-assembled history they are the line items you could
  not replay safely because of a genuine observation limit. Leave `profit`
  blank on every row of the group, and flag nothing unless the business really
  took one of the options. They carry no outcome and become the **unlabeled**
  context. Nothing else is asked of these rows: no availability flags, no
  reconstructed decision, no estimated profit, no placeholder flag.

A history can hold both kinds (partially observed) or observed groups only
(fully observed); current model versions fit either. There are volume floors:

- at least ~100 observed groups must share a qty option, or the fit fails
  with `insufficient_historical_data`;
- the history must span enough **decision moments**: a toy history of one or
  two menus fails with `insufficient_historical_data` — provide at least ~10
  historical menus (50+ recommended);
- each menu needs a healthy count of **observed deals**: internal fit
  candidates with fewer than ~10 outcome-carrying deals are skipped, and if
  every candidate is skipped the fit fails with `insufficient_historical_data`
  — aim for 20+ observed deals per menu;
- each historical key needs **at least two quantity rows per menu** — the
  quantity that was ordered and the alternatives that could have been
  (`profit` blank on those; see [The Menus table](#the-menus-table)). The
  model calibrates along the quantity axis and skips a key that offers a
  single point; a history where *every* key carries only the ordered quantity
  fails with `insufficient_historical_data`. The default business-led grounding adds the alternative
  quantities itself, so this applies where your rows are fitted as sent: a
  [`client_grounded`](02-endpoints.md#bringing-your-own-labels-client_grounded)
  fit, or a business-led one pinned to a non-default `grounding_executor`.
  There `/fit` refuses that case at intake (422) and warns in
  `parse_report.volume_warnings` when more than half of the groups are
  single-quantity.

As a rule of thumb: **hundreds of observed deals spread over a dozen or more
menus** is the practical minimum; real business histories clear these floors
easily, toy payloads usually don't.

### How much unlabeled context is enough

Any amount, including none. The floors above are **absolute counts on the
observed side** — enough labeled deals for the regressor to have something to
fit. They are **not a ratio**: no share of labeled groups and no share of
unlabeled groups is required. A history of thousands of options with a few
hundred outcomes among them is entirely normal; so is a history in which every
outcome is known, which current models fit as fully observed — see [observed
and unobserved
outcomes](01-overview.md#observed-and-unobserved-outcomes-the-load-bearing-requirement).

How much of a history is unlabeled follows from what you know, not from a
target. Label every outcome you know, on the options your business took and
on the ones it passed on alike, and leave blank only the outcomes nobody can
know. Never blank a known outcome or invent uncertainty to make unlabeled
context — see [Keep the record as it is](#keep-the-record-as-it-is).

What every menu does need is every option that was available at that decision
moment — the declined, rejected, and untested ones included, whatever their
outcome. P34's product is the refusals, and it learns them from the whole
menu; a history cut down to the deals that were taken does not describe the
menus the model will choose from.

`POST /fit` validates shape, not statistics — a history below the floors
above can pass intake and fail only when the calculation runs; see
[Fit-time failures](04-errors-and-checks.md#fit-time-failures).

Historical menus must represent the opportunity distribution at deployment,
not only the business's executed trades. Apply the same eligibility rules to
history and task data. The
[applicability checklist](10-applicability-assessment.md#checklist) calls for
at least 100 genuine feasible configurations in each assessed menu, targeting
1,000+, with quantity variants and expired context counted separately.
Selection bias does not require random or deliberately loss-making exploration.

## Keep the record as it is

The tables are a record of what the business faced and what happened, and the
fit is only as truthful as that record. Send it as it stands:

- **historical rows keep their recorded meaning** — the quantities that were
  offered, the costs and prices that applied, the outcomes that are known;
- **an unknown outcome is blank, never `0`.** `0` says the option was taken
  and returned nothing, and the model believes it;
- **do not invent a `historically_chosen` flag.** The column is optional and a
  group with no flag stays in the history — see [Your previous business
  policy](#your-previous-business-policy-what-historically_chosen-marks);
- **do not compensate the sample statistically**: no outcome-selective removal,
  no class balancing, no over- or undersampling, no duplicated or synthetic
  observations, no invented labels, and no weight or feature column whose
  purpose is to offset how often an outcome appears. P34 is pre-trained to work
  on the raw record: it takes no loss weighting and no compensation signal, and
  a balanced history describes a market that does not exist. What this forbids
  is anything whose purpose is to change the sample's distribution — not the
  contract's own derived option rows: rows whose outcome you calculated rather
  than executed, marked `historically_available = 0` and kept distinguishable
  from recorded offers, are the enrichment described in [Availability is not
  required on unlabeled rows](#availability-is-not-required-on-unlabeled-rows),
  and a history assembled entirely from research or replay is a first-class
  input ([You do not need an operating
  history](#you-do-not-need-an-operating-history));
- **ordinary work is unaffected.** Formula columns, recorded cost, fee and
  holding rates, faithful mapping into the shape above, and business statistics
  such as a quantity-weighted average price are all fine — the test is purpose;
- **shorten a history only by whole consecutive most-recent menus**: drop
  whole older menus, never a selection of rows or keys inside them, and never
  rows from the tape of a key you still send; say what you dropped;
- **the T=0 menu carries every currently executable quantity option**, each
  with the cost and terms that actually apply to it. Thin historical support is
  a caveat to report, not a reason to prune a real choice; `profit` stays blank
  there.

The long form — provenance, coverage records, and what to answer when one of
these is requested — is in
[the history contract](../skills/p34-prepare-inputs/references/history-contract.md).

## What intake drops, and what it reports

Some of what you send does not reach the model. This is worth stating precisely
rather than in passing, because the largest of these drops is at *group*
granularity and is easy to trigger by accident.

First, the scope of the word "drop". **Nothing is deleted anywhere.** Your
payload is not modified, nothing is written back, and no stored copy of your
data is altered. The drop happens while parsing one request into one training
context and applies to that request only: fix the input, resubmit, and every row
returns. Every drop is also **counted and returned to you** in `parse_report` on
the same response — none of it is silent, though all of it is easy to not read.

| `parse_report` counter | granularity | what goes, and why |
| --- | --- | --- |
| `menus_rows_dropped_incomplete` | **row** | rows with a blank `key`, or a non-numeric `T` or `qty`. These cannot be placed in a menu or a group at all. If it takes *every* row, the request is a 422 instead. |
| `menus_rows_dropped_no_choice` | — | **always `0`** since the flag became optional (2026-09-05); kept so older integrations that read it keep working. A group without a `historically_chosen = 1` row is no longer dropped — it is kept and receives the default business choice when the datasets are formed. |
| `profit_values_ignored_on_non_chosen` | **cell** | a `profit` written on a row that is not the chosen row of a *flagged* group. The row survives; only the number is discarded, because the derived modes are about to recompute it. Never counts a row of a group without a flag — there the profit is the outcome you know. Always `0` under [`client_grounded`](02-endpoints.md#bringing-your-own-labels-client_grounded), which keeps every one of those values and reports them as `client_labeled_rows` instead. |
| `sales_rows_received` | — | not a drop: every Sales row as you sent it, before anything is counted out. Compare it with your own row count to confirm the whole tape arrived. |
| `sales_rows_dropped_blank_key` | **row** | Sales rows with a blank `key`. They belong to no key, so no line item can count them. |
| `sales_rows_dropped_blank_t` | **row** | Sales rows with a blank `T`. They cannot be placed on the tape, so no line item's window can hold them. |
| `sales_rows_dropped_unknown_key` | **row** | Sales rows whose `key` is absent from the surviving historical menus. Note the cascade: a key that vanished with a no-choice group takes its sales with it, under *this* counter, not the menus one. |
| `sales_rows_dropped_nonpositive_or_blank_qty` | **row** | Sales rows with `qty` of 0, blank or negative (the older name `sales_rows_dropped_zero_or_blank_qty` carries the same value). `unit_fee` is harvested from them **before** they go, so a per-key fee row that carries no quantity still does its job — and it is the only way a position that sold nothing can carry its fee. One value per key: intake refuses a key whose rows disagree. |
| `client_grounding_rows` | — | not a drop at all: how many rows carried `historically_available = 0`. Informational. |
| `historically_chosen` | — | not a drop: `"provided"` when at least one historical row carried the flag, `"absent"` when the column was missing or flagged nothing. |
| `menus_groups_without_choice` | — | not a drop: how many historical `(menu, key)` groups carried no flag and receive the [default business choice](#what-happens-without-it) when the datasets are formed. Equals every group when the column is absent. |

**Why the flag count is still worth checking.** The flag column is coerced
leniently — anything non-numeric, and any blank, becomes `0`. So a mis-typed
header, a boolean exported as `TRUE`/`FALSE`, or a locale that wrote `1,0`
produce a column that flags nothing, which the service reads as "no policy on
record" and defaults silently. Nothing is lost, but the fit then runs without
the policy calibration you meant to send, and the only symptom is
`parse_report.historically_chosen` reading `"absent"`. Two flags in one group
is a 422. Guard against both client-side:

```python
g = hist.groupby(["menu", "key"])["historically_chosen"].sum()
assert (g <= 1).all(), g[g > 1]          # the business took at most one option
assert g.gt(0).any(), "column present but flags nothing — it will read as absent"
```

Everything a *labeled* group carries is kept: the non-chosen quantity options of
an observed group are the counterfactuals, and they go to the model in full.

**Kept, not counted.** A Sales row outside a line item's window is not a
drop and not an error: it stays on the tape you sent, and no label counts it
([The tape and the window](#the-tape-and-the-window)). Intake reports how many:

| `parse_report` counter | what it counts |
| --- | --- |
| `sales_rows_not_counted_before_menu` | Sales rows dated before their key's first historical menu (`T < T(menu)`). |
| `sales_rows_not_counted_after_horizon` | Sales rows in no window of their key after its first menu: at or after `T(menu)` + `inventory_holding_weeks_before_writeoff` for every menu of the key dated at or before them. Present only when that horizon is declared in `market_type.parameters`; without it, the replay's own horizon, from your business description, ends each window. |
| `menus_keys_in_several_menus` | Keys in historical menus at several `T`. Each (key, `T`) is a line item of its own, with its own window of the key's one tape. |
| `sales_rows_counted_in_several_windows` | Sales rows inside the windows of two or more line items of one key (menus closer together than the horizon, or any two without a declared one): each of them counts the sale. |
| `menus_dropped_unsettled` / `menus_rows_dropped_unsettled` | historical menus (and their rows) left out because their write-off is still ahead (`T + horizon > 0`). Business-led fits with a declared horizon only. |
| `sales_rows_not_counted_unsettled` | Sales rows of a key whose every historical menu was left out that way. |
| `sales_log_rows` | what the replay receives: one row per key and replay week, from the key's menu on — and inside the declared horizon, when there is one. |

## The Sales table

The Sales table is the **money tape**. For the model to function correctly
and with maximum accuracy, it is imperative that it contains the actual money
transferred/recorded in the "sales" tape of your asset-liquidation /
cash-return process — not estimates, not list prices, but what was really
realized. The `profit` values in the historical menus should likewise be
calculated as closely as possible to real values, updated with the **very
latest** state of the sales process (returns, late fees, adjustments), since
the replayed economics are only as honest as this tape. A return, fee or
adjustment counts toward a line item only inside its window; one that lands
after the window is on record, described, and not counted.

| column | required | meaning |
| --- | --- | --- |
| `key` | yes | must match a key in the historical Menus. |
| `menu` | no | the menu the sale belongs to (informational). |
| `T` | yes | when the sale happened, same axis as Menus. **Must be ≤ 0** — future-dated sales are rejected. |
| `T_signal_delay` | no | reporting delay of the sales reading vs. when the sale actually happened. Zero delay is assumed when the column is omitted. |
| `qty` | yes | units sold. `0`/blank rows are ignored (they may still carry per-key columns). Whole numbers are the usual case and the only thing some market types accept, but the wire itself only requires `qty > 0` — so **if your `profit` was computed from a fractional quantity, send the fraction**. See [The tape and the profit must agree](#the-tape-and-the-profit-must-agree). |
| `price` | format: yes | realized price at sale. The format spec treats it as required for the sales log — it is what lets the model infer price sensitivity on compatible markets and advise price behaviour — though the current wire validator only enforces `key`/`T`/`qty`. Send it. |
| `unit_holding_cost` | no | per-unit storage/holding cost as incurred at that date. If holding costs have changed over time, recalculate historical rows to **current** holding costs. An entire column holding a single constant value is fine. |
| `unit_fee` | no | a charge per unit **ordered**, one value per key. Replay subtracts `unit_fee × qty` of the option row once, at order time, whether or not those units later sell — so a position that sold part of its order, or nothing, still pays it in full. Send the same value on every Sales row of the key, or on one `qty = 0` placeholder row (any `T ≤ 0`); rows of one key that disagree are refused (422). This is the channel for a per-position charge (a settlement surcharge, a funding or listing fee): `unit_fee = charge / qty ordered`. It is **not** a commission that exists only when a unit sells — state such a fee, with its rate and basis, in the business description. See [Per-position charges](#per-position-charges-unit_fee-is-charged-on-ordered-units). |

A sale is attributed to the key's menu: its replay week is `T − T(menu)`.
Every sale must already have happened (`T ≤ 0`) — the pipeline refuses future
information. A sale outside a line item's window is not refused: it is kept on
the tape and never counted, as the rules below say.

### The tape and the window

**The tape is the whole record.** For every key in Menus, Sales carries every
recorded sale of that key, from the oldest recorded to the most recent
(`T ≤ 0`). Never cut it to the horizon, a window, a size limit, a label policy
or the options offered. Shortening a history drops whole older menus; it never
removes rows from the tape of a key you still send.

**A label counts only its own line item's window.** A line item of menu *m*
with quantity *q* earns only from sales at or after its arrival (`T(m)` plus
the lead time). Sales are taken in time order until *q* units have sold or the
horizon ends; what is left then follows the write-off. Sales before `T(m)`,
after the item sold out, or after the horizon stay on the tape and never
count. A line item whose window is still open at `T = 0` (not sold out,
horizon not reached) is unsettled: its `profit` is blank.

**Every menu stands alone.** Each menu is replayed as if it were the only lot
ever bought: no stock on hand, no outstanding order, no earlier batch still
selling. Two menus that offer the same item each replay its full tape from
their own `T`, so a sale inside both windows counts for both. A recorded
`profit` follows the same rule, never a FIFO share of a ledger.

Intake applies the window; it does not refuse rows for it. A row dated before
its key's menu is kept and not counted. With
`inventory_holding_weeks_before_writeoff` declared in `market_type.parameters`,
so is a row at or after `T(menu)` plus that horizon; without it, the replay's
own horizon, from your business description, ends each window. The counts are
in [`parse_report`](#what-intake-drops-and-what-it-reports).

**A menu whose write-off is still ahead is left out.** With the horizon
declared, a business-led fit leaves out every historical menu dated
`T > −horizon`: its write-off (`T + horizon`) has not happened yet, so none of
its outcomes is final. It leaves whole — every row, your own `profit`
included — before anything is grounded, and `POST /validate` says so
(`menus.unsettled_dropped`). Keep sending such menus: each enters a later fit
once it is written off. Without a declared horizon the API cannot tell which
menus are still selling; grounding then leaves the replayed outcomes of a
still-open window blank, but keeps a `profit` you recorded on such a menu as
sent — declare the horizon. A `client_grounded` fit keeps every menu: its
labels are yours.

Where the tape is your own sales, your stock-outs still censor it: a lot that
sold out measured your stock, not the demand, so quantities above it stay
unknown ([What happens without it](#what-happens-without-it)).

### Stock you already hold

Stock you already hold is not an input. P34 predicts every line item as a
fresh lot. When you act on a prediction while you still hold units of the same
item, reduce the order yourself: subtract the units you expect still to hold
when the new lot arrives (stock on hand and orders in transit, less what sells
or is written off before then), and round down to a quantity the supplier
quotes.

Do not send held stock or orders in transit as columns: the replay never
reads them, and as features they would describe your own past positions
rather than the offer. Do not net them out of the tape either; it stays the
whole record of the key's sales.

### The tape and the profit must agree

Grounding **replays** your Sales tape to reproduce the `profit` you reported on
each labeled menu row, and compares the two. Both numbers can be individually
correct and the fit will still fail if they were computed from *different*
quantities. The most common way that happens is an export step:

- realized sales were fractional (weight, volume, continuous demand, a modelled
  fill) and the tape was **rounded to whole units** on the way out;
- the tape was aggregated, truncated to a shorter window, or reconstructed from
  a different system than the one that produced `profit`;
- `profit` came from an authoritative ledger while the tape came from an
  operational feed that never quite matches it.

The replay has only the tape. It cannot recover the quantity your accounting
actually used, so it produces a different profit and reconciliation fails —
the fit ends `failed`, and its `feedback` names the positions that disagree.

**Recognising it.** Rounding noise and a wrong formula look nothing alike:

| | lossy tape | wrong profit model |
| --- | --- | --- |
| which rows disagree | an identifiable subset (the keys the export touched) | spread across all rows |
| direction | **two-sided** — model too high on some rows, too low on others | **one-signed** — a missing or extra cost term biases every row the same way |
| size | bounded by the rounding step — at most about one unit × `unit_price` per row | scales with the missing component |
| worst rows | the **smallest** `qty` — on a 1-unit order, one unit of rounding is the difference between selling at margin and writing off at cost, i.e. a sign flip |

If rows without the export problem reconcile *exactly*, the model is right and
the tape is the problem.

A third shape — most rows exact, the rest **one-signed and confined to the
keys that carry a `unit_fee` and sold less than they ordered** — is neither of
these: it is the fee sent on the wrong basis, described under
[Per-position charges](#per-position-charges-unit_fee-is-charged-on-ordered-units).

**Fixing it.** In order of preference:

1. **Send the quantity your `profit` was computed from**, fractional if that is
   what it was. The wire accepts it (`qty > 0` is the only rule). Check your
   market type first; if it requires whole units, a fractional tape needs a
   business-led fit with a compatible compiled adapter.
2. **Or recompute `profit` from the tape you can actually export.** If whole
   units are a hard constraint, make the label agree with the tape rather than
   the other way round. Consistency matters more than which of the two is more
   "true" — the model learns the economics you demonstrate.
3. **Only if neither is possible**, say so in your business description,
   naming the affected keys and the size of the discrepancy, and contact
   support: a market whose realized profits genuinely diverge per row can be
   moved to an advisory reconciliation policy per account. It is not automatic,
   and it is not a way around a fixable export — the same lossy tape also
   generates the counterfactual labels for every quantity you did *not* choose,
   so those rows carry the error too.

Describing the rounding in your business description does **not** exempt the
fit: the gate is arithmetic on your numbers, not a reading of your prose.

### Per-position charges: `unit_fee` is charged on ordered units

Some outcomes carry a charge that belongs to the **position**, not to a sale:
a settlement surcharge, a funding or listing fee, a logistics charge on the
lot. The contract has exactly one channel for it, and sending it on the wrong
basis is the most common reconciliation failure we see on otherwise exact
data.

**The contract.** `unit_fee` is one number per key, and the replay charges it
on **every unit ordered**, once, at order time:

```
profit = net sales proceeds − qty × (unit_cost + unit_fee) − holding + residual value − disposal costs
```

Here `qty` is ordered quantity, net sales proceeds are after sale-dependent
fees, and residual value follows the stated cutoff/write-off policy. A full
write-off means zero residual value: acquisition cost is already deducted
for the whole lot, so do not subtract it again as a separate write-off.

So the per-unit identity `price − unit_fee − unit_cost − unit_holding_cost`
is the net profit per unit only of a position that sold everything it bought.
To encode a charge of `S` on a position that ordered `q` units, send
`unit_fee = S / q` — the same value on every Sales row of that key, or on one
`qty = 0` placeholder row for the key. Intake reads the value from every row
of the key, placeholders included, before it drops the zero-quantity rows,
keeps one value per key, and refuses a key whose rows disagree.

**The typical failure.** An exporter spreads the charge over the units that
**sold** — `unit_fee = S / units sold`, the same on every row of the key. It
is right on every position that sold out, and those rows reconcile exactly.
On a position that sold `s` of `q` units the replay charges `q × S / s`,
over-charging by `S × (q − s) / s`; on a position that sold nothing there is
no sales row to carry the value, so the charge vanishes and the replay shows a
**smaller** loss than your books. The report then reads: most rows exact, a
one-signed residual only on the keys with a fee that sold less than they
ordered, each gap equal to `unit_fee × (ordered − sold)`, plus a few zero-sale
positions modelled too optimistically. No wording in the description repairs
this — the number on the tape is what replays — and no recompile can either.

**Two channels that do not exist.** A feature column is a predictor and is
never read by the replay: a charge carried in a column of the Menus table
(`realized_surcharge`, `f_settlement_fee`, or any other name) cannot reach the
profit, and those positions reconcile as if the charge did not exist. And a
fee that exists only when a unit sells — a marketplace commission per unit or
per cent of price — is not `unit_fee`: state it in the business description
with its rate and basis, and the compiled economics apply it per unit sold.

**Check before you submit.** For every key that carries a `unit_fee`:
`unit_fee × qty` on the executed Menus row equals the charge on your books;
every Sales row of the key carries the same value; and a position with no
sales carries it on a `qty = 0` row.

## market_type

Send the market identifier and parameters documented for the market you
actually operate. For a business-led request without fixed market parameters,
send an empty object and put the real operating rules and unit economics in
the business description:

```json
{
  "market_type": {},
  "business_description": "Small wholesale reseller buying supplier lots weekly. Net profit subtracts purchase cost, marketplace fees, fulfillment, returns, holding cost, and write-offs."
}
```

The short description above only illustrates the field. For a usable request,
fix the [profit window and write-off mechanics](02-endpoints.md#fix-the-profit-window-and-write-off-mechanics)
and describe [every submitted column](02-endpoints.md#describe-every-submitted-column)
in `business_description`. Include the cutoff, full or percentage write-off,
valuation base and residual value, and definitions for both tables and their
features. Keep the deterministic calculation and its inputs with the request.

The generated files under `examples/data/` are explicitly sample data for
`mock: true` input testing. They are not recorded customer history and must be
replaced before an actual fit.

## Start small, iterate

Dataset size trades directly against compute: line-item count and feature
count drive **both** accuracy and the time/effort/tokens a fit consumes. The
recommended deployment path is iterative:

1. **Start with a simpler instrument and feature-generation process** while
   supplying all available information for the assessed operation. Preserve
   full opportunity sets and report the source and history window assessed;
   the [applicability checklist](10-applicability-assessment.md) sets the
   genuine-choice and source-coverage requirements. Missing or withheld
   evidence does not pass a completeness check.
2. In the [business description](02-endpoints.md#business-description), start
   with **formula-based approximations** of the business cost structure per
   deal/item/asset ("net = price − 15% marketplace fee − $2.10 fulfillment −
   $0.04/unit/week storage"), then move on to more detailed/advanced cost
   structure and business-process documentation in later iterations.
3. Grow menus, features, and grounding richness where measured accuracy pays
   for the added compute — and **plan the deployment in iterations** rather
   than aiming for the perfect first payload.

**"Small" means shallow, not narrow.** A declared shorter history window can
reduce compute while retaining whole menus, their available information, and
the whole Sales tape of every key they carry.
Report exclusions and assess completeness explicitly. Each assessed historical
and task menu needs at least 100 economically distinct feasible configurations,
targeting 1,000 or more where supported, independently of quantity variants.
Broaden sourcing or improve the instrument when genuine choices are too few. See [reject markets, at
scale](01-overview.md#where-the-theory-meets-reality-reject-markets-at-scale).

Along the way, read what the service sends back: beyond `parse_report` and
the counters, a business-led fit returns **free-form text feedback** — notes
while it grounds, and a full diagnosis in `feedback` when it fails. If an
agentic LLM is assembling your inputs, it should treat that feedback as
instructions to consider and act upon when building the next iteration of the
input.
