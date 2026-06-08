# Payroll Magic — standalone web page

The simplest deployment: **one HTML file, double-click to run.** No install, no
Python, no Google, no internet, no server. Everything runs in your browser and your
payroll file never leaves your computer.

## Use it

1. Download **`PayrollMagic.html`** to your PC (e.g. your Desktop or a
   `C:\PayrollMagic` folder).
2. **Double-click it.** It opens in your default browser (Chrome/Edge).
   *(Tip: right-click → "Open with" if you want a specific browser. You can also
   drag the file onto a browser window.)*
3. **Choose Gusto IIF** → type each employee's check number → **Export QuickBooks
   IIF**. The file downloads as `QBFixed-WthCheckNo-<name>-<date>.iif`.
4. QuickBooks Desktop → **File → Utilities → Import → IIF Files** (back up your
   company file first).

That's it. To use it on another computer, just copy the one `.html` file over.

## Notes
- Works offline — nothing is uploaded anywhere.
- It's the same converter as the `gas/` web app, minus the Google wrapper. If you
  ever want it as a hosted link instead of a local file, use `gas/`.
- If a download is ever blocked, the page has a **"Trouble downloading? Show text"**
  button to copy the result and save it as a `.iif` manually.
