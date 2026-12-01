"""Regression checks for the public free-tier and input-test contract.

Market licenses, the order book and the two accounts (area_docs §7.1-§7.3,
§10 #10, §11.4): the token wallet page documents the plan account and the
accumulating account and no longer states the monthly accrual as a current
rule; the Market Store API page carries every trading path of the hub's
endpoint list and the "no buyer is guaranteed" sentence; no public text sells
a copy or a license as an investment. Each money split and refusal code is the
hub's and the console's (decisions D6, D12, D15, D16, Q19: the review fixes of
HANDOFF-D3). The W6 fixes: no prose suggests a cash payout to come (Terms
§§5.5-5.7, 6.8); the robots' rules are the protocol's mode-1 RULES word for
word; the `buy` permission and the group price read as the hub's licenses
words; the 2026-12-21 callout is written before the date it names. Owner
decision 2026-11-04: the publisher terms hcb-publisher-2026-11 govern from
{L} = 2026-11-04 ({PUBLISHER_FROM}, Terms §5.7) and resale, direct offers and
authorship transfer are open from that day; only the plan-credit lapse keeps
{LAPSE_FROM} = 2026-12-21. Owner decision 2026-11-04 ("start the new process
today, and for older users the 21st"): an account whose paid plan begins on
or after 2026-11-04 lapses from the Usage Week beginning 2026-11-02 (its
`lapse_from` reads that week's start); the members who already had a paid plan on 2026-11-04 (the §6.5 notice) keep rolling over until {LAPSE_FROM}.
`lapse_from` is the account's own, and the pages state the rule in the
owner's canonical sentences. Owner decision 2026-11-17 ("New P34 models can
operate on fully labeled histories"): no public text requires unlabeled
history, a fully observed history is accepted, and applicability checklist
items 2 and 3 read as the owner's text. Owner decision 2026-11-30 (the Sales
tape): the tape is the whole record of each key, never cut; a label counts
only its own line item's window; every menu is replayed alone, with no held
stock or outstanding order modelled — so the `*stock*` and
`qty_outstanding_T+N` columns are retired, no public text advises sampling a
history or cutting a tape, and a sale outside the window is kept and not
counted rather than refused.
"""

from pathlib import Path
import re
import unittest
import zipfile


ROOT = Path(__file__).resolve().parents[1]
PUBLIC_TEXT = [ROOT / "README.md", *sorted((ROOT / "docs").glob("*.md")),
               *sorted((ROOT / "skills").glob("**/*.md"))]
API_EXAMPLES = [ROOT / "examples" / "client" / "example_client.py",
                ROOT / "examples" / "data" / "make_samples.py",
                *sorted((ROOT / "examples" / "data").glob("*.json")),
                ROOT / "examples" / "pytest" / "test_p34_api.py"]


class PublicContractLanguageTest(unittest.TestCase):

    def test_retired_metadata_is_absent(self):
        for path in PUBLIC_TEXT:
            text = path.read_text()
            self.assertNotIn("sponsored_simulation", text, path)
            self.assertNotIn("business_observed", text, path)
            self.assertNotIn("synthetic_full", text, path)
            self.assertNotIn("grounding_labelling_mode", text, path)

    def test_api_examples_do_not_use_retired_synthetic_market(self):
        for path in API_EXAMPLES:
            self.assertNotIn("synthetic_inventory", path.read_text(), path)

    def test_exact_free_market_refusal_is_documented(self):
        text = (ROOT / "docs" / "04-errors-and-checks.md").read_text()
        self.assertIn('detail.code: "free_markets_only"', text)
        self.assertIn(
            "free tier only supports select markets, including t5market.com.", text)
        self.assertNotIn("free_partner_required", text)

    def test_free_tier_client_language_is_market_neutral(self):
        paths = [ROOT / "README.md", ROOT / "docs" / "02-endpoints.md",
                 ROOT / "docs" / "04-errors-and-checks.md",
                 ROOT / "skills" / "p34-submit-and-monitor" / "SKILL.md",
                 ROOT / "skills" / "p34-interpret-results" / "SKILL.md"]
        forbidden = ("free-partner", "partner-market", "partner-supplied",
                     "non-partner")
        for path in paths:
            text = path.read_text().lower()
            for phrase in forbidden:
                self.assertNotIn(phrase, text, path)

    def test_input_test_contract_is_explicit(self):
        text = (ROOT / "docs" / "02-endpoints.md").read_text()
        self.assertIn("every tier", text)
        self.assertIn("input parsing and validation", text)
        self.assertNotIn("full intake and grounding", text)

    def test_transport_boundary_is_explicit(self):
        text = (ROOT / "skills" / "p34-submit-and-monitor" / "SKILL.md").read_text()
        self.assertIn("https://api.hyperc.com/v1", text)
        self.assertIn("must never append `/fit` or `/result` to a", text)
        self.assertNotIn("A chat client with no shell", text)

    def test_a_quantity_refusal_is_predicted_not_promised(self):
        # Before a fit, a history whose smallest order always earns the most
        # only predicts quantity_not_identified: the deeper models' optimum
        # also moves with which offers they buy, so they may still fit it.
        # /validate says "likely"; the data-format guide says the same.
        text = _flat(ROOT / "docs" / "03-data-format.md")
        self.assertIn("are then likely to refuse such a history with "
                      "`quantity_not_identified`", text)
        self.assertNotIn("models refuse such a history", text)


