"""Characters tab."""
from tkinter import ttk
import csv
import shutil
import tkinter as tk
from . import core

# ---- Characters ----
cpage = ttk.Frame(core.tabs)
core.tabs.add(cpage, text="Characters")
cbar = ttk.Frame(cpage, padding=4)
cbar.pack(side="bottom", fill="x")
holder = ttk.Frame(cpage)
holder.pack(side="left", fill="y")
tree = ttk.Treeview(holder, show="tree", selectmode="browse")
tree.column("#0", width=270)  # room for the bold group names
core.scrolled(tree)
for name in core.chars:
    tree.insert("", "end", iid=name, text=name, image=core.face(core.pid_of(name)))
right = ttk.Frame(cpage, padding=10)
right.pack(side="left", fill="both", expand=True)
big = ttk.Label(right)
big.grid(row=0, column=0, columnspan=2)
fields = {h: tk.StringVar() for h in core.head[1:]}
current = [None]

def keep():
    if current[0]:
        core.chars[current[0]][1:] = [fields[h].get() for h in core.head[1:]]

def show(_=None):
    if not tree.selection() or tree.selection()[0].startswith("group:"):
        return
    keep()
    current[0] = tree.selection()[0]
    for h, value in zip(core.head[1:], core.chars[current[0]][1:]):
        fields[h].set(value)
    big.config(image=core.face(core.pid_of(current[0]), 3))

def set_portrait(pid):
    fields["PortraitID"].set(pid)
    keep()
    tree.item(current[0], image=core.face(pid))
    show()

ttk.Button(right, text="Change portrait...",
           command=lambda: current[0] and core.pick(core.portraits, core.face, set_portrait)).grid(row=0, column=2, columnspan=2)
for i, h in enumerate(core.head[1:]):
    col = i // 18
    ttk.Label(right, text=h).grid(row=i % 18 + 1, column=col * 2, sticky="e", padx=4)
    values = sorted(core.portraits) if h == "PortraitID" else sorted({r[i + 1] for r in core.chars.values() if len(r) > i + 1})
    ttk.Combobox(right, textvariable=fields[h], values=values, width=14).grid(row=i % 18 + 1, column=col * 2 + 1)
tree.bind("<<TreeviewSelect>>", show)

def backup(path):
    original = path.with_name(path.name + ".original")
    if not original.exists():
        shutil.copy(path, original)

def save_chars():
    keep()
    if core.rows(core.char_file) == core.table:
        return
    backup(core.char_file)
    with open(core.char_file, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(core.table)
