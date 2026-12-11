// Regression test for the Payroll Magic browser converter.
// Extracts the logic embedded in each HTML file and checks it against a sample
// Gusto export. Guards standalone/ and gas/ against drift.
//
// Run:  node tests/test.js     (Node is a dev tool — end users never run this)

const fs = require('fs');
const path = require('path');
const vm = require('vm');

const ROOT = path.dirname(__dirname);
const SAMPLE = fs.readFileSync(path.join(__dirname, 'sample-gusto.iif'), 'utf8');

function loadLogic(htmlPath) {
  const html = fs.readFileSync(htmlPath, 'utf8');
  const js = html.match(/<script>([\s\S]*)<\/script>/)[1].split('/* ---------- UI')[0];
  const sandbox = {};
  vm.createContext(sandbox);
  vm.runInContext(js, sandbox);
  return sandbox;
}

let failures = 0;
function check(cond, msg) {
  console.log((cond ? '  ok   - ' : '  FAIL - ') + msg);
  if (!cond) failures++;
}

function testFile(rel) {
  console.log('Testing ' + rel);
  const { parseGusto, generate } = loadLogic(path.join(ROOT, rel));

  const p = parseGusto(SAMPLE);
  const names = p.employees.map(e => e.name + '=' + e.amount.toFixed(2)).join(', ');
  check(names === 'John Doe=897.45, Jane Doe=1528.26, Richard Roe=850.70',
        'employees parsed: ' + names);
  check(Math.abs(p.taxTotal - 1382.80) < 0.005,
        'tax total 1382.80 (got ' + p.taxTotal.toFixed(2) + ')');
  check(p.bankAccount === 'Cash in bank' && p.expenseAccount === 'Payroll Expenses',
        'accounts kept from Gusto file');

  check(p.taxItems.length === 1 && p.taxItems[0].name === 'Off-Cycle payroll for John Doe, Jane Doe, and Richard Roe',
        'single tax line labeled by its memo: ' + JSON.stringify(p.taxItems.map(t => t.name)));

  p.employees.forEach((e, i) => { e.docnum = String(1001 + i); });
  p.taxItems.forEach(it => { it.docnum = 'EFT'; });
  const out = generate(p);

  check(out.includes('\r\n'), 'CRLF line endings');

  const rows = out.replace(/\r\n/g, '\n').replace(/\n$/, '').split('\n').map(l => l.split('\t'));
  check(rows.every(r => r.join('').trim() !== ''), 'no blank/spacer lines');
  // Amount fields (col 5) must never carry thousands separators — that would
  // break the QuickBooks import. Commas elsewhere (e.g. a memo) are fine: IIF
  // is tab-delimited, so a comma inside a field value is just text.
  check(rows.filter(r => r[0] === 'TRNS' || r[0] === 'SPL').every(r => !/,/.test(r[5])),
        'no thousands commas in amount fields');

  let pairs = 0, allZero = true, t = null;
  const docs = [];
  for (const r of rows) {
    if (r[0] === 'TRNS') { t = parseFloat(r[5]); docs.push(r[7]); }
    else if (r[0] === 'SPL') { if (Math.abs(t + parseFloat(r[5])) > 0.005) allZero = false; pairs++; }
  }
  check(pairs === 4 && allZero, '4 checks, each balances to zero');
  check(JSON.stringify(docs) === JSON.stringify(['1001', '1002', '1003', 'EFT']),
        'check numbers land in DOCNUM: ' + JSON.stringify(docs));
}

// Regression: a Gusto block with two distinct non-paycheck bank lines (e.g. a
// net-pay draft and a separate tax draft) must stay as TWO separate checks,
// never merged into one lumped "Payroll Taxes" total. (hollow-metal real case)
const SAMPLE_TWO_TAX = fs.readFileSync(path.join(__dirname, 'sample-two-tax.iif'), 'utf8');
function testTwoTax(rel) {
  console.log('Testing ' + rel + ' (two-tax split)');
  const { parseGusto, generate } = loadLogic(path.join(ROOT, rel));
  const p = parseGusto(SAMPLE_TWO_TAX);

  const taxes = p.taxItems.map(t => t.name + '=' + t.amount.toFixed(2)).join(', ');
  check(taxes === 'Payroll period 06/09/2026 - 06/15/2026=1518.11, Debit tax=1867.57',
        'two tax lines kept separate, labeled by memo: ' + taxes);
  check(p.employees.length === 2, '2 employee checks (got ' + p.employees.length + ')');

  const out = generate(p);
  check(out.includes('\t-1518.11\tPayroll period 06/09/2026 - 06/15/2026\t'),
        '1518.11 is its own check');
  check(out.includes('\t-1867.57\tDebit tax\t'), '1867.57 is its own check');
  check(!out.includes('3385.68') && !out.includes('-3385.68'),
        'the two are NOT combined into 3385.68');

  // every emitted check still balances to zero
  const rows = out.replace(/\r\n/g, '\n').replace(/\n$/, '').split('\n').map(l => l.split('\t'));
  let pairs = 0, allZero = true, t = null;
  for (const r of rows) {
    if (r[0] === 'TRNS') t = parseFloat(r[5]);
    else if (r[0] === 'SPL') { if (Math.abs(t + parseFloat(r[5])) > 0.005) allZero = false; pairs++; }
  }
  check(pairs === 4 && allZero, '4 checks (2 employees + 2 tax), each balances to zero');
}