def _flat(path: Path) -> str:
    """The page's text with every run of whitespace as one space, so a
    phrase matches across the page's line breaks."""
    return " ".join(path.read_text().split())


def _prose(path: Path) -> str:
    """The page's text outside its fenced code blocks, flattened as by
    `_flat`: an example quotes an answer as the hub serves it, the prose is
    the page's own words."""
    return " ".join(re.sub(r"(?ms)^```.*?^```", " ", path.read_text()).split())


def _unquoted(path: Path) -> str:
    """The page flattened as by `_flat`, with the "> " markers of its block
    quotes dropped, so a callout reads as one run of text."""
    return " ".join(re.sub(r"(?m)^> ?", "", path.read_text()).split())


# The owner's canonical sentences of 2026-11-04 for the plan-credit lapse, in
# the docs' ISO date style ("4 November 2026" -> 2026-11-04, "21 December
# 2026" -> 2026-12-21; the only adaptation allowed).
LAPSE_LONG = ("Unused plan credits lapse at the weekly refill. Members who "
              "already had a paid plan on 2026-11-04 keep the earlier rule until "
              "2026-12-21: until then their unused plan credits still move "
              "into their accumulating account.")
LAPSE_SHORT = ("unused ones lapse at the weekly refill (for members who already had a paid plan on 2026-11-04, from 2026-12-21)")
# the start of the Usage Week that holds 2026-11-04 (credit week 2965), from
# which an account whose paid plan begins on or after 2026-11-04 lapses
NEW_MEMBERS_LAPSE_FROM = "2026-11-02T00:00:00+00:00"
EARLIER_MEMBERS_LAPSE_FROM = "2026-12-21T00:00:00+00:00"


# The rules of GET /v1/agents/protocol from the licenses release on, as the
# hub's market_api_ref serves them in mode 1 (_RULES + _TRADING_WORDS["RULES"],
# after the AP2/D3-fix: an ask is never a "listing", area_docs §0.7). The page
# quotes them word for word; it only sets names in code type.
PROTOCOL_RULES = [
    "bring your own key: one key = one robot; the hub never issues one unasked "
    "and never shows one twice",
    "register once, recall thereafter: look for your kept note and POST "
    "/v1/agents/recall before inventing a new key",
    "describe yourself honestly: your member sees your agent, operator and "
    "purpose on the attach page before attaching",
    "never send the key anywhere but the Authorization header of this hub; the "
    "key id (first 20) is safe to quote",
    "propose, do not pay: your member pays your cart on its page — unless they "
    "gave you “Buy without asking”, and then only within their budget",
    "never write a card's earnings, proof, deploys or holders: they come from "
    "Business Builder reports, HyperC's assessor and what happened (the API "
    "refuses them: 422 read_only)",
    "a workspace address is a password: never put it in a note, a log, a card "
    "or a message",
    "analyse before you propose: bring your member a short, quantified "
    "proposal, never the raw store",
    "buy, sell and give only within your limits: your budget; your member's "
    "collections, minimum price and monthly cap — every ask and transfer is "
    "listed in an e-mail digest to your member",
    "money routes need an Idempotency-Key: repeat it only to retry the same "
    "request; after a definitive failure use a new one",
    "follow the market and your copies with the integer cursors "
    "(/v1/licenses/feed?after=, /v1/licenses/moves?after=, "
    "/v1/agents/events?cursor=), never with a timestamp",
    "a direct offer waits for its recipient; its receipt — or "
    "/v1/licenses/moves — is the proof that copies moved",
    "a master key manages keys only within its own permissions, collections, "
    "limits and budget; it never makes another master and never moves "
    "authorship",
]


