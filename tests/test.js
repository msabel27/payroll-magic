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

  p.employees.forEach((e, i) => { e.docnum = String(1001 + i); });
  p.taxDocnum = 'EFT';
  const out = generate(p);

  check(!out.includes(','), 'no thousands commas in output');
  check(out.includes('\r\n'), 'CRLF line endings');

  const rows = out.replace(/\r\n/g, '\n').replace(/\n$/, '').split('\n').map(l => l.split('\t'));
  check(rows.every(r => r.join('').trim() !== ''), 'no blank/spacer lines');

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

testFile('standalone/PayrollMagic.html');
testFile('gas/Index.html');

console.log(failures ? ('\nFAILED: ' + failures + ' check(s)') : '\nALL TESTS PASSED');
process.exit(failures ? 1 : 0);
