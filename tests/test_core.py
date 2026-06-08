"""Headless tests for Payroll Magic core logic. Run: python3 tests/test_core.py"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from payroll_core import (  # noqa: E402
    parse_gusto, generate_quickbooks_iif, PayrollParseError,
)

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLE = os.path.join(HERE, "sample_gusto_native.iif")

_failures = []


def check(cond, msg):
    if cond:
        print("  ok  - " + msg)
    else:
        print("  FAIL- " + msg)
        _failures.append(msg)


def approx(a, b, tol=0.005):
    return abs(a - b) <= tol


def test_parse():
    print("test_parse")
    with open(SAMPLE) as f:
        p = parse_gusto(f.read())

    check(p.bank_account == "Cash in bank", "bank account = Cash in bank")
    check(p.expense_account == "Payroll Expenses", "expense account = Payroll Expenses")
    check(p.date == "5/27/2026", "date normalized to 5/27/2026 (got %r)" % p.date)

    names = [(e.name, round(e.amount, 2)) for e in p.employees]
    check(names == [
        ("John Doe", 897.45),
        ("Jane Doe", 1528.26),
        ("Richard Roe", 850.70),
    ], "3 employees with correct net amounts (got %r)" % names)

    check(approx(p.tax_total, 1382.80), "tax total = 1382.80 (got %.2f)" % p.tax_total)

    # whole thing must tie to the original total cash out
    total = sum(e.amount for e in p.employees) + p.tax_total
    check(approx(total, 4659.21), "employees + tax tie to 4659.21 (got %.2f)" % total)


def test_generate_balances_and_format():
    print("test_generate_balances_and_format")
    with open(SAMPLE) as f:
        p = parse_gusto(f.read())
    # user types check numbers
    p.employees[0].docnum = "1001"
    p.employees[1].docnum = "1002"
    p.employees[2].docnum = "1003"
    p.tax_docnum = "EFT-TAX"

    out = generate_quickbooks_iif(p)

    check("," not in out, "no commas anywhere in output")
    check("\r\n" in out, "uses CRLF line endings for QB Desktop")

    # no blank spacer lines between records
    body = out.replace("\r\n", "\n").rstrip("\n").split("\n")
    check(all(l.strip() != "" for l in body), "no blank/spacer lines")

    # headers present
    check(body[0].split("\t")[0] == "!TRNS", "starts with !TRNS header")
    check(body[1].split("\t")[0] == "!SPL", "has !SPL header")
    check(body[2] == "!ENDTRNS", "has !ENDTRNS header")

    # each TRNS/SPL pair nets to zero, and docnums land in DOCNUM column
    rows = [l.split("\t") for l in body]
    trns_amt = None
    pairs = 0
    docnums = []
    for r in rows:
        if r[0] == "TRNS":
            trns_amt = float(r[5])
            docnums.append(r[7])
        elif r[0] == "SPL":
            spl_amt = float(r[5])
            check(approx(trns_amt + spl_amt, 0.0),
                  "check balances to 0 (TRNS %.2f + SPL %.2f)" % (trns_amt, spl_amt))
            pairs += 1
    check(pairs == 4, "4 checks generated (3 employees + tax), got %d" % pairs)
    check(docnums == ["1001", "1002", "1003", "EFT-TAX"],
          "check numbers placed in DOCNUM column (got %r)" % docnums)

    # employee TRNS lines carry the right payee + negative net
    check(any(r[0] == "TRNS" and r[6] == "John Doe" and r[5] == "-897.45"
              for r in rows), "John Doe check is -897.45")
    check(any(r[0] == "TRNS" and r[6] == "Payroll Taxes" and r[5] == "-1382.80"
              for r in rows), "Payroll Taxes check is -1382.80")
    check(all(r[-1] == "NONEED" for r in rows if r[0] == "SPL"),
          "every SPL ends with NONEED")


def test_blank_docnums_ok():
    print("test_blank_docnums_ok")
    with open(SAMPLE) as f:
        p = parse_gusto(f.read())
    out = generate_quickbooks_iif(p)  # no check numbers entered
    rows = [l.split("\t") for l in out.replace("\r\n", "\n").rstrip("\n").split("\n")]
    trns = [r for r in rows if r[0] == "TRNS"]
    check(all(r[7] == "" for r in trns), "blank DOCNUM is allowed (left empty)")


def test_bad_input_errors_cleanly():
    print("test_bad_input_errors_cleanly")
    try:
        parse_gusto("this is not an iif file\nrandom text")
        check(False, "should raise on garbage input")
    except PayrollParseError:
        check(True, "raises PayrollParseError on garbage input (no crash)")


def main():
    test_parse()
    test_generate_balances_and_format()
    test_blank_docnums_ok()
    test_bad_input_errors_cleanly()
    print()
    if _failures:
        print("FAILED: %d check(s)" % len(_failures))
        sys.exit(1)
    print("ALL TESTS PASSED")


if __name__ == "__main__":
    main()