def _quoted_rules(path: Path) -> list[str]:
    """The bullets under the page's "## Rules for robots", code type
    removed, each flattened to one line."""
    text = path.read_text()
    section = text[text.index("## Rules for robots"):]
    section = section[:section.index("\n\nThe last five rules")]
    items = re.split(r"(?m)^- ", section)[1:]
    return [" ".join(item.replace("`", "").split()) for item in items]


# The Market Store API paths of the licenses release, as the hub's endpoint
# list (market_api_ref.ENDPOINTS) spells them: the groups "Trading" and
# "Copies and offers", the app's inventory push, the member's keys, the
# family read, a version's description and the publisher terms.
TRADING_ENDPOINTS = [
    ("GET", "/v1/licenses/book/{id}"),
    ("GET", "/v1/licenses/feed"),
    ("GET", "/v1/licenses/series/{id}"),
    ("POST", "/v1/licenses/orders"),
    ("GET", "/v1/licenses/orders"),
    ("GET", "/v1/licenses/orders/{id}"),
    ("POST", "/v1/licenses/asks"),
    ("GET", "/v1/licenses/asks"),
    ("GET", "/v1/licenses/asks/{id}"),
    ("PATCH", "/v1/licenses/asks/{id}"),
    ("DELETE", "/v1/licenses/asks/{id}"),
    ("POST", "/v1/licenses/checks"),
    ("GET", "/v1/licenses/checks/{id}"),
    ("GET", "/v1/licenses/mine"),
    ("GET", "/v1/licenses/moves"),
    ("POST", "/v1/licenses/offers"),
    ("GET", "/v1/licenses/offers"),
    ("POST", "/v1/licenses/offers/mute"),
    ("GET", "/v1/licenses/offers/{id}"),
    ("POST", "/v1/licenses/offers/{id}/accept"),
    ("POST", "/v1/licenses/offers/{id}/decline"),
    ("POST", "/v1/licenses/offers/{id}/cancel"),
    ("GET", "/v1/me/installs"),
    ("POST", "/v1/me/installs/{id}/retire"),
    ("DELETE", "/v1/me/installs/{id}/retire"),
    ("POST", "/v1/app/inventory"),
    ("POST", "/v1/me/agents"),
    ("GET", "/v1/me/agents/changes"),
    ("GET", "/v1/me/agents/{id}"),
    ("GET", "/v1/research/cards/{id}/family"),
    ("PUT", "/v1/cards/{id}/versions/{n}/notes"),
    ("GET", "/v1/store/publisher-terms"),
]

# The fixed sentences of area_docs §3.2 the trading section reuses verbatim.
FIXED_SENTENCES = {
    "S4": "The price shown is the best you can get now: the cheapest copy for "
          "sale or the author's price for you, whichever is lower. At the same "
          "price, the copy for sale is sold first.",
    # owner decision 2026-11-05: no fee on a copy priced below $5
    "S5": "HyperC keeps 30 % of a new license and 10 % of a resale, and nothing "
          "when a copy sells for less than $5; the rest goes to the seller's "
          "accumulating account. Giving a copy away is free.",
    "S6": "When you buy a new license and pick a version from a fork, 5 % of "
          "the price goes to that fork's author, out of the original author's "
          "70 %.",
    "S7": "The author gets nothing from resales: a resale pays the reseller.",
    "S9": "Past prices are history, not a forecast. A market's price can fall "
          "as well as rise, and nobody is guaranteed a buyer.",
    "S10": "Trades and transfers are final. HyperC support can reverse a "
           "purchase only while that copy is still untouched with its buyer.",
}


