"""Payroll Magic - core conversion logic (no GUI).

Parses Gusto's native IIF payroll export (a single lumped journal entry) and
regenerates it as individual, balanced CHECK transactions — one per employee
plus one consolidated tax check — formatted so QuickBooks Desktop can import it
and so each paycheck reconciles separately against the bank.

Kept GUI-free on purpose so the logic can be unit-tested headlessly.
"""

import re

# ---------------------------------------------------------------------------
# Parsing
# ---------------------------------------------------------------------------


class PayrollParseError(Exception):
    """Raised when the input file is not a recognizable Gusto payroll export."""


class EmployeeCheck:
    """One employee paycheck pulled from the Gusto journal."""

    def __init__(self, name, amount):
        self.name = name          # e.g. "John Doe"
        self.amount = amount      # net pay, positive float
        self.docnum = ""          # check number, filled in by the user

    def __repr__(self):
        return "EmployeeCheck(%r, %.2f, doc=%r)" % (self.name, self.amount, self.docnum)


class ParsedPayroll:
    def __init__(self):
        self.date = ""            # M/D/YYYY
        self.bank_account = ""    # e.g. "Cash in bank"
        self.expense_account = "" # e.g. "Payroll Expenses"
        self.employees = []       # list[EmployeeCheck]
        self.tax_total = 0.0      # remaining cash (employer + withheld taxes)
        self.tax_docnum = ""      # optional ref# for the tax check


def _money(text):
    """Parse an IIF amount, tolerating commas, blanks and stray $ signs."""
    if text is None:
        return 0.0
    t = text.strip().replace(",", "").replace("$", "")
    if t == "":
        return 0.0
    return float(t)


def _reformat_date(text):
    """Normalize a date like '05/27/26' to QuickBooks style '5/27/2026'."""
    t = (text or "").strip()
    m = re.match(r"^(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})$", t)
    if not m:
        return t  # leave whatever was there; better than crashing
    mm, dd, yy = int(m.group(1)), int(m.group(2)), int(m.group(3))
    if yy < 100:
        yy += 2000
    return "%d/%d/%d" % (mm, dd, yy)


def _header_map(fields):
    """Map column name -> index from a header row like ['!TRNS','TRNSID',...]."""
    cols = {}
    for i, name in enumerate(fields):
        key = name.lstrip("!").strip().upper()
        if key and key not in cols:
            cols[key] = i
    return cols


def _get(row, cols, name):
    idx = cols.get(name.upper())
    if idx is None or idx >= len(row):
        return ""
    return row[idx]