// Grouping: lines are split by default, but the user can collapse any set of
// lines into one summed check. Multiple independent groups must be supported,
// across both paychecks and tax lines, with leftovers staying split.
function helpers(out) {
  const rows = out.replace(/\r\n/g, '\n').replace(/\n$/, '').split('\n').map(l => l.split('\t'));
  let pairs = 0, allZero = true, t = null;
  for (const r of rows) {
    if (r[0] === 'TRNS') t = parseFloat(r[5]);
    else if (r[0] === 'SPL') { if (Math.abs(t + parseFloat(r[5])) > 0.005) allZero = false; pairs++; }
  }
  return { checks: pairs, allZero };
}
function testGrouping(rel) {
  console.log('Testing ' + rel + ' (grouping)');
  const { parseGusto, generate } = loadLogic(path.join(ROOT, rel));

  // default = no grouping: 2 employees + 2 tax = 4 separate checks
  let p = parseGusto(SAMPLE_TWO_TAX);
  check(p.offsetTotal !== undefined && Math.abs(Math.abs(p.offsetTotal) -
        (p.employees.reduce((s, e) => s + e.amount, 0) + p.taxTotal)) < 0.005,
        'offsetTotal balances against the checks (cross-check works)');
  check(helpers(generate(p)).checks === 4, 'default: 4 separate checks');

  // combine the two tax lines into one named check
  p = parseGusto(SAMPLE_TWO_TAX);
  p.taxItems[0].groupId = 'gT'; p.taxItems[1].groupId = 'gT';
  p.groups = { gT: { memo: 'Payroll Taxes', docnum: 'EFT' } };
  let out = generate(p);
  check(out.includes('\t-3385.68\tPayroll Taxes\tEFT\t'), 'tax group -> one combined 3385.68 check');
  check(helpers(out).checks === 3 && helpers(out).allZero, '3 checks after grouping the two tax lines, all balance');

  // MULTIPLE independent groups: group both employees (gA) AND both tax lines
  // (gB) -> 2 checks; leftovers (none here) stay split.
  p = parseGusto(SAMPLE_TWO_TAX);
  p.employees[0].groupId = 'gA'; p.employees[1].groupId = 'gA';
  p.taxItems[0].groupId = 'gB'; p.taxItems[1].groupId = 'gB';
  p.groups = { gA: { memo: 'Net pay batch', docnum: '' }, gB: { memo: 'Tax drafts', docnum: '' } };
  out = generate(p);
  const empSum = (p.employees[0].amount + p.employees[1].amount).toFixed(2);
  check(out.includes('\t-' + empSum + '\tNet pay batch\t'), 'employee group combined into one check');
  check(out.includes('\t-3385.68\tTax drafts\t'), 'tax group combined into one check');
  check(helpers(out).checks === 2 && helpers(out).allZero, '2 independent group checks, all balance');
}

// Regression: a payroll paid entirely by direct deposit has no "Check for
// <name>" lines -- only the lump net-pay debit and the tax debit hit the bank.
// It must still convert (each bank line its own check), not error out.
const SAMPLE_DD = fs.readFileSync(path.join(__dirname, 'sample-direct-deposit.iif'), 'utf8');
function testDirectDepositOnly(rel) {
  console.log('Testing ' + rel + ' (direct deposit only)');
  const { parseGusto, generate } = loadLogic(path.join(ROOT, rel));
  let p;
  try { p = parseGusto(SAMPLE_DD); } catch (e) { check(false, 'parses without error (threw: ' + e.message + ')'); return; }
  check(p.employees.length === 0, 'no employee checks');
  const items = p.taxItems.map(t => t.name + '=' + t.amount.toFixed(2)).join(', ');
  check(items === 'Payroll period 12/01/2026 - 12/07/2026=1737.87, Debit tax=1867.57',
        'bank lines kept as separate checks: ' + items);
  const h = helpers(generate(p));
  check(h.checks === 2 && h.allZero, '2 checks, each balances to zero');

  let threw = false;
  try { parseGusto('!TRNS\tTRNSTYPE\tACCNT\tAMOUNT\tMEMO\nTRNS\tGENERAL JOURNAL\tCash in bank\t0\tx\nENDTRNS\n'); }
  catch (e) { threw = true; }
  check(threw, 'a file with no bank withdrawals still errors');
}

testFile('standalone/PayrollMagic.html');
testFile('gas/Index.html');
testTwoTax('standalone/PayrollMagic.html');
testTwoTax('gas/Index.html');
testGrouping('standalone/PayrollMagic.html');
testGrouping('gas/Index.html');
testDirectDepositOnly('standalone/PayrollMagic.html');
testDirectDepositOnly('gas/Index.html');

console.log(failures ? ('\nFAILED: ' + failures + ' check(s)') : '\nALL TESTS PASSED');
process.exit(failures ? 1 : 0);