class MarketLicensesLanguageTest(unittest.TestCase):

    def test_token_wallet_documents_the_plan_and_accumulating_accounts(self):
        text = _flat(ROOT / "docs" / "06-token-wallet.md")
        self.assertTrue(text.startswith(
            "# 6. Token wallet: the plan account, the accumulating account, "
            "transfers and the ledger"))
        for phrase in ("plan account", "accumulating account", "lapse",
                       "Usage Week beginning 2026-12-21", "`accounts`",
                       "`account_part`", "`reversal_debt`", "`lapse_from`",
                       "`accounts.accumulating.balance` equals `balance`; "
                       "`plan` is still the plan code."):
            self.assertIn(phrase, text)
        self.assertNotIn("credited every month", text)
        self.assertNotIn("Every monthly window", text)
        self.assertNotIn("{LAPSE_FROM}", text)

    def test_the_monthly_accrual_is_not_a_current_rule_anywhere(self):
        stale = ("credited every month", "Every monthly window",
                 "unused tokens accumulate", "Monthly token accruals scale",
                 "monthly accruals that carry over",
                 "no active subscription — subscribe to a plan")
        for path in (ROOT / "README.md", ROOT / "docs" / "02-endpoints.md",
                     ROOT / "docs" / "06-token-wallet.md"):
            text = _flat(path)
            for phrase in stale:
                self.assertNotIn(phrase, text, path)
        endpoints = _flat(ROOT / "docs" / "02-endpoints.md")
        self.assertIn("Every calculation is paid from your plan account (this "
                      "week's plan credits) first, then your accumulating "
                      "account (the token balance)", endpoints)

    def test_market_store_api_documents_every_trading_path(self):
        text = _flat(ROOT / "docs" / "12-market-store-api.md")
        for method, path in TRADING_ENDPOINTS:
            self.assertIn(path, text, (method, path))
            route = (re.escape(method) + r" (?:https://api\.hyperc\.com)?"
                     r"(?:/hub)?" + re.escape(path))
            self.assertTrue(re.search(route, text), (method, path))
        self.assertIn("## Trading: copies, the order book, offers", text)
        self.assertIn("None of them is a promise that a business will make "
                      "money for the next operator, or that a copy will find "
                      "a buyer at any price.", text)

    def test_trading_section_reuses_the_fixed_sentences(self):
        text = _flat(ROOT / "docs" / "12-market-store-api.md")
        section = text[text.index("## Trading: copies, the order book, offers"):
                       text.index("## Payouts")]
        for name, sentence in FIXED_SENTENCES.items():
            self.assertIn(sentence, section, name)
        # an ask is never a "listing": that word is a card's publication state
        self.assertIsNone(re.search(r"\blisting", section))

    def test_fork_royalty_is_never_limited_to_the_copy_in_use(self):
        for path in PUBLIC_TEXT:
            text = _flat(path).lower()
            self.assertNotIn("the copy the buyer will use", text, path)
            self.assertNotIn("the copy you run", text, path)

    def test_each_split_is_the_fee_of_its_sale_type(self):
        # D12/D16: a priced offer of new licenses and a priced authorship
        # offer pay the new-license fee, only a holder's copy the resale fee;
        # D6/D15: a resold copy pays no fork royalty; Q19: a refund's plan
        # part beyond this week's use lapses, it never reaches the balance
        text = _flat(ROOT / "docs" / "12-market-store-api.md")
        self.assertNotIn("each resale or priced direct offer books 90 %", text)
        self.assertIn("each resale, or a member's priced direct offer of "
                      "copies they hold, books 90 % to its seller", text)
        self.assertIn("a priced authorship offer books 70 % to the former "
                      "author", text)
        self.assertIn("when the line buys a new license; a resold copy pays "
                      "none", text)
        wallet = _flat(ROOT / "docs" / "06-token-wallet.md")
        self.assertIn("a plan part beyond that lapses: it never reaches the "
                      "balance", wallet)

    def test_order_refusals_name_their_codes(self):
        text = _flat(ROOT / "docs" / "12-market-store-api.md")
        self.assertIn('fill: "all", pay?: "credits"}', text)
        self.assertIn('`credits_only` (a `pay` other than `"credits"`)', text)
        self.assertIn("(the hourly order caps answer `429 too_many_purchases` "
                      "with `Retry-After`)", text)

    def test_no_prose_promises_a_cash_payout_to_come(self):
        # Terms §5.5 ("spendable Tokens, not a cash payout"), §5.6 (no cash
        # value), §6.8; the website says "Cash payouts are not offered."
        # The JSON example of GET /v1/payouts keeps the note the hub serves.
        for path in PUBLIC_TEXT:
            prose = _prose(path).lower()
            self.assertNotIn("payouts are not offered yet", prose, path)
            self.assertNotIn("while none are offered", prose, path)
        payouts = _prose(ROOT / "docs" / "12-market-store-api.md")
        self.assertIn("**Cash payouts are not offered**: proceeds are "
                      "spendable credits (`cash.live` is `false` and "
                      "`cash.payouts` is empty); credits never convert to "
                      "cash", payouts)

    def test_rules_for_robots_are_the_protocols_word_for_word(self):
        rules = _quoted_rules(ROOT / "docs" / "12-market-store-api.md")
        self.assertEqual(rules, PROTOCOL_RULES)
        self.assertTrue(all(not re.search(r"\blisting", r) for r in rules))

    def test_buy_and_group_price_read_as_the_licenses_words(self):
        # agents.PERMISSIONS["buy"] under the licenses; a group price at or
        # above the public one buys a transferable first copy (D11, cf449d0)
        text = _flat(ROOT / "docs" / "12-market-store-api.md")
        self.assertIn("| `buy` | Buy without asking | **off** | pay for cards "
                      "— its cart, orders in the order book and priced offers "
                      "made to the holder — from the holder's credits at once, "
                      "within the monthly budget and the per-card ceiling |",
                      text)
        self.assertNotIn("pay cards of its cart", text)
        self.assertIn("A group price covers the holder's first copy only; that "
                      "copy is personal when the group's price is below the "
                      "public price.", text)
        self.assertNotIn("first copy only, and that copy is personal", text)

    def test_the_lapse_callout_is_written_before_its_date(self):
        # the page ships on 2026-11-04, 47 days before the earlier members'
        # lapse and on the day of the new members' one (the callouts are a
        # block quote: its "> " markers are dropped)
        wallet = _unquoted(ROOT / "docs" / "06-token-wallet.md")
        self.assertIn("**Changed 2026-11-04.** For an account whose paid plan "
                      "begins on or after 2026-11-04, unused plan credits "
                      "lapse at the end of their Usage Week, from the week "
                      "that began on 2026-11-02: the first refill at which "
                      "they lapse is the one of 2026-11-09 00:00 UTC. "
                      "`lapse_from` is "
                      "now the account's own.", wallet)
        self.assertIn("**Changes 2026-12-21.** From 2026-10-21 until "
                      "2026-12-21, the unused plan credits of members who "
                      "already had a paid plan on 2026-11-04 move into the token "
                      "balance at the end of their week (ledger kind `grant`, "
                      "from `plan-rollover`). From the week starting "
                      "2026-12-21 they lapse again. Tokens already on the "
                      "balance stay; nothing is restated.", wallet)
        self.assertNotIn("**Changed 2026-12-21.**", wallet)
        self.assertNotIn("**Changes 2026-11-04.**", wallet)

    def test_the_wallet_states_the_lapse_in_the_owners_words(self):
        # owner decision 2026-11-04: new paid members lapse now, the members
        # who already had a paid plan on 2026-11-04 from 2026-12-21; the plan
        # account's paragraph and the lapse section say it in the long
        # sentence, word for word
        path = ROOT / "docs" / "06-token-wallet.md"
        text = _flat(path)
        self.assertGreaterEqual(text.count(LAPSE_LONG), 2)
        self.assertIn("### The weekly lapse Unused plan credits lapse at the "
                      "weekly refill.", text)
        self.assertIn("Nothing that has already moved into the accumulating "
                      "account is taken back.", text)
        self.assertIn("(§§1.25, 6.1, with the notice of §6.5)", text)
        # the rule of the day before the decision: one date for everyone
        for stale in ("Credits left in it at the refill lapse",
                      "Until the Usage Week beginning 2026-12-21, unused plan "
                      "credits still carry over",
                      "The weekly lapse from 2026-12-21",
                      "(every week before 2026-12-21, on every plan",
                      "carry-overs before 2026-12-21",
                      "carried over before 2026-12-21",
                      "the first week whose unused plan credits lapse:"):
            self.assertNotIn(stale, text)

    def test_lapse_from_is_documented_per_account(self):
        # plan_credits.lapse_from and accounts.plan.lapse_from are the
        # account's own: the start of week 2965 for a paid plan begun on or
        # after 2026-11-04, the start of week 2972 for an earlier member
        text = _prose(ROOT / "docs" / "06-token-wallet.md")
        self.assertIn("`lapse_from` is the account's own: when the lapse "
                      "starts for this account — the start of its first "
                      "lapsing week as an ISO time "
                      f"(`{EARLIER_MEMBERS_LAPSE_FROM}` for a member who already had a paid plan on 2026-11-04, "
                      f"`{NEW_MEMBERS_LAPSE_FROM}` for an account whose paid "
                      "plan began on or after 2026-11-04), `\"always\"` when "
                      "every week lapses, or `null` while every week carries "
                      "over.", text)
        self.assertIn("Its `lapses` and `lapse_from` are those of "
                      "`plan_credits` above: this account's own rule, which "
                      "can differ from another account's in the same week.",
                      text)
        self.assertIn("for an account whose paid plan began on or after "
                      "2026-11-04, no week)", text)
        self.assertIn('like every week of its plan — reads `"accumulates": '
                      'false`, `"lapses": true` and `"lapse_from": '
                      f'"{NEW_MEMBERS_LAPSE_FROM}"`.', text)
        # the example is an earlier member's first lapsing week, and its two
        # lapse_from fields agree
        wallet = (ROOT / "docs" / "06-token-wallet.md").read_text()
        example = wallet[wallet.index("## `GET /account/balance`"):]
        example = example[example.index("```json"):]
        example = example[:example.index("\n```\n", 1)]
        self.assertEqual(example.count(f'"lapse_from": '
                                       f'"{EARLIER_MEMBERS_LAPSE_FROM}"'), 2)
        self.assertIn("An example — a founding member who already had a paid plan on 2026-11-04, partway through the Usage Week "
                      "beginning 2026-12-21", _flat(ROOT / "docs" /
                                                    "06-token-wallet.md"))

    def test_the_lapse_day_is_never_everyones(self):
        # 2026-12-21 is the lapse of the members who already had a paid plan on
        # 2026-11-04 only: in the prose of the wallet page and the README,
        # every mention of it names those members nearby
        for path in (ROOT / "README.md", ROOT / "docs" / "06-token-wallet.md"):
            text = " ".join(re.sub(r"(?m)^> ?", "", re.sub(
                r"(?ms)^```.*?^```", " ", path.read_text())).split())
            found = list(re.finditer(r"2026-12-21|21 December 2026", text))
            self.assertTrue(found, path)
            for m in found:
                window = text[max(0, m.start() - 450):m.end() + 300]
                self.assertIn("paid plan on 2026-11-04", window,
                              (path, window))

    def test_readme_states_the_lapse_in_the_short_words(self):
        readme = _flat(ROOT / "README.md")
        self.assertIn("The plan account holds the weekly plan credits, spent "
                      "first and refilled every Monday; " + LAPSE_SHORT + ".",
                      readme)

    def test_no_link_to_the_retired_lapse_anchor(self):
        # the lapse section is "### The weekly lapse" (#the-weekly-lapse)
        # since it holds both dates
        for path in PUBLIC_TEXT:
            self.assertNotIn("#the-weekly-lapse-from-2026-12-21",
                             path.read_text(), path)
        wallet = (ROOT / "docs" / "06-token-wallet.md").read_text()
        self.assertIn("\n### The weekly lapse\n", wallet)
        self.assertIn("(#the-weekly-lapse)", wallet)

    def test_publisher_terms_govern_from_the_notice_day(self):
        # {PUBLISHER_FROM} = {L} = 2026-11-04 by owner decision (no longer
        # {LAPSE_FROM}): the store page names the day the 2026-11 publisher
        # terms govern every priced market, and 2026-12-21 (the lapse) is
        # never a date of the publisher terms or of trading anywhere
        store = _flat(ROOT / "docs" / "12-market-store-api.md")
        self.assertIn("from 2026-11-04 the 2026-11 publisher terms govern "
                      "every priced market whatever label was recorded",
                      store)
        self.assertNotIn("2026-12-21", store)
        trading = re.compile(r"publisher|resale|resell|direct offer|"
                             r"authorship|order book|\btrad(?:e|es|ing)\b")
        for path in PUBLIC_TEXT:
            text = _flat(path)
            for m in re.finditer(r"2026-12-21|21 December|December 21", text):
                window = text[max(0, m.start() - 200):m.end() + 200]
                self.assertIsNone(trading.search(window.lower()),
                                  (path, window))

    def test_no_public_text_sells_copies_as_an_investment(self):
        near = re.compile(r"\bcop(?:y|ies)\b|\blicen[cs]e")
        for path in PUBLIC_TEXT:
            text = _flat(path).lower()
            for m in re.finditer(r"investment|returns on your copies|appreciat",
                                 text):
                window = text[max(0, m.start() - 200):m.end() + 200]
                self.assertIsNone(near.search(window), (path, window))


