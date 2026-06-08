# ✨ Payroll Magic

**Turns a Gusto payroll export into a QuickBooks Desktop file you can actually reconcile — one clean check per employee.**

---

## The problem

When you run payroll in Gusto and export it for QuickBooks Desktop, Gusto writes
the **entire payroll run as a single lumped journal entry** (one `GENERAL JOURNAL`
transaction). Everyone's net pay, the gross wages, and all the taxes are bundled
together into that one entry.

That causes two real headaches:

1. **You can't reconcile the bank.** In real life, each employee's paycheck (or
   direct deposit) clears your bank account as its **own** separate withdrawal,
   and your tax payment clears separately too. But Gusto's file only gives
   QuickBooks **one combined journal entry** — so there are no individual
   paycheck transactions in your bank register to match against the line items on
   your bank statement. Ticking off the bank rec becomes a manual nightmare.

2. **QuickBooks Desktop often rejects the file.** Gusto's export uses formatting
   the IIF importer is picky about (thousands separators in amounts, blank rows,
   inconsistent columns), so the import errors out or brings numbers in wrong.

In short: Gusto's file is one big blob that doesn't match how the money actually
moves through your bank — which is exactly what reconciliation depends on.

## What Payroll Magic does

Payroll Magic reads the Gusto export and **rewrites it as clean, individual
transactions** that QuickBooks Desktop imports without complaint:

- **One balanced check per employee.** Each paycheck becomes its own `CHECK` —
  money out of your bank account, offset to your payroll-expense account. Now every
  paycheck shows up as a **separate line in the bank register**, so it reconciles
  **one-to-one against your bank statement**, just like the real withdrawals do.
- **You add the check numbers.** Before exporting, you type the check (or ACH)
  number for each employee, so the transaction in QuickBooks matches the actual
  item that cleared the bank.
- **Taxes kept whole.** The employer/withheld taxes are consolidated into a single
  "Payroll Taxes" check (with an optional reference number), so the bank still
  **ties out to the penny** — total money out matches the original Gusto run
  exactly.
- **Import-ready formatting.** The output is tab-delimited, two-decimal, no
  thousands commas, no blank rows, with the line endings QuickBooks Desktop
  expects — fixing the import errors Gusto's raw file causes.

**The result:** instead of one lumped journal entry you can't reconcile, you get a
tidy, reconcilable check for every paycheck — and the bank rec just ticks off.

### Before vs. after

| | Gusto's raw export | After Payroll Magic |
|---|---|---|
| Structure | 1 lumped journal entry | 1 check per employee + 1 tax check |
| Shows in bank register | As a single combined amount | Each paycheck separately |
| Bank reconciliation | Manual, painful | Ticks off one-to-one |
| Check numbers | None | You add them per employee |
| QuickBooks import | Often errors on formatting | Clean import |
| Totals | — | Tie to the penny vs. the original |

It does **not** invent any data — it only re-shapes the same dollars Gusto already
gave you. The accounts come straight from the Gusto file, and the grand total
always matches the original run.

## How it works (under the hood)

1. **Read** the Gusto file and find each employee from the `Check for <name>` lines
   (name + net pay). Anything left over (the gross/tax side) becomes the tax total —
   computed as *total cash out − sum of employee nets*, so the result always
   balances even if Gusto shifts its lines around.
2. **You enter** each check number.
3. **Export** a QuickBooks-ready IIF: one balanced `CHECK` per employee plus the tax
   check, every transaction netting to zero.
4. **Import** in QuickBooks Desktop: *File → Utilities → Import → IIF Files*
   (back up your company file first — IIF imports can't be undone).

## Two ways to run it — pick one

The repo is split into self-contained deployments, each with its own step-by-step
README. They all produce the **exact same** QuickBooks-ready output.

| | 📁 **[`standalone/`](standalone/README.md)** | 📁 **[`gas/`](gas/README.md)** | 📁 **[`desktop/`](desktop/README.md)** |
|---|---|---|---|
| What it is | One HTML file | A web page in your Google account | A native Windows app |
| Setup | **None — double-click the file** | Paste 2 files + deploy once | Run the installer once |
| Needs | A web browser (that's it) | A Google account | Windows |
| Internet | No | To open the link | No |
| Data privacy | Processed in your browser, never uploaded | Processed in your browser, never uploaded | All local |
| Best when | You want the simplest thing possible | You want a shareable link / any device | You want a desktop install with shortcuts |

- **Standalone (simplest):** download **[`standalone/PayrollMagic.html`](standalone/PayrollMagic.html)**, double-click it. See **[`standalone/README.md`](standalone/README.md)**.
- **Google Apps Script:** see **[`gas/README.md`](gas/README.md)**.
- **Windows desktop:** see **[`desktop/README.md`](desktop/README.md)**. The
  installer is built automatically by `.github/workflows/build-exe.yml` and
  attached to **[Releases](../../releases/latest)**.

`docs/DESIGN.md` has the architecture and design decisions.

## Notes

- Input is Gusto's native IIF export (a `GENERAL JOURNAL` with `Check for <name>`
  lines). The parser reads columns **by header name**, so it tolerates Gusto
  changing column order between exports.
- Per-employee amounts are **net pay** — what actually clears the bank — which is
  what reconciliation matches on. Employer/withheld taxes are consolidated into the
  single tax check, and the totals always tie back to the original file.
- When QuickBooks imports the file, any payee name or account it hasn't seen before
  is offered for creation on the spot.
