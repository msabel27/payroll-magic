# Payroll Magic — Google Apps Script (web app) deployment

Run Payroll Magic as a private web page in your own Google account. Nothing to
install; the conversion runs **in your browser**, so your payroll file never
leaves your computer.

**Files here**
- `Code.gs` — tiny server stub: serves the page (4 lines).
- `Index.html` — the actual app: UI + the whole converter, in JavaScript.

---

## One-time setup (~5 minutes)

### 1. Create the project
1. Go to **script.google.com** (signed in with your Google account).
2. Click **New project**.
3. Click the name **"Untitled project"** (top-left) → rename to **Payroll Magic**.

### 2. Paste `Code.gs`
1. The editor opens with a **Code.gs** file containing a default `myFunction`.
   Select all (**Ctrl+A**) → delete.
2. Open **`Code.gs`** in this folder on GitHub → click the **copy icon** (top-right
   of the file) → paste into the editor.

### 3. Add `Index`
1. Next to **Files**, click **+** → **HTML**.
2. Name it exactly **`Index`** — capital **I**, no “.html”.
   ⚠️ Must match `Code.gs`'s `createHtmlOutputFromFile('Index')`.
3. Select all default content (**Ctrl+A**) → delete.
4. Open **`Index.html`** on GitHub → copy icon → paste into the `Index` file.
5. Click the **💾 Save** icon.

### 4. Deploy as a web app
1. Top-right: **Deploy → New deployment**.
2. Click the **⚙️ gear** by "Select type" → **Web app**.
3. Set:
   - **Description:** `Payroll Magic`
   - **Execute as:** **Me**
   - **Who has access:** **Only myself**
4. Click **Deploy**.

### 5. Authorize (the "unverified app" screen)
1. **Authorize access** → pick your Google account.
2. **"Google hasn't verified this app"** → **Advanced** → **Go to Payroll Magic
   (unsafe)** → **Allow**.
   *(Normal — it's your own script; "unsafe" just means not publicly published.)*

### 6. Get your link
- Copy the **Web app URL** (ends in `/exec`) and **bookmark it**. That's your app.

---

## Every week
Open the bookmark → **Choose Gusto IIF** → type each check number → **Export
QuickBooks IIF** → import in QuickBooks Desktop (*File → Utilities → Import → IIF
Files*; back up the company file first).

The download is suggested as `QBFixed-WthCheckNo-<name>-<date>.iif`.

## Updating after a code change
Re-copy the changed file into the editor, **Save**, then
**Deploy → Manage deployments → ✏️ edit → Version: New version → Deploy**.
Your URL stays the same.

## If the Export doesn't download
Some browsers block downloads inside Apps Script. Click **"Trouble downloading?
Show text"** — it shows the result to copy into Notepad and **Save As** a file
ending in `.iif`. (Built-in fallback.)