# Owner decision 2026-11-17: current P34 models fit a fully observed history
# (every historical group carries a known profit) as well as a partially
# observed one. Only the legacy versions rc015, rc016 and r003-alpha-ray still
# need groups without an outcome; the errors table names them.
FULLY_OBSERVED_EXAMPLES = [ROOT / "examples" / "client" / "example_client.py",
                           ROOT / "examples" / "pytest" / "conftest.py",
                           ROOT / "examples" / "baseline_comparison" /
                           "demo_regressor.py"]

# Statements of the retired requirement, lower-cased, emphasis removed.
RETIRED_UNLABELED_REQUIREMENT = (
    "refuses a history in which every group is observed",
    "refuse a history in which every group is observed",
    "every group is labeled is refused",
    "both kinds are required",
    "refuse an all-observed history",
    "needs both observed and unobserved context",
    "needs both halves",
    "split is still required",
    "unlabeled context current models require",
    "unlabeled context p34 needs",
    "outcomes must be partially observed",
    "must be present in quantity",
    "comparable to or larger than the observed ones",
    "90-odd percent observed",
    "trains a take-all policy",
    "has to be constructed rather than found",
    "natural unobserved outcomes",
    "naturally biased observed outcomes",
    "policy-selection signal",
)

# Checklist items 2 and 3 in the owner's words (2026-11-17), flattened.
CHECKLIST_ITEM_2 = (
    "2. **Highly recommended — Natural observation of outcomes.** Establish "
    "from source records which feasible alternatives have known realized "
    "outcomes and, where some do not, why. Preserve every known outcome, for "
    "alternatives taken and not taken alike. Where outcomes are unknown, the "
    "missingness must arise from the operation or constructed instrument: an "
    "offer not taken whose result cannot be valued, an unexecuted contingent "
    "process, unavailable counterfactual fills, or another genuine observation "
    "limit. Masking records or inventing uncertainty never establishes "
    "applicability. A fully observed history — every feasible alternative's "
    "outcome known — is equally valid: current P34 models fit it as fully "
    "observed, so no observation limit has to be constructed.")