def parse_gusto(text):
    """Parse the text of a Gusto native IIF export into a ParsedPayroll.

    Robust to column-order differences: it reads values by the column
    NAME declared in the file's !TRNS / !SPL header rows, not by position.
    """
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    trns_cols = None
    spl_cols = None

    result = ParsedPayroll()
    found_block = False

    in_block = False
    cur_trns = None        # (cols, row)
    cur_spls = []          # list of (cols, row)

    def finish_block():
        nonlocal found_block
        if cur_trns is None:
            return
        found_block = True
        tcols, trow = cur_trns

        bank = _get(trow, tcols, "ACCNT").strip()
        if bank:
            result.bank_account = bank
        result.date = _reformat_date(_get(trow, tcols, "DATE"))

        trns_amt = _money(_get(trow, tcols, "AMOUNT"))

        other_cash = trns_amt        # cash lines that are NOT employee checks
        expense_guess = ""

        for scols, srow in cur_spls:
            acct = _get(srow, scols, "ACCNT").strip()
            amt = _money(_get(srow, scols, "AMOUNT"))
            memo = _get(srow, scols, "MEMO").strip()
            m = re.match(r"(?i)^\s*check\s+for\s+(.+?)\s*$", memo)
            if acct == result.bank_account and m:
                result.employees.append(EmployeeCheck(m.group(1).strip(), abs(amt)))
            elif acct == result.bank_account:
                other_cash += amt
            else:
                if not expense_guess:
                    expense_guess = acct

        if expense_guess:
            result.expense_account = expense_guess
        result.tax_total += abs(other_cash)

    for raw in lines:
        if raw.strip() == "":
            continue
        fields = raw.split("\t")
        tag = fields[0].strip().upper()

        if tag == "!TRNS":
            trns_cols = _header_map(fields)
            continue
        if tag == "!SPL":
            spl_cols = _header_map(fields)
            continue
        if tag in ("!ENDTRNS", "!ACCNT", "!CLASS", "!CUST", "!VEND", "!EMP"):
            continue
        # skip other definition/data rows we don't care about
        if tag.startswith("!"):
            continue
        if tag in ("ACCNT", "CLASS", "CUST", "VEND", "EMP"):
            continue

        if tag == "TRNS":
            if in_block:
                finish_block()
            in_block = True
            cur_trns = (trns_cols or _header_map(fields), fields)
            cur_spls = []
        elif tag == "SPL":
            if in_block:
                cur_spls.append((spl_cols or _header_map(fields), fields))
        elif tag == "ENDTRNS":
            if in_block:
                finish_block()
            in_block = False
            cur_trns = None
            cur_spls = []

    if in_block:
        finish_block()

    if not found_block:
        raise PayrollParseError(
            "No transactions found. This doesn't look like a Gusto IIF export."
        )
    if not result.employees:
        raise PayrollParseError(
            "No employee checks found. Expected 'Check for <name>' lines in the file."
        )
    if not result.expense_account:
        result.expense_account = "Payroll Expenses"
    if not result.bank_account:
        result.bank_account = "Cash in bank"

    return result


# ---------------------------------------------------------------------------
# Generation
# ---------------------------------------------------------------------------

OUT_TRNS_HEADER = ["!TRNS", "TRNSTYPE", "DATE", "ACCNT", "CLASS", "AMOUNT",
                   "NAME", "DOCNUM", "MEMO", "CLEAR", "TOPRINT"]
OUT_SPL_HEADER = ["!SPL", "TRNSTYPE", "DATE", "ACCNT", "CLASS", "AMOUNT",
                  "NAME", "INVITEM", "MEMO", "REIMBEXP"]


def _amt(value):
    """Format an amount QB-Desktop-safe: 2 decimals, no thousands commas."""
    return "%.2f" % (value + 0.0)


def _check_block(date, bank, expense, name, net, docnum, memo=""):
    """One CHECK: cash out of `bank`, offset into `expense`. Balances to 0."""
    trns = ["TRNS", "CHECK", date, bank, "", _amt(-net), name, docnum, memo, "N", "N"]
    spl = ["SPL", "CHECK", date, expense, "", _amt(net), "", "", "", "NONEED"]
    return ["\t".join(trns), "\t".join(spl), "ENDTRNS"]


def generate_quickbooks_iif(parsed, line_ending="\r\n"):
    """Build the QuickBooks-importable IIF text from a ParsedPayroll.

    Emits one balanced CHECK per employee plus the consolidated tax check.
    Each employee's check# comes from EmployeeCheck.docnum; the tax check
    uses parsed.tax_docnum (both optional / may be blank).
    """
    out = []
    out.append("\t".join(OUT_TRNS_HEADER))
    out.append("\t".join(OUT_SPL_HEADER))
    out.append("!ENDTRNS")

    for emp in parsed.employees:
        out.extend(_check_block(
            parsed.date, parsed.bank_account, parsed.expense_account,
            emp.name, emp.amount, (emp.docnum or "").strip(),
        ))

    if round(parsed.tax_total, 2) > 0:
        out.extend(_check_block(
            parsed.date, parsed.bank_account, parsed.expense_account,
            "Payroll Taxes", parsed.tax_total, (parsed.tax_docnum or "").strip(),
        ))

    return line_ending.join(out) + line_ending
