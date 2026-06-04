# ✨ Payroll Magic

Turns **Gusto's** native IIF payroll export into a **QuickBooks Desktop**–ready
IIF, in the **FingerCheck** style: one balanced `CHECK` per employee (plus one
tax check), with **you typing each check number** before exporting.

## First-time setup (one double-click)

1. Copy this `payroll-magic` folder to your Windows PC.
2. Double-click **`Build Payroll Magic.bat`**.
   - It uses Python if you already have it, otherwise it **downloads and installs
     Python quietly for you** — no python.org visit, no clicking through an
     installer. (Internet needed the first time only.)
   - When it finishes, your app is at **`dist\Payroll Magic.exe`**. Make a Desktop
     shortcut to it if you like.

That's the only setup. From then on it's just the weekly flow below.

## Weekly use (the normal flow)

1. Double-click **`Payroll Magic.exe`**.
2. Click **Open Gusto IIF…** and pick this week's Gusto export.
3. The window lists every employee with their net pay and a **Check #** box —
   type the check number for each one. (The **Payroll Taxes** row's ref# is
   optional — leave it blank if taxes go out by automatic ACH.)
4. Click **Export IIF…** and choose where to save.
5. In QuickBooks Desktop: **File → Utilities → Import → IIF Files** → pick the
   file you just saved. *(Back up your company file first — IIF imports can't be
   undone.)*

## What it produces

For each employee, a check that withdraws the net pay from **Cash in bank** and
offsets it to **Payroll Expenses**, so each paycheck shows up individually in the
bank register and reconciles cleanly. The leftover tax/withholding becomes one
**Payroll Taxes** check so the bank ties out. Output is tab-delimited, 2-decimal,
no thousands commas, no blank rows, CRLF line endings — all the things QuickBooks
Desktop's IIF importer is picky about.

The accounts (`Cash in bank`, `Payroll Expenses`) come straight from the Gusto
file. If a payee or account doesn't exist yet, QuickBooks will offer to create it
on import.

## Files

| File | What it is |
|------|------------|
| `payroll_magic.py` | The desktop app (GUI). |
| `payroll_core.py`  | The conversion logic — parse Gusto, generate the QB IIF. No GUI, fully unit-tested. |
| `tests/`           | Test suite + a sample Gusto export. Run `python3 tests/test_core.py`. |
| `build/build.bat`  | One-time rebuild script (only needed if you ever want to rebuild the .exe yourself). |

## Building / rebuilding the .exe

Double-click **`Build Payroll Magic.bat`** (in this folder). It auto-installs
Python if needed and produces a standalone `dist/Payroll Magic.exe`. Run it again
any time you change the code. (`build/build.bat` is an older variant that assumes
Python is already installed — the one-click file above is the one to use.)

## Notes / assumptions

- Input is Gusto's **native** IIF export (GENERAL JOURNAL with `Check for <name>`
  lines). The parser reads columns **by header name**, so it tolerates Gusto
  changing column order.
- Per-employee amounts are **net pay** (what clears the bank) — matching how you
  reconcile. Employer/withheld taxes are consolidated into the single Payroll
  Taxes check, and the totals always tie back to the original file.