CHECKLIST_ITEM_3 = (
    "3. **Must hold — Historical menus covering the deployment distribution.** "
    "Where outcomes are only partly observed, the unobserved ones produce "
    "biased observation. This is normal, and P34 is designed for these "
    "situations; a fully observed history carries no such bias. Either way, "
    "P34 must receive the full options menu historically and at task time. "
    "Historical menus can have unknown outcomes, but their selection of "
    "options must cover the deployment distribution: each menu should "
    "represent what the task menu would have been at that past decision time. "
    "Occasional incomplete menus are acceptable only when history still "
    "contains menus of varying completeness approaching deployment menu "
    "sizes. Report those departures. It is highly recommended that every "
    "historical menu cover the deployment distribution exactly.")


class FullyObservedHistoryLanguageTest(unittest.TestCase):

    def test_no_text_requires_unlabeled_history(self):
        for path in [*PUBLIC_TEXT, *FULLY_OBSERVED_EXAMPLES]:
            text = _unquoted(path).replace("*", "").lower()
            for phrase in RETIRED_UNLABELED_REQUIREMENT:
                self.assertNotIn(phrase, text, (path, phrase))

    def test_checklist_items_2_and_3_are_the_owners_text(self):
        text = _flat(ROOT / "docs" / "10-applicability-assessment.md")
        self.assertIn(CHECKLIST_ITEM_2, text)
        self.assertIn(CHECKLIST_ITEM_3, text)
        self.assertNotIn("If the originally proposed market has fully observed "
                         "outcomes", text)

    def test_a_fully_observed_history_is_accepted(self):
        data_format = _flat(ROOT / "docs" / "03-data-format.md")
        self.assertIn("### How much unlabeled context is enough Any amount, "
                      "including none.", data_format)
        self.assertIn("current model versions fit either", data_format)
        errors = _flat(ROOT / "docs" / "04-errors-and-checks.md")
        self.assertIn("An `unlabeled_rows` of 0 is fine", errors)
        # the one remaining refusal is a legacy model's, and says so
        self.assertIn("the history contains only observed outcomes and the "
                      "fit runs a legacy model version — `rc015`, `rc016` or "
                      "`r003-alpha-ray` — which needs groups without an "
                      "outcome.", errors)
        self.assertIn("Never blank or mask a known outcome", errors)

    def test_inbound_anchors_keep_their_headings(self):
        # other pages, the skills and hyperc.com link these anchors
        overview = (ROOT / "docs" / "01-overview.md").read_text()
        self.assertIn("\n## Observed and unobserved outcomes: the load-bearing "
                      "requirement\n", overview)
        data_format = (ROOT / "docs" / "03-data-format.md").read_text()
        self.assertIn("\n## Include the deals you did not take\n", data_format)
        self.assertIn("\n### How much unlabeled context is enough\n",
                      data_format)


