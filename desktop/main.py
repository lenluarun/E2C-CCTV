import os
import queue
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from control import ControlPanel
from catalog import Catalog
from viewer import CameraView

ASSETS = Path(__file__).resolve().parent
NAVY = "#101e33"


class ReviewDesk:
    def __init__(self, root, database):
        self.root = root
        self.database = database
        self.catalog = Catalog(database)
        self.events = queue.Queue()
        self.stop = threading.Event()
        self.busy = False
        self.pending = []
        root.title("E2C CCTV")
        root.geometry("940x630")
        root.minsize(700, 470)
        if sys.platform == "win32":
            root.iconbitmap(str(ASSETS / "lenlu.ico"))
        self.brand = tk.PhotoImage(file=ASSETS / "e2c.png")
        self.publisher = tk.PhotoImage(file=ASSETS / "publisher.png")
        header = tk.Frame(root, bg=NAVY, padx=22, pady=12)
        header.pack(fill="x")
        tk.Label(header, image=self.brand, bg=NAVY).pack(side="left", padx=(0, 16))
        tk.Label(header, text="CCTV workspace", font=("Segoe UI", 23, "bold"),
                 fg="white", bg=NAVY).pack(side="left")
        tabs = ttk.Notebook(root)
        tabs.pack(fill="both", expand=True)
        self.viewer = CameraView(tabs, database.parent / "Snapshots", lambda path: self.start([path]))
        tabs.add(self.viewer, text="Camera dashboard")
        body = ttk.Frame(tabs, padding=20)
        tabs.add(body, text="Evidence Desk")
        self.control = ControlPanel(tabs, database.parent, self.metrics, self.close)
        tabs.add(self.control, text="Models & updates")
        bar = ttk.Frame(body)
        bar.pack(fill="x", pady=(0, 14))
        self.buttons = []
        for label, action in [("Add files…", self.add), ("Verify selected", self.verify),
                              ("Export catalog…", self.export)]:
            btn = ttk.Button(bar, text=label, command=action)
            btn.pack(side="left", padx=(0, 8))
            self.buttons.append(btn)
        table = ttk.Frame(body)
        table.pack(fill="both", expand=True)
        columns = ("file", "size", "status", "checked")
        self.table = ttk.Treeview(table, columns=columns, show="headings")
        for key, title, width in zip(columns, ["File", "Baseline bytes", "Integrity", "Last check (UTC)"],
                                      [300, 95, 100, 170]):
            self.table.heading(key, text=title)
            self.table.column(key, width=width, stretch=key == "file")
        scroll = ttk.Scrollbar(table, command=self.table.yview)
        scroll.pack(side="right", fill="y")
        self.table.configure(yscrollcommand=scroll.set)
        self.table.pack(fill="both", expand=True)
        self.table.bind("<<TreeviewSelect>>", self.selection)
        self.detail = tk.StringVar()
        ttk.Label(body, textvariable=self.detail, wraplength=650).pack(anchor="w", pady=8)
        self.status = tk.StringVar(value="Add a recording or snapshot to save its first SHA-256 fingerprint.")
        ttk.Label(body, textvariable=self.status, wraplength=650).pack(anchor="w")
        footer = tk.Frame(root, bg=NAVY, padx=18, pady=6)
        footer.pack(fill="x")
        tk.Label(footer, text="A digital product by", bg=NAVY, fg="white").pack(side="left")
        tk.Label(footer, image=self.publisher, bg=NAVY).pack(side="left", padx=8)
        self.refresh()
        root.protocol("WM_DELETE_WINDOW", self.close)

    def metrics(self):
        count = self.catalog.db.execute("SELECT COUNT(*) FROM evidence").fetchone()[0]
        return {**self.viewer.metrics(), "catalog_entries": count}

    def refresh(self):
        self.table.delete(*self.table.get_children())
        self.detail.set("")
        for row in self.catalog.records():
            self.table.insert("", "end", iid=row["path"], values=(
                row["name"], row["bytes"], row["status"], row["checked"]))

    def selection(self, _event):
        paths = self.table.selection()
        self.detail.set(paths[0] if len(paths) == 1 else f"{len(paths)} files selected" if paths else "")

    def add(self):
        self.start(filedialog.askopenfilenames(title="Choose local evidence files"))

    def verify(self):
        paths = self.table.selection()
        if not paths:
            self.status.set("Select one or more files in the catalog to verify.")
        self.start(paths)

    def export(self):
        target = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV catalog", "*.csv")])
        if target:
            try:
                self.catalog.export(target)
                self.status.set("Catalog exported to " + target)
            except FileExistsError:
                messagebox.showinfo("Choose a new name", "An export with that name already exists.")
            except OSError as err:
                messagebox.showerror("Export failed", str(err))

    def start(self, paths):
        if self.busy:
            self.pending.extend(paths)
            return
        if not paths:
            return
        self.busy = True
        for button in self.buttons:
            button.state(["disabled"])
        self.status.set(f"Reading {len(paths)} file(s)…")
        threading.Thread(target=self.process, args=(paths,), daemon=True).start()
        self.root.after(100, self.poll)

    def process(self, paths):
        failures = []
        try:
            catalog = Catalog(self.database)
            try:
                for index, path in enumerate(paths, 1):
                    if self.stop.is_set():
                        break
                    try:
                        catalog.inspect(path)
                    except OSError as err:
                        failures.append(str(err))
                    self.events.put(("progress", f"Checked {index} of {len(paths)} files"))
            finally:
                catalog.db.close()
        except Exception as err:
            failures.append(str(err))
        self.events.put(("done", failures))

    def poll(self):
        while not self.events.empty():
            kind, value = self.events.get_nowait()
            if kind == "done":
                self.busy = False
                self.refresh()
                for button in self.buttons:
                    button.state(["!disabled"])
                self.status.set("Check complete." if not value else f"{len(value)} error(s). {value[0]}")
                pending, self.pending = self.pending, []
                self.start(pending)
                return
            self.status.set(value)
        self.root.after(120, self.poll)

    def close(self):
        self.control.close()
        self.viewer.close()
        self.stop.set()
        self.catalog.db.close()
        self.root.destroy()


if __name__ == "__main__":
    directory = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Lenlu Groups" / "E2C Evidence Desk"
    directory.mkdir(parents=True, exist_ok=True)
    root = tk.Tk()
    app = ReviewDesk(root, directory / "catalog.sqlite3")
    if "--smoke-test" in sys.argv:
        root.after(200, app.close)
    root.mainloop()
