"""Expense Tracker - a small desktop app to see where the money goes."""

import tkinter as tk
from datetime import date
from tkinter import filedialog, messagebox, ttk

from storage import (
    CATEGORIES,
    FILS,
    ExpenseStore,
    format_amount,
    parse_amount,
    parse_date,
)

CURRENCY = "JD"
ALL_MONTHS = "All time"


class App(ttk.Frame):
    def __init__(self, root, store):
        super().__init__(root, padding=12)
        self.root = root
        self.store = store
        self.editing_id = None  # set while a saved row is selected

        self.day_var = tk.StringVar(value=date.today().isoformat())
        self.category_var = tk.StringVar(value=CATEGORIES[0])
        self.amount_var = tk.StringVar()
        self.note_var = tk.StringVar()
        self.month_var = tk.StringVar(value=date.today().strftime("%Y-%m"))
        self.total_var = tk.StringVar()

        self.pack(fill="both", expand=True)
        self.build_form()
        self.build_toolbar()
        self.build_table()
        self.build_chart()
        self.refresh()

    # ---------- layout ----------

    def build_form(self):
        form = ttk.LabelFrame(self, text="Expense", padding=8)
        form.pack(fill="x")

        ttk.Label(form, text="Date").grid(row=0, column=0, sticky="w")
        ttk.Label(form, text="Category").grid(row=0, column=1, sticky="w")
        ttk.Label(form, text=f"Amount ({CURRENCY})").grid(row=0, column=2, sticky="w")
        ttk.Label(form, text="Note").grid(row=0, column=3, sticky="w")

        ttk.Entry(form, textvariable=self.day_var, width=12).grid(row=1, column=0, padx=(0, 6))
        ttk.Combobox(
            form,
            textvariable=self.category_var,
            values=CATEGORIES,
            state="readonly",
            width=12,
        ).grid(row=1, column=1, padx=(0, 6))
        self.amount_entry = ttk.Entry(form, textvariable=self.amount_var, width=12)
        self.amount_entry.grid(row=1, column=2, padx=(0, 6))
        note_entry = ttk.Entry(form, textvariable=self.note_var)
        note_entry.grid(row=1, column=3, sticky="ew")
        form.columnconfigure(3, weight=1)

        buttons = ttk.Frame(form)
        buttons.grid(row=2, column=0, columnspan=4, sticky="w", pady=(8, 0))
        self.save_button = ttk.Button(buttons, text="Add", command=self.save)
        self.save_button.pack(side="left")
        ttk.Button(buttons, text="Clear", command=self.clear_form).pack(side="left", padx=6)
        ttk.Button(buttons, text="Delete", command=self.delete).pack(side="left")

        # Enter saves, so you can add a few in a row without the mouse
        for widget in (self.amount_entry, note_entry):
            widget.bind("<Return>", lambda e: self.save())

    def build_toolbar(self):
        bar = ttk.Frame(self)
        bar.pack(fill="x", pady=8)

        ttk.Label(bar, text="Show").pack(side="left")
        self.month_box = ttk.Combobox(bar, textvariable=self.month_var, state="readonly", width=10)
        self.month_box.pack(side="left", padx=6)
        self.month_box.bind("<<ComboboxSelected>>", self.on_month_changed)

        ttk.Button(bar, text="Export CSV", command=self.export).pack(side="left")
        ttk.Label(bar, textvariable=self.total_var, font=("", 12, "bold")).pack(side="right")

    def build_table(self):
        frame = ttk.Frame(self)
        frame.pack(fill="both", expand=True)

        columns = ("day", "category", "amount", "note")
        self.table = ttk.Treeview(frame, columns=columns, show="headings", selectmode="browse", height=10)
        for name, title, width, anchor in (
            ("day", "Date", 100, "w"),
            ("category", "Category", 100, "w"),
            ("amount", "Amount", 90, "e"),
            ("note", "Note", 300, "w"),
        ):
            self.table.heading(name, text=title, anchor=anchor)
            self.table.column(name, width=width, anchor=anchor, stretch=name == "note")

        scroll = ttk.Scrollbar(frame, orient="vertical", command=self.table.yview)
        self.table.configure(yscrollcommand=scroll.set)
        self.table.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        self.table.bind("<<TreeviewSelect>>", self.on_select)
        self.table.bind("<Delete>", lambda e: self.delete())

    def build_chart(self):
        ttk.Label(self, text="By category").pack(anchor="w", pady=(10, 2))
        self.chart = tk.Canvas(self, height=170, bg="white", highlightthickness=0)
        self.chart.pack(fill="x")
        self.chart.bind("<Configure>", lambda e: self.draw_chart())

    # ---------- actions ----------

    def selected_month(self):
        month = self.month_var.get()
        return None if month == ALL_MONTHS else month

    def refresh(self):
        # the current month is always offered, even before it has anything in it
        months = set(self.store.months())
        months.add(date.today().strftime("%Y-%m"))
        self.month_box["values"] = [ALL_MONTHS] + sorted(months, reverse=True)

        self.table.delete(*self.table.get_children())
        total = 0
        for expense_id, day, category, amount, note in self.store.list(self.selected_month()):
            total += amount
            self.table.insert(
                "", "end", iid=str(expense_id), values=(day, category, format_amount(amount), note)
            )

        self.total_var.set(f"Total: {format_amount(total)} {CURRENCY}")
        self.draw_chart()

    def draw_chart(self):
        # plain canvas bars, not worth pulling in matplotlib (and a huge exe) for this
        self.chart.delete("all")
        totals = self.store.totals_by_category(self.selected_month())
        if not totals:
            self.chart.create_text(10, 20, anchor="w", text="Nothing here yet.", fill="gray")
            return

        biggest = totals[0][1]
        room = max(self.chart.winfo_width() - 210, 50)
        for i, (category, amount) in enumerate(totals):
            y = 6 + i * 23
            length = max(room * amount / biggest, 2)
            self.chart.create_text(8, y + 8, anchor="w", text=category)
            self.chart.create_rectangle(90, y, 90 + length, y + 16, fill="#3b7ddd", width=0)
            self.chart.create_text(98 + length, y + 8, anchor="w", text=format_amount(amount))

    def save(self):
        try:
            day = parse_date(self.day_var.get())
            amount = parse_amount(self.amount_var.get())
        except ValueError as error:
            messagebox.showerror("Check your input", str(error))
            return

        category = self.category_var.get()
        note = self.note_var.get().strip()

        if self.editing_id is None:
            self.store.add(day, category, amount, note)
        else:
            self.store.update(self.editing_id, day, category, amount, note)

        # jump to that month, otherwise the new row can look like it vanished
        if self.selected_month() is not None:
            self.month_var.set(day[:7])

        self.clear_form(keep_day=True)
        self.refresh()

    def delete(self):
        if self.editing_id is None:
            messagebox.showinfo("Delete", "Select a row first.")
            return
        if messagebox.askyesno("Delete", "Delete this expense?"):
            self.store.delete(self.editing_id)
            self.clear_form()
            self.refresh()

    def on_select(self, _event=None):
        selection = self.table.selection()
        if not selection:
            return
        self.editing_id = int(selection[0])
        # read from the db: tkinter turns a note like "007" into the number 7
        _, day, category, fils, note = self.store.get(self.editing_id)
        self.day_var.set(day)
        self.category_var.set(category)
        self.amount_var.set(f"{fils / FILS:.3f}")
        self.note_var.set(note)
        self.save_button.config(text="Save changes")

    def on_month_changed(self, _event=None):
        self.clear_form()
        self.refresh()

    def clear_form(self, keep_day=False):
        self.editing_id = None
        if not keep_day:
            self.day_var.set(date.today().isoformat())
        self.amount_var.set("")
        self.note_var.set("")
        self.save_button.config(text="Add")
        self.table.selection_remove(self.table.selection())
        self.amount_entry.focus_set()

    def export(self):
        month = self.selected_month()
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")],
            initialfile=f"expenses-{month or 'all'}.csv",
        )
        if not path:
            return
        try:
            self.store.export_csv(path, month)
        except OSError as error:
            # usually the file is still open in Excel
            messagebox.showerror("Export failed", str(error))
            return
        messagebox.showinfo("Export", "Saved.")


def main():
    root = tk.Tk()
    root.title("Expense Tracker")
    root.geometry("700x640")
    root.minsize(620, 560)

    store = ExpenseStore()
    App(root, store)
    root.mainloop()
    store.close()


if __name__ == "__main__":
    main()