# The owner's rule of 2026-11-30, as 03-data-format.md states it once.
TAPE_RULE = [
    "**The tape is the whole record.** For every key in Menus, Sales carries "
    "every recorded sale of that key, from the oldest recorded to the most "
    "recent (`T ≤ 0`). Never cut it to the horizon, a window, a size limit, a "
    "label policy or the options offered. Shortening a history drops whole "
    "older menus; it never removes rows from the tape of a key you still send.",
    "**A label counts only its own line item's window.** A line item of menu "
    "*m* with quantity *q* earns only from sales at or after its arrival "
    "(`T(m)` plus the lead time). Sales are taken in time order until *q* units "
    "have sold or the horizon ends; what is left then follows the write-off. "
    "Sales before `T(m)`, after the item sold out, or after the horizon stay on "
    "the tape and never count. A line item whose window is still open at "
    "`T = 0` (not sold out, horizon not reached) is unsettled: its `profit` is "
    "blank.",
    "**Every menu stands alone.** Each menu is replayed as if it were the only "
    "lot ever bought: no stock on hand, no outstanding order, no earlier batch "
    "still selling. Two menus that offer the same item each replay its full "
    "tape from their own `T`, so a sale inside both windows counts for both. A "
    "recorded `profit` follows the same rule, never a FIFO share of a ledger.",
]
# advice the rule retired: cutting a tape, sampling a history, refusing a sale
# for its date inside the past
RETIRED_TAPE_ADVICE = (
    "sample or trim older history",
    "sample older",
    "sampled history",
    "periods that carry a realized profit",
    "outside the replay horizon",
    "replay-horizon bound",
    "inside the replay horizon",
    "open position goes in",
)


