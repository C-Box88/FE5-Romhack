"""Settings, project folders, portraits and shared widgets."""
from PIL import Image
from PIL import ImageTk
from pathlib import Path
from tkinter import filedialog
from tkinter import ttk
import csv
import json
import sys
import tkinter as tk
from ._later import later
# defined further on; only used once the program is running
people_tab = later("people_tab")
naming = later("naming")

VERSION = "0.43.0"
CONFIG = Path.home() / ".fe5studio.json"
try:
    cfg = json.loads(CONFIG.read_text())
except (OSError, ValueError):
    cfg = {}
root = tk.Tk()

class Combo(ttk.Combobox):
    """A dropdown you can type into; matches appear underneath."""
    def __init__(self, master, **kw):
        self.strict = kw.get("state") == "readonly"
        kw.pop("state", None)
        super().__init__(master, **kw)
        self.before, self.pop = "", None
        self.bind("<FocusIn>", lambda e: setattr(self, "before", self.get()), add="+")
        self.bind("<KeyRelease>", self.typed, add="+")
        self.bind("<Return>", lambda e: self.take(), add="+")
        self.bind("<FocusOut>", lambda e: self.after(200, self.leave), add="+")
        self.bind("<<ComboboxSelected>>", lambda e: self.close(), add="+")
        self.bind("<Destroy>", lambda e: self.close(), add="+")

    def options(self):
        return [str(v) for v in self.tk.splitlist(self.cget("values"))]

    def typed(self, event):
        if event.keysym in ("Return", "Tab", "Escape"):
            if event.keysym == "Escape":
                self.close()
            return
        if event.keysym in ("Up", "Down") and self.pop:
            size = self.list.size()
            at = (self.list.curselection() or (0,))[0] + (1 if event.keysym == "Down" else -1)
            self.list.selection_clear(0, "end")
            self.list.selection_set(max(0, min(at, size - 1)))
            self.list.see(max(0, min(at, size - 1)))
            return
        found = [v for v in self.options() if v.lower().startswith(self.get().lower())]
        self.close()
        if not found:
            return
        win = self.winfo_toplevel()
        self.pop = ttk.Frame(win)
        self.list = tk.Listbox(self.pop, height=min(8, len(found)), exportselection=False, takefocus=0)
        bar_ = ttk.Scrollbar(self.pop, command=self.list.yview)
        self.list.config(yscrollcommand=bar_.set)
        self.list.pack(side="left", fill="both", expand=True)
        bar_.pack(side="left", fill="y")
        self.list.insert("end", *found)
        self.list.selection_set(0)
        self.list.bind("<ButtonRelease-1>", lambda e: self.take())
        x, y = self.winfo_rootx() - win.winfo_rootx(), self.winfo_rooty() - win.winfo_rooty()
        high = self.pop.winfo_reqheight()
        below = y + self.winfo_height()
        self.pop.place(x=x, y=below if below + high <= win.winfo_height() else max(0, y - high),
                       width=max(self.winfo_width(), 200))
        self.pop.lift()

    def take(self):
        if self.pop and self.list.curselection():
            self.set(self.list.get(self.list.curselection()[0]))
            self.close()
            self.event_generate("<<ComboboxSelected>>")

    def close(self):
        if self.pop:
            self.pop.destroy()
            self.pop = None

    def leave(self):
        if not self.winfo_exists() or (self.pop and str(self.tk.call("focus")).startswith(str(self.pop))):
            return
        self.close()
        if self.strict and self.get() not in self.options():
            same = [v for v in self.options() if v.lower() == self.get().lower()]
            self.set(same[0] if same else self.before)

ttk.Combobox = Combo
root.title(f"FE5 Studio {VERSION}")
root.geometry("1250x880")

def folder(key, title, must):
    p = Path(cfg.get(key, ""))
    while not (p / must).exists():
        chosen = filedialog.askdirectory(title=title)
        if not chosen:
            sys.exit()
        p = Path(chosen)
    cfg[key] = str(p)
    CONFIG.write_text(json.dumps(cfg))
    return p

project = folder("project", "Choose your Lil' Manster build folder", "buildfile.asm")
tools = folder("tools", "Choose your FE5Tools folder", "rip_portraits.py")
sys.path.insert(0, str(tools))
import rip_portraits as rp

def rows(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.reader(f))

char_file = project / "tables/UNITS/CharacterData.csv"
table = rows(char_file)
head = table[0]
chars = {r[0]: r for r in table[1:] if r and r[0]}
portraits = {r[0]: r[1:3] for r in rows(project / "tables/UNITS/PortraitTable.csv")[1:] if len(r) > 2}
cache = {}

def face(pid, scale=1):
    if (pid, scale) not in cache:
        try:
            label, pal = portraits[pid]
            sprites = project / "graphics/portraits/sprites"
            data = (sprites / (label.replace("g4bppc", "") + ".4bpp.comp")).read_bytes()
            raw, _ = rp.decompress(data, 0, bytearray())
            colors = (sprites / f"PortraitPalette{pal.strip('$').upper()}.bin").read_bytes()
            sheet = rp.rip_image(raw, (128, 32), rp.Palette.from_bytes(colors, 16, 0), indexed_output=False)
            img = Image.new("RGB", (48, 64))
            img.paste(sheet.crop((0, 0, 48, 32)), (0, 0))
            img.paste(sheet.crop((48, 0, 96, 32)), (0, 32))
        except Exception:
            img = Image.new("RGB", (48, 64), "gray")
        cache[pid, scale] = ImageTk.PhotoImage(img.resize((48 * scale, 64 * scale), Image.NEAREST))
    return cache[pid, scale]

def pid_of(name):
    return chars[name][head.index("PortraitID")] if name in chars else ""

def refresh_faces():
    """Reload portraits, giving the list its new pictures before the old ones are freed."""
    cache.clear()
    for name in chars:
        if people_tab.tree.exists(name):
            people_tab.tree.item(name, image=face(pid_of(name)))

def window(title):
    win = tk.Toplevel(root)
    win.title(title)
    win.config(bg=ttk.Style().lookup("TFrame", "background"))
    return win

lists = []

def scrolled(widget):
    """Pack a widget with a scrollbar you can drag."""
    bar_ = ttk.Scrollbar(widget.master, command=widget.yview)
    widget.config(yscrollcommand=bar_.set)
    widget.pack(side="left", fill="both", expand=True)
    bar_.pack(side="left", fill="y")

def pick(items, image_for, done):
    """A scrollable grid of pictures with names."""
    win = window("Choose")
    box = tk.Text(win, width=92, height=30, cursor="arrow", bg=ttk.Style().lookup("TFrame", "background"))
    bar = ttk.Scrollbar(win, command=box.yview)
    box.config(yscrollcommand=bar.set)
    bar.pack(side="right", fill="y")
    box.pack(fill="both", expand=True)
    known = naming.nicks()
    for item in items:
        button = ttk.Button(box, text=known.get(item, item.replace("Portrait", ""))[:16], image=image_for(item),
                            compound="top", width=14, command=lambda i=item: (win.destroy(), done(i)))
        box.window_create("end", window=button)
    box.config(state="disabled")

bar = ttk.Frame(root, padding=4)
bar.pack(side="bottom", fill="x")
tabs = ttk.Notebook(root)
tabs.pack(fill="both", expand=True)
