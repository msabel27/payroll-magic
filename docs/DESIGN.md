# Payroll Magic — Design

**Updated:** 2026-06-08
**Status:** built (browser-only)

## Purpose

A weekly tool that converts **Gusto's native IIF payroll export** (a single lumped
journal entry) into a **QuickBooks Desktop–importable IIF** made of individual,
balanced checks — one per employee — so each paycheck reconciles separately against
the bank. The user types each employee's **check number** before exporting.

## Decisions

| Decision | Choice |
|----------|--------|
| Runtime | Runs entirely in the browser (client-side JS) — no install, no server |
| Delivery | `standalone/` (one HTML file) and `gas/` (same page hosted via Google Apps Script) |
| Input | Gusto's native IIF export (GENERAL JOURNAL + `Check for <name>` lines) |
| Structure | One CHECK per employee (separate, so each paycheck reconciles) |
| Tax handling | One consolidated "Payroll Taxes" check (optional ref#) |
| Accounts | Keep Gusto's (`Cash in bank`, `Payroll Expenses`) |
| Privacy | File is read + converted in the browser; never uploaded anywhere |

The Windows desktop app and installer were removed — the standalone web page covers
the same need with nothing to install.

## Architecture

The converter is plain HTML + JavaScript, runs client-side, and has **no
dependencies and no network calls**. The same converter ships two ways:

- **`standalone/PayrollMagic.html`** — one self-contained file; double-click to run.
- **`gas/Code.gs` + `gas/Index.html`** — same page served by Apps Script. `Code.gs`
  only serves the page (a 4-line `doGet`); all logic is client-side in `Index.html`.

### The converter logic (inside the `<script>` of each HTML file)

- `parseGusto(text) -> parsed` — header-driven parse (reads columns by name from the
  `!TRNS`/`!SPL` headers, so column-order changes don't break it). Employees =
  bank-account splits whose memo matches `Check for <name>`. Tax = remaining cash
  (`total cash out − sum of employee nets`), so output always balances even if Gusto
  reshuffles its lines.
- `generate(parsed) -> string` — emits the split-check IIF. Each check: `TRNS CHECK`
  cash out of the bank, one `SPL` offset into the expense account, balancing to zero.
  QB-safe formatting: tabs, 2 decimals, no thousands commas, no blank spacer lines,
  CRLF endings.

## Data flow

```
Gusto .iif ──parseGusto──> parsed ──[user types check #s]──>
            generate ──> QuickBooks-ready .iif ──> QB Desktop import
```

## Error handling

- Not an IIF / no transactions / no bank withdrawals → a clear in-page error.
- Direct-deposit-only payrolls (no `Check for` lines) are fine: the net-pay lump and
  tax debit on the bank account each become their own check.
- Amounts tolerant of commas, `$`, blanks.
- Tax check omitted when it computes to 0.
- If a browser blocks the download, a "Show text" fallback lets the user copy the
  result and save it manually.

## Testing

`tests/test.js` (Node) extracts the logic from **both** HTML files and checks it
against `tests/sample-gusto.iif`: parsing (employees, amounts, tax, accounts),
per-check balancing, DOCNUM placement, and QB-safe formatting (no commas / no blank
lines / CRLF). Running it on both files guards `standalone/` and `gas/` against
drift. Run: `node tests/test.js`.

## Known limitation / next

Direct-deposit handling: Gusto debits all direct deposits to the bank as **one
combined ACH** (plus one tax debit), not per employee. So per-employee checks
reconcile for **paper checks** but not for **direct deposit**, which should roll up
into a single "Direct Deposit" transaction matching the lump debit. Needs a real
direct-deposit Gusto export to implement the rollup.

## Out of scope (YAGNI)

Per-employee tax breakdown, multi-file batch, config screens, direct QB API
integration.