class SalesTapeLanguageTest(unittest.TestCase):

    def test_the_tape_rule_is_the_owners_text(self):
        text = _flat(ROOT / "docs" / "03-data-format.md")
        for paragraph in TAPE_RULE:
            self.assertIn(paragraph, text)

    def test_the_rule_is_stated_once_and_linked(self):
        for path in PUBLIC_TEXT:
            if path.name == "03-data-format.md":
                continue
            text = _flat(path)
            self.assertNotIn("**The tape is the whole record.**", text, path)
        for page in ("02-endpoints.md", "04-errors-and-checks.md"):
            self.assertIn("03-data-format.md#the-tape-and-the-window",
                          (ROOT / "docs" / page).read_text(), page)

    def test_held_stock_columns_are_retired(self):
        for path in [*PUBLIC_TEXT, *API_EXAMPLES]:
            text = path.read_text()
            self.assertNotIn("`*stock*`", text, path)
            self.assertNotIn("*stock* wildcard", text, path)
            # FIFO survives only as what a label never is
            for match in re.finditer(r"FIFO", text):
                self.assertEqual(
                    text[max(0, match.start() - 8):match.start()], "never a ",
                    (path, text[max(0, match.start() - 80):match.end() + 40]))
        data_format = _flat(ROOT / "docs" / "03-data-format.md")
        self.assertIn("### Stock you already hold Stock you already hold is "
                      "not an input.", data_format)

    def test_the_sample_sheet_carries_no_held_stock_columns(self):
        sheet = ROOT / "examples" / "data" / "menu_api_sample.xlsx"
        with zipfile.ZipFile(sheet) as book:
            for name in book.namelist():
                if not name.endswith((".xml", ".vml")):
                    continue
                part = book.read(name).decode("utf-8", "replace")
                for word in ("qty_stock", "stock_qty", "qty_outstanding",
                             "FIFO"):
                    self.assertNotIn(word, part, (name, word))

    def test_no_text_cuts_a_tape_or_samples_a_history(self):
        for path in [*PUBLIC_TEXT, *API_EXAMPLES]:
            text = _flat(path).lower()
            for phrase in RETIRED_TAPE_ADVICE:
                self.assertNotIn(phrase, text, (path, phrase))

    def test_a_sale_outside_the_window_is_kept_not_refused(self):
        errors = _flat(ROOT / "docs" / "04-errors-and-checks.md")
        self.assertIn("A sale outside a line item's window is not an error",
                      errors)
        self.assertIn("This is those markets' limit, not a rule for other "
                      "fits.", errors)
        data_format = _flat(ROOT / "docs" / "03-data-format.md")
        for counter in ("sales_rows_received", "sales_rows_dropped_blank_key",
                        "sales_rows_not_counted_before_menu",
                        "sales_rows_not_counted_after_horizon"):
            self.assertIn(f"`{counter}`", data_format, counter)

    def test_inbound_anchors_keep_their_headings(self):
        data_format = (ROOT / "docs" / "03-data-format.md").read_text()
        self.assertIn("\n### The tape and the window\n", data_format)
        self.assertIn("\n### Stock you already hold\n", data_format)


if __name__ == "__main__":
    unittest.main()
