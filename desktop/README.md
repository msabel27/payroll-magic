# Payroll Magic — Windows desktop deployment

Run Payroll Magic as a native Windows program. Same converter as the web version,
just installed locally.

**Files here**
- `payroll_magic.py` — the desktop app (tkinter GUI).
- `payroll_core.py` — the conversion engine (no GUI, fully unit-tested).
- `PayrollMagic.iss` — Inno Setup script that builds the installer.
- `Build Payroll Magic.bat` — one-click local build (installs Python if needed).
- `run-payroll-magic.bat` — run the app directly with Python (no build).
- `tests/` — test suite + a sample export (placeholder names).

---

## Easiest: download the installer (no build, no Python)

The GitHub Actions workflow builds a signed-free installer in the cloud and
attaches it to the repo's **Releases**.

1. Download **PayrollMagic-Setup.exe** from the latest release:
   <https://github.com/msabel27/payroll-magic/releases/latest>
2. **Move it to a local folder** (e.g. `C:\PayrollMagic`) before running — running
   an installer straight from a network-redirected Downloads folder can be blocked
   by Windows.
3. Double-click it. If you see *"Windows protected your PC"* → **More info → Run
   anyway**.
4. It installs to your local drive (`%LOCALAPPDATA%\Programs\Payroll Magic`, no
   admin needed) and adds **Start Menu + Desktop** shortcuts.

Then each week: click the **Payroll Magic** shortcut.

---

## Alternative: build the installer/app yourself

On a Windows PC, double-click **`Build Payroll Magic.bat`**. It:
- uses Python if present, otherwise downloads + installs it quietly (via winget or
  the official installer), then
- builds a standalone **`dist\Payroll Magic.exe`** with PyInstaller.

To also produce the installer, install [Inno Setup](https://jrsoftware.org/isdl.php)
and run:
```
"C:\Program Files (x86)\Inno Setup 6\ISCC.exe" PayrollMagic.iss
```
→ `installer_out\PayrollMagic-Setup.exe`.

## Alternative: just run it (no build)
Double-click **`run-payroll-magic.bat`** (needs Python installed). Opens the app
directly.

---

## Using it
1. **Open Gusto IIF…** → pick the week's Gusto export.
2. Type each employee's **check #** (the Payroll Taxes ref# is optional).
3. **Export IIF…** → it suggests `QBFixed-WthCheckNo-<name>-<date>.iif`.
4. QuickBooks Desktop → **File → Utilities → Import → IIF Files** (back up first).

## Developing / tests
```
cd desktop
python3 tests/test_core.py
```
`payroll_core.py` has zero dependencies (standard library only); `payroll_magic.py`
uses tkinter (bundled with Python on Windows).
