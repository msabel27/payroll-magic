# Payroll Magic — Design

**Date:** 2026-06-04
**Status:** approved (built)

## Purpose

A weekly tool that converts **Gusto's native IIF payroll export** (a single lumped
journal entry) into a **QuickBooks Desktop–importable IIF** made of individual,
balanced checks — one per employee — so each paycheck reconciles separately against
the bank. The user types each employee's **check number** before exporting.

## Decisions (from brainstorming)

| Decision | Choice |
|----------|--------|
| Runtime | Windows desktop app (`.exe`) |
| How the .exe is produced | Cross-built from Linux via Wine + PyInstaller (fallback: `build.bat` on Windows) |
| Input | Gusto's native IIF export (GENERAL JOURNAL + `Check for <name>` lines) |
| Structure | One CHECK per employee (separate, so each paycheck reconciles) |
| Tax handling | One consolidated "Payroll Taxes" check (optional ref#) |
| Accounts | Keep Gusto's (`Cash in bank`, `Payroll Expenses`) |
| Name | **Payroll Magic** |

## Architecture

The repo has two deployments that share one conversion logic:
- **`desktop/`** — Windows app (Python/tkinter) + installer.
- **`gas/`** — Google Apps Script web app (the logic re-implemented in browser JS,
  kept behavior-identical to the Python core).

Desktop architecture — two units, separated so the logic is testable without a display:

- **`desktop/payroll_core.py`** — pure functions, no GUI:
  - `parse_gusto(text) -> ParsedPayroll` — header-driven parse (reads columns by
    name from the `!TRNS`/`!SPL` headers, so column-order changes don't break it).
    Employees = bank-account splits whose memo matches `Check for <name>`. Tax =
    remaining cash (`total cash out − sum of employee nets`), so output always
    balances even if Gusto reshuffles its lines.
  - `generate_quickbooks_iif(parsed) -> str` — emits the split-check IIF.
    Each check: `TRNS CHECK` cash out of the bank, one `SPL` offset into the
    expense account, balancing to zero. QB-safe formatting: tabs, 2 decimals, no
    thousands commas, no blank spacer lines, CRLF endings.
- **`desktop/payroll_magic.py`** — tkinter GUI (stdlib only). Open → table of
  employees + check# entry boxes (+ optional tax ref#) → Export (save dialog).
  Clean error dialogs; never crashes on bad input.
- **`gas/Code.gs` + `gas/Index.html`** — same flow in the browser; `Code.gs`
  only serves the page, all logic is client-side in `Index.html`.

## Data flow

```
Gusto .iif ──parse_gusto──> ParsedPayroll ──[user types check #s]──>
            generate_quickbooks_iif ──> QuickBooks-ready .iif ──> QB Desktop import
```

## Error handling

- Not an IIF / no transactions / no `Check for` lines → `PayrollParseError`,
  shown as a friendly dialog.
- Amounts tolerant of commas, `$`, blanks.
- Tax check omitted when it computes to 0.

## Testing

`tests/test_core.py` runs headless and verifies, against the real sample:
parsing (employees, amounts, tax, date, accounts), per-check balancing, DOCNUM
placement, QB-safe formatting (no commas / no blank lines / CRLF), blank-docnum
handling, and clean failure on garbage input. The GUI is smoke-tested under Xvfb.

## Out of scope (YAGNI)

Per-employee tax breakdown (user explicitly doesn't need it), multi-file batch,
config screens, direct QB API integration.
