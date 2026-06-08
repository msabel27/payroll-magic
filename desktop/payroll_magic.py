"""Payroll Magic - desktop GUI.

Open a Gusto IIF export, type each employee's check number, and export a
QuickBooks-Desktop-ready IIF: one balanced CHECK per employee plus one tax
check, so each paycheck reconciles separately against the bank.

Run:  python3 payroll_magic.py
Build (Windows .exe):  see build/ for the PyInstaller spec.
"""

import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from payroll_core import parse_gusto, generate_quickbooks_iif, PayrollParseError

APP_NAME = "Payroll Magic"


def _date_for_name(d):
    """Turn a 'M/D/YYYY' payroll date into a sortable, file-safe '2026-05-27'."""
    import re
    m = re.match(r"^(\d{1,2})/(\d{1,2})/(\d{2,4})$", (d or "").strip())
    if not m:
        return ""
    mm, dd, yy = m.group(1).zfill(2), m.group(2).zfill(2), m.group(3)
    if len(yy) < 4:
        yy = "20" + yy
    return "%s-%s-%s" % (yy, mm, dd)


class PayrollMagicApp:
    def __init__(self, root):
        self.root = root
        self.parsed = None
        self.input_path = None
        self.emp_entries = []     # list of (EmployeeCheck, tk.StringVar)
        self.tax_var = tk.StringVar()

        root.title(APP_NAME)
        root.geometry("640x560")
        root.minsize(520, 420)

        self._build_header()
        self._build_table_area()
        self._build_footer()

    # -- layout ------------------------------------------------------------
    def _build_header(self):
        bar = ttk.Frame(self.root, padding=(14, 12))
        bar.pack(fill="x")

        title = ttk.Label(bar, text="✨  Payroll Magic",
                          font=("Segoe UI", 16, "bold"))
        title.pack(side="left")

        self.open_btn = ttk.Button(bar, text="Open Gusto IIF…",
                                   command=self.on_open)
        self.open_btn.pack(side="right")

        self.file_lbl = ttk.Label(self.root, text="No file loaded.",
                                  foreground="#666", padding=(16, 0))
        self.file_lbl.pack(fill="x")

    def _build_table_area(self):
        outer = ttk.Frame(self.root, padding=(12, 10))
        outer.pack(fill="both", expand=True)

        head = ttk.Frame(outer)
        head.pack(fill="x")
        ttk.Label(head, text="Employee", font=("Segoe UI", 10, "bold"),
                  width=26).pack(side="left")
        ttk.Label(head, text="Amount", font=("Segoe UI", 10, "bold"),
                  width=14, anchor="e").pack(side="left")
        ttk.Label(head, text="   Check #", font=("Segoe UI", 10, "bold")
                  ).pack(side="left")
        ttk.Separator(outer).pack(fill="x", pady=(4, 6))

        # scrollable rows
        canvas = tk.Canvas(outer, highlightthickness=0)
        scroll = ttk.Scrollbar(outer, orient="vertical", command=canvas.yview)
        self.rows_frame = ttk.Frame(canvas)
        self.rows_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=self.rows_frame, anchor="nw")
        canvas.configure(yscrollcommand=scroll.set)
        canvas.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self._canvas = canvas

    def _build_footer(self):
        foot = ttk.Frame(self.root, padding=(14, 12))
        foot.pack(fill="x")
        self.status = ttk.Label(foot, text="", foreground="#444")
        self.status.pack(side="left")
        self.export_btn = ttk.Button(foot, text="Export IIF…",
                                     command=self.on_export, state="disabled")
        self.export_btn.pack(side="right")

    # -- actions -----------------------------------------------------------
    def on_open(self):
        path = filedialog.askopenfilename(
            title="Open Gusto IIF export",
            filetypes=[("IIF files", "*.iif"), ("All files", "*.*")])
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as f:
                text = f.read()
            parsed = parse_gusto(text)
        except PayrollParseError as e:
            messagebox.showerror(APP_NAME, str(e))
            return
        except Exception as e:  # noqa: BLE001 - surface anything else cleanly
            messagebox.showerror(APP_NAME, "Could not read the file:\n\n%s" % e)
            return

        self.parsed = parsed
        self.input_path = path
        self.file_lbl.config(text="Loaded:  " + os.path.basename(path))
        self._populate_rows()
        self.export_btn.config(state="normal")
        n = len(parsed.employees)
        self.status.config(
            text="%d employee check%s + tax. Enter check numbers, then Export."
            % (n, "" if n == 1 else "s"))

    def _populate_rows(self):
        for child in self.rows_frame.winfo_children():
            child.destroy()
        self.emp_entries = []

        def add_row(name, amount, var, bold=False):
            row = ttk.Frame(self.rows_frame)
            row.pack(fill="x", pady=2)
            font = ("Segoe UI", 10, "bold") if bold else ("Segoe UI", 10)
            ttk.Label(row, text=name, width=26, font=font).pack(side="left")
            ttk.Label(row, text="{:,.2f}".format(amount), width=14, anchor="e",
                      font=font).pack(side="left")
            ttk.Label(row, text="   ").pack(side="left")
            ent = ttk.Entry(row, textvariable=var, width=16)
            ent.pack(side="left")
            return ent

        first = None
        for emp in self.parsed.employees:
            var = tk.StringVar(value=emp.docnum)
            ent = add_row(emp.name, emp.amount, var)
            if first is None:
                first = ent
            self.emp_entries.append((emp, var))

        if round(self.parsed.tax_total, 2) > 0:
            self.tax_var = tk.StringVar(value=self.parsed.tax_docnum)
            add_row("Payroll Taxes  (ref# optional)",
                    self.parsed.tax_total, self.tax_var, bold=True)

        if first is not None:
            first.focus_set()

    def on_export(self):
        if not self.parsed:
            return
        for emp, var in self.emp_entries:
            emp.docnum = var.get().strip()
        self.parsed.tax_docnum = self.tax_var.get().strip()

        base = "payroll"
        if self.input_path:
            base = os.path.splitext(os.path.basename(self.input_path))[0]
        d = _date_for_name(self.parsed.date)
        default_name = "QBFixed-WthCheckNo-" + base + (("-" + d) if d else "") + ".iif"

        out_path = filedialog.asksaveasfilename(
            title="Export QuickBooks IIF",
            defaultextension=".iif",
            initialfile=default_name,
            filetypes=[("IIF files", "*.iif"), ("All files", "*.*")])
        if not out_path:
            return
        try:
            text = generate_quickbooks_iif(self.parsed)
            # newline="" so our explicit CRLF is preserved verbatim
            with open(out_path, "w", encoding="utf-8", newline="") as f:
                f.write(text)
        except Exception as e:  # noqa: BLE001
            messagebox.showerror(APP_NAME, "Could not write the file:\n\n%s" % e)
            return

        self.status.config(text="Exported ✓  " + os.path.basename(out_path))
        messagebox.showinfo(
            APP_NAME,
            "Saved:\n%s\n\nImport in QuickBooks Desktop:\n"
            "File → Utilities → Import → IIF Files\n\n"
            "(Back up your company file first — IIF imports can't be undone.)"
            % out_path)


def main():
    root = tk.Tk()
    try:
        ttk.Style().theme_use("clam")
    except tk.TclError:
        pass
    PayrollMagicApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
