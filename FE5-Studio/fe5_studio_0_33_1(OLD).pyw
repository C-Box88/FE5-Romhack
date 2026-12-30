"""FE5 Studio: a desktop editor for Lil' Manster build files. Needs Python, Pillow and FE5Tools."""
import csv, json, os, re, shutil, subprocess, sys, textwrap, time
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog, colorchooser
from PIL import Image, ImageTk

VERSION = "0.33.1"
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
        if tree.exists(name):
            tree.item(name, image=face(pid_of(name)))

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
    known = nicks()
    for item in items:
        button = ttk.Button(box, text=known.get(item, item.replace("Portrait", ""))[:16], image=image_for(item),
                            compound="top", width=14, command=lambda i=item: (win.destroy(), done(i)))
        box.window_create("end", window=button)
    box.config(state="disabled")

bar = ttk.Frame(root, padding=4)
bar.pack(side="bottom", fill="x")
tabs = ttk.Notebook(root)
tabs.pack(fill="both", expand=True)

# ---- Characters ----
cpage = ttk.Frame(tabs)
tabs.add(cpage, text="Characters")
cbar = ttk.Frame(cpage, padding=4)
cbar.pack(side="bottom", fill="x")
holder = ttk.Frame(cpage)
holder.pack(side="left", fill="y")
tree = ttk.Treeview(holder, show="tree", selectmode="browse")
tree.column("#0", width=270)  # room for the bold group names
scrolled(tree)
for name in chars:
    tree.insert("", "end", iid=name, text=name, image=face(pid_of(name)))
right = ttk.Frame(cpage, padding=10)
right.pack(side="left", fill="both", expand=True)
big = ttk.Label(right)
big.grid(row=0, column=0, columnspan=2)
fields = {h: tk.StringVar() for h in head[1:]}
current = [None]

def keep():
    if current[0]:
        chars[current[0]][1:] = [fields[h].get() for h in head[1:]]

def show(_=None):
    if not tree.selection() or tree.selection()[0].startswith("group:"):
        return
    keep()
    current[0] = tree.selection()[0]
    for h, value in zip(head[1:], chars[current[0]][1:]):
        fields[h].set(value)
    big.config(image=face(pid_of(current[0]), 3))

def set_portrait(pid):
    fields["PortraitID"].set(pid)
    keep()
    tree.item(current[0], image=face(pid))
    show()

ttk.Button(right, text="Change portrait...",
           command=lambda: current[0] and pick(portraits, face, set_portrait)).grid(row=0, column=2, columnspan=2)
for i, h in enumerate(head[1:]):
    col = i // 18
    ttk.Label(right, text=h).grid(row=i % 18 + 1, column=col * 2, sticky="e", padx=4)
    values = sorted(portraits) if h == "PortraitID" else sorted({r[i + 1] for r in chars.values() if len(r) > i + 1})
    ttk.Combobox(right, textvariable=fields[h], values=values, width=14).grid(row=i % 18 + 1, column=col * 2 + 1)
tree.bind("<<TreeviewSelect>>", show)

def backup(path):
    original = path.with_name(path.name + ".original")
    if not original.exists():
        shutil.copy(path, original)

def save_chars():
    keep()
    if rows(char_file) == table:
        return
    backup(char_file)
    with open(char_file, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(table)

# ---- Battle looks ----
battle = project / "tables/BATTLE"
looks_file = battle / "BattleAnimationCharacterPalettes.csv"
pal_table = battle / "BattleAnimationPaletteTable.csv"
pal_data = battle / "BattleAnimationPaletteData.csv"
installers = project / "graphics/battle_animations"

def asset(label, installer):
    m = re.search(re.escape(label) + r'\s+\.binary\s+"([^"]+)"', (installers / installer).read_text(encoding="utf-8"))
    return installers / m[1] if m else None

def lookup(path, key):
    return next((r[1] for r in rows(path) if r and r[0] == key), None)

def definitions(cls, name):
    found = [r for r in rows(battle / "BattleAnimationDefinitions.csv") if len(r) > 8 and r[1] == cls]
    mine = [r for r in found if r[3] == name]
    return mine or [r for r in found if r[3] == "$00"] or found

def palette_of(name, cls):
    for r in rows(looks_file):
        if len(r) > 3 and r[1] == name and r[2] == cls:
            return r[3]
    found = definitions(cls, name)
    return found[0][8] if found else None

def colors_of(pal):
    label = lookup(pal_data, lookup(pal_table, pal))
    data = asset(label, "_BattlePaletteInstaller.asm").read_bytes()
    words = [int.from_bytes(data[i:i + 2], "little") for i in range(0, len(data), 2)]
    return [(128, 128, 128)] + [snap(((w & 31) << 3, (w >> 5 & 31) << 3, (w >> 10 & 31) << 3)) for w in words]

def frame_image(rom, script, sub, sheet, colors, fixed=b""):
    """Draw the first body frame. script and sub are file offsets."""
    w = lambda a: rom[a] | rom[a + 1] << 8
    for i in range(200):
        at = script + w(script + i * 2)
        index, count = rom[at], w(at + 1)
        if index > 40 or not 1 <= count <= 60:
            continue
        parts = [(w(e), rom[e + 2], w(e + 3)) for e in range(at + 3, at + 3 + count * 5, 5)]
        body = [p for p in parts if (p[2] >> 9) & 7 < 2 and p[2] & 0x1FF < 0x100]
        if len(body) < 3:
            continue
        rec = sub + w(sub + index * 2)
        vram = {}
        for n in range(min(rom[rec], 4)):
            src, size = w(rec + 1 + n * 4), w(rec + 3 + n * 4) & 0x7FFF
            for k in range(size // 32):
                vram[n * 16 + k] = sheet[src + k * 32: src + k * 32 + 32]
        for k in range(len(fixed) // 32):  # a mounted rider sits at tile $80
            vram[0x80 + k] = fixed[k * 32: k * 32 + 32]
        img = Image.new("RGBA", (128, 112))
        for x, y, attr in reversed(body):
            side = 2 if x & 0x8000 else 1
            x = (x & 0x1FF) - (512 if x & 0x100 else 0)
            y -= 256 if y > 127 else 0
            tile = Image.new("RGBA", (side * 8, side * 8))
            for ty in range(side):
                for tx in range(side):
                    data = vram.get((attr & 0x1FF) + ty * 16 + tx, b"")
                    if len(data) < 32:
                        continue
                    for py in range(8):
                        for px in range(8):
                            v = sum((data[p // 2 * 16 + py * 2 + p % 2] >> (7 - px) & 1) << p for p in range(4))
                            if v:
                                tile.putpixel((tx * 8 + px, ty * 8 + py), colors[v + 16 * ((attr >> 9) & 1) if len(colors) > 16 else v] + (255,))
            if attr & 0x4000:
                tile = tile.transpose(Image.FLIP_LEFT_RIGHT)
            if attr & 0x8000:
                tile = tile.transpose(Image.FLIP_TOP_BOTTOM)
            img.alpha_composite(tile, (64 + x, 80 + y)) if 0 <= 64 + x <= 112 and 0 <= 80 + y <= 96 else None
        return img.crop(img.getbbox())
    raise ValueError("No standing frame found")

def off(address):
    return (address & 0x7F0000) >> 1 | address & 0x7FFF

rom_cache = []

def rom_data():
    """The base ROM and how far its data is shifted (it varies once expanded)."""
    if not rom_cache:
        rom = (project / "base_rom/FE5.sfc").read_bytes()
        text = (project / "asm/constants/BattleAnimations.inc").read_text(encoding="utf-8")
        where = {m[0]: int(m[1], 16) for m in re.findall(r"(aBA\w+)\s*=\s*\$(\w+)", text)}
        found = rom.find(bytes.fromhex("040026004e00540060007a00"))  # the first soldier script
        if found < 0:
            raise ValueError("base_rom/FE5.sfc is not the expected ROM.")
        rom_cache.extend((rom, found - off(where["aBAScript_Soldier_Lance"]), where))
    return rom_cache

def graphic(table_name, data_name, key, column=0):
    label = next(r for r in rows(battle / data_name) if r and r[0] == lookup(battle / table_name, key))[1 + column]
    path = asset(label, "_UnitsInstaller.asm")
    return path.with_suffix("").read_bytes() if path.suffix == ".fe4" else path.read_bytes()

def sprite_image(cls, row, colors):
    rom, shift, where = rom_data()
    script, sub = next(r for r in rows(battle / "BattleAnimationScriptData.csv")
                       if r and r[0] == lookup(battle / "BattleAnimationScriptTable.csv", row[5]))[1:3]
    sheet = graphic("BattleAnimationDynamicSpriteTable.csv", "BattleAnimationDynamicSpriteData.csv", row[6])
    fixed = b""
    if "Mount" in row[6] or "Mounted" in row[7]:  # the rider is on a second sheet
        fixed = graphic("BattleAnimationStaticSpriteTable.csv", "BattleAnimationStaticSpriteData.csv", row[7], 1)
    return frame_image(rom, off(where[script]) + shift, off(where[sub]) + shift, sheet, colors, fixed)

def look_picture(cls, name, colors, scale=1, row=None):
    """The standing sprite above its colour swatches."""
    try:
        sprite = sprite_image(cls, row or definitions(cls, name)[0], colors)
    except Exception:
        sprite = Image.new("RGBA", (1, 1))
    sprite = sprite.resize((sprite.width * 2, sprite.height * 2), Image.NEAREST)
    img = Image.new("RGBA", (max(100, sprite.width), sprite.height + 34))
    img.alpha_composite(sprite, ((img.width - sprite.width) // 2, 0))
    for i, c in enumerate(colors[1:16]):
        x, y = i % 5 * 20 + (img.width - 100) // 2, sprite.height + 4 + i // 5 * 10
        img.paste(c + (255,), (x, y, x + 20, y + 10))
    return ImageTk.PhotoImage(img.resize((img.width * scale, img.height * scale), Image.NEAREST))

def write_looks(table_rows):
    backup(looks_file)
    with open(looks_file, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(table_rows)

def add_look(data, who, cls, pal):
    used = {r[0] for r in data if r}
    number = next(n for n in range(999) if f"BattlePalette{n:02X}" not in used)
    data.append([f"BattlePalette{number:02X}", who, cls, pal])

def set_look(name, cls, pal):
    """Change a character's existing color entry. The table cannot grow."""
    data = [r for r in rows(looks_file) if r]
    mine = [r for r in data if r[1] == name and r[2] == cls]
    if not mine:
        return False
    mine[0][3] = pal
    write_looks(data)
    return True

def copy_looks(source, target):
    """Copy battle colors wherever the target already has an entry for that class."""
    for r in [r for r in rows(looks_file)[1:] if len(r) > 3 and r[1] == source]:
        set_look(target, r[2], r[3])

def palette_file(pal):
    return asset(lookup(pal_data, lookup(pal_table, pal)), "_BattlePaletteInstaller.asm")

def new_palette(name, cls, colors, parent=None):
    """Overwrite the palette this character uses (there is no room for new ones).
    Returns False if it is shared and the player backs out."""
    path = palette_file(palette_of(name, cls))
    uses = [(r[1], r[2], r[3]) for r in rows(looks_file)[1:] if len(r) > 3]
    uses += [(r[3], r[1], r[8]) for r in rows(battle / "BattleAnimationDefinitions.csv")[1:] if len(r) > 8]
    same, known, others = {}, nicks(), {}
    for who, kind, pal in uses:
        if who == name or who == "$FF":
            continue
        if pal not in same:
            try:
                same[pal] = palette_file(pal) == path
            except Exception:
                same[pal] = False
        if same[pal]:
            label = f"generic {kind}" if who == "$00" else known.get(who, who)
            others[label] = True
    if others:
        listed = ", ".join(list(others)[:12]) + (f" and {len(others) - 12} more" if len(others) > 12 else "")
        if not messagebox.askyesno("Shared colors", "These also change color:\n" + listed + "\nSave anyway?", parent=parent):
            return False
    size = len(path.read_bytes())
    words = [(r >> 3) | (g >> 3) << 5 | (b >> 3) << 10 for r, g, b in colors[1:]]
    backup(path)
    path.write_bytes(b"".join(w.to_bytes(2, "little") for w in words)[:size])
    return True

def repair_palette_tables():
    """Undo entries an earlier version added; they overwrote the data after them."""
    changed = False
    for path in (pal_table, pal_data, looks_file):
        saved = path.with_name(path.name + ".original")
        if saved.exists() and len(rows(path)) > len(rows(saved)):
            shutil.copy(saved, path)
            changed = True
    inst = installers / "_BattlePaletteInstaller.asm"
    text = inst.read_text(encoding="utf-8")
    cleaned = "".join(l for l in text.splitlines(True) if "BA_Custom_" not in l)
    if cleaned != text:
        inst.write_text(cleaned, encoding="utf-8")
        changed = True
    if changed:
        messagebox.showinfo("Project repaired", "Extra battle color entries from an earlier version were removed "
                            "because they could break the game. Choose battle colors again where needed.")

repair_palette_tables()

look_frame = ttk.Frame(cpage, padding=(8, 10))
look_frame.pack(side="left", fill="y", before=right)
ttk.Frame(look_frame, width=270, height=1).pack()  # steady width between characters
ttk.Label(look_frame, text="In battle").pack()
look_label = ttk.Label(look_frame, text="")
look_label.pack(pady=4)

def show_look():
    if "sprite_owner" in globals() and current[0]:
        owner = sprite_owner(current[0], fields["Class"].get())
        sprite_label.config(text=f"Sprite: {nicks().get(owner, owner)}'s" if owner else "Sprite: generic")
    try:
        name, cls = current[0], fields["Class"].get()
        look_label.photo = look_picture(cls, name, colors_of(palette_of(name, cls)))
        look_label.config(image=look_label.photo, text="")
    except Exception:
        look_label.config(image="", text="No battle colors\nfor this class")

def choose_look():
    name, cls = current[0], fields["Class"].get()
    if not name or not definitions(cls, name):
        messagebox.showinfo("Battle look", "This class has no battle animation to preview.")
        return
    choices = {palette_of(name, cls), definitions(cls, name)[0][8]}
    choices |= {r[3] for r in rows(looks_file)[1:] if len(r) > 3 and r[2] == cls}
    pictures = {}
    for pal in sorted(filter(None, choices)):
        try:
            pictures[pal] = look_picture(cls, name, colors_of(pal))
        except Exception:
            pass

    def done(pal):
        if not set_look(name, cls, pal):
            messagebox.showinfo("Battle look", "This character has no color entry for this class, "
                                "and the game has no room to add one.")
        show_look()

    win = window(f"Battle look: {cls}")
    box = tk.Text(win, width=64, height=32, cursor="arrow", bg=steps.cget("bg"))
    scrolled(box)
    for pal, picture in pictures.items():
        label = pal.replace("BA_", "").replace("_Palette", "").replace("_", " ")[:28]
        button = ttk.Button(box, text=label, image=picture, compound="top",
                            command=lambda p=pal: (win.destroy(), done(p)))
        button.photo = picture
        box.window_create("end", window=button)
    box.config(state="disabled")

def edit_colors():
    name, cls = current[0], fields["Class"].get()
    try:
        colors = colors_of(palette_of(name, cls))
    except Exception:
        messagebox.showinfo("Battle colors", "This class has no battle animation to edit.")
        return
    win = window("Battle colors")
    view = ttk.Label(win)
    view.pack(side="left", padx=8, pady=8)
    panel_ = ttk.Frame(win, padding=8)
    panel_.pack(side="left", fill="y")
    grid = ttk.Frame(panel_)
    grid.pack()
    swatches = []

    def draw():
        view.photo = look_picture(cls, name, colors, 3)
        view.config(image=view.photo)
        for i, swatch in enumerate(swatches, 1):
            swatch.config(bg="#%02x%02x%02x" % colors[i])

    def recolor(i):
        chosen = colorchooser.askcolor("#%02x%02x%02x" % colors[i], parent=win)[0]
        if chosen:
            colors[i] = snap(tuple(int(v) for v in chosen))
            draw()

    for i in range(1, 16):
        swatch = tk.Button(grid, width=4, command=lambda i=i: recolor(i))
        swatch.grid(row=(i - 1) // 3, column=(i - 1) % 3)
        swatches.append(swatch)

    def save():
        try:
            if not new_palette(name, cls, colors, win):
                return
        except Exception as error:
            messagebox.showerror("Not saved", str(error), parent=win)
            return
        show_look()
        win.destroy()

    for text, command in (("Save colors", save),):
        ttk.Button(panel_, text=text, command=command).pack(fill="x", pady=3)
    draw()
    return save

ttk.Button(look_frame, text="Battle look...", command=choose_look).pack(fill="x", pady=2)
ttk.Button(look_frame, text="Battle colors...", command=edit_colors).pack(fill="x", pady=2)

# ---- Unique battle sprites ----
defs_file = battle / "BattleAnimationDefinitions.csv"

def original_defs():
    saved = defs_file.with_name(defs_file.name + ".original")
    return rows(saved if saved.exists() else defs_file)

def family(cls):
    base = cls.replace("Dismounted", "")
    return {base, base + "Dismounted"}

def unique_owners(cls):
    """Characters who originally had their own sprite in this class."""
    return sorted({r[3] for r in original_defs()[1:] if len(r) > 8 and r[1] in family(cls) and r[3] != "$00"})

def sprite_owner(name, cls):
    for now, was in zip(rows(defs_file), original_defs()):
        if len(now) > 8 and now[1] in family(cls) and now[3] == name:
            return was[3]
    return None

def set_sprite(name, cls, owner):
    """Give name the sprite that was made for owner, or None for the class's generic one."""
    if owner and list(chars).index(name) + 1 > 255:
        raise ValueError("The game cannot give a unique sprite to a character this far down the list.")
    data, first = rows(defs_file), original_defs()
    for now, was in zip(data, first):
        if len(now) <= 8 or now[1] not in family(cls) or was[3] == "$00":
            continue
        if owner and was[3] == owner:
            now[3] = name
        elif now[3] == name:  # give the old sprite back, or park it unused
            now[3] = "$FF" if was[3] == name else was[3]
    backup(defs_file)
    with open(defs_file, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(data)
    if owner:
        pal = next((r[3] for r in rows(looks_file)[1:] if len(r) > 3 and r[1] == owner and r[2] == cls), None)
        pal = pal or next(r[8] for r in first[1:] if len(r) > 8 and r[1] in family(cls) and r[3] == owner)
        set_look(name, cls, pal)

def choose_sprite():
    name, cls = current[0], fields["Class"].get()
    if not name:
        return
    owners = unique_owners(cls)
    if not owners:
        messagebox.showinfo("Battle sprite", f"{cls or 'This class'} only has the generic sprite.")
        return
    win = window(f"Battle sprite: {cls}")
    known = nicks()

    def done(owner):
        try:
            set_sprite(name, cls, owner)
        except Exception as error:
            messagebox.showerror("Not changed", str(error), parent=win)
            return
        win.destroy()
        show_look()

    first = original_defs()
    for owner in [None] + owners:
        row = next((r for r in first[1:] if len(r) > 8 and r[1] == cls and r[3] == (owner or "$00")), None)
        row = row or definitions(cls, owner or "")[0]
        try:
            palette = colors_of((owner and palette_of(owner, cls)) or row[8])
            picture = look_picture(cls, name, palette, row=row)
        except Exception:
            picture = face(pid_of(owner or name))
        button = ttk.Button(win, text=f"{known.get(owner, owner)}'s unique sprite" if owner else "Generic class sprite",
                            image=picture, compound="left", command=lambda o=owner: done(o))
        button.photo = picture
        button.pack(fill="x", padx=12, pady=2)
    ttk.Label(win, wraplength=300, padding=8, text="A unique sprite can belong to one character. "
              "Picking it takes it from whoever has it now.").pack()

sprite_label = ttk.Label(look_frame, text="")
sprite_label.pack(pady=(10, 2))
ttk.Button(look_frame, text="Battle sprite...", command=choose_sprite).pack(fill="x", pady=2)

# ---- Editing battle sprite pieces ----
SPRITE_AT = "* = $5D0000"

def sheet_file(row, second):
    table_, data_, column = (("Static", "Static", 1) if second else ("Dynamic", "Dynamic", 0))
    key = row[7] if second else row[6]
    label = next(r for r in rows(battle / f"BattleAnimation{data_}SpriteData.csv")
                 if r and r[0] == lookup(battle / f"BattleAnimation{table_}SpriteTable.csv", key))[1 + column]
    return label, asset(label, "_UnitsInstaller.asm")

def save_sheet(label, path, raw):
    """Store edited pieces. Art that no longer fits its space moves to empty ROM space."""
    plain = path.with_suffix("") if path.suffix == ".fe4" else path
    packed = compress(bytes(raw)) if path.suffix == ".fe4" else bytes(raw)
    backup(path)
    if plain != path:
        backup(plain)
    size = len(path.with_name(path.name + ".original").read_bytes())
    inst = installers / "_UnitsInstaller.asm"
    text = inst.read_text(encoding="utf-8")
    block = text[text.find(SPRITE_AT):] if SPRITE_AT in text else ""
    name = path.relative_to(installers).as_posix()
    if f'"{name}"' not in block:
        if len(packed) <= size:
            packed = packed.ljust(size, b"\xff")
        else:
            line = re.search(rf'^[ \t]*{label}[ \t]+\.binary[ \t]+"{re.escape(name)}".*$', text, re.M)
            if not line:
                raise ValueError("This sprite cannot be moved, and the new art is too detailed to fit.")
            text = text[:line.start()] + f"\t.fill {size}  ; {label} moved" + text[line.end():]
            if not block:
                text = text.rstrip() + f"\n\n{SPRITE_AT}\n.logical $3A8000\n{MOVED}\n"
            text = insert(text, MOVED, f'\t{label} .binary "{name}"')
            backup(inst)
            inst.write_text(text, encoding="utf-8")
    path.write_bytes(packed)
    if plain != path:
        plain.write_bytes(bytes(raw))

def edit_sprite():
    name, cls = current[0], fields["Class"].get()
    try:
        row = definitions(cls, name)[0]
        colors = colors_of(palette_of(name, cls))
        sheet_file(row, False)
    except Exception:
        messagebox.showinfo("Battle sprite", "This class has no battle sprite to edit.")
        return
    second = bool("Mount" in row[6] or "Mounted" in row[7])
    win = window(f"Edit sprite: {cls}")
    side_ = ttk.Frame(win, padding=8)
    side_.pack(side="right", fill="y")
    holder_ = ttk.Frame(win)
    holder_.pack(side="left", fill="both", expand=True)
    canvas_ = tk.Canvas(holder_, width=520, height=560, bg="#444444", highlightthickness=0, cursor="crosshair")
    scrolled(canvas_)
    which, color = tk.BooleanVar(value=False), tk.IntVar(value=1)
    art, history, radios = {}, [], []
    first_colors = colors[:]

    def pixel_at(x, y):
        raw = art["raw"]
        at = (y // 8 * 16 + x // 8) * 32 + y % 8 * 2
        return sum((raw[at + p // 2 * 16 + p % 2] >> (7 - x % 8) & 1) << p for p in range(4))

    def set_pixel(x, y, value):
        raw = art["raw"]
        at = (y // 8 * 16 + x // 8) * 32 + y % 8 * 2
        for p in range(4):
            k, bit = at + p // 2 * 16 + p % 2, 1 << (7 - x % 8)
            raw[k] = raw[k] | bit if value >> p & 1 else raw[k] & ~bit

    def shade(value):
        return colors[value] if value else (90, 90, 90)

    def preview():
        rom, shift, where = rom_data()
        try:
            script, sub = next(r for r in rows(battle / "BattleAnimationScriptData.csv")
                               if r and r[0] == lookup(battle / "BattleAnimationScriptTable.csv", row[5]))[1:3]
            main = bytes(art["raw"]) if not which.get() else graphic("BattleAnimationDynamicSpriteTable.csv", "BattleAnimationDynamicSpriteData.csv", row[6])
            fixed = b""
            if second:
                fixed = bytes(art["raw"]) if which.get() else sheet_file(row, True)[1].with_suffix("").read_bytes()
            img = frame_image(rom, off(where[script]) + shift, off(where[sub]) + shift, main, colors, fixed)
            shown.photo = ImageTk.PhotoImage(img.resize((img.width * 2, img.height * 2), Image.NEAREST))
            shown.config(image=shown.photo)
        except Exception:
            shown.config(image="", text="No preview")

    def load():
        art["label"], art["path"] = sheet_file(row, which.get())
        plain = art["path"].with_suffix("") if art["path"].suffix == ".fe4" else art["path"]
        art["raw"] = bytearray(plain.read_bytes())
        art["loaded"] = bytes(art["raw"])
        history.clear()
        draw()

    def remember():
        history.append((bytearray(art["raw"]), colors[:]))

    def draw():
        for i, radio in enumerate(radios):
            radio.config(bg="#%02x%02x%02x" % shade(i), selectcolor="#%02x%02x%02x" % shade(i))
        canvas_.delete("all")
        rows_ = len(art["raw"]) // 512
        img = Image.new("RGB", (128, rows_ * 8))
        img.putdata([shade(pixel_at(x, y)) for y in range(rows_ * 8) for x in range(128)])
        art["photo"] = ImageTk.PhotoImage(img.resize((512, rows_ * 32), Image.NEAREST))
        canvas_.create_image(0, 0, image=art["photo"], anchor="nw")
        canvas_.config(scrollregion=(0, 0, 512, rows_ * 32))
        preview()

    def paint(event):
        x, y = int(canvas_.canvasx(event.x) // 4), int(canvas_.canvasy(event.y) // 4)
        if 0 <= x < 128 and 0 <= y < len(art["raw"]) // 512 * 8:
            set_pixel(x, y, color.get())
            art["photo"].tk.call(art["photo"], "put", "#%02x%02x%02x" % shade(color.get()), "-to", x * 4, y * 4, x * 4 + 4, y * 4 + 4)

    def pick_color(event):
        x, y = int(canvas_.canvasx(event.x) // 4), int(canvas_.canvasy(event.y) // 4)
        if 0 <= x < 128 and 0 <= y < len(art["raw"]) // 512 * 8:
            color.set(pixel_at(x, y))

    def undo():
        if history:
            art["raw"], colors[:] = history.pop()
            draw()

    canvas_.bind("<Button-1>", lambda e: (remember(), paint(e)))
    canvas_.bind("<B1-Motion>", paint)
    canvas_.bind("<ButtonRelease-1>", lambda e: preview())
    canvas_.bind("<Button-3>", pick_color)
    shown = ttk.Label(side_)
    shown.pack()
    grid = ttk.Frame(side_)
    grid.pack(pady=6)
    for i in range(16):
        radios.append(tk.Radiobutton(grid, variable=color, value=i, indicatoron=False, width=4, text="clear" if not i else "",
                                     bg="#%02x%02x%02x" % shade(i), selectcolor="#%02x%02x%02x" % shade(i), bd=4))
        radios[i].grid(row=i // 4, column=i % 4)
        radios[i].bind("<Double-Button-1>", lambda e, i=i: (color.set(i), replace_color()))
    if second:
        for text, value in (("First sheet (mount)", False), ("Second sheet (rider)", True)):
            ttk.Radiobutton(side_, text=text, variable=which, value=value, command=load).pack(anchor="w")

    def replace_color():
        """Give the selected color a new RGB value; every pixel using it follows."""
        i = color.get()
        if not i:
            messagebox.showinfo("Replace color", "Clear is transparent. Select another color first.", parent=win)
            return
        chosen = colorchooser.askcolor("#%02x%02x%02x" % shade(i), parent=win)[0]
        if chosen:
            remember()
            colors[i] = snap(tuple(int(v) for v in chosen))
            draw()

    def export():
        path = filedialog.asksaveasfilename(parent=win, defaultextension=".png", initialfile=f"{cls}_sprite.png")
        if path:
            img = Image.new("P", (128, len(art["raw"]) // 512 * 8))
            img.putdata([pixel_at(x, y) for y in range(img.height) for x in range(128)])
            img.putpalette([v for i in range(16) for v in shade(i)])
            img.save(path)

    def bring_in():
        path = filedialog.askopenfilename(parent=win, filetypes=[("PNG", "*.png")])
        if not path:
            return
        img = Image.open(path).convert("RGB")
        if img.size != (128, len(art["raw"]) // 512 * 8):
            messagebox.showerror("Import", "Edit a copy of the exported sheet and keep its size.", parent=win)
            return
        remember()
        near = {}
        for y in range(img.height):
            for x in range(128):
                c = img.getpixel((x, y))
                if c not in near:
                    near[c] = min(range(16), key=lambda i: sum((a - b) ** 2 for a, b in zip(c, shade(i))))
                set_pixel(x, y, near[c])
        draw()

    def sharers():
        known = nicks()
        mine = row[7 if which.get() else 6]
        found = [f"{known.get(r[3], r[3]) if r[3] != '$00' else 'every generic'} {r[1]}" for r in
                 rows(battle / "BattleAnimationDefinitions.csv")[1:] if len(r) > 8 and r[7 if which.get() else 6] == mine]
        return list(dict.fromkeys(found))

    def save():
        painted = bytes(art["raw"]) != art["loaded"]
        if painted and not messagebox.askyesno("Shared art", "This sheet is used by: " + ", ".join(sharers()[:12]) +
                                               ".\nThey all change. Save?", parent=win):
            return
        try:
            if colors != first_colors:
                if not new_palette(name, cls, colors, win):
                    return
                first_colors[:] = colors
            if painted:
                save_sheet(art["label"], art["path"], art["raw"])
                art["loaded"] = bytes(art["raw"])
        except Exception as error:
            messagebox.showerror("Not saved", str(error), parent=win)
            return
        cache.clear() if "refresh_faces" not in globals() else refresh_faces()
        show_look()

    for text, command in (("Replace color...", replace_color),
                          ("Undo", undo), ("Export PNG...", export), ("Import PNG...", bring_in), ("Save sprite", save)):
        ttk.Button(side_, text=text, command=command).pack(fill="x", pady=2)
    ttk.Label(side_, wraplength=200, text="Pieces of every pose, not a whole body. The picture above shows the standing pose.").pack(pady=4)
    load()
    return set_pixel, art, save

ttk.Button(look_frame, text="Edit sprite pieces...", command=edit_sprite).pack(fill="x", pady=2)


# ---- Starting stats ----
classes = rows(project / "tables/UNITS/ClassData.csv")
class_stats = {r[0]: dict(zip(classes[0], r)) for r in classes[1:] if r}
totals = ttk.Label(cpage, font=("", 11), padding=(8, 4), wraplength=800)

def show_totals(*_):
    base = class_stats.get(fields["Class"].get())
    parts = []
    for stat in ("HP", "STR", "MAG", "SKL", "SPD", "DEF", "CON", "MOV", "LUK"):
        try:
            own = int(fields["HPOrAutolevel" if stat == "HP" else stat].get())
            from_class = int(base.get(stat, 0))
            parts.append(f"{stat} {own + from_class} ({from_class}+{own})")
        except (ValueError, TypeError, AttributeError):
            pass
    totals.config(text="Starting stats (class + character):  " + "    ".join(parts))

for key in ("Class", "HPOrAutolevel", "STR", "MAG", "SKL", "SPD", "DEF", "CON", "MOV", "LUK"):
    fields[key].trace_add("write", show_totals)
fields["Class"].trace_add("write", lambda *_: root.after_idle(show_look))
totals.pack(side="bottom", fill="x", before=holder)

# ---- New characters ----
def snap(c):
    """Round a colour to what the SNES can show."""
    return tuple((v >> 3) << 3 | v >> 5 for v in c[:3])

def from_picture(path, zoom=1.0, dx=0.5, dy=0.0):
    """Return (face pixel numbers, two mouth frames, 16 colours)."""
    src = Image.open(path).convert("RGBA")
    flat = Image.new("RGBA", src.size, src.getpixel((0, 0))[:3] + (255,))
    flat.alpha_composite(src)
    flat = flat.convert("RGB")
    template = flat.size == (80, 64)
    if not template:
        scale = max(48 / flat.width, 64 / flat.height) * zoom
        flat = flat.resize((max(48, round(flat.width * scale)), max(64, round(flat.height * scale))), Image.LANCZOS)
        left, top = round((flat.width - 48) * dx), round((flat.height - 64) * dy)
        flat = flat.crop((left, top, left + 48, top + 64))
    if template:
        colors = [flat.getpixel((48 + i, 0)) for i in range(16)]
    else:
        q = flat.quantize(16, dither=Image.Dither.NONE)
        pal = q.getpalette()
        order = sorted((i for _, i in q.getcolors()), key=lambda i: i != q.getpixel((0, 0)))
        colors = [tuple(pal[i * 3:i * 3 + 3]) for i in order]
        flat = q.convert("RGB")
    colors = [snap(c) for c in colors] + [(0, 0, 0)] * (16 - len(colors))
    def numbers(box):
        part = flat.crop(box)
        return [[min(range(16), key=lambda i: sum((a - b) ** 2 for a, b in zip(snap(part.getpixel((x, y))), colors[i])))
                 for x in range(part.width)] for y in range(part.height)]
    face_px = numbers((0, 0, 48, 64))
    if template:
        mouths = [numbers((48, 32, 80, 48)), numbers((48, 48, 80, 64))]
    else:
        mouths = [[row[:32] for row in face_px[32:48]] for _ in range(2)]
    return face_px, mouths, colors

def compress(data):
    """Pack with the game's repeat, look-back and literal blocks."""
    out, plain, i = bytearray(), bytearray(), 0
    def flush():
        for at in range(0, len(plain), 64):
            chunk = plain[at:at + 64]
            out.extend(bytes([len(chunk) - 1]) + chunk)
        plain.clear()
    while i < len(data):
        run = 1
        while run < 10 and i + run < len(data) and data[i + run] == data[i]:
            run += 1
        best, back = 0, 0
        for start in range(max(0, i - 1023), i):
            n = 0
            while n < 17 and i + n < len(data) and data[start + n] == data[i + n]:
                n += 1
            if n > best:
                best, back = n, i - start
        if run >= 3 and run - 2 >= best - 2:
            flush()
            out.extend((0xF0 | (run - 3), data[i]))
            i += run
        elif best >= 3:
            flush()
            out.extend((0x80 | (best - 2) << 2 | back >> 8, back & 255))
            i += best
        else:
            plain.append(data[i])
            i += 1
    flush()
    return bytes(out) + b"\xff"

def encode(face_px, mouths, colors):
    """Turn pixel numbers into (graphics file, palette file)."""
    sheet = [[0] * 128 for _ in range(32)]
    for y in range(32):
        sheet[y][0:48] = face_px[y]
        sheet[y][48:96] = face_px[y + 32]
        sheet[y][96:128] = mouths[y // 16][y % 16]
    tiles = bytearray()
    for ty in range(0, 32, 8):
        for tx in range(0, 128, 8):
            for planes in ((0, 1), (2, 3)):
                for line in sheet[ty:ty + 8]:
                    tiles += bytes(sum(((c >> p) & 1) << (7 - x) for x, c in enumerate(line[tx:tx + 8])) for p in planes)
    words = [(r >> 3) | (g >> 3) << 5 | (b >> 3) << 10 for r, g, b in colors]
    return compress(bytes(tiles)), b"".join(w.to_bytes(2, "little") for w in words)

def insert(text, mark, new, last=False):
    at = text.rfind(mark) if last else text.find(mark)
    if at < 0:
        raise ValueError("Could not find " + mark)
    at = text.rfind("\n", 0, at) + 1
    return text[:at] + new + "\n" + text[at:]

MOVED = ".here  ; moved art"

def save_art(pid, graphics, palette):
    """Replace a portrait's art. Nothing else in the ROM may move."""
    label, pal = portraits[pid]
    name = label.replace("g4bppc", "") + ".4bpp.comp"
    sprites = project / "graphics/portraits/sprites"
    art = sprites / name
    colors = sprites / f"PortraitPalette{pal.strip('$').upper()}.bin"
    backup(art)
    size = len(art.with_name(name + ".original").read_bytes())
    inst = project / "graphics/portraits/_PortraitInstaller.asm"
    text = inst.read_text(encoding="utf-8")
    block = text[text.find("* = $5F0000"):] if "* = $5F0000" in text else ""
    if f'"sprites/{name}"' not in block:
        if len(graphics) <= size:
            graphics = graphics.ljust(size, b"\xff")
        else:  # too big for its old spot: leave a same-sized gap and use empty ROM space
            line = re.search(rf'^[ \t]*{label}[ \t]+\.binary[ \t]+"sprites/{re.escape(name)}".*$', text, re.M)
            if not line:
                raise ValueError("This portrait cannot be moved, and the new art is too detailed to fit. "
                                 "Use fewer colors or flatter shading.")
            text = text[:line.start()] + f"\t.fill {size}  ; {label} moved" + text[line.end():]
            if not block:
                text = text.rstrip() + f"\n\n* = $5F0000\n.logical $3E8000\n{MOVED}\n"
            text = insert(text, MOVED, f'\t{label} .binary "sprites/{name}"')
            backup(inst)
            inst.write_text(text, encoding="utf-8")
    backup(colors)
    art.write_bytes(graphics)
    colors.write_bytes(palette)
    refresh_faces()

def repair_portraits():
    """Remove portrait slots from earlier versions: they overwrote game data."""
    table_file = project / "tables/UNITS/PortraitTable.csv"
    saved = table_file.with_name(table_file.name + ".original")
    if len(portraits) <= 249 or not saved.exists():
        return
    before = {r[0]: r[PID] for r in rows(char_file.with_name(char_file.name + ".original"))[1:] if r}
    for n, r in chars.items():
        if r[PID].endswith("CustomPortrait"):
            r[PID] = before.get(n, "LeifPortrait")
    with open(char_file, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(table)
    for path in (table_file, project / "buildfile.asm", project / "graphics/portraits/_PortraitInstaller.asm",
                 project / "text_dialogues/PortraitDefinitions.asm"):
        old = path.with_name(path.name + ".original")
        if old.exists():
            shutil.copy(old, path)
    portraits.clear()
    portraits.update({r[0]: r[1:3] for r in rows(table_file)[1:] if len(r) > 2})
    messagebox.showinfo("Project repaired", "Added portrait slots were removed because they crash the game. "
                        "Those characters have their earlier portraits again; use Edit portrait to replace the art.")

PID = head.index("PortraitID")
repair_portraits()

# art replaced by earlier versions may have changed size where it sits
for pid_, (label_, pal_) in list(portraits.items()):
    art_ = project / "graphics/portraits/sprites" / (label_.replace("g4bppc", "") + ".4bpp.comp")
    saved_ = art_.with_name(art_.name + ".original")
    if saved_.exists() and art_.stat().st_size != saved_.stat().st_size:
        colors_ = project / "graphics/portraits/sprites" / f"PortraitPalette{pal_.strip('$').upper()}.bin"
        try:
            save_art(pid_, art_.read_bytes(), colors_.read_bytes())
        except Exception as error:
            messagebox.showerror("Portrait needs attention", f"{pid_}: {error}")

# The menu font draws wide letters in two halves, so each needs a mark before it
WIDE = {"M": "(", "N": "+", "W": ")", "m": "[", "w": "]"}

def from_menu(text):
    return re.sub(r"\(M|\+N|\)W|\[m|\]w", lambda m: m[0][1], text)

def to_menu(text):
    return "".join(WIDE.get(c, "") + c for c in from_menu(text))

def check_room(extra):
    """Character stats and names have 196 spare bytes before other game data."""
    used = 50 * (len(chars) - 342)  # 48 bytes of stats and a name pointer each
    for text in re.findall(r'menutextUnit(?:New|Rep)\w+Name\s+\.text\s+"(.*?)\\n"',
                           (project / "text_menus/UnitNames.asm").read_text(encoding="utf-8")):
        used += len(text) + 2
    if used + extra > 196:
        raise ValueError(f"There is only room for {max(0, 196 - used)} more bytes of characters and names. "
                         "Replace an existing character with a shorter name, or keep its name.")

def create(ident, shown, model, image):
    if image:
        raise ValueError("The game has no room for extra portraits. Create the character without an image, "
                         "then use Edit portrait on the portrait it borrows, or use Replace character.")
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9]*", ident):
        raise ValueError("The ID must be letters and numbers only, starting with a letter.")
    taken = {n.lower() for n in chars} | {r[0].lower() for r in rows(project / "tables/UNITS/ClassData.csv") if r}
    if ident.lower() in taken:
        raise ValueError("That ID is already a character or class.")
    if not 0 < len(shown) <= 14 or '"' in shown:
        raise ValueError("The in-game name needs 1 to 14 characters, without quotes.")
    check_room(52 + len(to_menu(shown)))
    name_file = project / "text_menus/UnitNames.asm"
    names_asm = name_file.read_text(encoding="utf-8")
    if len(re.findall(r"\.word\s+<>menutextUnit", names_asm)) != len(chars) + 1:
        raise ValueError("The name list and character table are out of step, so nothing was changed.")
    label = f"menutextUnitNew{ident}Name"
    names_asm = insert(names_asm, ".endsection UnitNamePointersSection", f"\t\t.word\t<>{label}")
    written = to_menu(shown)
    padded = written + " " * (len(written) % 2)
    names_asm = insert(names_asm, ".endsection UnitNameTextSection", f'\t\t{label}\n\t\t\t.text "{padded}\\n"\n')
    writes = {name_file: names_asm}
    words = project / "text_menus/textformatter/TextEntries.txt"  # names must be listed to be drawable
    writes[words] = words.read_text(encoding="utf-8").rstrip("\n") + "\n" + written + "\n"
    row = [ident] + chars[model][1:]
    for path, text in writes.items():
        backup(path)
        path.write_text(text, encoding="utf-8")
    keep()
    table.append(row)
    chars[ident] = row
    backup(char_file)
    with open(char_file, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(table)
    copy_looks(model, ident)
    if place_names():
        check_names()
    tree.insert("", "end", iid=ident, text=ident, image=face(pid_of(ident)))
    regroup()
    tree.selection_set(ident)
    tree.see(ident)
    find_speakers()

def new_character():
    win = window("New character")
    ident, shown, image = tk.StringVar(), tk.StringVar(), tk.StringVar()
    model = tk.StringVar(value=current[0] or next(iter(chars)))
    for r, (text, var) in enumerate([("ID (used in code)", ident), ("Name shown in game", shown)]):
        ttk.Label(win, text=text).grid(row=r, column=0, sticky="e", padx=6, pady=4)
        ttk.Entry(win, textvariable=var, width=30).grid(row=r, column=1, padx=6)
    ttk.Label(win, text="Mimic stats of").grid(row=2, column=0, sticky="e", padx=6)
    ttk.Combobox(win, textvariable=model, values=list(chars), state="readonly", width=28).grid(row=2, column=1, pady=4)
    ttk.Label(win, text="The character borrows the mimicked portrait.").grid(row=3, column=0, columnspan=2, pady=4)

    def ok():
        try:
            create(ident.get().strip(), shown.get().strip(), model.get(), image.get())
        except Exception as error:
            messagebox.showerror("Not created", str(error), parent=win)
        else:
            win.destroy()
    ttk.Button(win, text="Create", command=ok).grid(row=5, column=0, columnspan=2, pady=8)

def mimic():
    if not current[0]:
        return
    def copy(source):
        for h, value in zip(head[1:], chars[source][1:]):
            if h != "PortraitID":
                fields[h].set(value)
        keep()
        copy_looks(source, current[0])
        show_look()
    pick(chars, lambda n: face(pid_of(n)), copy)

ttk.Button(right, text="Mimic another character...", command=mimic).grid(row=0, column=4, columnspan=2)
ttk.Button(cbar, text="New character", command=new_character).pack(side="left", padx=(0, 6))

def load_portrait(pid):
    label, pal = portraits[pid]
    sprites = project / "graphics/portraits/sprites"
    raw, _ = rp.decompress((sprites / (label.replace("g4bppc", "") + ".4bpp.comp")).read_bytes(), 0, bytearray())
    data = (sprites / f"PortraitPalette{pal.strip('$').upper()}.bin").read_bytes()
    words = [int.from_bytes(data[i:i + 2], "little") for i in range(0, 32, 2)]
    colors = [snap(((w & 31) << 3, (w >> 5 & 31) << 3, (w >> 10 & 31) << 3)) for w in words]
    def pixel(x, y):
        at = (y // 8 * 16 + x // 8) * 32 + y % 8 * 2
        return sum((raw[at + (p // 2) * 16 + p % 2] >> (7 - x % 8) & 1) << p for p in range(4))
    face_px = [[pixel(x, y) if y < 32 else pixel(x + 48, y - 32) for x in range(48)] for y in range(64)]
    mouths = [[[pixel(x + 96, y + top) for x in range(32)] for y in range(16)] for top in (0, 16)]
    return face_px, mouths, colors

ANGRY = {"Leif": "Leif2Portrait"}  # characters with a separate angry face

def edit_portrait(angry=False):
    name = current[0]
    if not name or (angry and ANGRY.get(name) not in portraits):
        return
    target_pid = lambda: ANGRY[name] if angry else pid_of(name)
    try:
        face_px, mouths, colors = load_portrait(target_pid())
    except Exception as error:
        messagebox.showerror("Cannot open portrait", str(error))
        return
    win = window(("Angry portrait of " if angry else "Portrait of ") + name)
    frame, color, source = tk.IntVar(value=0), tk.IntVar(value=1), [None]
    history, playing = [], [False]
    canvas = tk.Canvas(win, width=384, height=512, highlightthickness=0, cursor="crosshair")
    canvas.pack(side="left", padx=8, pady=8)
    panel = ttk.Frame(win, padding=8)
    panel.pack(side="left", fill="y")

    def picture(which):
        img = Image.new("RGB", (48, 64))
        for y in range(64):
            for x in range(48):
                part = which and x < 32 and 32 <= y < 48
                img.putpixel((x, y), colors[mouths[which - 1][y - 32][x] if part else face_px[y][x]])
        return img

    def draw(which=None):
        which = frame.get() if which is None else which
        canvas.photo = ImageTk.PhotoImage(picture(which).resize((384, 512), Image.NEAREST))
        canvas.delete("all")
        canvas.create_image(0, 0, image=canvas.photo, anchor="nw")
        if which and not playing[0]:
            canvas.create_rectangle(0, 256, 256, 384, outline="yellow", width=2)
        for i, swatch in enumerate(swatches):
            swatch.config(bg="#%02x%02x%02x" % colors[i], relief="sunken" if i == color.get() else "raised",
                          bd=5 if i == color.get() else 2)

    def remember():
        history.append(([r[:] for r in face_px], [[r[:] for r in m] for m in mouths], colors[:]))
        del history[:-40]

    def restore(state):
        face_px[:], mouths[:], colors[:] = state

    def undo():
        if history:
            restore(history.pop())
            draw()

    def paint(event):
        x, y, which = event.x // 8, event.y // 8, frame.get()
        if not (0 <= x < 48 and 0 <= y < 64) or playing[0]:
            return
        if not which:
            face_px[y][x] = color.get()
        elif x < 32 and 32 <= y < 48:
            mouths[which - 1][y - 32][x] = color.get()
        draw()

    def sample(event):
        x, y, which = event.x // 8, event.y // 8, frame.get()
        if 0 <= x < 48 and 0 <= y < 64:
            part = which and x < 32 and 32 <= y < 48
            color.set(mouths[which - 1][y - 32][x] if part else face_px[y][x])
            draw()

    canvas.bind("<Button-1>", lambda e: (remember(), paint(e)))
    canvas.bind("<B1-Motion>", paint)
    canvas.bind("<Button-3>", sample)

    swatches = []
    grid = ttk.Frame(panel)

    def recolor(i):
        chosen = colorchooser.askcolor("#%02x%02x%02x" % colors[i], parent=win)[0]
        if chosen:
            remember()
            colors[i] = snap(tuple(int(v) for v in chosen))
            draw()

    for i in range(16):
        swatch = tk.Button(grid, width=3, command=lambda i=i: (color.set(i), draw()))
        swatch.bind("<Double-Button-1>", lambda e, i=i: recolor(i))
        swatch.grid(row=i // 4, column=i % 4)
        swatches.append(swatch)

    zoom, across, down = tk.DoubleVar(value=1), tk.DoubleVar(value=0.5), tk.DoubleVar(value=0)

    def reframe(_=None):
        if source[0]:
            restore(from_picture(source[0], zoom.get(), across.get(), down.get()))
            draw()

    def import_picture():
        path = filedialog.askopenfilename(parent=win, filetypes=[("Images", "*.png *.bmp *.gif *.jpg")])
        if path:
            remember()
            source[0] = path
            reframe()

    def copy_mouth():
        remember()
        mouths[:] = [[row[:32] for row in face_px[32:48]] for _ in range(2)]
        draw()

    def animate(step=0):
        if playing[0] and win.winfo_exists():
            draw((0, 1, 2, 1)[step % 4])
            win.after(130, animate, step + 1)

    def play():
        playing[0] = not playing[0]
        animate() if playing[0] else draw()

    def save():
        pid = target_pid()
        sharing = [p for p, v in portraits.items() if p != pid and (v[0] == portraits[pid][0] or v[1] == portraits[pid][1])]
        if sharing and not messagebox.askyesno("Shared art", "These also change:\n" + ", ".join(sharing[:10]), parent=win):
            return
        try:
            save_art(pid, *encode(face_px, mouths, colors))
        except Exception as error:
            messagebox.showerror("Not saved", str(error), parent=win)
            return
        cache.clear()
        if not angry:  # the angry face must not become the character's normal one
            fields["PortraitID"].set(pid)
        keep()
        backup(char_file)
        with open(char_file, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerows(table)
        for each in chars:
            tree.item(each, image=face(pid_of(each)))
        big.config(image=face(pid_of(name), 3))
        messagebox.showinfo("Saved", "Portrait saved. Build the ROM to see it.", parent=win)

    ttk.Button(panel, text="Import picture...", command=import_picture).pack(fill="x")
    for text, var, low, high in (("Zoom", zoom, 1, 4), ("Left / right", across, 0, 1), ("Up / down", down, 0, 1)):
        ttk.Label(panel, text=text).pack(anchor="w")
        ttk.Scale(panel, variable=var, from_=low, to=high, command=reframe).pack(fill="x")
    ttk.Label(panel, text="Colors (double-click to change)").pack(anchor="w", pady=(10, 0))
    grid.pack(anchor="w")
    ttk.Label(panel, text="Left-click paints, right-click picks").pack(anchor="w")
    for i, text in enumerate(("Face (mouth closed)", "Mouth frame 1", "Mouth frame 2")):
        ttk.Radiobutton(panel, text=text, variable=frame, value=i, command=draw).pack(anchor="w")
    for text, command in (("Reset mouths from face", copy_mouth), ("Play / stop mouth", play),
                          ("Undo", undo), ("Save portrait", save)):
        ttk.Button(panel, text=text, command=command).pack(fill="x", pady=2)
    draw()
    return save, draw

ttk.Button(right, text="Edit portrait...", command=edit_portrait).grid(row=0, column=2, columnspan=2, sticky="s")

angry_button = ttk.Button(right, text="Edit angry portrait...", command=lambda: edit_portrait(angry=True))

def show_angry(_=None):
    if ANGRY.get(current[0]) in portraits:
        angry_button.grid(row=0, column=4, columnspan=2, sticky="s")
    else:
        angry_button.grid_remove()

tree.bind("<<TreeviewSelect>>", show_angry, add="+")

# ---- Replace a character ----
name_file = project / "text_menus/UnitNames.asm"
POINTER = r"\.word\s+<>(menutextUnit\w+)"

def shown_names():
    text = name_file.read_text(encoding="utf-8")
    words = dict(re.findall(r'(menutextUnit\w+)\s+\.text\s+"(.*?)(?:\\n)?"', text))
    return {n: from_menu(words.get(label, "")).strip() for n, label in zip(chars, re.findall(POINTER, text)[1:])}

def nicks():
    """Map each ID to its in-game name, adding the ID only when several share a name."""
    shown = shown_names()
    seen = list(shown.values())
    return {n: n if not v else v if seen.count(v) == 1 or v == n else f"{v} ({n})" for n, v in shown.items()}

def label_row(name):
    shown = shown_names().get(name, "")
    tree.item(name, text=name if shown in ("", name) else f"{shown}  ({name})")

def replace_character(target, shown, model, image, angry=""):
    if shown and (len(shown) > 14 or '"' in shown):
        raise ValueError("The in-game name can be up to 14 characters, without quotes.")
    writes = {}
    if shown and shown != shown_names().get(target):
        check_room(len(to_menu(shown)) + 3)
    else:
        shown = ""
    if shown:
        text = name_file.read_text(encoding="utf-8")
        place = list(re.finditer(POINTER, text))
        if len(place) != len(chars) + 1:
            raise ValueError("The name list and character table are out of step, so nothing was changed.")
        spot = place[list(chars).index(target) + 1]
        label = f"menutextUnitRep{target}Name"
        written = to_menu(shown)
        line = f'\t\t{label}\n\t\t\t.text "{written + " " * (len(written) % 2)}\\n"'
        text = text[:spot.start(1)] + label + text[spot.end(1):]
        existing = re.compile(rf'\t\t{label}\n\t\t\t\.text ".*"')
        if existing.search(text):
            text = existing.sub(lambda m: line, text)
        else:
            text = insert(text, ".endsection UnitNameTextSection", line + "\n")
        writes[name_file] = text
        words = project / "text_menus/textformatter/TextEntries.txt"
        writes[words] = words.read_text(encoding="utf-8").rstrip("\n") + "\n" + written + "\n"
    if image:
        save_art(pid_of(target), *encode(*from_picture(image)))
    if angry:
        save_art(ANGRY[target], *encode(*from_picture(angry)))
    for path, content in writes.items():
        backup(path)
        path.write_text(content, encoding="utf-8")
    keep()
    if model and model != target:
        col = head.index("PortraitID")
        for i in range(1, len(head)):
            if i != col:
                chars[target][i] = chars[model][i]
        if current[0] == target:
            for h, value in zip(head[1:], chars[target][1:]):
                fields[h].set(value)
    if model:
        copy_looks(model, target)
    backup(char_file)
    with open(char_file, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(table)
    cache.clear()
    for each in chars:
        tree.item(each, image=face(pid_of(each)))
    if shown and place_names():
        check_names()
    label_row(target)
    tree.selection_set(target)
    tree.see(target)
    show()

def replace_dialog(target):
    win = window("Replace " + target)
    shown, image = tk.StringVar(value=shown_names().get(target, target)), tk.StringVar()
    model = tk.StringVar(value=target)
    ttk.Label(win, image=face(pid_of(target), 2)).grid(row=0, column=0, columnspan=2, pady=6)
    ttk.Label(win, text="New in-game name").grid(row=1, column=0, sticky="e", padx=6)
    ttk.Entry(win, textvariable=shown, width=30).grid(row=1, column=1, padx=6)
    ttk.Label(win, text="Take stats from").grid(row=2, column=0, sticky="e", padx=6)
    ttk.Combobox(win, textvariable=model, values=list(chars), state="readonly", width=28).grid(row=2, column=1, pady=4)
    ttk.Button(win, text="Choose new portrait image...", command=lambda: image.set(filedialog.askopenfilename(
        parent=win, filetypes=[("Images", "*.png *.bmp *.gif *.jpg")]) or image.get())).grid(row=3, column=0, padx=6)
    ttk.Label(win, textvariable=image, wraplength=250).grid(row=3, column=1)

    angry = tk.StringVar()
    if ANGRY.get(target) in portraits:
        ttk.Button(win, text="Choose new angry image...", image=face(ANGRY[target]), compound="left",
                   command=lambda: angry.set(filedialog.askopenfilename(parent=win, filetypes=[
                       ("Images", "*.png *.bmp *.gif *.jpg")]) or angry.get())).grid(row=4, column=0, padx=6, pady=4)
        ttk.Label(win, textvariable=angry, wraplength=250).grid(row=4, column=1)

    def ok():
        changed_ = ([pid_of(target)] if image.get() else []) + ([ANGRY[target]] if angry.get() else [])
        sharing = list(dict.fromkeys(p for pid in changed_ if pid in portraits for p, v in portraits.items()
                                     if p not in changed_ and (v[0] == portraits[pid][0] or v[1] == portraits[pid][1])))
        if sharing and not messagebox.askyesno("Shared art",
                "These portraits share art or colors and will change too:\n" + ", ".join(sharing[:10]) + "\nContinue?", parent=win):
            return
        try:
            replace_character(target, shown.get().strip(), model.get(), image.get(), angry.get())
        except Exception as error:
            messagebox.showerror("Not replaced", str(error), parent=win)
        else:
            win.destroy()
    ttk.Button(win, text="Replace", command=ok).grid(row=5, column=0, columnspan=2, pady=8)

# The map pop-up only draws the first 320 letter tiles. The font builder hands tiles out in the order
# words are listed, so names added here go at the start of the name list.
MAP_TILES = 320
BLOCK = ("//FE5 Studio names", "//FE5 Studio names end")
formatter = project / "text_menus/textformatter"

def place_names():
    """Returns True if the word list changed."""
    path = formatter / "TextEntries.txt"
    custom = [m.rstrip() for m in re.findall(r'menutextUnit(?:New|Rep)\w+Name\s+\.text\s+"(.*?)\\n"',
                                             name_file.read_text(encoding="utf-8"))]
    listed = path.read_text(encoding="utf-8").split("\n")
    old = listed[:]
    if BLOCK[0] in listed and BLOCK[1] in listed:
        del listed[listed.index(BLOCK[0]):listed.index(BLOCK[1]) + 1]
    at = next((i for i, l in enumerate(listed) if l.startswith("//NAMES")), None)
    if at is None or not custom:
        return False
    listed[at + 1:at + 1] = [BLOCK[0], *dict.fromkeys(custom), BLOCK[1]]
    if listed == old:
        return False
    backup(path)
    path.write_text("\n".join(listed), encoding="utf-8")
    return True

def cut_off(word_list):
    """Unit names that would lose letters in the map pop-up, using the project's own font builder."""
    import runpy
    sys.path.insert(0, str(formatter))
    try:
        tool = runpy.run_path(str(formatter / "MenuTextFormatter.py"), run_name="fe5studio")
    finally:
        sys.path.remove(str(formatter))
    base = Image.open(formatter / "Vanilla.png")
    if base.mode != "P":
        base = tool["convert_image"](base, (120, 40))
    used, table_, at = tool["process_base_files"](base, (formatter / "FixedLayout.txt").read_text(encoding="utf-8").splitlines(), "layout")
    _, table_, _ = tool["process_text_entries"](base, Image.open(formatter / "Font.png"),
        (formatter / "Font.txt").read_text(encoding="utf-8"), word_list.read_text(encoding="utf-8").splitlines(), used, table_, at)
    tile = {v[0].strip('"'): max(tool["c2i"](t[0], base) for t in v[1:]) for v in table_.values()}
    found = set()
    for word in re.findall(r'\.text\s+"(.*?)(?:\\n)?"', name_file.read_text(encoding="utf-8")):
        word = word.rstrip()
        word += " " * (len(word) % 2)
        if any(tile.get(word[i:i + 2], 0) >= MAP_TILES for i in range(0, len(word), 2)):
            found.add(from_menu(word).strip())
    return found

def check_names():
    """Warn about names this editor's changes would cut off on the map."""
    path = formatter / "TextEntries.txt"
    before = path.with_name(path.name + ".original")
    try:
        new = cut_off(path) - (cut_off(before) if before.exists() else set())
    except (Exception, SystemExit) as error:
        messagebox.showwarning("Names not checked", f"The font could not be checked: {error}")
        return
    if new:
        messagebox.showwarning("Cut off on the map", "These names will lose letters in the map pop-up: " +
                               ", ".join(sorted(new)) + ".\nTry a shorter or different spelling for your new names.")

def repair_names():
    text = name_file.read_text(encoding="utf-8")
    fixed, skipped = [], []
    for m in list(re.finditer(r'(menutextUnit(?:New|Rep)\w+Name\s+\.text\s+")(.*?)(\\n")', text)):
        old = m[2].rstrip(" ")
        new = to_menu(old)
        if new == old:
            continue
        padded = new + " " * (len(new) % 2)
        try:
            check_room(len(padded) - len(m[2]))
        except ValueError:
            skipped.append(from_menu(old))
            continue
        text = text.replace(m[0], m[1] + padded + m[3])
        backup(name_file)
        name_file.write_text(text, encoding="utf-8")  # so the next room check counts it
        fixed.append(new)
    if fixed:
        words = project / "text_menus/textformatter/TextEntries.txt"
        backup(words)
        words.write_text(words.read_text(encoding="utf-8").rstrip("\n") + "\n" + "\n".join(fixed) + "\n", encoding="utf-8")
        messagebox.showinfo("Names repaired", "Fixed cut-off wide letters in: " + ", ".join(map(from_menu, fixed)) +
                            ".\nBuild the ROM again to see it.")
    if skipped:
        messagebox.showwarning("Names not repaired", "There is no room to fix: " + ", ".join(skipped) +
                               ".\nUse Replace character to give a shorter name.")

repair_names()
if place_names():
    messagebox.showinfo("Names updated", "Your added names were moved where the map pop-up can draw them.\n"
                        "Build the ROM again to see it.")
    check_names()
for each in chars:
    label_row(each)
ttk.Button(cbar, text="Replace character",
           command=lambda: pick(chars, lambda n: face(pid_of(n)), replace_dialog)).pack(side="left", padx=(0, 6))

# ---- Events ----
# ---- Character groups ----
GROUPS = ["Player characters", "NPCs", "Unique enemies", "Generic enemies", "Dialogue only", "Unused"]

def default_groups():
    sides = {}
    for path in (project / "events").glob("Chapter*.event"):
        for who, side_ in re.findall(r"^\s*UNIT\s+(\w+),\s*(\w+)", path.read_text(encoding="utf-8"), re.M):
            sides.setdefault(who, set()).add(side_)
    shown, order = shown_names(), list(chars)
    count = list(shown.values())
    cast = order.index("Raydrik") if "Raydrik" in order else 0
    result = {}
    for i, n in enumerate(order):
        seen = sides.get(n, set())
        if re.search("Dialogue|Portrait", n):
            group = "Dialogue only"
        elif "Player" in seen or i < cast and n not in ("Dalsin", "Conomor", "CedChp23") or i >= 342:
            group = "Player characters"
        elif "Enemy" in seen:
            group = "Generic enemies" if count.count(shown.get(n)) > 1 or n[-1].isdigit() else "Unique enemies"
        else:
            group = "NPCs" if "NPC" in seen else "Unused"
        result[n] = group
    return result

# older versions let the mouse wheel over the Group box move a character by accident
if not cfg.get("lord_group_fixed"):
    if cfg.get("groups", {}).get("Leif") == "NPCs":
        del cfg["groups"]["Leif"]
    cfg["lord_group_fixed"] = True
    CONFIG.write_text(json.dumps(cfg))

def regroup():
    result = default_groups()
    result.update({k: v for k, v in cfg.get("groups", {}).items() if k in result})
    for group in GROUPS:
        iid = "group:" + group
        if not tree.exists(iid):
            tree.insert("", "end", iid=iid, open=group == GROUPS[0], tags="header")
    for n in chars:
        tree.move(n, "group:" + result[n], "end")
    for group in GROUPS:
        tree.item("group:" + group, text=f"{group} ({len(tree.get_children('group:' + group))})")

group_var = tk.StringVar()
group_box = ttk.Combobox(cbar, textvariable=group_var, values=GROUPS, state="readonly", width=18)

def set_group(name, group):
    """Put a character in a group by hand, or back in its automatic one (group None)."""
    if group:
        cfg.setdefault("groups", {})[name] = group
    else:
        cfg.get("groups", {}).pop(name, None)
    CONFIG.write_text(json.dumps(cfg))
    regroup()
    tree.see(name)
    group_var.set(tree.item(tree.parent(name), "text").rsplit(" (", 1)[0])
    if "who_box_" in globals():
        who_box_.config(values=names_of_type())

def move_group(_=None):
    if current[0] and group_var.get() in GROUPS:
        set_group(current[0], group_var.get())

def group_menu(event):
    name = tree.identify_row(event.y)
    if not name or name.startswith("group:"):
        return
    tree.selection_set(name)
    now = tree.parent(name)[len("group:"):]
    menu = tk.Menu(tree, tearoff=False)
    menu.add_command(label="Move to group:", state="disabled")
    for group in GROUPS:
        menu.add_command(label=("\u2713 " if group == now else "    ") + group,
                         command=lambda g=group: set_group(name, g))
    menu.add_separator()
    menu.add_command(label="    Back to automatic", command=lambda: set_group(name, None))
    menu.tk_popup(event.x_root, event.y_root)

for button in ([2, 3] if root.tk.call("tk", "windowingsystem") == "aqua" else [3]):
    tree.bind(f"<Button-{button}>", group_menu)
for wheel in ("<MouseWheel>", "<Button-4>", "<Button-5>"):  # scrolling must never regroup anyone
    group_box.bind(wheel, lambda e: "break")

ttk.Label(cbar, text="  Move to group").pack(side="left", padx=4)
group_box.pack(side="left")
ttk.Label(cbar, text="(or right-click a character)").pack(side="left", padx=4)
group_box.bind("<<ComboboxSelected>>", move_group, add="+")
tree.bind("<<TreeviewSelect>>", lambda e: current[0] and group_var.set(tree.item(tree.parent(current[0]), "text").rsplit(" (", 1)[0]), add="+")
regroup()

epage = ttk.Frame(tabs, padding=8)
tabs.add(epage, text="Chapters")
files = sorted((project / "events").glob("Chapter*.event"))

def chapter_title(path):
    label = "dialogue" + path.stem + "Title"
    for d in (project / "text_dialogues").glob("*.asm"):
        m = re.search(label + r'\s*\n\s*\.text "((?:[^"\n]|"")*)"', d.read_text(encoding="utf-8"))
        if m:
            return m[1].replace('""', '"')
    return path.stem.replace("Chapter", "Chapter ")

left = ttk.Frame(epage)
left.pack(side="left", fill="y", padx=(0, 8))
chapter_list = tk.Listbox(left, width=32, exportselection=False, activestyle="none")
scrolled(chapter_list)
for path in files:
    chapter_list.insert("end", chapter_title(path))
area = ttk.Frame(epage)
area.pack(side="left", fill="both", expand=True)
name_bar = ttk.Frame(area)
name_bar.pack(fill="x", pady=(0, 6))
ttk.Label(name_bar, text="Chapter name").pack(side="left")
chapter_name = tk.StringVar()
name_entry = ttk.Entry(name_bar, textvariable=chapter_name, font=("", 13))
name_entry.pack(side="left", fill="x", expand=True, padx=6)

def title_pattern(path):
    return re.compile("(dialogue" + path.stem + r'Title\s*\n\s*\.text ")((?:[^"\n]|"")*)(")')

def rename_chapter(_=None):
    n = chapter[0]
    new = chapter_name.get().strip()
    if n is None or new == chapter_title(files[n]):
        return
    if not 0 < len(new) <= 37:
        messagebox.showerror("Chapter name", "Use 1 to 37 characters, the length of the longest original.")
        return
    pattern = title_pattern(files[n])
    for d in (project / "text_dialogues").glob("*.asm"):
        text = d.read_text(encoding="utf-8")
        if pattern.search(text):
            backup(d)
            safe = new.replace('"', '""')
            d.write_text(pattern.sub(lambda m: m[1] + safe + m[3], text), encoding="utf-8")
            chapter_list.delete(n)
            chapter_list.insert(n, new)
            chapter_list.selection_set(n)
            if d == dialogue_file():
                load_dialogue()
            return
    messagebox.showerror("Chapter name", "This chapter has no name entry to change.")

name_entry.bind("<Return>", rename_chapter)
ttk.Button(name_bar, text="Rename", command=rename_chapter).pack(side="left")
subtabs = ttk.Notebook(area)
subtabs.pack(fill="both", expand=True)
pages = {}
for text in ("Units", "Events", "Dialogue"):
    pages[text] = ttk.Frame(subtabs, padding=6)
    subtabs.add(pages[text], text=text)
panel = ttk.Frame(area)  # shared by Units and Events
block_box = ttk.Combobox(panel, state="readonly", width=40)
block_box.pack(anchor="w", pady=4)
side = ttk.Frame(panel, padding=(8, 0))
side.pack(side="right", fill="y")
middle = ttk.Frame(panel)
middle.pack(side="left", fill="both", expand=True)
steps = tk.Listbox(middle, font=("Consolas", 11), exportselection=False, selectmode="extended")
scrolled(steps)
lists += [chapter_list, steps]
chapter, dirty = [None], {"events": False, "dialogue": False}
names = cfg.setdefault("names", {})
lines, blocks, span = [], {}, [0, 0]

UNIT = r"UNIT\s+(\w+),\s*(\w+),\s*\[(\d+),\s*(\d+)\],\s*\[(\d+),\s*(\d+)\],\s*(\w+),\s*\[(.*?)\],\s*(\d+)\s*(.*)"
items = [r[0] for r in rows(project / "tables/ITEMS/ItemData.csv")[1:] if r and r[0]]
titles = {}
item_rows = rows(project / "tables/ITEMS/ItemData.csv")
item_info = {r[0]: dict(zip(item_rows[0], r)) for r in item_rows[1:] if r and r[0]}
WEAPONS = ("Sword", "Lance", "Axe", "Bow", "Staff", "Fire", "Thunder", "Wind", "Light", "Dark")

def rank_level(text):
    m = re.match(r"Rank([A-E])", text or "")
    return "EDCBA".index(m[1]) + 1 if m else 0

def rank_points(text):
    """Weapon experience for "RankE", "RankD+10", "40" or "None"; each rank is 50 points."""
    m = re.match(r"(?:Rank([A-E]))?\+?(\d*)$", (text or "").strip())
    if not m:
        return 0
    return (1 + 50 * "EDCBA".index(m[1]) if m[1] else 0) + int(m[2] or 0)

def ranks_of(char):
    """Ranks as the game works them out: the class decides which types can be used at all,
    and the character's own experience is added to the class's."""
    base = class_stats.get(char.get("Class"), {})
    have = {}
    for t in WEAPONS:
        start = rank_points(base.get(t + "Rank"))
        total = start + rank_points(char.get(t + "Rank")) if start else 0
        have[t] = min(5, (total + 49) // 50)
    return have

def can_use(item, have):
    info_ = item_info.get(item, {})
    need = rank_level(info_.get("WeaponRank"))  # personal weapon locks count as usable
    kinds = [k for k in (info_.get("Type", "")[4:], info_.get("AlternateType", "")[4:]) if k in have]
    return not need or not kinds or any(have[k] >= need for k in kinds)

def match_item(item, have):
    """The item itself, or a weapon this unit can use that is no stronger in rank; "" if none."""
    if can_use(item, have):
        return item
    info_ = item_info[item]
    own = info_["Type"][4:]
    for kind in [own] + sorted(have, key=have.get, reverse=True):
        cap = min(have.get(kind, 0), rank_level(info_["WeaponRank"]))
        fits = [n for n, i in item_info.items() if i["Type"] == "Type" + kind
                and 0 < rank_level(i["WeaponRank"]) <= cap and i["Cost"] != "0"]
        if fits:
            return max(fits, key=lambda n: rank_level(item_info[n]["WeaponRank"]))
    return ""

def equips(item, have):
    """Is this a weapon or staff that the unit can hold ready?"""
    info_ = item_info.get(item, {})
    kinds = (info_.get("Type", "")[4:], info_.get("AlternateType", "")[4:])
    return can_use(item, have) and any(have.get(k) for k in kinds)

def starting_items(item, have):
    """Items for a new unit, with a weapon it can use first so that it starts equipped."""
    chosen = match_item(item, have) if item in item_info else item
    if equips(chosen, have):
        return [chosen]
    weapon = ""
    for kind in sorted(have, key=have.get, reverse=True):  # its best type, then the basic weapon
        fits = [n for n, i in item_info.items() if i["Type"] == "Type" + kind and 0 < rank_level(i["WeaponRank"]) <= have[kind]]
        if fits:
            weapon = min(fits, key=lambda n: (item_info[n]["Cost"] == "0", rank_level(item_info[n]["WeaponRank"])))
            break
    return [v for v in (weapon, chosen) if v]

own_names_file = project / "fe5studio_names.json"
try:
    own_names = json.loads(own_names_file.read_text(encoding="utf-8"))
except (OSError, ValueError):
    own_names = {}

def own_name(label):
    """The name you gave this event or conversation in the current chapter, or None."""
    return own_names.get(f"{files[chapter[0]].stem}/{label}")

def keep_own_names():
    own_names_file.write_text(json.dumps(own_names, indent=1, ensure_ascii=False), encoding="utf-8")

def forget_names(prefix=""):
    """Drop names whose events were removed, so a later event cannot inherit them."""
    gone = [k for k in own_names if k.startswith(prefix)]
    for k in gone:
        del own_names[k]
    if gone:
        keep_own_names()

def title(label, kind):
    if own_name(label):
        return f"{kind}: {own_name(label)}"
    return f"{kind}: " + re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", label.strip("_"))

def pretty(line):
    known = nicks()
    u = re.match(UNIT, line.strip())
    if u:
        return f"{known.get(u[1], u[1])}  |  {u[2]}  |  level {u[9]}  |  tile {u[5]},{u[6]}  |  {u[8] or 'no items'}"
    if line.strip() == "UNIT":
        return ""
    m = re.match(r"\s*(SET_MUSIC|PLAY_SOUND_FORCED)\s+(\$\w+)", line)
    if m:
        kind = "Music" if m[1] == "SET_MUSIC" else "Sound"
        return f"{kind}: {names.get(m[1] + m[2], 'unnamed ' + m[2])}"
    if m := re.match(r"\s*DIALOGUE (\w+)", line):
        for key, at in talks.items():
            if words[at].strip() == m[1]:
                return f"Say: {own_name(m[1])}" if own_name(m[1]) else f'Say: "{first_words(key)[:44]}"'
    return re.sub(r"(?<![\w.])[A-Z]\w*", lambda w: known.get(w[0], w[0]), line.strip())

def target_of(line):
    """What a step links to: ("units", group), ("talk", menu entry) or None."""
    text = line.split(";")[0]
    group = re.search(r"(?:Data\.|LOAD_GROUP )(_\w+|ExtraGroup\w+)", text)
    if group and group[1] in blocks and lines[blocks[group[1]][1]].strip().startswith("UNIT"):
        return "units", group[1]
    for label in re.findall(r"\bdialogue\w+", text):
        for key, at in talks.items():
            if words[at].strip() == label:
                return "talk", key
    return None

def refresh(select=None):
    steps.delete(0, "end")
    for line in lines[span[0]:span[1]]:
        steps.insert("end", pretty(line))
        if target_of(line):
            steps.itemconfig("end", fg="#6cb6ff" if cfg.get("dark", True) else "#0b57d0")
    if select is not None:
        steps.selection_set(select)
        steps.see(select)

def scan():
    blocks.clear()
    start = None
    for i, line in enumerate(lines):
        m = re.match(r"\s*(_\w+|ExtraGroup\w+|PlaceEvent\w+)\s*(;.*)?$", line)
        if m:
            start, label = i + 1, m[1]
        elif start and re.match(r"\s*(END\d\b|UNIT\s*(;.*)?$)", line):
            blocks[label] = [start, i]
            start = None

def show_blocks(keep_name=None):
    units = subtabs.index("current") == 0
    titles.clear()
    for name, (a, b) in blocks.items():
        if lines[b].strip().startswith("UNIT") == units:
            titles[title(name, "Units" if units else "Scene")] = name
    order = sorted(titles, key=lambda t: not units and "Opening" not in titles[t])
    block_box.config(values=order)
    chosen = next((t for t, n in titles.items() if n == keep_name), order[0] if order else "")
    block_box.set(chosen)
    load_block()

def load_block(_=None):
    name = titles.get(block_box.get())
    span[:] = blocks[name] if name else [0, 0]
    refresh()

def load_chapter(n):
    chapter[0] = n
    chapter_name.set(chapter_title(files[n]))
    lines[:] = with_extra(files[n].read_text(encoding="utf-8").split("\n"), "Units")
    dirty.update(events=False, dialogue=False)
    scan()
    load_dialogue()
    show_tab()

def choose_chapter(_=None):
    if not chapter_list.curselection():
        return
    n = chapter_list.curselection()[0]
    if n == chapter[0]:
        return
    if any(dirty.values()):
        answer = messagebox.askyesnocancel("Unsaved changes", "Save this chapter first?")
        if answer is None:
            chapter_list.selection_clear(0, "end")
            chapter_list.selection_set(chapter[0])
            return
        if answer:
            if dirty["events"]:
                save_events()
            if dirty["dialogue"]:
                save_dialogue()
    load_chapter(n)

wanted = [None]

def show_tab(_=None):
    current_tab = subtabs.index("current")
    panel.pack_forget()
    if current_tab < 2:
        panel.pack(in_=pages["Units" if current_tab == 0 else "Events"], fill="both", expand=True)
        panel.lift()
        group_bar.pack_forget()
        palette_frame.pack_forget()
        if current_tab == 0:
            flow_box.pack_forget()
            if not block_box.winfo_manager():
                block_box.pack(anchor="w", pady=4, before=side)
            group_bar.pack(anchor="w", before=block_box)
        else:
            block_box.pack_forget()
            flow_box.pack(side="left", fill="y", before=side)
            palette_frame.pack(in_=flow_box, fill="x")
            palette_frame.lift()
        show_blocks(wanted[0])
        wanted[0] = None
        if current_tab == 1:
            draw_flow()
    elif current_tab == 2:
        find_speakers()
    elif current_tab == 3:
        group_pick.set("")
        draw_chapter_map()

# ---- Dialogue ----
TEXT = re.compile(r'\s*\.text "(.*)"')
SLOT = re.compile(r"\s*\.byte (Left|Right)_[Ss]lot\b")
LOAD = re.compile(r"\s*\.word LoadPortrait\s*(;.*)?$")
CLEAR = re.compile(r"\s*\.word ClearPortrait\s*(;.*)?$")
WHO = re.compile(r"\s*\.word (\w+_(?:portrait|potrait)\w*)")
SCROLL = re.compile(r"\s*\.byte ScrollText\b")

def seat(line, st):
    """Follow which side is talking and who is seated there. A box keeps its text position
    when its portrait changes, so reusing it still needs a scroll."""
    if m := SLOT.match(line):
        st["slot"] = m[1]
    elif CLEAR.match(line):
        st["who"].pop(st["slot"], None)
    elif m := WHO.match(line):
        st["who"][st["slot"]] = m[1]

def parse(body):
    """Split a conversation into blocks, one per text box."""
    blocks_, part = [], []
    for line in body:
        part.append(line)
        if re.match(r"\s*\.byte WaitForA\b", line):
            blocks_.append({"lines": part})
            part = []
    blocks_.append({"lines": part})
    st = {"slot": "Left", "who": {}, "said": set()}
    for b in blocks_:
        for line in b["lines"]:
            if TEXT.match(line) and "slot" not in b:
                b.update(slot=st["slot"], who=st["who"].get(st["slot"]), said=st["slot"] in st["said"])
            seat(line, st)
        if "slot" in b:
            st["said"].add(b["slot"])
    return blocks_

STOCK = set()  # original boxes that rightly have no scroll command

def quirks(all_lines):
    found, start = set(), None
    for i, line in enumerate(all_lines):
        if re.match(r"dialogue\w+\s*$", line):
            start = i + 1
        elif start and re.match(r"\s*\.byte EndText\b", line):
            for b in parse(all_lines[start:i + 1]):
                if "slot" in b and b["said"]:
                    first = next(k for k, x in enumerate(b["lines"]) if TEXT.match(x))
                    if not any(SCROLL.match(x) or re.match(r"\s*\.byte NewLine\b", x) for x in b["lines"][:first]):
                        found.add(b["lines"][first].strip())
            start = None
    return found

def assemble(blocks_):
    """Join blocks, adding only the commands that an edit made necessary."""
    st = {"slot": "Left", "who": {}, "said": set()}
    out = []
    for b in blocks_:
        lines_ = b["lines"]
        anchor = None
        if "slot" in b:  # just before the text and its scroll or font commands
            anchor = next(i for i, x in enumerate(lines_) if TEXT.match(x))
            while anchor and (SCROLL.match(lines_[anchor - 1]) or ".byte $09" in lines_[anchor - 1]):
                anchor -= 1
        for i, line in enumerate(lines_):
            if i == anchor:
                side_, who = b["slot"], b["who"]
                add = []
                if who and st["who"].get(side_) != who:
                    add = [f"\t.byte {side_}_Slot"] + (["\t.word ClearPortrait", "\t.word RetractBox"] if side_ in st["who"] else [])
                    add += ["\t.word LoadPortrait", f"\t.word {who}"]
                elif st["slot"] != side_:
                    add = [f"\t.byte {side_}_Slot"]
                for new in add:
                    seat(new, st)
                    out.append(new)
                said = side_ in st["said"]
                first = next(k for k, x in enumerate(lines_) if TEXT.match(x))
                advances = any(SCROLL.match(x) or re.match(r"\s*\.byte NewLine\b", x) for x in lines_[:first])
                if said and not advances and lines_[first].strip() not in STOCK:  # without this the text prints over the last box
                    lines_.insert(i, "\t.byte ScrollText")
                elif not said and b["said"]:
                    lines_[i:] = [x for x in lines_[i:] if not SCROLL.match(x)]
                b["said"] = said
                line = lines_[i]
            seat(line, st)
            out.append(line)
        if "slot" in b:
            st["said"].add(b["slot"])
    return out

def text_of(b):
    return "\n".join(m[1].replace('""', '"') for x in b["lines"] if (m := TEXT.match(x)))

def pages_of(text, width=48):
    lines_ = [w for part in text.split("\n") if part.strip() for w in textwrap.wrap(part, width)]
    return [lines_[i:i + 3] for i in range(0, len(lines_), 3)]

def text_lines(page):
    out = []
    for n, line in enumerate(page):
        if n:
            out.append("\t.byte NewLine")
        safe = line.replace('"', '""')
        out.append(f'\t.text "{safe}"')
    return out

def new_block(slot, who, page):
    return {"lines": text_lines(page) + ["\t.byte WaitForA", ""], "slot": slot, "who": who, "said": False}

def set_message(blocks_, n, slot, who, text):
    """Change one box. Text too long for it flows into extra boxes."""
    b, pages = blocks_[n], pages_of(text)
    if not pages:
        raise ValueError("Type some words, or use Delete.")
    lines_ = b["lines"]
    if (slot, who) != (b["slot"], b["who"]):
        lines_ = [x for x in lines_ if not (SLOT.match(x) or LOAD.match(x) or CLEAR.match(x) or WHO.match(x))]
        b.update(slot=slot, who=who)
    if text != text_of(b):
        spots = [i for i, x in enumerate(lines_) if TEXT.match(x)]
        inside = [x for x in lines_[spots[0]:spots[-1] + 1] if not TEXT.match(x) and "NewLine" not in x]
        lines_ = lines_[:spots[0]] + text_lines(pages[0]) + inside + lines_[spots[-1] + 1:]
        blocks_[n + 1:n + 1] = [new_block(slot, who, p) for p in pages[1:]]
    b["lines"] = lines_

def delete_message(blocks_, n):
    drop = (TEXT, SCROLL, SLOT, LOAD, CLEAR, WHO)
    kept = [x for x in blocks_[n]["lines"] if not any(r.match(x) for r in drop)
            and not any(word in x for word in ("NewLine", "WaitForA", ".word RetractBox"))]
    del blocks_[n]
    blocks_[n]["lines"] = kept + blocks_[n]["lines"]

def tidy(body):
    """Drop portraits that are swapped out again before anyone says anything."""
    slot, slots = "Left", []
    for x in body:
        if m := SLOT.match(x):
            slot = m[1]
        slots.append(slot)
    gone = set()
    for i, x in enumerate(body):
        if not LOAD.match(x) or i + 1 >= len(body) or not WHO.match(body[i + 1]):
            continue
        for k in range(i + 2, len(body)):
            if TEXT.match(body[k]):
                break
            if slots[k] == slots[i] and (LOAD.match(body[k]) or CLEAR.match(body[k])):
                gone.update((i, i + 1))
                break
        else:
            gone.update((i, i + 1))
    seated, out, emptied = set(), [], False
    for i, x in enumerate(body):
        if i in gone or (emptied and ".word RetractBox" in x):
            continue
        emptied = bool(CLEAR.match(x)) and slots[i] not in seated
        if emptied:
            continue
        if CLEAR.match(x):
            seated.discard(slots[i])
        if WHO.match(x):
            seated.add(slots[i])
        out.append(x)
    return out

# ---- Who is on screen ----
def prefix_of(b):
    at = next(i for i, x in enumerate(b["lines"]) if TEXT.match(x))
    while at and (SCROLL.match(b["lines"][at - 1]) or ".byte $09" in b["lines"][at - 1]):
        at -= 1
    return at

def stage_before(n):
    """Walk the conversation up to box n: who sits where, and what each side last said."""
    st = {"slot": "Left", "who": {}, "said": set()}
    said = {}
    for k, b in enumerate(convo[:n + 1]):
        before = dict(st["who"])
        for x in b["lines"]:
            seat(x, st)
            for side_ in list(said):
                if st["who"].get(side_) != said[side_][1]:
                    del said[side_]
        if "slot" in b:
            st["said"].add(b["slot"])
            said[b["slot"]] = (text_of(b), st["who"].get(b["slot"]))
    return before, st["who"], said

def stage_of(n):
    """(clear left first, clear right first, newcomer on the other side) for box n."""
    before, now, _ = stage_before(n)
    b = convo[n]
    cleared, slot = set(), stage_before(n - 1)[1] if n else {}
    st = {"slot": "Left", "who": {}, "said": set()}
    for earlier in convo[:n]:
        for x in earlier["lines"]:
            seat(x, st)
    for x in b["lines"][:prefix_of(b)]:
        if CLEAR.match(x):
            cleared.add(st["slot"])
        seat(x, st)
    other = "Right" if b["slot"] == "Left" else "Left"
    joins = now.get(other) if now.get(other) != before.get(other) else None
    gone = {s_ for s_ in cleared if s_ in before}
    return "Left" in gone, "Right" in gone, joins

def set_stage(n, clear_left, clear_right, joins):
    if (clear_left, clear_right, joins) == stage_of(n):
        return
    b = convo[n]
    at = prefix_of(b)
    portrait_only = lambda x: SLOT.match(x) or LOAD.match(x) or CLEAR.match(x) or WHO.match(x) or ".word RetractBox" in x
    add = []
    for side_, wanted_ in (("Left", clear_left), ("Right", clear_right)):
        if wanted_:
            add += [f"\t.byte {side_}_Slot", "\t.word ClearPortrait", "\t.word RetractBox"]
    if joins:
        other = "Right" if b["slot"] == "Left" else "Left"
        add += [f"\t.byte {other}_Slot"]
        if stage_before(n)[0].get(other) and not (clear_left if other == "Left" else clear_right):
            add += ["\t.word ClearPortrait", "\t.word RetractBox"]
        add += ["\t.word LoadPortrait", f"\t.word {joins}"]
    b["lines"] = add + [x for x in b["lines"][:at] if not portrait_only(x)] + b["lines"][at:]

class Chat:
    """A conversation drawn as it reads in game: left speakers left, right speakers right."""
    def __init__(self, parent):
        self.canvas = tk.Canvas(parent, highlightthickness=0, width=420)
        scrolled(self.canvas)
        self.rows, self.chosen, self.anchor = [], None, None
        self.canvas.bind("<B1-Motion>", self.drag)
        self.canvas.bind("<Shift-Button-1>", self.drag)
        self.canvas.bind("<Control-c>", lambda e: copy_lines())
        self.canvas.bind("<Control-v>", lambda e: paste_lines())
        self.canvas.bind("<Button-1>", self.click)
        self.canvas.bind("<Configure>", lambda e: self.draw())

    def set(self, rows_):
        self.rows, self.chosen = rows_, None
        self.draw()

    def draw(self):
        c = self.canvas
        dark = cfg.get("dark", True)
        c.delete("all")
        c.config(bg="#2b2d31" if dark else "#ffffff")
        width, y = max(c.winfo_width(), 420), 4
        for k, (side_, name, text, who, note) in enumerate(self.rows):
            tag = f"row{k}"
            if note:
                c.create_text(width // 2, y + 8, text=note, fill="#9ca3af", tags=tag)
                y += 20
            left = side_ == "Left"
            x = 56 if left else width - 56
            words_ = c.create_text(x, y + 20, text=text, anchor="nw" if left else "ne", width=width - 150,
                                   fill="#ffffff", tags=tag)
            c.create_text(x, y + 3, text=name, anchor="nw" if left else "ne", fill="#facc15" if dark else "#92400e", tags=tag)
            x1, y1, x2, y2 = c.bbox(words_)
            bubble = c.create_rectangle(x1 - 6, y1 - 3, x2 + 6, y2 + 4, fill="#24397a", width=3 if k in self.marked() else 1,
                                        outline="#facc15" if k in self.marked() else "#6b7bb5", tags=tag)
            c.tag_lower(bubble, words_)
            picture = face_for(who)
            if picture:
                c.create_image(4 if left else width - 4, y, image=picture, anchor="nw" if left else "ne", tags=tag)
            y = max(y2 + 12, y + 68)
        c.config(scrollregion=(0, 0, width, y))

    def row_at(self, event):
        y = self.canvas.canvasy(event.y)
        hits = [t for item in self.canvas.find_overlapping(0, y - 6, 2000, y + 6) for t in self.canvas.gettags(item) if t.startswith("row")]
        return int(hits[0][3:]) if hits else None

    def click(self, event):
        self.canvas.focus_set()
        k = self.row_at(event)
        if k is not None:
            self.selection_set(k)
            pick_line()

    def drag(self, event):
        if event.y < 0 or event.y > self.canvas.winfo_height():
            self.canvas.yview_scroll(-1 if event.y < 0 else 1, "units")
        k = self.row_at(event)
        if k is not None and k != self.chosen and self.anchor is not None:
            self.chosen = k
            self.draw()
            pick_line()

    def marked(self):
        if self.chosen is None:
            return []
        return list(range(min(self.anchor, self.chosen), max(self.anchor, self.chosen) + 1))

    # the same calls the old list answered
    def curselection(self):
        return () if self.chosen is None else (self.chosen,)

    def selection_set(self, k):
        self.chosen = self.anchor = k
        self.draw()

    def selection_clear(self, *_):
        self.chosen = None

    def see(self, k):
        box = self.canvas.bbox(f"row{k}")
        total = self.canvas.bbox("all")
        top, bottom = self.canvas.yview()
        if box and total and not (top * total[3] <= box[1] and box[3] <= bottom * total[3]):
            self.canvas.yview_moveto(max(0, box[1] - 80) / total[3])

def number_for(who):
    """Portrait table position for a dialogue portrait name, or -1."""
    return {k.lower(): v for k, v in portrait_ids().items()}.get((who or "").lower(), -1)

def face_for(who, scale=1):
    number_ = number_for(who)
    return face(list(portraits)[number_], scale) if 0 <= number_ < len(portraits) else None

def draw_stage(n):
    """Preview the two portraits and text boxes at this line."""
    scene_.delete("all")
    if n is None:
        return
    _, seated, said = stage_before(n)
    for side_, x, top in (("Left", 14, 4), ("Right", 226, 222)):
        picture = face_for(seated.get(side_), 2)
        if picture:
            scene_.create_image(x, 84, image=picture, anchor="nw")
        if side_ in said:
            now = convo[n]["slot"] == side_
            scene_.create_rectangle(4, top, 332, top + 74, fill="#24397a", outline="#facc15" if now else "#55618f", width=2)
            scene_.create_text(14, top + 10, anchor="nw", width=310, fill="#ffffff" if now else "#8b93b5", text=said[side_][0])

page_ = pages["Dialogue"]
top = ttk.Frame(page_)
top.pack(fill="x", pady=4)
talk_box = ttk.Combobox(top, state="readonly", width=45)
talk_box.pack(side="left")
editor = ttk.Frame(page_, padding=(0, 6))
editor.pack(side="bottom", fill="x")
talk_middle = ttk.Frame(page_)
talk_middle.pack(fill="both", expand=True)
stage_side = ttk.Frame(talk_middle)
stage_side.pack(side="right", fill="y", padx=(8, 0))
ttk.Label(stage_side, text="As it looks in game").pack()
scene_ = tk.Canvas(stage_side, width=336, height=300, bg="#16291c", highlightthickness=0)
scene_.pack()
chat_holder = ttk.Frame(talk_middle)
chat_holder.pack(side="left", fill="both", expand=True)
talk = Chat(chat_holder)
words, talks, convo, shown_at = [], {}, [], []
speakers = {}
side_var, who_var = tk.StringVar(value="Left"), tk.StringVar()
portrait_box = ttk.Label(editor)
portrait_box.grid(row=0, column=0, rowspan=4, padx=(0, 8))
ttk.Combobox(editor, textvariable=side_var, values=["Left", "Right"], state="readonly", width=7).grid(row=0, column=1, sticky="w")
who_box = ttk.Combobox(editor, textvariable=who_var, state="readonly", width=34)
who_box.grid(row=0, column=2, sticky="w", padx=6)
ttk.Button(editor, text="Pick by picture...", command=lambda: pick_any_portrait()).grid(row=0, column=3, sticky="w")
entry = tk.Text(editor, height=3, width=52, wrap="word", undo=True)
entry.grid(row=1, column=1, columnspan=2, sticky="we", pady=4)
stage_row = ttk.Frame(editor)
stage_row.grid(row=2, column=1, columnspan=2, sticky="w", pady=(0, 4))
clear_left, clear_right, joins_var = tk.BooleanVar(), tk.BooleanVar(), tk.StringVar(value="(no change)")
ttk.Label(stage_row, text="Before this line:").pack(side="left")
ttk.Checkbutton(stage_row, text="clear left", variable=clear_left).pack(side="left", padx=4)
ttk.Checkbutton(stage_row, text="clear right", variable=clear_right).pack(side="left", padx=4)
ttk.Label(stage_row, text="  other side shows").pack(side="left")
joins_box = ttk.Combobox(stage_row, textvariable=joins_var, state="readonly", width=20)
joins_box.pack(side="left", padx=4)
buttons = ttk.Frame(editor)
buttons.grid(row=3, column=1, columnspan=2, sticky="w")

DEFS = "text_dialogues/PortraitDefinitions.asm"
ADDED = "; FE5 Studio"
DEFINITION = r"^[ \t]*(\w+_(?:portrait|potrait)\w*)[ \t]*=[ \t]*\$(\w+)"

def portrait_ids():
    text = (project / DEFS).read_text(encoding="utf-8")
    return {m[0]: int(m[1], 16) for m in re.findall(DEFINITION, text, re.M)}

def sync_speakers():
    """Give every added character a dialogue name that points at its current portrait."""
    path = project / DEFS
    text = path.read_text(encoding="utf-8")
    lines_ = text.rstrip("\n").split("\n")
    manual = {m[1].lower() for l in lines_ if ADDED not in l and (m := re.match(DEFINITION, l))}
    order = list(portraits)
    wanted_ = {}
    for name in list(chars)[342:]:  # the game shipped with 342 characters
        symbol = f"{name.lower()}_portrait"
        if symbol not in manual and pid_of(name) in order:
            wanted_[symbol] = f"{symbol} = ${order.index(pid_of(name)):04X}  {ADDED}"
    out = []
    for l in lines_:
        m = re.match(DEFINITION, l)
        out.append(wanted_.pop(m[1].lower(), l) if m and ADDED in l else l)
    out += wanted_.values()
    if out != lines_:
        backup(path)
        path.write_text("\n".join(out) + "\n", encoding="utf-8")

def find_speakers():
    sync_speakers()
    known = {k.lower(): v for k, v in shown_names().items() if v}
    labels = {}
    for symbol in portrait_ids():
        base, extra = re.match(r"(\w+?)_(?:portrait|potrait)(\w*)", symbol).groups()
        label = known.get(base.lower(), base.title())
        if extra:
            label += " (angry)" if symbol.lower() == "leif_portrait2" else f" (alternate {extra})"
        labels[symbol] = label
    seen = list(labels.values())
    speakers.clear()
    speakers.update({(v if seen.count(v) == 1 else f"{v} ({p.split('_')[0]})"): p for p, v in labels.items()})
    who_box.config(values=sorted(speakers))
    joins_box.config(values=["(no change)"] + sorted(speakers))

def label_of(who):
    return next((k for k, v in speakers.items() if v.lower() == (who or "").lower()), who or "(no portrait)")

def show_face(_=None):
    picture = face_for(speakers.get(who_var.get(), who_var.get()), 2)
    portrait_box.config(image=picture or "")

def pick_any_portrait():
    """Choose the speaker by picture, including portraits the game never gave a dialogue name."""
    def chosen(pid):
        number_ = list(portraits).index(pid)
        symbol = next((k for k, v in portrait_ids().items() if v == number_), None)
        if not symbol:
            symbol = f"fe5s_{pid.lower()}_portrait"
            path = project / DEFS
            backup(path)
            text = path.read_text(encoding="utf-8").rstrip("\n")
            path.write_text(f"{text}\n{symbol} = ${number_:04X}  {ADDED}\n", encoding="utf-8")
        find_speakers()
        who_var.set(label_of(symbol))
        show_face()
    pick(portraits, face, chosen)

def dialogue_file():
    return project / "text_dialogues" / (files[chapter[0]].stem + "Dialogue.asm")

def index_talks():
    talks.clear()
    for i, line in enumerate(words):
        if m := re.match(r"(dialogue\w+)\s*$", line):
            name = title(m[1], "Talk") if own_name(m[1]) else title(m[1].split("Chapter", 1)[-1].lstrip("0123456789xAB"), "Talk")
            talks[name if name not in talks else f"{name} ({m[1]})"] = i

def load_dialogue():
    path = dialogue_file()
    words[:] = with_extra(path.read_text(encoding="utf-8").split("\n"), "Talk") if path.exists() else []
    index_talks()
    STOCK.clear()
    if path.exists():
        STOCK.update(quirks(original_text(path).split("\n")))
    for key in sorted(talks, key=talks.get, reverse=True):  # repair boxes saved without a scroll
        a, z = body_range(key)
        fixed = assemble(parse(words[a:z]))
        if fixed != words[a:z]:
            words[a:z] = fixed
            dirty["dialogue"] = True
    index_talks()
    talk_box.config(values=list(talks))
    talk_box.set(next(iter(talks), ""))
    find_speakers()
    show_talk()

def body_range(key=None):
    start = talks[key or talk_box.get()] + 1
    for i in range(start, len(words)):
        if re.match(r"dialogue\w+\s*$", words[i]):
            break
        if re.match(r"\s*\.byte EndText\b", words[i]):
            return start, i + 1
    return start, start

def show_talk(_=None, select=0):
    convo[:] = parse(words[slice(*body_range())]) if talk_box.get() in talks else []
    shown_at[:] = [n for n, b in enumerate(convo) if "slot" in b]
    bubbles = []
    for n in shown_at:
        left_gone, right_gone, _ = stage_of(n)
        gone = [side_ for side_, flag in (("left", left_gone), ("right", right_gone)) if flag]
        note = f"-- {' and '.join(gone)} portrait{'s' if len(gone) > 1 else ''} cleared --" if gone else ""
        bubbles.append((convo[n]["slot"], label_of(convo[n]["who"]), text_of(convo[n]).replace("\n", " "), convo[n]["who"], note))
    talk.set(bubbles)
    entry.delete("1.0", "end")
    who_var.set("")
    portrait_box.config(image="")
    draw_stage(None)
    if shown_at:
        select = max(0, min(select, len(shown_at) - 1))
        talk.selection_set(select)
        talk.see(select)
        pick_line()

def pick_line(_=None):
    if not talk.curselection():
        return
    b = convo[shown_at[talk.curselection()[0]]]
    side_var.set(b["slot"])
    who_var.set(label_of(b["who"]))
    entry.delete("1.0", "end")
    entry.insert("1.0", text_of(b))
    n = shown_at[talk.curselection()[0]]
    left_gone, right_gone, joins = stage_of(n)
    clear_left.set(left_gone)
    clear_right.set(right_gone)
    joins_var.set(label_of(joins) if joins else "(no change)")
    show_face()
    draw_stage(n)

def commit(select):
    start, end = body_range()
    words[start:end] = assemble(convo)
    index_talks()
    dirty["dialogue"] = True
    show_talk(select=select)

def talk_action(action):
    if not shown_at:
        messagebox.showinfo("Dialogue", "This conversation has no text boxes to work from.")
        return
    at = talk.curselection()[0] if talk.curselection() else len(shown_at) - 1
    n = shown_at[at]
    who = speakers.get(who_var.get(), convo[n]["who"])
    text = entry.get("1.0", "end").strip()
    try:
        if action == "apply":
            set_message(convo, n, side_var.get(), who, text)
            joins = speakers.get(joins_var.get())
            set_stage(n, clear_left.get(), clear_right.get(), joins)
        elif action == "add":
            convo.insert(n + 1, new_block(side_var.get(), who, ["..."]))
            at += 1
        elif action == "delete":
            if len(shown_at) == 1:
                raise ValueError("A conversation needs at least one line.")
            delete_message(convo, n)
        elif 0 <= at + action < len(shown_at):
            m = shown_at[at + action]
            one, two = [(convo[k]["slot"], convo[k]["who"], text_of(convo[k])) for k in (n, m)]
            set_message(convo, n, *two)
            set_message(convo, m, *one)
            at += action
        else:
            return
    except ValueError as error:
        messagebox.showerror("Dialogue", str(error))
        return
    commit(at)

clip = []

def copy_lines():
    if talk.marked():
        clip[:] = [(convo[n]["slot"], convo[n]["who"], text_of(convo[n])) for n in (shown_at[k] for k in talk.marked())]
        root.clipboard_clear()
        root.clipboard_append("\n".join(f"{label_of(w)}: {t}" for _, w, t in clip))

def paste_lines():
    if not clip or not talk.marked():
        messagebox.showinfo("Paste", "Copy some lines, then select the line to paste after.")
        return
    last = talk.marked()[-1]
    n = shown_at[last]
    convo[n + 1:n + 1] = [new_block(side_, who, text.split("\n")) for side_, who, text in clip]
    commit(last + len(clip))

def split_lines():
    picked = talk.marked()
    if not picked or len(picked) == len(shown_at):
        messagebox.showinfo("Split", "Drag over some of the lines, leaving at least one behind.")
        return
    source = words[talks[talk_box.get()]].strip()
    found = next((i for i, l in enumerate(lines) if re.match(rf"\s*DIALOGUE {source}\b", l)), None)
    if found is not None and room_left() < 8:
        messagebox.showerror("Split", "There is no room for another event step. Delete some steps first.")
        return
    stem = files[chapter[0]].stem
    n = next(k for k in range(1, 99) if not any(w_.strip() == f"dialogue{stem}Custom{k}" for w_ in words))
    label = f"dialogue{stem}Custom{n}"
    moved = [new_block(convo[m]["slot"], convo[m]["who"], text_of(convo[m]).split("\n")) for m in (shown_at[k] for k in picked)]
    moved[0]["lines"].insert(0, "\t.byte $09")
    for k in reversed(picked):
        delete_message(convo, shown_at[k])
    commit(picked[0])
    words.extend([label, "\t.byte Left_Slot"] + assemble(moved + [{"lines": ["\t.byte EndText", ""]}]))
    index_talks()
    talk_box.config(values=list(talks))
    talk_box.set(next(k for k, at in talks.items() if words[at] == label))
    save_dialogue()
    show_talk()
    if found is None:
        note = "No event in this chapter played the original, so add a Show conversation step for the new one."
    else:
        at = found
        if picked[0]:  # play after the original, unless the selection was its beginning
            at += 2 if lines[found + 1].strip() == "YIELD" else 1
        lines[at:at] = [f"          DIALOGUE {label}", "          YIELD"]
        dirty["events"] = True
        save_events()
        note = "It plays " + ("after" if picked[0] else "before") + " the original."
    messagebox.showinfo("Split", "New conversation created and saved. " + note)

def remove_ghosts():
    if talk_box.get() not in talks:
        return
    a, z = body_range()
    cleaned = tidy(words[a:z])
    if cleaned == words[a:z]:
        messagebox.showinfo("Ghost portraits", "This conversation has none.")
        return
    words[a:z] = assemble(parse(cleaned))
    index_talks()
    dirty["dialogue"] = True
    show_talk()

ttk.Button(top, text="Remove ghosts", command=remove_ghosts).pack(side="left")

def save_dialogue():
    if not words:
        return
    backup(dialogue_file())
    for key in sorted(talks, key=talks.get, reverse=True):  # repair missing scrolls
        a, z = body_range(key)
        words[a:z] = assemble(parse(words[a:z]))
    index_talks()
    main_, added = split_extra(words)
    dialogue_file().write_text("\n".join(main_), encoding="utf-8")
    if any(l.strip() for l in added) or extra_file("Talk").exists():
        write_extra("Talk", added)
    dirty["dialogue"] = False

talk_box.bind("<<ComboboxSelected>>", show_talk)
who_box.bind("<<ComboboxSelected>>", show_face)
for text, action in [("Apply change", "apply"), ("Add line after", "add"), ("Delete line", "delete"),
                     ("Move up", -1), ("Move down", 1)]:
    ttk.Button(buttons, text=text, command=lambda a=action: talk_action(a)).pack(side="left", padx=(0, 4))
select_row = ttk.Frame(editor)
select_row.grid(row=4, column=1, columnspan=2, sticky="w", pady=(4, 0))
ttk.Label(select_row, text="Drag over lines:").pack(side="left")
for text, command in (("Copy", copy_lines), ("Paste after", paste_lines), ("Split to new conversation", split_lines)):
    ttk.Button(select_row, text=text, command=command).pack(side="left", padx=(4, 0))

# ---- Map ----
import base64, gzip, heapq, zlib
import xml.etree.ElementTree as ET
lorom = off

def draw_map(rom, shift, gfx, config, palette_at, map_data):
    """Return (image, width, height) for a decompressed map."""
    at_ = lorom(palette_at) + shift
    words = [int.from_bytes(rom[at_ + i:at_ + i + 2], "little") for i in range(0, 256, 2)]
    colors = [((w & 31) << 3, (w >> 5 & 31) << 3, (w >> 10 & 31) << 3) for w in words]
    tiles = {}
    def tile(entry):
        if entry not in tiles:
            n, pal = entry & 0x3FF, entry >> 10 & 7
            raw = gfx[max(n - 128, 0) * 32:max(n - 128, 0) * 32 + 32].ljust(32, b"\0")
            img = Image.new("RGB", (8, 8))
            img.putdata([colors[pal * 16 + sum((raw[p // 2 * 16 + y * 2 + p % 2] >> (7 - x) & 1) << p for p in range(4))]
                         for y in range(8) for x in range(8)])
            if entry & 0x4000: img = img.transpose(Image.FLIP_LEFT_RIGHT)
            if entry & 0x8000: img = img.transpose(Image.FLIP_TOP_BOTTOM)
            tiles[entry] = img
        return tiles[entry]
    w, h = map_data[0] | map_data[1] << 8, map_data[2] | map_data[3] << 8
    out = Image.new("RGB", (w * 16, h * 16))
    for i in range(w * h):
        at = map_data[4 + i * 2] | map_data[5 + i * 2] << 8
        for k in range(4):
            entry = config[at + k * 2] | config[at + k * 2 + 1] << 8
            out.paste(tile(entry), (i % w * 16 + k // 2 * 8, i // w * 16 + k % 2 * 8))
    return out, w, h

mpage = ttk.Frame(subtabs, padding=6)
subtabs.add(mpage, text="Map")
tool_holder = ttk.Frame(mpage)  # the side menu scrolls when the window is too short for it
tool_holder.pack(side="right", fill="y")
tool_view = tk.Canvas(tool_holder, highlightthickness=0, width=240)
scrolled(tool_view)
tool = ttk.Frame(tool_view, padding=(8, 0))
tool_view.create_window(0, 0, window=tool, anchor="nw")
tool.bind("<Configure>", lambda e: tool_view.config(scrollregion=(0, 0, e.width, e.height), width=e.width))

def wheel_tool(event):
    if tool.winfo_height() > tool_view.winfo_height():
        tool_view.yview_scroll(-1 if event.num == 4 or event.delta > 0 else 1, "units")

tool_view.config(yscrollincrement=30)
tool_holder.bind("<Enter>", lambda e: [root.bind_all(k, wheel_tool) for k in ("<MouseWheel>", "<Button-4>", "<Button-5>")])
tool_holder.bind("<Leave>", lambda e: [root.unbind_all(k) for k in ("<MouseWheel>", "<Button-4>", "<Button-5>")])
mframe = ttk.Frame(mpage)
mframe.pack(side="left", fill="both", expand=True)
canvas = tk.Canvas(mframe, highlightthickness=0)
for orient, cmd, key, side_ in (("horizontal", canvas.xview, "xscrollcommand", "bottom"), ("vertical", canvas.yview, "yscrollcommand", "right")):
    sb = ttk.Scrollbar(mframe, orient=orient, command=cmd)
    sb.pack(side=side_, fill="x" if side_ == "bottom" else "y")
    canvas.config(**{key: sb.set})
canvas.pack(fill="both", expand=True)
placing = tk.BooleanVar()
group_pick, who_pick, weapon_pick, info = tk.StringVar(), tk.StringVar(), tk.StringVar(value="IronSword"), tk.StringVar()
drawn, shown_units, held_unit, groups_ = {}, {}, [None], {}
TINT = {"Player": "#3b82f6", "Enemy": "#ef4444", "NPC": "#22c55e"}

def chapter_row():
    data = rows(project / "tables/CHAPTERS/ChapterDataTable.csv")
    name = files[chapter[0]].stem + "ChapterData"
    return data, next((i for i, r in enumerate(data) if r and r[0] == name), None)

def unpack(at):
    rom, shift, _ = rom_data()
    return bytes(rp.decompress(rom, lorom(at) + shift, bytearray())[0])

def map_bytes(row):
    saved = project / "maps" / (files[chapter[0]].stem + ".bin")
    if saved.exists():
        return bytes(rp.decompress(saved.read_bytes(), 0, bytearray())[0])
    return unpack(int(row[4].strip("$"), 16))

def render(row, data):
    rom, shift, _ = rom_data()
    gfx, config, pal = (int(row[i].strip("$"), 16) for i in (1, 2, 3))
    return draw_map(rom, shift, unpack(gfx), unpack(config), pal, data)

def draw_chapter_map():
    n = chapter[0]
    hide_card()
    canvas.delete("all")
    try:
        if n not in drawn:
            table_, i = chapter_row()
            img, w, h = render(table_[i], map_bytes(table_[i]))
            drawn[n] = ImageTk.PhotoImage(img.resize((w * 32, h * 32), Image.NEAREST)), w, h
    except Exception as error:
        canvas.create_text(20, 20, anchor="nw", fill="gray", text=f"This map cannot be drawn: {error}")
        return
    photo, w, h = drawn[n]
    canvas.config(bg=steps.cget("bg"))
    canvas.create_image(0, 0, image=photo, anchor="nw", tags="map")
    show_size()
    canvas.config(scrollregion=(0, 0, w * 32, h * 32))
    draw_units()

def small_face(who):
    key = ("small", pid_of(who))
    if key not in cache:
        cache[key] = ImageTk.PhotoImage(ImageTk.getimage(face(pid_of(who))).crop((0, 4, 48, 52)).resize((30, 30)))
    return cache[key]

# ---- Unit AI: the first two values of a UNIT line's last bracket ----
ACTION_NAMES = ("IgnoreNone 100 NoAction NoAttack TargetHighestHP TargetLord Chapter1Guards Dance Chapter3Bishop "
                "AmaldaGroup 80 50 80SkipMove 50SkipMove Chapter4xAsbel IgnoreLeif Chapter8xThief 11 ForceHeal "
                "20SkipMove XavierGroup Chapter18Thief Chapter20KeyEnemies Chapter19Cavalry Chapter22Reinhardt "
                "Chapter3Enemies").split()
MOVE_NAMES = ("Pursue PursueInRange PursueLowThreat Stationary Arion 05 06 StationaryIfWeapon PursueInRangeExtended "
              "09 GroupPatrolUntilAlerted Flee PursueIsolated 0D CaptureExit CaptureGate Random TalkToLeif IgnoreLeif "
              "13 14 15 StayWithFred 17 CaptureChurchAndGate 19 XavierCivilian9 XavierCivilian10 XavierCivilian11 "
              "XavierCivilian12 XavierCivilian13 XavierCivilian14 XavierCivilian15 XavierCivilian16 CaptureThrone 23 "
              "24 IgnoreOlwen StayWithReinhardt IgnoreCedChp23 28 IgnoreChp3NPCs AvoidMultipleOpponents").split()
AI_VALUES = {f"ActionAI_{n}": k for k, n in enumerate(ACTION_NAMES)}
AI_VALUES.update({f"MovementAI_{n}": k for k, n in enumerate(MOVE_NAMES)})
# label: ((ActionAI, MovementAI), what it does)
BEHAVIORS = {
    "Charge": ((0x00, 0x00), "Heads for your units from any distance and attacks."),
    "Move when it can attack": ((0x00, 0x01), "Waits until a target is within reach, then moves in."),
    "Move to attack (common original)": ((0x00, 0x03), "The original game's usual waiting enemy."),
    "Guard: never moves, attacks": ((0x01, 0x03), "Stays on its tile and attacks what it can from there."),
    "Never moves or attacks": ((0x02, 0x03), "Stays on its tile and does not start fights."),
    "Wait, then charge": ((0x02, 0x08), "Once you come within 1.5x its movement, it charges."),
}
MOVE_HELP = {"Flee": "Runs away.", "CaptureGate": "Heads for the gate to seize it.",
             "CaptureThrone": "Heads for the throne to seize it.", "CaptureExit": "Heads for the exit.",
             "GroupPatrolUntilAlerted": "Patrols with its group until alerted.",
             "PursueIsolated": "Goes after units standing alone.", "Random": "Wanders at random.",
             "StationaryIfWeapon": "Holds position while it has a weapon."}
# the boss flag, then the AI list
AI_LIST = r"(\]\s*,\s*\d+\s*,\s*(?:true|false)\s*,\s*\[)\s*([^,\]]+?)\s*,\s*([^,\]]+?)\s*(?=[,\]])"

def ai_of(line):
    """(ActionAI, MovementAI) as numbers, or None if the line has no readable AI."""
    m = re.search(AI_LIST, line.split(";")[0])
    if not m:
        return None
    pair = []
    for text in (m[2], m[3]):
        value = AI_VALUES.get(text)
        if value is None:
            if not re.fullmatch(r"\$[0-9A-Fa-f]+|\d+", text):
                return None
            value = int(text[1:], 16) if text.startswith("$") else int(text)
        pair.append(value)
    return tuple(pair)

def set_ai(line, pair):
    """Change only the first two AI values; flags and patrol data stay as they were."""
    action, move = (f"${v:02X}" for v in pair)
    code, mark, comment = line.partition(";")
    if re.search(AI_LIST, code):
        code = re.sub(AI_LIST, lambda m: f"{m[1]}{action}, {move}", code, count=1)
    else:  # no AI list yet
        code, count = re.subn(r"(\]\s*,\s*\d+)(\s*,\s*(?:true|false))?(\s*)$",
                              lambda m: f"{m[1]}{m[2] or ', false'}, [{action}, {move}, $00, $00]{m[3]}", code)
    return code + mark + comment

def behavior_of(pair):
    return next((k for k, v in BEHAVIORS.items() if v[0] == pair), None)

def describe_ai(pair):
    if pair is None:
        return "Not set"
    name = behavior_of(pair)
    if name:
        return f"{name}\n{BEHAVIORS[name][1]}"
    action, move = pair
    move_name = MOVE_NAMES[move] if move < len(MOVE_NAMES) else f"${move:02X}"
    action_name = ACTION_NAMES[action] if action < len(ACTION_NAMES) else f"${action:02X}"
    return f"Custom: {spaced(move_name)} / {spaced(action_name)}" + (
        "\n" + MOVE_HELP[move_name] if move_name in MOVE_HELP else "")

def ai_kind(pair):
    """Which map icon: "leaf" never moves or attacks, "shield" never moves, "charge" pursues from
    anywhere. The rest can move: "yellow" and "orange" boots for those two presets, else white."""
    action, move = pair
    # actions 00, 04, 05 and the like pick a target first, so they can step out to attack
    if move in (0x03, 0x07) and action in (0x01, 0x02, 0x03, 0x0C, 0x0D, 0x13):
        return "leaf" if action in (0x02, 0x03) else "shield"
    if move == 0x00:
        return "charge"
    return {BEHAVIORS["Move when it can attack"][0]: "yellow", BEHAVIORS["Wait, then charge"][0]: "orange"}.get(pair, "boot")

ICON_ART = {  # 14 x 14, drawn inside a black border to match the gate and house markers
    "shield": ("#93c5fd", [
        "..............",
        "..##########..",
        "..#...##...#..",
        "..#...##...#..",
        "..#...##...#..",
        "..##########..",
        "..#...##...#..",
        "..#...##...#..",
        "...#..##..#...",
        "...#..##..#...",
        "....#.##.#....",
        ".....####.....",
        "......##......",
        ".............."]),
    "boot": ("#e5e7eb", [
        "..............",
        "...######.....",
        "...######.....",
        "....####......",
        "....####......",
        "....####......",
        "....####......",
        "....#####.....",
        "....########..",
        "...##########.",
        "...##########.",
        "..............",
        "...##########.",
        ".............."]),
    "charge": ("#f87171", [
        "..............",
        ".####.....#...",
        ".####.....##..",
        "..##..#######.",
        "..##..#######.",
        "..##......##..",
        "..##......#...",
        "..###.........",
        "..######......",
        ".########.....",
        ".########.....",
        "..............",
        ".########.....",
        ".............."]),
}
ICON_ART.update({
    "yellow": ("#facc15", ICON_ART["boot"][1]),
    "orange": ("#fb923c", ICON_ART["boot"][1]),
    "leaf": ("#4ade80", [
        "..............",
        "..........###.",
        "......#######.",
        "....#########.",
        "...######.###.",
        "..######.####.",
        "..#####.#####.",
        "..####.######.",
        "..###.######..",
        "..##.######...",
        "...#.####.....",
        "..#...........",
        ".#............",
        ".............."]),
})
icon_cache, ai_marks = {}, {}

def ai_icon(kind):
    if kind not in icon_cache:
        color, art = ICON_ART[kind]
        img = Image.new("RGB", (16, 16), "black")
        img.paste(color, (1, 1, 15, 15))
        for y, row in enumerate(art):
            for x, dot in enumerate(row):
                if dot == "#":
                    img.putpixel((x + 1, y + 1), (0, 0, 0))
        icon_cache[kind] = ImageTk.PhotoImage(img)
    return icon_cache[kind]

def draw_units():
    hide_card()
    canvas.delete("unit")
    shown_units.clear()
    ai_marks.clear()
    groups_.clear()
    for name, (a, b) in blocks.items():
        if not lines[b].strip().startswith("UNIT"):
            continue
        groups_[title(name, "Units")] = name
        if group_pick.get() and group_pick.get() != title(name, "Units"):
            continue
        for i in range(a, b):
            u = re.match(UNIT, lines[i].strip())
            if u and u[1] in chars:
                x, y = int(u[5]) * 32, int(u[6]) * 32
                box = canvas.create_rectangle(x, y, x + 32, y + 32, outline=TINT.get(u[2], "white"), width=3, tags="unit")
                pic = canvas.create_image(x + 1, y + 1, image=small_face(u[1]), anchor="nw", tags="unit")
                canvas.tag_raise(box)
                shown_units[pic] = shown_units[box] = i, box, pic
                pair = ai_of(lines[i]) if u[2] != "Player" else None
                if pair:
                    ai_marks[pic] = canvas.create_image(x + 16, y + 16, image=ai_icon(ai_kind(pair)),
                                                        anchor="nw", tags=("unit", "ai"))
                if (u[3], u[4]) != (u[5], u[6]):
                    start, end = (int(u[3]), int(u[4])), (int(u[5]), int(u[6]))
                    ok_ = can_walk(u[1], start, end)
                    walk_arrow(start, end, TINT.get(u[2], "white") if ok_ else "#ff00ff")
                    if not ok_:
                        info.set("Magenta arrow: " + NO_ROUTE)
    canvas.tag_raise("ai")  # keep walk arrows from covering the icons
    draw_features()
    if "describe_objectives" in globals():
        win, lose = describe_objectives()
        win_text.set(win)
        lose_text.set(lose)
    group_box_.config(values=[""] + list(groups_))

def unit_at(event):
    x, y = canvas.canvasx(event.x), canvas.canvasy(event.y)
    hit = [shown_units[k] for k in canvas.find_overlapping(x, y, x, y) if k in shown_units]
    return (hit[-1] if hit else None), int(x // 32), int(y // 32)

def changed():
    dirty["events"] = True
    scan()
    draw_units()

def set_tile(line, x, y):
    u = re.match(UNIT, line.strip())
    start = (x, y) if (u[3], u[4]) == (u[5], u[6]) else (u[3], u[4])
    rest = (" " + u[10]) if u[10] and not u[10].startswith(",") else u[10]
    return f"          UNIT {u[1]}, {u[2]}, [{start[0]}, {start[1]}], [{x}, {y}], {u[7]}, [{u[8]}], {u[9]}{rest}"

def unit_total(text):
    return len(re.findall(r"^\s*UNIT\s+\w+,", text, re.M))

def spare_units():
    """Event data has room for about 30 units more than the original game."""
    extra = 0
    for f in files:
        saved = f.with_name(f.name + ".original")
        if f == files[chapter[0]]:
            now = unit_total("\n".join(split_extra(lines)[0]))
        elif saved.exists():
            now = unit_total(f.read_text(encoding="utf-8"))
        else:
            continue
        extra += now - unit_total((saved if saved.exists() else f).read_text(encoding="utf-8"))
    return 30 - extra

def empty_group_unit(name, side_, who):
    """The leader, level and AI settings for the first unit of an empty group, copied from a similar unit."""
    original = original_text(files[chapter[0]])
    found = re.search(rf"(?ms)^[ \t]*{name}[ \t]*(?:;[^\n]*)?$(.*?)^[ \t]*(?:END\d|UNIT[ \t]*(?:;[^\n]*)?$)", original)
    every = [f.read_text(encoding="utf-8") for f in files]
    # best first: this group as the game shipped it, then this chapter, then any chapter
    for place, text in enumerate([found[1] if found else "", "\n".join(lines), original] + every):
        for line in text.split("\n"):
            u = re.match(UNIT, line.strip())
            if u and u[2] == side_:
                leader = "Leif" if side_ == "Player" else u[7] if place == 0 else who
                return leader, u[9] if place == 0 else "1", u[10]
    return "Leif" if side_ == "Player" else who, "1", "false"

def group_is_loaded(name):
    header = blocks[name][0] - 1
    return any(re.search(rf"(?<!\w){name}\b", l.split(";")[0]) for k, l in enumerate(lines) if k != header)

def press(event):
    hide_card()
    hit, x, y = unit_at(event)
    held_unit[0] = hit
    photo, w, h = drawn.get(chapter[0], (None, 0, 0))
    if hit:
        u = re.match(UNIT, lines[hit[0]].strip())
        info.set(f"{nicks().get(u[1], u[1])}  {u[2]}  level {u[9]}\n{u[8] or 'no items'}")
    elif placing.get() and x < w and y < h:
        name = groups_.get(group_pick.get())
        who = {v: k for k, v in nicks().items()}.get(who_pick.get(), who_pick.get())
        if not name or who not in chars:
            messagebox.showinfo("Add unit", "Choose a unit group and a character first.")
            return
        a, b = blocks[name]
        model = next((lines[i] for i in range(a, b) if re.match(UNIT, lines[i].strip())), None)
        if not name.startswith("ExtraGroup") and spare_units() <= 0:
            messagebox.showinfo("Add unit", "No room for more units. Delete some first.")
            return
        side_of = {"Player Units": "Player", "NPCs": "NPC"}.get(type_pick.get(), "Enemy")
        if model:
            u = re.match(UNIT, model.strip())
            if u[2] != side_of and not messagebox.askyesno("Different side",
                    f"This group's units are {u[2]}, so the new unit will be {u[2]} too. Add it anyway?"):
                return
            side_of, leader, level, rest = u[2], u[7], u[9], u[10]
        else:
            leader, level, rest = empty_group_unit(name, side_of, who)
        rest = rest if rest.startswith(",") else " " + rest
        new = f"UNIT {who}, {side_of}, [{x}, {y}], [{x}, {y}], {leader}, [{', '.join(starting_items(weapon_pick.get(), ranks_of(character(who))))}], {level}{rest}"
        lines.insert(b, "          " + new.rstrip())
        changed()
        if not group_is_loaded(name):
            info.set("Added. No event loads this group yet; it needs a LOAD_GROUP step.")

def drag(event):
    if held_unit[0]:
        _, box, pic = held_unit[0]
        x, y = int(canvas.canvasx(event.x) // 32) * 32, int(canvas.canvasy(event.y) // 32) * 32
        canvas.coords(box, x, y, x + 32, y + 32)
        canvas.coords(pic, x + 1, y + 1)
        if pic in ai_marks:
            canvas.coords(ai_marks[pic], x + 16, y + 16)

def drop(event):
    if not held_unit[0]:
        return
    i = held_unit[0][0]
    photo, w, h = drawn[chapter[0]]
    x, y = int(canvas.canvasx(event.x) // 32), int(canvas.canvasy(event.y) // 32)
    u = re.match(UNIT, lines[i].strip())
    held_unit[0] = None
    if 0 <= x < w and 0 <= y < h and (x, y) != (int(u[5]), int(u[6])):
        lines[i] = set_tile(lines[i], x, y)
        changed()
    else:
        draw_units()

def remove(event):
    hit = unit_at(event)[0]
    if hit:
        delete_unit(hit[0])

def redraw_units():
    scan()
    draw_units()

def open_unit(event):
    hide_card()
    hit = unit_at(event)[0]
    held_unit[0] = None
    if hit:
        for name, (a, b) in blocks.items():
            if a <= hit[0] < b:
                span[:] = [a, b]
        edit_unit(hit[0] - span[0], re.match(UNIT, lines[hit[0]].strip()), full=True)
        win_ = root.winfo_children()[-1]
        win_.bind("<Destroy>", lambda e: e.widget is win_ and root.after_idle(redraw_units), add="+")

def export_map():
    folder_ = filedialog.askdirectory(title="Folder for the Tiled files")
    if not folder_:
        return
    table_, i = chapter_row()
    data = map_bytes(table_[i])
    every = bytearray((32).to_bytes(2, "little") * 2)
    for n in range(1024):
        every += (n * 8).to_bytes(2, "little")
    stem = files[chapter[0]].stem
    render(table_[i], bytes(every))[0].save(Path(folder_) / f"{stem}_tiles.png")
    w, h = data[0] | data[1] << 8, data[2] | data[3] << 8
    ids = [str((data[4 + k * 2] | data[5 + k * 2] << 8) // 8 + 1) for k in range(w * h)]
    grid = ",\n".join(",".join(ids[y * w:(y + 1) * w]) for y in range(h))
    (Path(folder_) / f"{stem}.tmx").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<map version="1.0" orientation="orthogonal" width="{w}" height="{h}" tilewidth="16" tileheight="16">\n'
        f'<tileset firstgid="1" name="{stem}" tilewidth="16" tileheight="16" tilecount="1024" columns="32"><image source="{stem}_tiles.png" width="512" height="512"/></tileset>\n'
        f'<layer name="Main" width="{w}" height="{h}"><data encoding="csv">\n{grid}\n</data></layer>\n</map>\n', encoding="utf-8")
    messagebox.showinfo("Exported", f"Open {stem}.tmx in Tiled, save it, then use Import map.")

def read_tmx(path):
    """Returns (width, height, tile numbers, chapter stem whose tileset the map uses, or None)."""
    tree_ = ET.parse(path).getroot()
    layers = tree_.findall("layer")
    layer = next((l for l in layers if l.get("name", "").lower() == "main"), layers[0])
    w, h = int(layer.get("width")), int(layer.get("height"))
    node = layer.find("data")
    if node.get("encoding") == "csv":
        gids = [int(v) for v in node.text.replace("\n", "").split(",") if v.strip()]
    elif node.get("encoding") == "base64":
        raw = base64.b64decode(node.text.strip())
        raw = zlib.decompress(raw) if node.get("compression") == "zlib" else gzip.decompress(raw) if node.get("compression") == "gzip" else raw
        gids = [int.from_bytes(raw[k:k + 4], "little") for k in range(0, len(raw), 4)]
    else:
        raise ValueError("In Tiled, set the tile layer format to CSV.")
    if len(gids) != w * h:
        raise ValueError("The tile layer does not match the map size.")
    if any(g & 0xE0000000 for g in gids):
        raise ValueError("Some tiles are flipped or rotated. Undo that in Tiled; the game cannot do it per tile.")
    if 0 in gids:
        raise ValueError("Some squares are empty. Every square needs a tile.")
    sets = sorted(tree_.findall("tileset"), key=lambda t: int(t.get("firstgid")))
    owner = lambda g: [t for t in sets if int(t.get("firstgid")) <= g][-1]
    used = {id(owner(g)): owner(g) for g in gids}
    if len(used) > 1:
        raise ValueError("The map uses more than one tileset. Use tiles from a single tileset.")
    chosen = next(iter(used.values()))
    first = int(chosen.get("firstgid"))
    if any(not 0 <= g - first < 1024 for g in gids):
        raise ValueError("Every square needs a tile from one of the exported 32 x 32 tile sheets (Export for Tiled).")
    # the exported sheet is called <Chapter>_tiles.png; that name says which tileset it is
    hints, parts = [chosen.get("name", ""), chosen.get("source", "")], [chosen]
    if chosen.get("source"):
        try:
            parts.append(ET.parse(Path(path).parent / chosen.get("source")).getroot())
        except (OSError, ET.ParseError):
            pass
    for part in parts:
        hints.append(part.get("name", ""))
        image = part.find("image")
        if image is not None:
            hints.append(image.get("source", ""))
    known = {f.stem for f in files}
    stem = next((m[0] for t in hints if (m := re.search(r"Chapter\d+x?(?!\d)", t)) and m[0] in known), None)
    return w, h, [g - first for g in gids], stem

def install_map(path):
    """Save the map and, if it was painted with another chapter's tileset, switch this chapter to it.
    Returns (width, height, note)."""
    w, h, ids, stem = read_tmx(path)
    if not stem or stem == files[chapter[0]].stem:
        return (*save_map(w, h, ids), "")
    table_, i = chapter_row()
    other = next((r for r in table_ if r and r[0] == stem + "ChapterData"), None)
    if other is None:
        raise ValueError(f"{stem} has no entry in the chapter table.")
    old = [table_[i][c] for c in TILE_COLUMNS]
    for c in TILE_COLUMNS:
        table_[i][c] = other[c]
    write_chapter_table(table_)
    try:
        size = save_map(w, h, ids)
    except Exception:
        table_, i = chapter_row()  # put the old tileset back
        for c, v in zip(TILE_COLUMNS, old):
            table_[i][c] = v
        write_chapter_table(table_)
        raise
    return (*size, f"\nThis chapter now uses the tileset from {stem}.")

def current_ids():
    table_, i = chapter_row()
    data = map_bytes(table_[i])
    w, h = data[0] | data[1] << 8, data[2] | data[3] << 8
    return w, h, [(data[4 + k * 2] | data[5 + k * 2] << 8) // 8 for k in range(w * h)]

def save_map(w, h, ids):
    table_, i = chapter_row()
    if not (15 <= w <= 64 and 10 <= h <= 64) or w * h > 1200:
        raise ValueError("Use 15 to 64 tiles wide, 10 to 64 tall, and no more than 1200 tiles in total.")
    data = w.to_bytes(2, "little") + h.to_bytes(2, "little") + b"".join((n * 8).to_bytes(2, "little") for n in ids)
    packed = compress(data)
    stem = files[chapter[0]].stem
    offset = i * 0x1000
    address = (0x34 + offset // 0x8000) << 16 | 0x8000 + offset % 0x8000
    if len(packed) > 0x1000:
        raise ValueError("This map is too large.")
    (project / "maps").mkdir(exist_ok=True)
    (project / "maps" / f"{stem}.bin").write_bytes(packed)
    table_path = project / "tables/CHAPTERS/ChapterDataTable.csv"
    backup(table_path)
    table_[i][4] = f"${address:06X}"
    with open(table_path, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(table_)
    build_file = project / "buildfile.asm"
    text = build_file.read_text(encoding="utf-8")
    if f'"maps/{stem}.bin"' not in text:
        backup(build_file)
        build_file.write_text(text.rstrip() + f'\n\n* = ${0x5A0000 + offset:06X}\n.logical ${address:06X}\n.binary "maps/{stem}.bin"\n.here\n', encoding="utf-8")
    drawn.pop(chapter[0], None)
    draw_chapter_map()
    return w, h

width_var, height_var = tk.StringVar(), tk.StringVar()

def resize_map():
    try:
        w, h, ids = current_ids()
        new_w, new_h = int(width_var.get()), int(height_var.get())
        fill = max(set(ids), key=ids.count)  # the commonest tile, usually open ground
        out = [ids[y * w + x] if x < w and y < h else fill for y in range(new_h) for x in range(new_w)]
        cut = sum(int(m[5]) >= new_w or int(m[6]) >= new_h for l in lines if (m := re.match(UNIT, l.strip())))
        if (new_w < w or new_h < h) and not messagebox.askyesno(
                "Shrink map", f"Tiles on the right and bottom edges are lost, and {cut} units would be off the map. Continue?"):
            return
        save_map(new_w, new_h, out)
    except Exception as error:
        messagebox.showerror("Map not resized", str(error))

def show_size():
    photo, w, h = drawn.get(chapter[0], (None, "", ""))
    width_var.set(w)
    height_var.set(h)

# choosing what kind of unit to add
TYPES = {"Player Units": "Player characters", "NPCs": "NPCs", "Enemies": "Generic enemies", "Unique Enemies": "Unique enemies"}
type_pick = tk.StringVar(value="Player Units")

def names_of_type():
    kinds = default_groups()
    kinds.update({k: v for k, v in cfg.get("groups", {}).items() if k in kinds})
    known = nicks()
    return sorted(known.get(n, n) for n in chars if kinds[n] == TYPES[type_pick.get()])

# deleting a unit: show what mentions it
def references(who, skip):
    found = []
    for i, line in enumerate(lines):
        text = line.split(";")[0].strip()
        if i == skip or not re.search(rf"(?<![\w.]){who}\b", text):
            continue
        u = re.match(UNIT, text)
        if u and u[7] != who:  # another copy of the same character is not a reference
            continue
        block = next((n for n, (a, b) in blocks.items() if a <= i < b), None)
        found.append((i, block, "Leader of " + u[1] if u else pretty(text)))
    return found

def jump(i, block):
    units = lines[blocks[block][1]].strip().startswith("UNIT")
    tab = 0 if units else 1
    wanted[0] = block
    subtabs.select(tab)

    def pick_step():
        steps.selection_clear(0, "end")
        steps.selection_set(i - span[0])
        steps.see(i - span[0])
    root.after(100, pick_step)

def delete_unit(i):
    u = re.match(UNIT, lines[i].strip())
    who = u[1]
    others = any((m := re.match(UNIT, l.strip())) and m[1] == who for k, l in enumerate(lines) if k != i)
    refs = [] if others else references(who, i)
    win = window("Delete " + nicks().get(who, who))

    def confirm():
        win.destroy()
        del lines[i]
        changed()

    note = ("Other copies of this unit remain, so events still work." if others else
            "These mention this unit and may break:" if refs else "No events in this chapter mention this unit.")
    ttk.Label(win, text=note, padding=10).pack(anchor="w")
    for at, block, text in refs:
        row_ = ttk.Frame(win, padding=(10, 2))
        row_.pack(fill="x")
        ttk.Label(row_, text=f"{title(block, 'Event') if block else 'Chapter settings'}:  {text[:70]}").pack(side="left")
        if block:
            ttk.Button(row_, text="Jump", command=lambda a=at, b=block: (win.destroy(), jump(a, b))).pack(side="right", padx=(10, 0))
    ttk.Button(win, text="Delete anyway" if refs else "Delete", command=confirm).pack(side="left", padx=10, pady=10)
    ttk.Button(win, text="Cancel", command=win.destroy).pack(side="left", pady=10)
    return confirm

TILE_COLUMNS = (1, 2, 3, -2, -1)  # graphics, layout, colors, alternates, animations

def write_chapter_table(table_):
    path = project / "tables/CHAPTERS/ChapterDataTable.csv"
    backup(path)
    with open(path, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(table_)

def make_new_map(source, w, h):
    """A blank map for this chapter, using another chapter's tiles."""
    if not (15 <= w <= 64 and 10 <= h <= 64) or w * h > 1200:
        raise ValueError("Use 15 to 64 tiles wide, 10 to 64 tall, and no more than 1200 tiles in total.")
    table_, i = chapter_row()
    other = next(r for r in table_ if r and r[0] == files[source].stem + "ChapterData")
    saved = project / "maps" / (files[source].stem + ".bin")
    if saved.exists():
        data = bytes(rp.decompress(saved.read_bytes(), 0, bytearray())[0])
    else:
        data = unpack(int(other[4].strip("$"), 16))
    ids = [(data[k] | data[k + 1] << 8) // 8 for k in range(4, len(data), 2)]
    for column in TILE_COLUMNS:
        table_[i][column] = other[column]
    write_chapter_table(table_)
    def visible(n):  # skip the black void around indoor maps
        one = (1).to_bytes(2, "little") * 2 + (n * 8).to_bytes(2, "little")
        pixels = render(table_[i], one)[0].convert("L").tobytes()
        return sum(pixels) / len(pixels) > 30
    ranked = sorted(set(ids), key=ids.count, reverse=True)
    save_map(w, h, [next((n for n in ranked if visible(n)), ranked[0])] * (w * h))

def restore_map():
    """Remove a custom map so the chapter uses its original one again."""
    table_, i = chapter_row()
    path = project / "tables/CHAPTERS/ChapterDataTable.csv"
    saved = path.with_name(path.name + ".original")
    stem = files[chapter[0]].stem
    if not saved.exists() or not (project / "maps" / f"{stem}.bin").exists():
        raise ValueError("This chapter already uses its original map.")
    old = next(r for r in rows(saved) if r and r[0] == table_[i][0])
    for column in TILE_COLUMNS + (4,):
        table_[i][column] = old[column]
    write_chapter_table(table_)
    build_file = project / "buildfile.asm"
    text = build_file.read_text(encoding="utf-8")
    block = rf'\n\n\* = \$\w+\n\.logical \$\w+\n\.binary "maps/{stem}\.bin"\n\.here'
    build_file.write_text(re.sub(block, "", text), encoding="utf-8")
    (project / "maps" / f"{stem}.bin").unlink()
    drawn.pop(chapter[0], None)
    draw_chapter_map()

def new_map():
    win = window("New map")
    titles_ = [chapter_list.get(k) for k in range(chapter_list.size())]
    style_, w, h = tk.StringVar(value=titles_[chapter[0]]), tk.StringVar(value="24"), tk.StringVar(value="20")
    for row_, (text, var) in enumerate((("Use the tiles from", style_), ("Width", w), ("Height", h))):
        ttk.Label(win, text=text).grid(row=row_, column=0, sticky="e", padx=6, pady=4)
        box_ = ttk.Combobox(win, textvariable=var, values=titles_, state="readonly", width=38) if not row_ else ttk.Entry(win, textvariable=var, width=6)
        box_.grid(row=row_, column=1, sticky="w", padx=6)

    def ok():
        try:
            make_new_map(titles_.index(style_.get()), int(w.get()), int(h.get()))
        except Exception as error:
            messagebox.showerror("No new map", str(error), parent=win)
        else:
            win.destroy()
    ttk.Label(win, wraplength=360, text="This replaces the chapter's map right away. Export it for Tiled to paint it.").grid(row=3, column=0, columnspan=2, pady=6)
    ttk.Button(win, text="Create", command=ok).grid(row=4, column=0, columnspan=2, pady=8)

def delete_map():
    if messagebox.askyesno("Delete map", "Delete this chapter's custom map and bring back the original?"):
        try:
            restore_map()
        except Exception as error:
            messagebox.showinfo("Delete map", str(error))

def import_map():
    path = filedialog.askopenfilename(filetypes=[("Tiled map", "*.tmx")])
    if not path:
        return
    try:
        w, h, note = install_map(path)
    except Exception as error:
        messagebox.showerror("Map not imported", str(error))
        return
    outside = sum(int(m[5]) >= w or int(m[6]) >= h for l in lines if (m := re.match(UNIT, l.strip())))
    messagebox.showinfo("Imported", f"Map saved. {outside} units are now outside it; move or delete them. "
                        "Houses, doors and scenes still use the old map's tiles." + note)

# the chapter's objectives sit above everything else on this tab
win_text, lose_text = tk.StringVar(), tk.StringVar()
goal_box = ttk.LabelFrame(tool, text="Objectives", style="Goal.TLabelframe", padding=8)
goal_box.pack(fill="x", pady=(0, 10))
for heading, var, color in (("WIN", win_text, "#22a447"), ("LOSE", lose_text, "#e5484d")):
    ttk.Label(goal_box, text=heading, foreground=color, font=("", 13, "bold")).pack(anchor="w")
    ttk.Label(goal_box, textvariable=var, font=("", 12), wraplength=210, justify="left").pack(anchor="w", pady=(0, 6))
ttk.Button(goal_box, text="Change objectives...", style="Goal.TButton", command=lambda: edit_objectives()).pack(fill="x")

ttk.Label(tool, text="Show / add to group").pack(anchor="w")
group_box_ = ttk.Combobox(tool, textvariable=group_pick, state="readonly", width=26)
group_box_.pack()
group_box_.bind("<<ComboboxSelected>>", lambda e: draw_units(), add="+")
ai_row = ttk.LabelFrame(tool, text="AI for several units", padding=4)
ai_row.pack(fill="x", pady=(8, 0))
ttk.Checkbutton(tool, text="Click map to add a unit", variable=placing).pack(anchor="w", pady=(8, 2))
ttk.Label(tool, text="Unit type").pack(anchor="w")
type_box_ = ttk.Combobox(tool, textvariable=type_pick, values=list(TYPES), state="readonly", width=26)
type_box_.pack()
ttk.Label(tool, text="Character").pack(anchor="w")
who_box_ = ttk.Combobox(tool, textvariable=who_pick, state="readonly", width=26, postcommand=lambda: who_box_.config(values=names_of_type()))
who_box_.pack()
ttk.Label(tool, text="Starting item").pack(anchor="w")
ttk.Combobox(tool, textvariable=weapon_pick, values=items, width=26).pack()
ttk.Label(tool, textvariable=info, wraplength=200).pack(anchor="w", pady=8)
ttk.Label(tool, text="Hover: details  Drag: move\nDouble-click: modify and AI\n(also middle or Shift+click)\nRight-click: delete\nShift+right-click: clear tile\nBlue player, red enemy, green NPC").pack(anchor="w")
type_box_.bind("<<ComboboxSelected>>", lambda e: (who_pick.set(""), who_box_.config(values=names_of_type())), add="+")
size_row = ttk.Frame(tool)
ttk.Label(tool, text="Map size in tiles (width x height)").pack(anchor="w", pady=(10, 0))
size_row.pack(anchor="w")
ttk.Entry(size_row, textvariable=width_var, width=5).pack(side="left")
ttk.Label(size_row, text=" x ").pack(side="left")
ttk.Entry(size_row, textvariable=height_var, width=5).pack(side="left")
ttk.Button(size_row, text="Resize", command=resize_map).pack(side="left", padx=6)
map_buttons = ttk.Frame(tool)
map_buttons.pack(fill="x", pady=4)
for k, (text, command) in enumerate((("Export for Tiled", export_map), ("Import map", import_map),
                                     ("New map", new_map), ("Delete map", delete_map))):
    ttk.Button(map_buttons, text=text, command=command).grid(row=k // 2, column=k % 2, sticky="ew", padx=1, pady=1)
canvas.bind("<Button-1>", press)
canvas.bind("<B1-Motion>", drag)
canvas.bind("<ButtonRelease-1>", drop)

# ---- Extra unit groups and conversations (kept in empty ROM space) ----
MARK = "; ---- added by FE5 Studio ----"

def extra_file(kind):
    return project / "custom" / (files[chapter[0]].stem + kind + ".asm")

def with_extra(path_lines, kind):
    """A chapter file's lines, followed by the additions kept in their own file."""
    path = extra_file(kind)
    return path_lines + [MARK] + (path.read_text(encoding="utf-8").split("\n") if path.exists() else [])

def write_extra(kind, added):
    folder_ = project / "custom"
    folder_.mkdir(exist_ok=True)
    extra_file(kind).write_text("\n".join(added), encoding="utf-8")
    write_installer()

def write_installer():
    folder_ = project / "custom"
    includes = "".join(('.enc "DialogueCharacters"\n' if p.name.endswith("Talk.asm") else "") + f'.include "{p.name}"\n'
                       for p in sorted(folder_.glob("Chapter*.asm")))
    if (folder_ / "DeathQuotes.asm").exists():
        includes += '.include "DeathQuotes.asm"\n'
    (folder_ / "_Installer.asm").write_text(includes, encoding="utf-8")
    build_file = project / "buildfile.asm"
    text = build_file.read_text(encoding="utf-8")
    if '"custom/_Installer.asm"' not in text:
        backup(build_file)
        build_file.write_text(text.rstrip() + '\n\n* = $5C8000\n.logical $398000\n.include "custom/_Installer.asm"\n.here\n', encoding="utf-8")

def split_extra(all_lines):
    at = all_lines.index(MARK) if MARK in all_lines else len(all_lines)
    return all_lines[:at], all_lines[at + 1:]

def room_left():
    """Rough spare bytes for the original chapters' events: about 500 to share."""
    used = 0
    for f in files:
        saved = f.with_name(f.name + ".original")
        current_ = f == files[chapter[0]]
        if not current_ and not saved.exists():
            continue
        def size(text):
            code = [l.split(";")[0].strip() for l in text.split("\n")]
            return sum(16 if re.match(r"UNIT\s+\w", l) else 4 for l in code if l and l not in ("YIELD", "WAIT_MOVE")) + sum(
                1 for l in code if l in ("YIELD", "WAIT_MOVE"))
        now = "\n".join(split_extra(lines)[0]) if current_ else f.read_text(encoding="utf-8")
        used += size(now) - size((saved if saved.exists() else f).read_text(encoding="utf-8"))
    return 500 - used

def scene_names():
    return {title(n, "Scene"): n for n, (a, b) in blocks.items() if not lines[b].strip().startswith("UNIT")}

def add_to_scene(scene, commands):
    end = blocks[scene][1]
    lines[end:end] = ["          " + c for c in commands]
    dirty["events"] = True
    save_events()

# ---- Unit groups ----
def group_label(name):
    return name if name.startswith("ExtraGroup") else f"event{files[chapter[0]].stem}Data.{name}"

def create_group(side_, who, at_start):
    stem = files[chapter[0]].stem
    text = original_text(files[chapter[0]])
    model = re.search(rf"(?m)^\s*UNIT\s+\w+,\s*{side_},.*$", text) or re.search(r"(?m)^\s*UNIT\s+\w+,.*$", text)
    u = re.match(UNIT, model[0].strip())
    n = next(k for k in range(1, 99) if f"ExtraGroup{k}{stem}" not in blocks)
    name = f"ExtraGroup{n}{stem}"
    rest = u[10] if u[10].startswith(",") else " " + u[10]
    leader = "Leif" if side_ == "Player" else who
    lines.extend([name, f"          UNIT {who}, {side_}, [5, 5], [5, 5], {leader}, [{', '.join(starting_items('IronSword', ranks_of(character(who))))}], 1{rest}", "          UNIT", ""])
    dirty["events"] = True
    scan()
    opening = "_OpeningEvent" if "_OpeningEvent" in blocks else None
    if at_start and opening:
        add_to_scene(opening, [f"LOAD_GROUP {name}", "WAIT_MOVE", "YIELD"])
    else:
        save_events()
    show_blocks(name)

def new_group():
    win = window("New unit group")
    side_, who, start = tk.StringVar(value="Enemy"), tk.StringVar(), tk.BooleanVar(value=True)
    known = nicks()
    ids = {v: k for k, v in known.items()}
    for row_, (label, var, values) in enumerate((("Side", side_, ["Player", "Enemy", "NPC"]), ("First unit", who, sorted(ids)))):
        ttk.Label(win, text=label).grid(row=row_, column=0, sticky="e", padx=6, pady=4)
        ttk.Combobox(win, textvariable=var, values=values, state="readonly", width=28).grid(row=row_, column=1, padx=6)
    ttk.Checkbutton(win, text="Appears when the chapter starts", variable=start).grid(row=2, column=1, sticky="w", pady=4)

    def ok():
        if who.get() not in ids:
            messagebox.showinfo("New group", "Choose the first unit.", parent=win)
            return
        win.destroy()
        create_group(side_.get(), ids[who.get()], start.get())
    ttk.Button(win, text="Create", command=ok).grid(row=3, column=0, columnspan=2, pady=8)

def delete_group():
    name = titles.get(block_box.get())
    if not name or not messagebox.askyesno("Delete group", f"Delete {block_box.get()} and the steps that make it appear?"):
        return
    a, b = blocks[name]
    if name.startswith("ExtraGroup"):
        del lines[a - 1:b + 1]
    else:  # the game's own groups must keep their name, so they are emptied
        del lines[a:b]
    if name.startswith("ExtraGroup"):
        forget_names(f"{files[chapter[0]].stem}/{name}")
    reference = re.compile(rf"LOAD_?\w*\s+{re.escape(group_label(name))}\b")
    lines[:] = [l for l in lines if not reference.search(l)]
    dirty["events"] = True
    save_events()

group_bar = ttk.Frame(panel)
ttk.Button(group_bar, text="New group...", command=new_group).pack(side="left")
ttk.Button(group_bar, text="Delete group", command=delete_group).pack(side="left", padx=6)

# ---- New conversations ----
def create_talk(scene):
    stem = files[chapter[0]].stem
    n = next(k for k in range(1, 99) if not any(w_.strip() == f"dialogue{stem}Custom{k}" for w_ in words))
    label = f"dialogue{stem}Custom{n}"
    words.extend([label, "\t.byte Left_Slot", "\t.word LoadPortrait", "\t.word leif_portrait", "\t.byte $09",
                  '\t.text "..."', "\t.byte WaitForA", "\t.byte EndText", ""])
    write_extra("Talk", split_extra(words)[1])
    index_talks()
    talk_box.config(values=list(talks))
    talk_box.set(next(k for k, at in talks.items() if words[at] == label))
    show_talk()
    if scene:
        add_to_scene(scene, [f"DIALOGUE {label}", "YIELD"])
    return label

def new_talk():
    win = window("New conversation")
    names_ = scene_names()
    scene = tk.StringVar(value=next((k for k, v in names_.items() if v == "_OpeningEvent"), "(none)"))
    ttk.Label(win, text="Play it at the end of").grid(row=0, column=0, padx=8, pady=8)
    ttk.Combobox(win, textvariable=scene, values=["(none)"] + list(names_), state="readonly", width=34).grid(row=0, column=1, padx=8)

    def ok():
        chosen = names_.get(scene.get())
        win.destroy()
        create_talk(chosen)
    ttk.Button(win, text="Create", command=ok).grid(row=1, column=0, columnspan=2, pady=8)

ttk.Button(top, text="Add dialogue...", command=new_talk).pack(side="left", padx=8)

# ---- Command palette ----
def talk_labels():
    return {k: words[at].strip() for k, at in talks.items()}

def group_labels():
    return {title(n, "Units"): group_label(n) for n, (a, b) in blocks.items() if lines[b].strip().startswith("UNIT")}

def people():
    return {v: k for k, v in nicks().items()}

def codes(command):
    found = {c for f in files for c in re.findall(command + r"\s+(\$\w+)", f.read_text(encoding="utf-8"))}
    return {names.get(command + c, c): c for c in sorted(found)}

def number(default):
    return str(default)

# name: (what it does, [(field, choices or default)], lines to insert)
COMMANDS = {
    "Show conversation": ("Plays a conversation.", [("talk", talk_labels)], ["DIALOGUE {talk}", "YIELD"]),
    "Units appear": ("A unit group arrives.", [("group", group_labels)], ["LOAD_GROUP {group}", "WAIT_MOVE", "YIELD"]),
    "Move unit": ("A unit walks to a tile.", [("who", people), ("x", "5"), ("y", "5")], ["MOVE_CHAR {who}, [{x}, {y}], 1", "WAIT_MOVE", "YIELD"]),
    "Remove unit": ("A unit leaves the map.", [("who", people)], ["macroASMCRemoveUnit {who}", "WAIT_MOVE", "YIELD"]),
    "Move camera": ("Scrolls the view to a tile.", [("x", "0"), ("y", "0")], ["SCROLL_CAMERA_COORDS [{x}, {y}], 4", "YIELD"]),
    "Pause": ("Waits. 60 is about a second.", [("length", "60")], ["PAUSE_SKIPPABLE {length}", "YIELD"]),
    "Play music": ("Changes the song.", [("song", lambda: codes("SET_MUSIC"))], ["SET_MUSIC {song}", "YIELD"]),
    "Play sound": ("Plays a sound effect.", [("sound", lambda: codes("PLAY_SOUND_FORCED"))], ["PLAY_SOUND_FORCED {sound}", "YIELD"]),
    "Fade out": ("Screen fades to black.", [], ["FADE_OUT $02", "YIELD"]),
    "Fade in": ("Screen fades back.", [], ["FADE_IN 2", "YIELD"]),
    "Unit gives chase": ("A unit starts pursuing.", [("who", people)], ["macroSetCharacterAI {who}, [ActionAI_IgnoreNone, $00, MovementAI_Pursue, $00]"]),
}

def insert_command(name, position):
    help_, fields_, template = COMMANDS[name]
    if not span[1]:
        return

    def put(values):
        new = [t.format(**values) for t in template]
        if room_left() < 4 * len(new):
            messagebox.showerror("No room", "The original chapters have no room for more steps. Delete some first.")
            return
        at = span[0] + min(position, span[1] - span[0])
        lines[at:at] = ["          " + t for t in new]
        dirty["events"] = True
        save_events()
    if not fields_:
        return put({})
    win = window(name)
    held = {}
    for row_, (key, source) in enumerate(fields_):
        options = source() if callable(source) else None
        var = tk.StringVar(value=next(iter(options), "") if options is not None else source)
        ttk.Label(win, text=key).grid(row=row_, column=0, sticky="e", padx=6, pady=4)
        if options is None:
            ttk.Entry(win, textvariable=var, width=8).grid(row=row_, column=1, sticky="w", padx=6)
        else:
            ttk.Combobox(win, textvariable=var, values=list(options), state="readonly", width=34).grid(row=row_, column=1, padx=6)
        held[key] = (var, options)

    def ok():
        values = {}
        for key, (var, options) in held.items():
            v = var.get()
            if (options is not None and v not in options) or (options is None and not v.isdigit()):
                messagebox.showerror(name, f"Check the {key} field.", parent=win)
                return
            values[key] = options[v] if options is not None else v
        win.destroy()
        put(values)
    ttk.Button(win, text="Add", command=ok).grid(row=len(fields_), column=0, columnspan=2, pady=8)

palette_frame = ttk.Frame(panel, padding=(0, 4))
ttk.Label(palette_frame, text="Drag a command onto the steps").pack()
palette = tk.Listbox(palette_frame, width=30, height=len(COMMANDS), exportselection=False)
palette.pack()
palette.insert("end", *COMMANDS)
lists.append(palette)
palette_help = ttk.Label(palette_frame, wraplength=260)
palette_help.pack(pady=6)

held_command = [None]
drag_tag = tk.Label(root, bg="#4a6fa5", fg="white", padx=6, pady=2)
drop_mark = tk.Frame(steps, bg="#facc15", height=3)

def drop_position(event):
    """Where in the step list the pointer is, or None when it is elsewhere."""
    if root.winfo_containing(event.x_root, event.y_root) not in (steps, drop_mark):
        return None
    y = event.y_root - steps.winfo_rooty()
    at = steps.nearest(y)
    box_ = steps.bbox(at)
    return at + (1 if box_ and y > box_[1] + box_[3] / 2 else 0)

def palette_pick(event):
    k = palette.nearest(event.y)
    held_command[0] = palette.get(k)
    palette.selection_clear(0, "end")
    palette.selection_set(k)
    palette_help.config(text=COMMANDS[held_command[0]][0])
    return "break"

def palette_drag(event):
    if held_command[0]:
        drag_tag.config(text=held_command[0])
        drag_tag.place(x=event.x_root - root.winfo_rootx() + 14, y=event.y_root - root.winfo_rooty() + 10)
        drag_tag.lift()
        at = drop_position(event)
        if at is None:
            drop_mark.place_forget()
        else:
            last = steps.bbox(min(at, steps.size() - 1)) if steps.size() else None
            y = 0 if not last else last[1] + (last[3] if at >= steps.size() else 0)
            drop_mark.place(x=0, y=y, relwidth=1)
    return "break"

def palette_drop(event):
    name, held_command[0] = held_command[0], None
    at = drop_position(event)
    drag_tag.place_forget()
    drop_mark.place_forget()
    if name and at is not None:
        insert_command(name, at)
    return "break"

palette.bind("<ButtonPress-1>", palette_pick)
palette.bind("<B1-Motion>", palette_drag)
palette.bind("<ButtonRelease-1>", palette_drop)
palette.bind("<B1-Leave>", lambda e: "break")  # stops the list scrolling and reselecting

# ---- Chapter flow ----
def triggers():
    """Every trigger in the chapter: (array, scene label, conditions)."""
    array, label, found, conditions = None, None, [], []
    for x in lines:
        t = x.split(";")[0].strip()
        if m := re.match(r"_(\w+?)EventDefinitions", t):
            array = m[1]
        elif t == "END_DEFINITION_ARRAY":
            array = None
        elif array and (m := re.match(r"EVENT \w+, (\w+)", t)):
            label, conditions = m[1], []
        elif array and t == "END_DEFINITION" and label:
            found.append((array, label, " ".join(conditions)))
            label = None
        elif label:
            conditions.append(t)
    return found

def scene_talks(label):
    keys = {words[at].strip(): k for k, at in talks.items()}
    out = []
    for i in body_of(label):
        out += [keys[d] for d in re.findall(r"\bdialogue\w+", lines[i].split(";")[0]) if d in keys and "Title" not in d]
    return list(dict.fromkeys(out))

def first_words(key):
    for x in words[talks[key] + 1:talks[key] + 40]:
        if m := TEXT.match(x):
            return m[1].replace('""', '"')
    return ""

def flow_rows():
    known = nicks()
    say = lambda n: known.get(n, n)
    sections = {k: [] for k in ("Before the map", "Opening", "Turn events", "Talks between units",
                                "Houses and places", "During battle", "Ending", "Other scenes")}
    listed = set()
    for array, label, cond in triggers():
        if label.startswith("eventMap") or not body_of(label):
            continue
        nice = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", label.strip("_"))
        if "Ending" in label:
            where = "Ending"
        elif array == "Opening":
            where = "Opening"
        elif array == "Turn":
            where = "Turn events"
            nice = re.sub(r"^Place Event Chapter\w+? T(\d+)$", r"Added event \1", nice)
            turn = re.search(r"wCurrentTurn, (\d+)", cond)
            if turn:
                phase = re.search(r"wCurrentPhase, (\w+)", cond)
                nice = f"Turn {turn[1]} ({phase[1] if phase else 'any'} phase): {nice}"
        elif array == "Talk":
            where = "Talks between units"
            if pair := re.search(r"CHECK_CHARS2 (\w+), (\w+)", cond):
                nice = f"{say(pair[1])} talks to {say(pair[2])}"
        elif array == "Location":
            where = "Houses and places"
            if spot := re.search(r"\[(\d+), (\d+)\]", cond):
                nice += f"  ({spot[1]}, {spot[2]})"
        else:
            where = "During battle"
        sections[where].append((nice, label))
        listed.add(label)
    sections["Turn events"].sort(key=lambda r: int(re.match(r"Turn (\d+)", r[0])[1]) if r[0].startswith("Turn ") else 999)
    for name, (a, b) in blocks.items():
        if name in listed or lines[b].strip().startswith("UNIT") or not body_of(name):
            continue
        world = any("WMDialogue" in lines[i] for i in body_of(name))
        sections["Before the map" if world else "Other scenes"].append(
            ("World map story" if world else re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", name.strip("_")), name))
    return sections

flow_box = ttk.Frame(panel, padding=(0, 0, 8, 0))
flow_holder = ttk.Frame(flow_box)
flow_holder.pack(fill="both", expand=True)
flow = ttk.Treeview(flow_holder, show="tree", selectmode="browse", style="Flow.Treeview", height=12)
flow.column("#0", width=270)
scrolled(flow)
flow_info = {}

def draw_flow():
    flow.delete(*flow.get_children())
    flow_info.clear()
    current_ = titles.get(block_box.get())
    for section, entries in flow_rows().items():
        if not entries:
            continue
        head_ = flow.insert("", "end", text=section, open=section != "Other scenes", tags="header")
        for nice, label in entries:
            shown = own_name(label)
            if shown and (turn := re.match(r"Turn \d+", nice)):
                shown = f"{turn[0]}: {shown}"
            node = flow.insert(head_, "end", text=shown or nice, open=True)
            flow_info[node] = ("scene", label)
            if label == current_:
                flow.selection_set(node)
                root.after_idle(lambda n_=node: flow.exists(n_) and flow.see(n_))
            for key in scene_talks(label):
                said = own_name(words[talks[key]].strip()) or first_words(key)[:34]
                child = flow.insert(node, "end", text=f"\u25b8 {said}", tags="talk")
                flow_info[child] = ("talk", key)
    flow.tag_configure("talk", foreground="#6cb6ff" if cfg.get("dark", True) else "#0b57d0")

def flow_click(event):
    info_ = flow_info.get(flow.identify_row(event.y))
    if not info_:
        return
    kind, value = info_
    if kind == "talk":
        talk_box.set(value)
        subtabs.select(2)
        show_talk()
    else:
        chosen = next((t for t, n in titles.items() if n == value), None)
        if chosen and value != titles.get(block_box.get()):
            block_box.set(chosen)
            load_block()

flow.bind("<ButtonRelease-1>", flow_click)

# ---- Walk-ins: a UNIT line's first tile is where it appears, the second is where it walks to ----
walking = [None]

def set_start(line, x, y):
    u = re.match(UNIT, line.strip())
    rest = (" " + u[10]) if u[10] and not u[10].startswith(",") else u[10]
    return f"          UNIT {u[1]}, {u[2]}, [{x}, {y}], [{u[5]}, {u[6]}], {u[7]}, [{u[8]}], {u[9]}{rest}"

def walk_arrow(start, end, color, tag="unit"):
    if start == end:
        return
    ax, ay, bx, by = (v * 32 + 16 for v in (*start, *end))
    canvas.create_rectangle(ax - 12, ay - 12, ax + 12, ay + 12, outline=color, width=2, dash=(3, 3), tags=tag)
    canvas.create_line(ax, ay, bx, by, fill=color, width=3, arrow="last", arrowshape=(12, 14, 5), tags=tag)

def can_walk(who, start, end):
    """Is there a route from start to end over terrain this unit's class can cross?"""
    try:
        kind = class_stats[character(who)["Class"]]["MovementTypePointer"].replace("MovementTypeEntry", "")
        costs = next(r[1:] for r in rows(project / "tables/UNITS/MovementType.csv") if r and r[0] == kind)
        table_, i = chapter_row()
        terrain = unpack(int(table_[i][2].strip("$"), 16))[8192:]
        w, h, ids = current_ids()
        open_ = lambda x, y: 0 <= x < w and 0 <= y < h and int(costs[terrain[ids[y * w + x]]]) >= 0
        corner = start != end and start[0] in (0, w - 1) and start[1] in (0, h - 1)
        if corner or not (open_(*start) and open_(*end)):
            return False
        seen, todo = {start}, [start]
        while todo:
            x, y = todo.pop()
            for step in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if step not in seen and open_(*step):
                    seen.add(step)
                    todo.append(step)
        return end in seen
    except Exception:
        return True  # the terrain could not be read, so do not block the edit

def walkable(i, x, y):
    u = re.match(UNIT, lines[i].strip())
    end = int(u[5]), int(u[6])
    return (x, y) == end or can_walk(u[1], (x, y), end)

NO_ROUTE = "A walk cannot start in a map corner or without a route on foot; the game could stall."

def walk_note(changed_lines):
    """Remind the player when no event would actually show the walk."""
    for name, (a, b) in blocks.items():
        if any(a <= i < b for i in changed_lines) and not group_is_loaded(name):
            info.set("Set, but no event loads this group, so it will not walk. Add a Units appear step.")
            return
    info.set("Walk-in set. Press Save all, then build.")

def walk_start(event):
    if ai_painting[0]:
        return paint_ai(event)
    hide_card()
    hit = unit_at(event)[0]
    held_unit[0] = held_mark[0] = None
    walking[0] = hit[0] if hit else None

def group_walk(x, y):
    name = groups_.get(group_pick.get())
    if not name:
        messagebox.showinfo("Walk in", "Choose a unit group at the top first.")
        return
    picked = [i for i in range(*blocks[name]) if re.match(UNIT, lines[i].strip())]
    good = [i for i in picked if walkable(i, x, y)]
    for i in good:
        lines[i] = set_start(lines[i], x, y)
    changed()
    walk_note(good)
    if len(good) < len(picked):
        messagebox.showinfo("Walk in", f"{len(picked) - len(good)} of {len(picked)} units were left as they were. {NO_ROUTE}")

def stop_walks():
    name = groups_.get(group_pick.get())
    if not name:
        messagebox.showinfo("Walk in", "Choose a unit group at the top first.")
        return
    for i in range(*blocks[name]):
        if u := re.match(UNIT, lines[i].strip()):
            lines[i] = set_start(lines[i], u[5], u[6])
    changed()

def preview_walks():
    """A straight-line sketch of who comes from where; the game picks the real path."""
    draw_units()
    moves = []
    for i, box, pic in set(shown_units.values()):
        u = re.match(UNIT, lines[i].strip())
        dx, dy = (int(u[3]) - int(u[5])) * 32, (int(u[4]) - int(u[6])) * 32
        if dx or dy:
            canvas.move(box, dx, dy)
            canvas.move(pic, dx, dy)
            if pic in ai_marks:
                canvas.move(ai_marks[pic], dx, dy)
            moves.append((box, pic, -dx / 30, -dy / 30))

    def step(n=0):
        if n < 30 and moves and canvas.find_withtag(moves[0][0]):
            for box, pic, sx, sy in moves:
                canvas.move(box, sx, sy)
                canvas.move(pic, sx, sy)
                if pic in ai_marks:
                    canvas.move(ai_marks[pic], sx, sy)
            canvas.after(30, step, n + 1)
    canvas.after(400, step)

# ---- Gate, houses, shops and doors ----
XY = r"\[(\d+), (\d+)\]"
BADGE = {"chest": ("C", "#a3e635"), "gate": ("G", "#facc15"), "house": ("H", "#fb923c"), "shop": ("S", "#22d3ee"), "door": ("D", "#c084fc")}
feature_marks, held_mark, pending = {}, [None], [None]

# ---- Adding and removing events ----
ARRAY = {"Turn": "_TurnEventDefinitions", "Talk": "_TalkEventDefinitions"}

def add_event(kind, turn=1, phase="Player", first=None, second=None):
    """A new trigger in the chapter, with its own script in empty ROM space."""
    n = 1
    while any(l.strip() == f"PlaceEvent{files[chapter[0]].stem}T{n}" for l in lines):
        n += 1
    label = f"PlaceEvent{files[chapter[0]].stem}T{n}"
    at = next((i for i, l in enumerate(lines) if l.strip().startswith(ARRAY[kind])), None)
    if at is None:
        raise ValueError("This chapter has no list for that kind of event.")
    if room_left() < 40:
        raise ValueError("The original chapters have no room for more events.")
    flag = new_flag()
    at = next(i for i, l in enumerate(lines) if l.strip().startswith(ARRAY[kind]))
    end = next(i for i in range(at, len(lines)) if lines[i].strip().startswith("END_DEFINITION_ARRAY"))
    conditions = [f"CMP_WORD wCurrentTurn, {turn}", f"CMP_WORD wCurrentPhase, {phase}"] if kind == "Turn" else [f"CHECK_CHARS2 {first}, {second}"]
    lines[end:end] = [f"          EVENT {flag}, {label}"] + ["            " + c for c in conditions] + ["          END_DEFINITION"]
    lines.extend([label, "          PAUSE_SKIPPABLE 16", "          YIELD", "        END2", ""])
    dirty["events"] = True
    save_events()
    return label

def remove_event(label):
    """Take away whatever starts this event; added events lose their script too."""
    if label.startswith("PlaceEvent"):
        forget_names(f"{files[chapter[0]].stem}/{label}")
    for array, name, a, b in reversed(definition_spans()):
        if name == label:
            del lines[a:b + 1]
    if label.startswith("PlaceEvent"):
        body = body_of(label)
        if len(body):
            del lines[body[0]:body[-1] + 2]
    dirty["events"] = True
    save_events()

def definition_spans():
    found, array, start = [], None, None
    for i, l in enumerate(lines):
        t = l.split(";")[0].strip()
        if m := re.match(r"_(\w+?)EventDefinitions", t):
            array = m[1]
        elif t.startswith("END_DEFINITION_ARRAY"):
            array = None
        elif array and (m := re.match(r"EVENT \w+, (\w+)", t)):
            start, name = i, m[1]
        elif array and t == "END_DEFINITION" and start is not None:
            found.append((array, name, start, i))
            start = None
    return found

def open_scene(label):
    draw_flow()
    chosen = next((t for t, n in titles.items() if n == label), None)
    if not chosen:
        show_blocks(label)
    else:
        block_box.set(chosen)
        load_block()
    draw_flow()

def new_event():
    win = window("New event")
    known = nicks()
    ids = {v: k for k, v in known.items()}
    kind, turn, phase = tk.StringVar(value="On a turn"), tk.StringVar(value="2"), tk.StringVar(value="Player")
    first, second = tk.StringVar(), tk.StringVar()
    fields_ = (("Starts", kind, ["On a turn", "When two units talk"]), ("Turn number", turn, None),
               ("During", phase, ["Player", "Enemy"]), ("Talker", first, sorted(ids)), ("Talks to", second, sorted(ids)))
    for row_, (text, var, values) in enumerate(fields_):
        ttk.Label(win, text=text).grid(row=row_, column=0, sticky="e", padx=6, pady=3)
        widget = ttk.Combobox(win, textvariable=var, values=values, state="readonly", width=28) if values else ttk.Entry(win, textvariable=var, width=6)
        widget.grid(row=row_, column=1, sticky="w", padx=6)

    def ok():
        try:
            if kind.get() == "On a turn":
                if not turn.get().isdigit() or not 1 <= int(turn.get()) <= 999:
                    raise ValueError("Give a turn number from 1 to 999.")
                label = add_event("Turn", int(turn.get()), phase.get())
            else:
                if first.get() not in ids or second.get() not in ids or first.get() == second.get():
                    raise ValueError("Choose two different units.")
                label = add_event("Talk", first=ids[first.get()], second=ids[second.get()])
        except ValueError as error:
            messagebox.showerror("Not added", str(error), parent=win)
            return
        win.destroy()
        open_scene(label)
    ttk.Label(win, text="Then drag commands onto its steps.").grid(row=len(fields_), column=0, columnspan=2, pady=4)
    ttk.Button(win, text="Create", command=ok).grid(row=len(fields_) + 1, column=0, columnspan=2, pady=8)

def delete_event():
    label = titles.get(block_box.get())
    if not label or "Opening" in label or "Ending" in label or not any(n == label for _, n, _, _ in definition_spans()):
        messagebox.showinfo("Delete event", "Choose a turn, talk, house or battle event. Openings, endings and story "
                            "scenes are needed by the chapter.")
        return
    if messagebox.askyesno("Delete event", f"Stop '{block_box.get()}' from ever happening?"):
        remove_event(label)
        draw_flow()

event_bar = ttk.Frame(flow_box)
event_bar.pack(fill="x", pady=3)
ttk.Button(event_bar, text="New event...", command=new_event).pack(side="left")
ttk.Button(event_bar, text="Delete event", command=delete_event).pack(side="left", padx=4)

def location_range(text_lines):
    a = next((i for i, l in enumerate(text_lines) if l.strip().startswith("_LocationEventDefinitions")), None)
    if a is None:
        return 0, 0
    return a, next(i for i in range(a, len(text_lines)) if text_lines[i].strip().startswith("END_DEFINITION_ARRAY"))

def definitions_in(text_lines):
    """(event label, first line, last line, position) for each map location event."""
    a, b = location_range(text_lines)
    found, start, label = [], None, None
    for i in range(a, b):
        l = text_lines[i].strip()
        if m := re.match(r"EVENT \w+, (\w+)", l):
            start, label, where = i, m[1], None
        elif start is not None and (m := re.match("macroECCheckCoordinates " + XY, l)):
            where = int(m[1]), int(m[2])
        elif start is not None and l == "END_DEFINITION":
            found.append((label, start, i, where))
            start = None
    return found

def body_of(label):
    """Line numbers belonging to an event's script."""
    start = next((i for i, l in enumerate(lines) if re.match(rf"\s*{label}\b", l)), None)
    if start is None:
        return range(0)
    return range(start, next((i for i in range(start, len(lines)) if re.match(r"\s*END\d\b", lines[i])), start))

def house_line(label):
    return next((i for i in body_of(label) if "macroItemHouse " in lines[i]), None)

def shop_lines():
    """Shop positions that the chapter currently switches on."""
    active = {m[1] for l in lines if (m := re.match(r"\s*macroECShop \w+\.(\w+)", l))}
    label = None
    for i, l in enumerate(lines):
        if m := re.match(r"\s*(_\w+)\b", l):
            label = m[1]
        if (m := re.search("SHOP " + XY, l)) and label in active:
            yield i, label, (int(m[1]), int(m[2]))

def features():
    found = {}
    for label, a, b, where in definitions_in(lines):
        if where:
            kind = "gate" if label == "_EndingEvent" else "house"
            found.setdefault((kind, where), label)
    for i, label, where in shop_lines():
        found[("shop", where)] = label
    for l in lines:
        if m := re.match(r"\s*macroECDoor \w+, " + XY + r", (\w+)", l):
            found[("door", (int(m[1]), int(m[2])))] = m[3]
    a, b = location_range(lines)
    for i in range(a, b - 1):
        x_ = re.match(r"\s*CMP_BYTE wCursorXCoord, (\d+)", lines[i])
        y_ = re.match(r"\s*CMP_BYTE wCursorYCoord, (\d+)", lines[i + 1])
        if x_ and y_:
            found[("chest", (int(x_[1]), int(y_[1])))] = ""
    for _, name, _, where in chest_data():
        found[("chest", where)] = name
    return [(kind, where, label) for (kind, where), label in found.items()]

def draw_features():
    canvas.delete("feature")
    feature_marks.clear()
    for kind, (x, y), label in features():
        letter, color = BADGE[kind]
        wrong = terrain_missing(kind, (x, y)) is not None
        a = canvas.create_rectangle(x * 32, y * 32, x * 32 + 15, y * 32 + 15, fill=color,
                                    outline="red" if wrong else "black", width=3 if wrong else 1, tags="feature")
        b = canvas.create_text(x * 32 + 8, y * 32 + 8, text=letter, fill="black", font=("", 9, "bold"), tags="feature")
        feature_marks[a] = feature_marks[b] = (kind, (x, y), label)

def mark_at(event):
    x, y = canvas.canvasx(event.x), canvas.canvasy(event.y)
    hit = [feature_marks[k] for k in canvas.find_overlapping(x, y, x, y) if k in feature_marks]
    return (hit[-1] if hit else None), int(x // 32), int(y // 32)

def original_tile(kind):
    """The tile the game expects for this kind of place, taken from the untouched chapter."""
    text = original_text(files[chapter[0]]).split("\n")
    where = None
    if kind in ("gate", "house"):
        where = next((w_ for label, a, b, w_ in definitions_in(text) if w_ and (label == "_EndingEvent") == (kind == "gate")), None)
    else:
        m = re.search({"shop": "SHOP ", "chest": r"VANILLA_CHEST \w+, ", "door": r"macroECDoor \w+, "}[kind] + XY, "\n".join(text))
        where = m and (int(m[1]), int(m[2]))
    if not where:
        return None
    path = project / "tables/CHAPTERS/ChapterDataTable.csv"
    saved = path.with_name(path.name + ".original")
    name = files[chapter[0]].stem + "ChapterData"
    data = unpack(int(next(r for r in rows(saved if saved.exists() else path) if r and r[0] == name)[4].strip("$"), 16))
    at = 4 + (where[1] * (data[0] | data[1] << 8) + where[0]) * 2
    return (data[at] | data[at + 1] << 8) // 8

def terrain_missing(kind, where):
    """The tile to paint if this spot lacks the terrain the game needs, else None."""
    wanted_tile = original_tile(kind)
    if wanted_tile is None:
        return None
    table_, i = chapter_row()
    terrain = unpack(int(table_[i][2].strip("$"), 16))[8192:]
    w, h, ids = current_ids()
    if where[0] < w and where[1] < h and terrain[ids[where[1] * w + where[0]]] == terrain[wanted_tile]:
        return None
    return wanted_tile

def tile_help(kind, tile):
    name = {"gate": "gate", "house": "house door", "shop": "shop", "door": "door", "chest": "chest"}[kind]
    return (f"Red outline: the game needs a {name} tile here. Paint it in Tiled: "
            f"tileset row {tile // 32 + 1}, column {tile % 32 + 1}.")

def features_changed():
    dirty["events"] = True
    save_events()
    draw_units()

def move_feature(kind, old, new):
    if any(where == new for _, where, _ in features()):
        messagebox.showinfo("Move", "Something is already on that tile.")
        return
    if kind == "chest":
        rules, _ = read_rules(kind, old)
        write_rules(kind, old, [])
        write_rules(kind, new, rules)
        features_changed()
        return
    starts = {"gate": ("macroECCheckCoordinates",), "house": ("macroECCheckCoordinates", "macroItemHouse", "macroASMCSingleTileChangeByCoords"),
              "shop": ("SHOP",), "door": ("macroECDoor",)}[kind]
    for i, l in enumerate(lines):
        if any(s in l for s in starts):
            lines[i] = l.replace(f"[{old[0]}, {old[1]}]", f"[{new[0]}, {new[1]}]")
    features_changed()

def add_shop(x, y):
    if list(shop_lines()):
        messagebox.showinfo("Add shop", "This chapter has one shop. Drag it where you want it.")
        return
    name = next((m[1] for l in original_text(files[chapter[0]]).split("\n")
                 if (m := re.match(r"\s*macroECShop (\w+\.\w+)", l))), None)
    at = next((i for i, l in enumerate(lines) if l.strip().startswith("_ShopEventDefinitions")), None)
    if not name or at is None:
        messagebox.showinfo("Add shop", "This chapter never had a shop, so one cannot be added.")
        return
    lines.insert(at + 1, "          macroECShop " + name)
    i, _, old = next(shop_lines())
    lines[i] = re.sub("SHOP " + XY, f"SHOP [{x}, {y}]", lines[i])
    features_changed()

# ---- Houses, chests and shops: who gets what ----
ANY = "Any unit"

def chest_data():
    """Original-style chests: line number, item and position, for those switched on."""
    active = {m[1] for l in lines if (m := re.match(r"\s*macroECVanillaChest \w+, \w+\.(\w+)", l))}
    for i, l in enumerate(lines):
        if (m := re.match(r"\s*(_\w+) VANILLA_CHEST (\w+), " + XY, l)) and m[1] in active:
            yield i, m[1], m[2], (int(m[3]), int(m[4]))

def place_events(kind, where):
    """(label, first line, last line, flag) of the location events at this spot."""
    a, b = location_range(lines)
    found, start = [], None
    for i in range(a, b):
        t = lines[i].split(";")[0].strip()
        if m := re.match(r"EVENT (\w+), (\w+)", t):
            start, flag, label, body = i, m[1], m[2], []
        elif t == "END_DEFINITION" and start is not None:
            text = " ".join(body)
            x = re.search(r"CMP_BYTE wCursorXCoord, (\d+)", text)
            y = re.search(r"CMP_BYTE wCursorYCoord, (\d+)", text)
            house = re.search("macroECCheckCoordinates " + XY, text)
            spot, found_kind = ((int(x[1]), int(y[1])), "chest") if x and y else (
                ((int(house[1]), int(house[2])), "house") if house else (None, None))
            if spot == where and found_kind == kind and label != "_EndingEvent":
                who = re.search(r"aSelectedCharacterBuffer\.Character, (\w+)", text)
                found.append((label, start, i, flag, who[1] if who else None))
            start = None
        elif start is not None:
            body.append(t)
    return found

def read_rules(kind, where):
    """What each visitor gets now, and whether the script does anything this editor cannot keep."""
    rules, unusual = [], False
    known = ("macroItemHouse", "macroDialogue", "DIALOGUE", "YIELD", "macroASMCActiveUnit", "macroGiveActiveUnitItem",
             "macroASMCAddGoldWord", "macroASMCSingleTileChangeByCoords")
    for label, a, b, flag, who in place_events(kind, where):
        rule = {"who": who, "talk": None, "item": None, "gold": 0}
        for i in list(body_of(label))[1:]:
            t = lines[i].split(";")[0].strip()
            if not t:
                continue
            unusual |= not t.startswith(known)
            if m := re.search(r"\b(dialogue\w+)", t):
                rule["talk"] = m[1]
            if m := re.match(r"macroItemHouse \w+, (\w+)", t) or re.match(r"macroGiveActiveUnitItem (\w+)", t):
                rule["item"] = m[1]
            if m := re.match(r"macroASMCAddGoldWord (\d+)", t):
                rule["gold"] = int(m[1])
        rules.append(rule)
    if kind == "chest":
        rules += [{"who": None, "talk": None, "item": item, "gold": 0} for _, _, item, spot in chest_data() if spot == where]
    return rules, unusual

def new_flag():
    """A flag of its own, so that each new house or chest can only be emptied once."""
    n = 1
    while any(f"_FlagAdded{n} " in l for l in lines):
        n += 1
    at = max((i for i, l in enumerate(lines) if re.match(r"\s*_Flag\w+\s*=\s*enum\.enum\(", l)), default=None)
    if at is None:
        raise ValueError("This chapter has no flag list, so nothing new can be added.")
    lines.insert(at + 1, f"          _FlagAdded{n} = enum.enum()")
    return f"_FlagAdded{n}"

def write_rules(kind, where, rules):
    """Replace the events at a spot with one event per rule (none removes the place)."""
    x, y = where
    old = place_events(kind, where)
    flag = next((f for _, _, _, f, _ in old if f != "FlagAlwaysZero"), None)
    stale = {label for label, *_ in old if label.startswith("PlaceEvent")}
    for label, a, b, _, _ in reversed(old):
        del lines[a:b + 1]
    if kind == "chest":
        for i, name, _, spot in list(chest_data()):
            if spot == where:
                for k in reversed(range(len(lines))):
                    if re.match(rf"\s*macroECVanillaChest (\w+), \w+\.{name}\b", lines[k]):
                        flag = flag or lines[k].split()[1].rstrip(",")
                        del lines[k]
    for label in stale:
        span_ = body_of(label)
        if len(span_):
            del lines[span_[0]:span_[-1] + 2]
    if not rules:
        return
    flag = flag or new_flag()
    definitions_, scripts, n = [], [], 1
    for rule in sorted(rules, key=lambda r: r["who"] is None):
        while any(l.strip() == f"PlaceEvent{files[chapter[0]].stem}N{n}" for l in lines):
            n += 1
        label = f"PlaceEvent{files[chapter[0]].stem}N{n}"
        n += 1
        reward = kind == "chest" or rule["item"] or rule["gold"]
        definitions_ += [f"          EVENT {flag if reward else 'FlagAlwaysZero'}, {label}"]
        if not reward:
            definitions_ += [f"            TEST_FLAG_UNSET {flag}"]
        if kind == "house":
            definitions_ += [f"            macroECCheckCoordinates [{x}, {y}]"]
        else:
            definitions_ += [f"            CMP_BYTE wCursorXCoord, {x}", f"            CMP_BYTE wCursorYCoord, {y}"]
        if rule["who"]:
            definitions_ += [f"            CMP_WORD aSelectedCharacterBuffer.Character, {rule['who']}"]
        definitions_ += ["          END_DEFINITION"]
        body = []
        if kind == "chest":
            body.append(f"macroASMCSingleTileChangeByCoords [{x}, {y}], $0026")
        if rule["talk"]:
            body.append(f"macroDialogue {rule['talk']}")
        if rule["item"]:
            body += ["macroASMCActiveUnitSetUnitState UnitStateHidden", f"macroGiveActiveUnitItem {rule['item']}",
                     "macroASMCActiveUnitUnsetUnitState UnitStateHidden"]
        if rule["gold"]:
            body.append(f"macroASMCAddGoldWord {rule['gold']}")
        if kind == "house" and reward:
            body.append(f"macroASMCSingleTileChangeByCoords [{x}, {y}], $03F0")
        scripts += [label] + ["          " + l for l in body] + ["        END2", ""]
    end = location_range(lines)[1]
    lines[end:end] = definitions_
    lines.extend(scripts)

def edit_place(kind, where):
    rules, unusual = read_rules(kind, where)
    if unusual and not messagebox.askyesno("Special event", "This one does more than talk and reward (for example it recruits "
                                           "someone). Saving here removes that. Continue?"):
        return
    known = nicks()
    ids = {v: k for k, v in known.items()}
    by_label = {words[at].strip(): key for key, at in talks.items()}
    win = window(f"{'House' if kind == 'house' else 'Chest'} at {where[0]}, {where[1]}")
    table_ = ttk.Frame(win, padding=8)
    table_.pack()
    held = []
    for column, text in enumerate(("Who", "Conversation", "Item", "Gold")):
        ttk.Label(table_, text=text).grid(row=0, column=column, sticky="w", padx=4)

    def add_row(rule):
        row_ = len(held) + 1
        values = [tk.StringVar(value=known.get(rule["who"], rule["who"]) if rule["who"] else ANY),
                  tk.StringVar(value=by_label.get(rule["talk"], rule["talk"] or "(none)")),
                  tk.StringVar(value=rule["item"] or "(none)"), tk.StringVar(value=str(rule["gold"]))]
        widgets = [ttk.Combobox(table_, textvariable=values[0], values=[ANY] + sorted(ids), state="readonly", width=20),
                   ttk.Combobox(table_, textvariable=values[1], values=["(none)", "(new conversation)"] + list(talks), state="readonly", width=24),
                   ttk.Combobox(table_, textvariable=values[2], values=["(none)"] + items, state="readonly", width=18),
                   ttk.Entry(table_, textvariable=values[3], width=7)]
        for column, widget in enumerate(widgets):
            widget.grid(row=row_, column=column, padx=4, pady=2)
        entry_ = {"values": values, "removed": False}

        def drop_row():
            entry_["removed"] = True
            for widget in widgets:
                widget.grid_remove()
        widgets.append(ttk.Button(table_, text="\u2715", width=3, command=drop_row))
        widgets[-1].grid(row=row_, column=4)
        held.append(entry_)

    def save():
        new = []
        for row_ in (h for h in held if not h["removed"]):
            who, talk_, item, gold = (v.get() for v in row_["values"])
            if (who != ANY and who not in ids) or not gold.isdigit() or int(gold) > 50000:
                messagebox.showerror("Check this", "Pick a listed unit, and gold from 0 to 50000.", parent=win)
                return
            if talk_ == "(none)" and item == "(none)" and gold == "0":
                messagebox.showerror("Check this", "Each row needs a conversation, an item or gold.", parent=win)
                return
            new.append({"who": ids.get(who) if who != ANY else None, "talk": talk_,
                        "item": None if item == "(none)" else item, "gold": int(gold)})
        if len({r["who"] for r in new}) != len(new):
            messagebox.showerror("Check this", "Use each unit only once.", parent=win)
            return
        if room_left() < 30 * max(0, len(new) - len(rules)):
            messagebox.showerror("No room", "The original chapters have no room for more rows.", parent=win)
            return
        win.destroy()
        for rule in new:
            if rule["talk"] == "(new conversation)":
                rule["talk"] = create_talk(None)
            elif rule["talk"] == "(none)":
                rule["talk"] = None
            elif rule["talk"] in talks:
                rule["talk"] = words[talks[rule["talk"]]].strip()
        write_rules(kind, where, new)
        features_changed()

    for rule in rules or [{"who": None, "talk": None, "item": "Vulnerary", "gold": 0}]:
        add_row(rule)
    buttons_ = ttk.Frame(win, padding=8)
    buttons_.pack(fill="x")
    ttk.Button(buttons_, text="Add unit", command=lambda: add_row({"who": None, "talk": None, "item": None, "gold": 0})).pack(side="left")
    ttk.Button(buttons_, text="Save", command=save).pack(side="left", padx=8)
    note = "A unit's own row wins over Any unit. Edit the words in the Dialogue tab."
    if kind == "chest":
        note += "\nOpening still needs a thief or a chest key."
    ttk.Label(win, text=note, padding=8).pack(anchor="w")
    return add_row, save, held

def edit_shop(label):
    i = next(i for i, name, _ in shop_lines() if name == label)
    m = re.search(r"(SHOP \[\d+, \d+\], )\[(.*?)\]", lines[i])
    stock = [v.strip() for v in m[2].split(",") if v.strip()]
    original = re.search(rf"{label} SHOP \[\d+, \d+\], \[(.*?)\]", original_text(files[chapter[0]]))
    limit = len((original[1] if original else m[2]).split(",")) + 4
    win = window("Shop stock")
    box = tk.Listbox(win, height=12, width=30, exportselection=False, bg=steps.cget("bg"), fg=steps.cget("fg"))
    box.pack(padx=8, pady=8)
    box.insert("end", *stock)
    pick_ = tk.StringVar(value="Vulnerary")
    ttk.Combobox(win, textvariable=pick_, values=items, state="readonly", width=28).pack(padx=8)
    row_ = ttk.Frame(win, padding=8)
    row_.pack()

    def add():
        if box.size() >= limit:
            messagebox.showinfo("Shop", f"This shop can hold {limit} items.", parent=win)
        elif pick_.get() in items:
            box.insert("end", pick_.get())

    def remove_():
        if box.curselection():
            box.delete(box.curselection()[0])

    def save():
        new = box.get(0, "end")
        if not new:
            messagebox.showinfo("Shop", "A shop needs at least one item.", parent=win)
            return
        lines[i] = lines[i].replace(m[0], m[1] + "[" + ", ".join(new) + "]")
        win.destroy()
        features_changed()
    for text, command in (("Add item", add), ("Remove", remove_), ("Save", save)):
        ttk.Button(row_, text=text, command=command).pack(side="left", padx=3)
    return add, save

def add_place(kind, x, y):
    if any(where == (x, y) for _, where, _ in features()):
        messagebox.showinfo("Add", "Something is already on that tile.")
        return
    if room_left() < 40:
        messagebox.showinfo("Add", "The original chapters have no room for more.")
        return
    edit_place(kind, (x, y))

def add_house(x, y):
    add_place("house", x, y)

def add_chest(x, y):
    add_place("chest", x, y)

def edit_feature(kind, label, where=None):
    if kind == "shop":
        edit_shop(label)
    elif kind in ("house", "chest"):
        edit_place(kind, where)

ai_painting = [False]
paint_pick = tk.StringVar(value="Charge")

def set_painting(on):
    ai_painting[0] = on
    held_unit[0] = held_mark[0] = walking[0] = pending[0] = None
    hide_card()
    paint_button.config(text="Done setting AI" if on else "Set AI by clicking")
    canvas.config(cursor="hand2" if on else "")
    info.set("Click each unit to give it this AI. Press Done or Esc to stop." if on else "")

def paint_ai(event):
    hit = unit_at(event)[0]
    if not hit:
        return
    i = hit[0]
    u = re.match(UNIT, lines[i].strip())
    name = nicks().get(u[1], u[1])
    if u[2] == "Player":
        info.set(f"{name} is a player unit, so it has no AI to set.")
        return
    pair = BEHAVIORS[paint_pick.get()][0]
    if ai_of(lines[i]) != pair:  # an untouched setting keeps its original spelling
        lines[i] = set_ai(lines[i], pair)
        changed()
    info.set(f"{name}: {paint_pick.get()}\nPress Save all to keep it.")

def map_press(event):
    if ai_painting[0]:
        return paint_ai(event)
    mark, x, y = mark_at(event)
    photo, w, h = drawn.get(chapter[0], (None, 0, 0))
    if pending[0] and x < w and y < h:
        add, pending[0] = pending[0], None
        add(x, y)
    elif mark:
        held_mark[0] = mark
        tile = terrain_missing(mark[0], mark[1])
        info.set(tile_help(mark[0], tile) if tile is not None else
                 {"gate": "Gate (seize point)", "house": "House", "shop": "Shop", "door": "Door", "chest": "Chest"}[mark[0]])
    else:
        press(event)

def map_drag(event):
    if walking[0] is not None:
        u = re.match(UNIT, lines[walking[0]].strip())
        canvas.delete("aim")
        walk_arrow((int(canvas.canvasx(event.x) // 32), int(canvas.canvasy(event.y) // 32)),
                   (int(u[5]), int(u[6])), "#facc15", "aim")
    elif not held_mark[0]:
        drag(event)

def map_drop(event):
    if walking[0] is not None:
        i, walking[0] = walking[0], None
        canvas.delete("aim")
        _, w, h = drawn[chapter[0]]
        x, y = int(canvas.canvasx(event.x) // 32), int(canvas.canvasy(event.y) // 32)
        if 0 <= x < w and 0 <= y < h:
            if not walkable(i, x, y):
                info.set(NO_ROUTE)
                return
            lines[i] = set_start(lines[i], x, y)
            changed()
            walk_note([i])
        return
    if not held_mark[0]:
        return drop(event)
    (kind, old, label), held_mark[0] = held_mark[0], None
    photo, w, h = drawn[chapter[0]]
    new = int(canvas.canvasx(event.x) // 32), int(canvas.canvasy(event.y) // 32)
    if new != old and 0 <= new[0] < w and 0 <= new[1] < h:
        move_feature(kind, old, new)
        tile = terrain_missing(kind, new)
        if tile is not None:
            info.set(tile_help(kind, tile))

def map_right(event):
    mark = mark_at(event)[0]
    if not mark:
        return remove(event)
    kind, where, label = mark
    if kind not in ("house", "shop", "chest"):
        messagebox.showinfo("Remove", "This can be moved, but not removed.")
    elif messagebox.askyesno("Remove", f"Remove this {kind}?"):
        if kind in ("house", "chest"):
            write_rules(kind, where, [])
        else:
            lines[:] = [l for l in lines if not re.match(rf"\s*macroECShop \w+\.{label}\b", l)]
        features_changed()

# ---- Character details (hover card and the middle-click window) ----
STATS = ("HP", "STR", "MAG", "SKL", "SPD", "DEF", "CON", "LUK", "MOV")
RANKS = [w + "Rank" for w in ("Sword", "Lance", "Axe", "Bow", "Staff", "Fire", "Thunder", "Wind", "Light", "Dark")]
SKILLS = {1: "Dance Steal FakeImmortal Bargain Renewal Mount MountMove Noncombatant".split(),
          2: "Adept Charm Anchor Miracle Vantage Accost Pavise Nihil".split(),
          3: "Wrath Astra Luna Sol Paragon Scroll Brave Immortal".split()}
auto_file = project / "tables/UNITS/AutolevelData.csv"
schemes = {}
if auto_file.exists():
    table_rows_ = rows(auto_file)
    schemes = {r[0]: dict(zip(table_rows_[0][1:], r[1:])) for r in table_rows_[1:] if r and r[0]}

def spaced(name):
    return re.sub(r"(?<=[a-z])(?=[A-Z0-9])", " ", name)

def number_of(text):
    try:
        return int(str(text).replace("$", "0x"), 0)
    except ValueError:
        return 0

def character(name):
    keep()  # include edits still sitting on the Characters tab
    return dict(zip(head, chars[name]))

def skill_names(text):
    return [s.strip() for s in text.split("|") if s.strip() not in ("", "None")]

def skills_of(char):
    """The character's own skills, then any extra ones the class gives."""
    base = class_stats.get(char.get("Class"), {})
    own = [s for n in SKILLS for s in skill_names(char.get(f"Skills{n}", ""))]
    extra = [s for n in SKILLS for s in skill_names(base.get(f"Skills{n}", "")) if s not in own]
    return [spaced(re.sub(r"^Skill\d", "", s)) for s in own], [spaced(re.sub(r"^Skill\d", "", s)) for s in extra]

def stats_of(char, level):
    """(stat, value) pairs, and whether they are only averages for a randomly levelled unit."""
    base = class_stats.get(char.get("Class"), {})
    auto = char.get("HPOrAutolevel", "").startswith("-")
    growths = schemes.get(char.get("HPOrAutolevel", "").lstrip("-"), {})
    out = []
    for stat in STATS:
        start = number_of(base.get(stat, 0))
        if auto:  # the game rolls 0-3 (MOV: 10% chance of 1), then growths for each level
            value = round(start + (0.1 if stat == "MOV" else 1.5) + number_of(growths.get(stat, 0)) * max(level - 1, 0) / 100)
            out.append((stat, f"~{value}"))
        else:
            out.append((stat, str(start + number_of(char.get("HPOrAutolevel" if stat == "HP" else stat, 0)))))
    return out, auto

def save_character(name, changes):
    """Write only these columns of one character to the table, and update what is open."""
    if not changes:
        return
    backup(char_file)
    disk = rows(char_file)
    for r in disk:
        if r and r[0] == name:
            for h, value in changes.items():
                r[disk[0].index(h)] = value
    with open(char_file, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(disk)
    for h, value in changes.items():
        chars[name][head.index(h)] = value
        if current[0] == name:
            fields[h].set(value)

def character_panel(win):
    """Class, stats, ranks and skills. Returns load(name) and changes(), which is None if something is wrong."""
    frame = ttk.Frame(win, padding=6)
    frame.grid(row=0, column=1, sticky="n")
    shown, original = [None], {}
    keys = ["Class", "HPOrAutolevel"] + list(STATS[1:]) + RANKS
    var = {h: tk.StringVar(master=win) for h in keys}
    flags = {(n, f): tk.BooleanVar(master=win) for n in SKILLS for f in SKILLS[n]}
    total = {s: ttk.Label(frame, width=12) for s in STATS}
    entries = []
    ttk.Label(frame, text="Class").grid(row=0, column=0, sticky="e", padx=4)
    ttk.Combobox(frame, textvariable=var["Class"], values=list(class_stats), state="readonly", width=24).grid(
        row=0, column=1, columnspan=4, sticky="w", pady=2)
    ttk.Label(frame, text="Stat (own)").grid(row=1, column=1, sticky="w")
    ttk.Label(frame, text="With class").grid(row=1, column=2, sticky="w", padx=6)
    ttk.Label(frame, text="Weapon rank").grid(row=1, column=4, sticky="w")
    for k, stat in enumerate(STATS):
        key = "HPOrAutolevel" if stat == "HP" else stat
        ttk.Label(frame, text=stat).grid(row=2 + k, column=0, sticky="e", padx=4)
        if stat == "HP":
            widget = ttk.Combobox(frame, textvariable=var[key], values=["0"] + ["-" + s for s in schemes], width=18)
        else:
            widget = ttk.Entry(frame, textvariable=var[key], width=6)
            entries.append(widget)
        widget.grid(row=2 + k, column=1, sticky="w", pady=1)
        total[stat].grid(row=2 + k, column=2, sticky="w", padx=6)
    ranks = ["None"] + ["Rank" + c for c in "EDCBA"]
    for k, key in enumerate(RANKS):
        ttk.Label(frame, text=key[:-4]).grid(row=2 + k, column=3, sticky="e", padx=(12, 4))
        ttk.Combobox(frame, textvariable=var[key], values=ranks, width=10).grid(row=2 + k, column=4, pady=1)
    boxes = ttk.Frame(frame)
    boxes.grid(row=13, column=0, columnspan=5, pady=(10, 0), sticky="w")
    ttk.Label(boxes, text="Skills of this character").grid(row=0, column=0, columnspan=3, sticky="w")
    for col, n in enumerate(SKILLS):
        for k, f in enumerate(SKILLS[n]):
            ttk.Checkbutton(boxes, text=spaced(f), variable=flags[n, f]).grid(row=k + 1, column=col, sticky="w", padx=(0, 16))
    note = ttk.Label(frame, wraplength=440, justify="left")
    note.grid(row=14, column=0, columnspan=5, sticky="w", pady=(6, 0))

    def update(*_):
        char = dict(original, **{h: v.get() for h, v in var.items()})
        level_stats, auto = stats_of(char, 1)
        for stat, value in level_stats:
            total[stat].config(text=value + (" at Lv 1" if auto else ""))
        for widget in entries:
            widget.state(["disabled" if auto else "!disabled"])
        extra = skills_of(dict(char, Skills1="", Skills2="", Skills3=""))[1]
        text = "The class also gives: " + (", ".join(extra) or "no skills")
        if auto:
            text += "\nThis character levels at random (an autolevel scheme), so the game ignores its own stats."
        note.config(text=text)

    for v in var.values():
        v.trace_add("write", update)

    def load(name):
        shown[0] = name
        original.clear()
        original.update(character(name))
        for n, f in flags:
            flags[n, f].set(f"Skill{n}{f}" in skill_names(original.get(f"Skills{n}", "")))
        for h in keys:
            var[h].set(original.get(h, ""))

    def changes():
        out = {h: v.get().strip() for h, v in var.items() if h in original and v.get().strip() != original[h]}
        wrong = []
        for h, value in out.items():
            if h == "Class":
                ok_ = value in class_stats
            elif h in RANKS:
                ok_ = bool(re.fullmatch(r"None|Rank[A-E](\+\d+)?|\d+", value))
            elif h == "HPOrAutolevel":
                ok_ = value[1:] in schemes if value.startswith("-") else value.isdigit() and int(value) <= 80
            else:
                ok_ = value.isdigit() and int(value) <= 99
            if not ok_:
                wrong.append(f"{'HP' if h == 'HPOrAutolevel' else h}: {value or '(empty)'}")
        if wrong:
            messagebox.showerror("Check the character", "These values are not valid:\n" + "\n".join(wrong), parent=win)
            return None
        for n in SKILLS:
            key = f"Skills{n}"
            if key not in original:
                continue
            had = skill_names(original[key])
            unknown = [s for s in had if s[6:] not in SKILLS[n]]
            now = unknown + [f"Skill{n}{f}" for f in SKILLS[n] if flags[n, f].get()]
            if set(now) != set(had):
                out[key] = " | ".join(now) or "None"
        # a character still using its old class's usual map sprite gets the new class's
        if "Class" in out:
            old = class_stats.get(original["Class"], {}).get("DefaultMapSprite")
            new = class_stats[out["Class"]].get("DefaultMapSprite")
            if new and original.get("MapSprite") == old:
                out["MapSprite"] = new
        return out

    return load, changes

card = [None, None]  # the hover window and the unit line it describes

def hide_card(_=None):
    canvas.delete("range")
    if card[0]:
        card[0].destroy()
    card[:] = [None, None]

def build_card(i, stacked):
    u = re.match(UNIT, lines[i].strip())
    char = character(u[1])
    level = number_of(u[9])
    stats, auto = stats_of(char, level)
    frame = ttk.Frame(root, padding=8, borderwidth=2, relief="solid")
    top_ = ttk.Frame(frame)
    top_.pack(anchor="w")
    ttk.Label(top_, image=face(pid_of(u[1]))).pack(side="left", padx=(0, 8))
    ttk.Label(top_, justify="left", text=f"{nicks().get(u[1], u[1])}\n{spaced(char.get('Class', ''))}\n"
              f"Level {u[9]}  {u[2]}").pack(side="left")
    grid = ttk.Frame(frame)
    grid.pack(anchor="w", pady=6)
    for k, (stat, value) in enumerate(stats):
        ttk.Label(grid, text=stat).grid(row=k % 5, column=k // 5 * 2, sticky="w")
        ttk.Label(grid, text=value, width=5, anchor="e").grid(row=k % 5, column=k // 5 * 2 + 1, padx=(4, 18))
    if auto:
        ttk.Label(frame, text="~ average; the game rolls these randomly", wraplength=240).pack(anchor="w")
    if u[2] != "Player":
        ttk.Label(frame, justify="left", wraplength=240, text="AI behavior\n" + describe_ai(ai_of(lines[i]))).pack(anchor="w", pady=(4, 0))
    held = [spaced(v.strip()) for v in u[8].split(",") if v.strip()]
    ttk.Label(frame, justify="left", text="Inventory\n" + "\n".join("  " + v for v in held or ["(empty)"])).pack(anchor="w", pady=(4, 0))
    own, extra = skills_of(char)
    skills = own + [s + " (class)" for s in extra]
    ttk.Label(frame, justify="left", text="Skills\n" + "\n".join("  " + s for s in skills or ["(none)"])).pack(anchor="w", pady=(6, 0))
    if stacked > 1:
        ttk.Label(frame, text=f"{stacked - 1} more on this tile (choose a group)").pack(anchor="w", pady=(6, 0))
    return frame

# ---- Movement and attack range of the unit under the pointer ----
range_cache = {}

def shade(color):
    """A see-through square; tkinter draws the image's transparency."""
    if color not in range_cache:
        img = Image.new("RGBA", (32, 32), color + (150,))
        img.paste(color + (100,), (1, 1, 31, 31))
        range_cache[color] = ImageTk.PhotoImage(img)
    return range_cache[color]

def ranges(i):
    """(tiles the unit can move over, further tiles its weapons reach)."""
    u = re.match(UNIT, lines[i].strip())
    char = character(u[1])
    base = class_stats[char["Class"]]
    move = number_of(base.get("MOV", 0))
    if not char.get("HPOrAutolevel", "").startswith("-"):  # random units may roll +1; show the usual value
        move += number_of(char.get("MOV", 0))
    kind = base["MovementTypePointer"].replace("MovementTypeEntry", "")
    costs = next(r[1:] for r in rows(project / "tables/UNITS/MovementType.csv") if r and r[0] == kind)
    table_, n = chapter_row()
    pointer = table_[n][2].strip("$")
    if ("terrain", pointer) not in range_cache:
        range_cache["terrain", pointer] = unpack(int(pointer, 16))[8192:]
    terrain = range_cache["terrain", pointer]
    w, h, ids = current_ids()
    others, hostile = set(), set()
    for j in {v[0] for v in shown_units.values()} - {i}:  # the units drawn on the map
        o = re.match(UNIT, lines[j].strip())
        at = int(o[5]), int(o[6])
        others.add(at)
        if (o[2] == "Enemy") != (u[2] == "Enemy"):
            hostile.add(at)
    start = int(u[5]), int(u[6])
    best, todo = {start: 0}, [(0, start)]
    while todo:
        spent, (x, y) = heapq.heappop(todo)
        if spent > best[x, y]:
            continue
        for at in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if not (0 <= at[0] < w and 0 <= at[1] < h) or at in hostile:
                continue
            cost = int(costs[terrain[ids[at[1] * w + at[0]]]])
            total = spent + cost
            if cost >= 0 and total <= move and total < best.get(at, move + 1):
                best[at] = total
                heapq.heappush(todo, (total, at))
    have = ranks_of(char)
    reach = set()
    for item in (v.strip() for v in u[8].split(",")):
        data = item_info.get(item, {})
        if "TraitWeapon" not in data.get("Traits", "") or data.get("Type") == "TypeStaff" or not can_use(item, have):
            continue
        low, high = number_of(data.get("MinRange", 0)), number_of(data.get("MaxRange", 0))
        for dx in range(-high, high + 1):
            for dy in range(-(high - abs(dx)), high - abs(dx) + 1):
                if abs(dx) + abs(dy) >= low:
                    reach.add((dx, dy))
    attack = {(x + dx, y + dy) for x, y in best if (x, y) not in others for dx, dy in reach
              if 0 <= x + dx < w and 0 <= y + dy < h}
    return set(best), attack - set(best)

def draw_ranges(i):
    canvas.delete("range")
    try:
        moves, attack = ranges(i)
    except Exception as error:
        info.set(f"Range not shown: {error}")
        return
    for tiles, color in ((moves, (40, 110, 255)), (attack, (235, 40, 40))):
        for x, y in tiles:
            canvas.create_image(x * 32, y * 32, image=shade(color), anchor="nw", tags="range")
    canvas.tag_raise("range", "map")  # above the map, under units and markers

def hover(event):
    hit = unit_at(event)[0]
    if not hit:
        hide_card()
        return
    if card[1] != hit[0]:
        hide_card()
        x, y = canvas.canvasx(event.x), canvas.canvasy(event.y)
        stacked = len({shown_units[k][0] for k in canvas.find_overlapping(x, y, x, y) if k in shown_units})
        card[:] = [build_card(hit[0], stacked), hit[0]]
        draw_ranges(hit[0])
        card[0].update_idletasks()
    # beside the pointer, never under it, and inside the program window
    w, h = card[0].winfo_reqwidth(), card[0].winfo_reqheight()
    px, py = event.x_root - root.winfo_rootx(), event.y_root - root.winfo_rooty()
    left_ = px + 20 if px + 20 + w <= root.winfo_width() else px - 20 - w
    card[0].place(x=max(0, left_), y=max(0, min(py - 20, root.winfo_height() - h)))
    card[0].lift()

def modify_unit(event):
    """Double, middle or Shift+click: a house, shop or chest opens its own window; a unit opens the unit window."""
    if ai_painting[0]:  # a quick second click must not open the unit window
        return paint_ai(event)
    held_mark[0] = None
    mark, x, y = mark_at(event)
    if not mark and not unit_at(event)[0]:  # anywhere on the tile counts
        mark = next((m for m in features() if m[1] == (x, y)), None)
    if mark and mark[0] in ("house", "shop", "chest"):
        hide_card()
        edit_feature(mark[0], mark[2], mark[1])
    else:
        open_unit(event)

def clear_tile(event):
    w, h, ids = current_ids()
    x, y = int(canvas.canvasx(event.x) // 32), int(canvas.canvasy(event.y) // 32)
    if x < w and y < h:
        ids[y * w + x] = max(set(ids), key=ids.count)
        try:
            save_map(w, h, ids)
        except Exception as error:
            messagebox.showerror("Clear tile", str(error))

old_mac = root.tk.call("tk", "windowingsystem") == "aqua" and tk.TkVersion < 8.7
MIDDLE, RIGHT = (3, 2) if old_mac else (2, 3)
canvas.bind(f"<Shift-Button-{RIGHT}>", clear_tile)

def want(action):
    set_painting(False)
    pending[0] = action
    info.set("Now click the tile.")

ttk.Combobox(ai_row, textvariable=paint_pick, values=list(BEHAVIORS), state="readonly", width=28).pack(fill="x")
paint_button = ttk.Button(ai_row, text="Set AI by clicking", command=lambda: set_painting(not ai_painting[0]))
paint_button.pack(fill="x", pady=(3, 0))
root.bind("<Escape>", lambda e: ai_painting[0] and set_painting(False), add="+")
ttk.Label(tool, text="G gate  H house  S shop  D door").pack(anchor="w", pady=(8, 2))
ttk.Button(map_buttons, text="Add house", command=lambda: want(add_house)).grid(row=2, column=0, columnspan=2, sticky="ew", padx=1, pady=1)
ttk.Button(map_buttons, text="Add shop", command=lambda: want(add_shop)).grid(row=3, column=0, sticky="ew", padx=1, pady=1)
ttk.Button(map_buttons, text="Add chest", command=lambda: want(add_chest)).grid(row=3, column=1, sticky="ew", padx=1, pady=1)
for k, (text, command) in enumerate((("Group walks in from...", lambda: want(group_walk)), ("Stop group walking", stop_walks),
                                     ("Preview walk-ins", preview_walks))):
    ttk.Button(map_buttons, text=text, command=command).grid(row=4 + k, column=0, columnspan=2, sticky="ew", padx=1, pady=1)
legend = ttk.Frame(mframe, padding=(0, 4))  # under the map, where it is never cut off
legend.pack(side="bottom", fill="x", before=canvas)
for k, (kind, text) in enumerate((("boot", "Move to attack / other"), ("yellow", "Move when it can attack"),
                                  ("orange", "Wait, then charge"), ("charge", "Charges"),
                                  ("shield", "Guard: doesn't move"), ("leaf", "Never attacks"))):
    ttk.Label(legend, image=ai_icon(kind), text=" " + text, compound="left").grid(
        row=k // 3, column=k % 3, sticky="w", padx=(0, 14), pady=1)
ttk.Label(tool, text="Ctrl+drag a unit: set where it walks from\n(drag back onto it to cancel)").pack(anchor="w")
for sequence, handler in (("<Control-Button-1>", walk_start), ("<Button-1>", map_press), ("<B1-Motion>", map_drag), ("<ButtonRelease-1>", map_drop),
                          ("<Double-Button-1>", modify_unit), (f"<Button-{RIGHT}>", map_right),
                          (f"<Button-{MIDDLE}>", modify_unit), ("<Shift-Button-1>", modify_unit),
                          ("<Motion>", hover), ("<Leave>", hide_card)):
    canvas.bind(sequence, handler)

# ---- Objectives ----
# Win and lose conditions are written as event definitions marked with a comment, so this window can read them
# back and rewrite them. Counting is by character ID, so a generic enemy type counts as one entry.
OBJ = "; FE5S-OBJ "

def defeat_label():
    return f"PlaceEvent{files[chapter[0]].stem}Defeat"

def objective_marks():
    """(first line, last line, kind, args) of every objective event written by this window."""
    found, start, mark = [], None, []
    for i, l in enumerate(lines):
        if OBJ in l and re.match(r"\s*EVENT\s", l):
            start, mark = i, l.split(OBJ, 1)[1].split()
        elif start is not None and l.split(";")[0].strip() == "END_DEFINITION":
            found.append((start, i, mark[0], mark[1:]))
            start = None
    return found

def read_objectives():
    goals = {"rout": None, "kill": None, "survive": None, "lossunit": [], "lossturns": None}
    for a, b, kind, args in objective_marks():
        try:
            if kind == "rout":
                goals["rout"] = int(args[0])
            elif kind == "kill":
                goals["kill"] = (int(args[0]), args[1].split(","))
            elif kind == "survive":
                goals["survive"] = int(args[0])
            elif kind == "lossunit" and args[0] not in goals["lossunit"]:
                goals["lossunit"].append(args[0])
            elif kind == "lossturns":
                goals["lossturns"] = int(args[0])
        except (IndexError, ValueError):
            pass
    return goals

def gate_span():
    """(first line, last line) of the seize-the-gate event, or None."""
    return next(((a, b) for label, a, b, where in definitions_in(lines) if label == "_EndingEvent" and where), None)

def original_gate():
    text = original_text(files[chapter[0]]).split("\n")
    return next((text[a:b + 1] for label, a, b, where in definitions_in(text) if label == "_EndingEvent" and where), None)

def roster(side_):
    """Characters placed on the map on this side, in the order they appear."""
    out = []
    for l in lines:
        u = re.match(UNIT, l.strip())
        if u and u[2] == side_ and u[1] in chars and u[1] not in out:
            out.append(u[1])
    return out

def countable_enemies():
    """(enemies that can be counted by character ID, enemies that cannot).
    Units are counted by ID, so an enemy whose ID is also used by a player or NPC unit could never reach zero."""
    shared = set(roster("Player")) | set(roster("NPC"))
    enemies = roster("Enemy")
    return [w for w in enemies if w not in shared], [w for w in enemies if w in shared]

def sync_rout():
    """Keep each rout objective's list of enemies in step with the units now on the map."""
    marks = [m for m in objective_marks() if m[2] == "rout"]
    if not marks:
        return
    fresh, _ = countable_enemies()
    if not fresh:
        return
    for a, b, kind, args in reversed(marks):
        keep = [l for l in lines[a + 1:b] if "CHECK_NUM_UNITS_LTE" not in l]
        lines[a + 1:b] = keep + [f"            CHECK_NUM_UNITS_LTE {who}, 0" for who in fresh]

def array_end(name):
    at = next((i for i, l in enumerate(lines) if l.split(";")[0].strip().startswith(name)), None)
    if at is None:
        raise ValueError("This chapter has no " + name.strip("_") + " list, so this objective cannot be added.")
    return next(i for i in range(at, len(lines)) if lines[i].split(";")[0].strip().startswith("END_DEFINITION_ARRAY"))

def objective_event(target, tag, conditions):
    return ([f"          EVENT FlagAlwaysZero, {target}  {OBJ}{tag}"] + ["            " + c for c in conditions]
            + ["          END_DEFINITION"])

def after_turn(n):
    return [f"CMP_WORD_RANGE wCurrentTurn, {n}, $FFFF"] if n > 1 else []

def apply_objectives(seize, rout, kill, survive, lose_units, lose_turns):
    """rout: first turn or None. kill: (first turn, [characters]) or None. survive, lose_turns: turns or None."""
    stem = files[chapter[0]].stem
    saved, before = lines[:], room_left()
    try:
        for a, b, kind, args in reversed(objective_marks()):
            del lines[a:b + 1]
        body = body_of(defeat_label())
        if len(body):
            del lines[body[0]:body[-1] + 2]
        gate = gate_span()
        if seize and not gate:
            block = cfg.get("gates", {}).get(stem) or original_gate()
            if not block:
                raise ValueError("This chapter has no seize point to bring back.")
            end = location_range(lines)[1]
            lines[end:end] = block
        elif gate and not seize:
            cfg.setdefault("gates", {})[stem] = lines[gate[0]:gate[1] + 1]
            del lines[gate[0]:gate[1] + 1]
        adds = {"_TurnEventDefinitions": [], "_AfterActionEventDefinitions": []}
        counted, skipped = countable_enemies()
        if rout is not None:
            if not counted:
                raise ValueError("Rout needs at least one enemy that no player or NPC unit shares an ID with.")
            conditions = after_turn(rout) + [f"CHECK_NUM_UNITS_LTE {who}, 0" for who in counted]
            adds["_AfterActionEventDefinitions"] += objective_event("_EndingEvent", f"rout {rout}", conditions)
            # a last enemy lost in the enemy phase is only noticed after the next player action, so also check when the player phase starts
            adds["_TurnEventDefinitions"] += objective_event("_EndingEvent", f"rout {rout}", conditions + ["CMP_WORD wCurrentPhase, Player"])
        if kill:
            conditions = after_turn(kill[0]) + [f"CHECK_NUM_UNITS_LTE {who}, 0" for who in kill[1]]
            tag = f"kill {kill[0]} {','.join(kill[1])}"
            adds["_AfterActionEventDefinitions"] += objective_event("_EndingEvent", tag, conditions)
            adds["_TurnEventDefinitions"] += objective_event("_EndingEvent", tag, conditions + ["CMP_WORD wCurrentPhase, Player"])
        if survive:
            adds["_TurnEventDefinitions"] += objective_event("_EndingEvent", f"survive {survive}", [
                f"CMP_WORD_RANGE wCurrentTurn, {survive + 1}, $FFFF", "CMP_WORD wCurrentPhase, Player"])
        for who in lose_units:
            adds["_AfterActionEventDefinitions"] += objective_event(defeat_label(), f"lossunit {who}", [f"CHECK_NUM_UNITS_LTE {who}, 0"])
            adds["_TurnEventDefinitions"] += objective_event(defeat_label(), f"lossunit {who}", [f"CHECK_NUM_UNITS_LTE {who}, 0"])
        if lose_turns:
            adds["_TurnEventDefinitions"] += objective_event(defeat_label(), f"lossturns {lose_turns}", [
                f"CMP_WORD_RANGE wCurrentTurn, {lose_turns + 1}, $FFFF", "CMP_WORD wCurrentPhase, Player"])
        for name in sorted((n for n in adds if adds[n]), key=array_end, reverse=True):
            end = array_end(name)
            lines[end:end] = adds[name]
        if lose_units or lose_turns:
            lines.extend([f"{defeat_label()}  {OBJ}script", "          PLAY_SOUND_FORCED $00E0", "          PAUSE_SKIPPABLE 32",
                          "          YIELD", "          macroASMCGameOver", "        END1", ""])
        if room_left() < 0 and room_left() < before:
            raise ValueError("The original chapters have no room for that many objective steps. Choose fewer units.")
    except Exception:
        lines[:] = saved
        raise
    CONFIG.write_text(json.dumps(cfg))
    dirty["events"] = True
    save_events()
    draw_units()
    return skipped if rout is not None else []

def describe_objectives():
    goals, known = read_objectives(), nicks()
    names_ = lambda ids: ", ".join(known.get(i, i) for i in ids)
    win = (["seize the gate"] if gate_span() else [])
    if goals["rout"] is not None:
        win.append("rout the enemy" + (f" (from turn {goals['rout']})" if goals["rout"] > 1 else ""))
    if goals["kill"]:
        win.append("defeat " + names_(goals["kill"][1]))
    if goals["survive"]:
        win.append(f"survive {goals['survive']} turns")
    # the game itself always ends when the lord, Leif, dies
    lose = ["Lord dies"] + [known.get(i, i) + " dies" for i in goals["lossunit"] if i != "Leif"]
    if files[chapter[0]].stem == "Chapter23":  # the game also ends if Ced falls here
        lose.insert(1, "Ced dies")
    if goals["lossturns"]:
        lose.append(f"more than {goals['lossturns']} turns")
    return "\nor ".join(win) or "none set", "\nor ".join(lose)

def edit_objectives():
    if chapter[0] is None:
        return
    known = nicks()
    goals, gate = read_objectives(), gate_span()
    can_seize = bool(gate or cfg.get("gates", {}).get(files[chapter[0]].stem) or original_gate())
    win = window("Objectives")
    form = ttk.Frame(win, padding=10)
    form.pack()
    seize = tk.BooleanVar(win, value=bool(gate))
    rout, rout_turn = tk.BooleanVar(win, value=goals["rout"] is not None), tk.StringVar(win, value=str(goals["rout"] or 1))
    kill, kill_turn = tk.BooleanVar(win, value=bool(goals["kill"])), tk.StringVar(win, value=str(goals["kill"][0] if goals["kill"] else 1))
    survive, survive_turns = tk.BooleanVar(win, value=bool(goals["survive"])), tk.StringVar(win, value=str(goals["survive"] or 10))
    limit, limit_turns = tk.BooleanVar(win, value=bool(goals["lossturns"])), tk.StringVar(win, value=str(goals["lossturns"] or 20))
    enemies, players = roster("Enemy"), roster("Player") + [p for p in roster("NPC") if p not in roster("Player")]

    def picker(parent, ids, chosen):
        box = tk.Listbox(parent, selectmode="multiple", exportselection=False, height=6, width=30,
                         bg=steps.cget("bg"), fg=steps.cget("fg"), selectbackground="#4a6fa5")
        box.insert("end", *[known.get(i, i) for i in ids])
        for k, i in enumerate(ids):
            if i in chosen:
                box.selection_set(k)
        return box

    ttk.Label(form, text="Victory (any one of these ends the chapter)", font=("", 11, "bold")).grid(row=0, column=0, columnspan=3, sticky="w")
    seize_box = ttk.Checkbutton(form, text="Seize the gate", variable=seize, state="normal" if can_seize else "disabled")
    seize_box.grid(row=1, column=0, columnspan=3, sticky="w")
    ttk.Checkbutton(form, text="Rout: defeat every enemy", variable=rout).grid(row=2, column=0, sticky="w")
    ttk.Label(form, text="not before turn").grid(row=2, column=1, sticky="e")
    ttk.Entry(form, textvariable=rout_turn, width=5).grid(row=2, column=2, sticky="w")
    ttk.Checkbutton(form, text="Defeat selected enemies (all of them)", variable=kill).grid(row=3, column=0, sticky="w", pady=(6, 0))
    ttk.Label(form, text="not before turn").grid(row=3, column=1, sticky="e")
    ttk.Entry(form, textvariable=kill_turn, width=5).grid(row=3, column=2, sticky="w")
    kill_list = picker(form, enemies, goals["kill"][1] if goals["kill"] else [])
    kill_list.grid(row=4, column=0, columnspan=3, sticky="we")
    ttk.Checkbutton(form, text="Survive this many turns", variable=survive).grid(row=5, column=0, sticky="w", pady=(6, 0))
    ttk.Entry(form, textvariable=survive_turns, width=5).grid(row=5, column=2, sticky="w", pady=(6, 0))
    ttk.Label(form, text="Defeat (any one of these is a game over)", font=("", 11, "bold")).grid(row=6, column=0, columnspan=3, sticky="w", pady=(12, 0))
    ttk.Label(form, text="Game over if any selected unit dies or is captured").grid(row=7, column=0, columnspan=3, sticky="w")
    lose_list = picker(form, players, goals["lossunit"])
    lose_list.grid(row=8, column=0, columnspan=3, sticky="we")
    ttk.Checkbutton(form, text="Turn limit", variable=limit).grid(row=9, column=0, sticky="w", pady=(6, 0))
    ttk.Entry(form, textvariable=limit_turns, width=5).grid(row=9, column=2, sticky="w", pady=(6, 0))
    ttk.Label(form, wraplength=420, justify="left", padding=(0, 8), text=
              "Only units placed on the map by this chapter's unit groups are listed. A unit that is not on the map yet counts "
              "as defeated, so do not pick units that join later. Rout and defeat checks run after each action; use "
              "'not before turn' if reinforcements arrive later. Escape objectives are not supported yet.").grid(row=10, column=0, columnspan=3)

    def save():
        try:
            numbers = {}
            for key, flag, var, low in (("rout", rout, rout_turn, 1), ("kill", kill, kill_turn, 1),
                                        ("survive", survive, survive_turns, 1), ("limit", limit, limit_turns, 1)):
                if flag.get():
                    if not var.get().isdigit() or not low <= int(var.get()) <= 99:
                        raise ValueError("Turn numbers must be whole numbers from 1 to 99.")
                    numbers[key] = int(var.get())
            picked = [enemies[k] for k in kill_list.curselection()]
            if kill.get() and not picked:
                raise ValueError("Select the enemy units to defeat.")
            if rout.get() and not enemies:
                raise ValueError("This chapter has no enemy units to rout.")
            if not (seize.get() or rout.get() or kill.get() or survive.get()) and not messagebox.askyesno(
                    "No victory", "Nothing here can end the chapter. Save anyway?", parent=win):
                return
            skipped = apply_objectives(seize.get(), numbers.get("rout"), (numbers["kill"], picked) if kill.get() else None,
                             numbers.get("survive"), [players[k] for k in lose_list.curselection()], numbers.get("limit"))
        except Exception as error:
            messagebox.showerror("Objectives not saved", str(error), parent=win)
            return
        win.destroy()
        info.set("Objectives saved.")
        if skipped:
            messagebox.showinfo("Rout", "These enemies share a character with a player or NPC unit, so the game cannot "
                                "count them separately and rout ignores them: " + ", ".join(known.get(i, i) for i in skipped))

    row_ = ttk.Frame(win, padding=8)
    row_.pack()
    ttk.Button(row_, text="Save", command=save).pack(side="left", padx=4)
    ttk.Button(row_, text="Cancel", command=win.destroy).pack(side="left", padx=4)
    win.transient(root)
    return save


# ---- Blank chapter ----
def original_text(path):
    saved = path.with_name(path.name + ".original")
    return (saved if saved.exists() else path).read_text(encoding="utf-8")

def set_block(text, label, body, end):
    """Replace what is between a label and its closing line."""
    pattern = rf"(?m)(^[ \t]*{label}\b[^\n]*\n)(?:.*\n)*?(?=[ \t]*{end}[ \t]*(;.*)?$)"
    new, count = re.subn(pattern, lambda m: m[1] + "".join("          " + x + "\n" for x in body), text, count=1)
    if not count:
        raise ValueError(f"This chapter is laid out differently ({label} was not found), so nothing was changed.")
    return new

def set_script(text, label, body, close):
    """Replace a whole script, however the original one ended."""
    lines_ = text.split("\n")
    start = next((i for i, l in enumerate(lines_) if re.match(rf"\s*{label}\b", l)), None)
    if start is None:
        raise ValueError(f"This chapter has no {label} script, so nothing was changed.")
    z = start + 1
    while z < len(lines_) and not re.match(r"\s*((_\w+|PlaceEvent\w+|ExtraGroup\w+)\s*(;.*)?$|\.(endsection|send)\b)", lines_[z]):
        z += 1
        if re.match(r"\s*END\d\b", lines_[z - 1]):
            break
    lines_[start + 1:z] = ["          " + x for x in body] + [f"        {close}"]
    return "\n".join(lines_)

def blank_chapter(boss, w, h):
    n = chapter[0]
    event_path, talk_path = files[n], dialogue_file()
    stem = event_path.stem
    text = original_text(event_path)
    goal = re.search(r"_EndingEvent\s*\n\s*macroECCheckCoordinates \[(\d+), (\d+)\]", text)
    units = {side_: re.search(rf"(?m)^\s*UNIT\s+\w+,\s*{side_},.*$", text) for side_ in ("Player", "Enemy")}
    if not goal or not all(units.values()) or "PrepScreen" in re.findall(r"LOAD_PREP\w*|PrepScreen", text):
        raise ValueError("This template needs a chapter with a seize point and no preparation screen, such as Chapter 1.")

    def unit(side_, who, x, y, gear, level):
        u = re.match(UNIT, units[side_][0].strip())
        rest = u[10] if u[10].startswith(",") else " " + u[10]
        return f"UNIT {who}, {side_}, [{x}, {y}], [{x}, {y}], {u[7] if side_ == 'Player' else boss}, [{', '.join(filter(None, (match_item(g, ranks_of(character(who))) for g in gear.split(', '))))}], {level}{rest}"

    seize = (w - 4, 3)
    player = [unit("Player", "Leif", 3, h - 4, "IronSword, Vulnerary", 1)]
    enemy = [unit("Enemy", boss, *seize, "IronSword", 5)]
    # empty every unit group, then fill the first player group and the first enemy group
    groups = {}
    for m in re.finditer(r"(?m)^[ \t]*(_\w+)[^\n]*\n((?:[ \t]*UNIT[ \t]+\w+,[^\n]*\n)+)[ \t]*UNIT[ \t]*(;[^\n]*)?$", text):
        side_ = re.search(r"UNIT\s+\w+,\s*(\w+)", m[2])[1]
        groups[m[1]] = side_
    first = {side_: next(k for k, v in groups.items() if v == side_) for side_ in ("Player", "Enemy")}
    for label in groups:
        body = player if label == first["Player"] else enemy if label == first["Enemy"] else []
        text = set_block(text, label, body, "UNIT")
    text = set_block(text, "_TurnEventDefinitions", ["EVENT FlagAlliedDeath, eventMapDeathQuoteDummyEvent",
                     "  TEST_FLAG_SET FlagPlayerDeath", "END_DEFINITION"], "END_DEFINITION_ARRAY")
    for label in ("_TalkEventDefinitions", "_BattleEventDefinitions", "_ShopEventDefinitions"):
        text = set_block(text, label, [], "END_DEFINITION_ARRAY")
    text = set_block(text, "_LocationEventDefinitions", [
        "EVENT FlagAlwaysZero, _EndingEvent", f"  macroECCheckCoordinates [{seize[0]}, {seize[1]}]",
        "  CMP_WORD wCurrentPhase, Player", "  CMP_WORD aSelectedCharacterBuffer.Character, Leif",
        "END_DEFINITION"], "END_DEFINITION_ARRAY")
    data = f"event{stem}Data."
    text = set_script(text, "_OpeningEvent", [
        "SET_CAMERA_POSITION [0, 0]", "HALT_UNTIL_BYTE_SKIPPABLE bBufferINIDISP, INIDISP_Setting(false, 15)", "",
        "SET_MUSIC $39", "YIELD", "", f"macroChapterTitlePopup dialogue{stem}Title", "",
        f"LOAD_GROUP {data}{first['Enemy']}", "WAIT_MOVE", "YIELD", "",
        f"LOAD_GROUP {data}{first['Player']}", "WAIT_MOVE", "YIELD", "",
        "CALL_ASM_LOOP rlASMCSetLordIndefatigable", "", f"DIALOGUE dialogue{stem}Opening1", "YIELD"], "END3")
    text = set_script(text, "_EndingEvent", [
        "PLAY_SOUND_FORCED $00E0", "PAUSE_SKIPPABLE 16", "YIELD", "", "CALL_ASM_LOOP rlASMCSaveActiveUnitClearHDMA", "",
        "SET_MUSIC $41", "YIELD", "", "CALL_ASM_LOOP rlASMCSaveChapterTurncount", "",
        "STORE_BYTE bBufferINIDISP, INIDISP_Setting(false, 0)", "PLAY_SOUND_FORCED $00E7", "FADE_OUT $01", "YIELD", "",
        "CALL_ASM_LOOP rlASMCChapterEnd"], "END1")

    # placeholder opening conversation
    ids = {v: k for k, v in reversed(list(portrait_ids().items()))}
    order = list(portraits)
    talk = talk_path.read_text(encoding="utf-8")
    found = re.search(rf"(?m)^dialogue{stem}Opening1[ \t]*\n(?:.*\n)*?[ \t]*\.byte EndText.*$", talk)
    if not found:
        raise ValueError("The opening conversation was not found, so nothing was changed.")
    said = [f"dialogue{stem}Opening1", "\t.byte $09"]
    for side_, who, words_ in (("Left", "Leif", "Our story begins here."), ("Right", boss, "Come and take this gate!")):
        face_name = ids.get(order.index(pid_of(who)))
        said += [f"\t.byte {side_}_Slot"]
        said += ["\t.word LoadPortrait", f"\t.word {face_name}"] if face_name else []
        said += [f'\t.text "{words_}"', "\t.byte WaitForA"]
    said.insert(1, said.pop(1))
    said.append("\t.byte EndText")
    talk = talk[:found.start()] + "\n".join(said) + talk[found.end():]

    # a blank map in this chapter's own tiles, with its gate at the seize point
    table_, i = chapter_row()
    saved_table = project / "tables/CHAPTERS/ChapterDataTable.csv"
    old = next(r for r in rows(saved_table.with_name(saved_table.name + ".original") if saved_table.with_name(saved_table.name + ".original").exists()
                               else saved_table) if r and r[0] == table_[i][0])
    source = unpack(int(old[4].strip("$"), 16))
    old_w = source[0] | source[1] << 8
    cell = lambda x, y: (source[4 + (y * old_w + x) * 2] | source[5 + (y * old_w + x) * 2] << 8) // 8
    every = [cell(x, y) for y in range(source[2]) for x in range(old_w)]
    tiles = [max(set(every), key=every.count)] * (w * h)
    tiles[seize[1] * w + seize[0]] = cell(int(goal[1]), int(goal[2]))
    for column in TILE_COLUMNS:
        table_[i][column] = old[column]
    write_chapter_table(table_)
    save_map(w, h, tiles)
    for kind in ("Units", "Talk"):
        if extra_file(kind).exists():
            write_extra(kind, [])
    for path, content in ((event_path, text), (talk_path, talk)):
        backup(path)
        path.write_text(content, encoding="utf-8")
    forget_names(f"{stem}/")
    load_chapter(n)

def start_blank():
    if chapter[0] is None or any(dirty.values()):
        messagebox.showinfo("Blank chapter", "Save your chapter changes first.")
        return
    win = window("Start blank chapter")
    kinds, known = default_groups(), nicks()
    bosses = {known.get(k, k): k for k, v in kinds.items() if v == "Unique enemies"}
    boss, w, h = tk.StringVar(value=known.get("Weissmann", "Weissmann")), tk.StringVar(value="20"), tk.StringVar(value="16")
    for row_, (label, var) in enumerate((("Boss", boss), ("Width", w), ("Height", h))):
        ttk.Label(win, text=label).grid(row=row_, column=0, sticky="e", padx=6, pady=4)
        box_ = ttk.Combobox(win, textvariable=var, values=sorted(bosses), state="readonly", width=24) if not row_ else ttk.Entry(win, textvariable=var, width=6)
        box_.grid(row=row_, column=1, sticky="w", padx=6)
    ttk.Label(win, wraplength=360, text=f"This REPLACES {chapter_list.get(chapter[0])}: its map, units, events and opening "
              "conversation. Goal: Leif seizes the gate. Backups are kept.").grid(row=3, column=0, columnspan=2, padx=8, pady=8)

    def ok():
        try:
            blank_chapter(bosses[boss.get()], int(w.get()), int(h.get()))
        except Exception as error:
            messagebox.showerror("Not created", str(error), parent=win)
        else:
            win.destroy()
    ttk.Button(win, text="Replace with blank chapter", command=ok).grid(row=4, column=0, columnspan=2, pady=8)

def restore_chapter():
    if not messagebox.askyesno("Restore chapter", "Put back this chapter's original map, units, events and dialogue? "
                               "All your changes to it are lost."):
        return
    for path in (files[chapter[0]], dialogue_file()):
        saved = path.with_name(path.name + ".original")
        if saved.exists():
            shutil.copy(saved, path)
    for kind in ("Units", "Talk"):
        if extra_file(kind).exists():
            write_extra(kind, [])
    try:
        restore_map()
    except ValueError:
        pass
    drawn.pop(chapter[0], None)
    forget_names(f"{files[chapter[0]].stem}/")
    load_chapter(chapter[0])

chapter_buttons = ttk.Frame(area)
chapter_buttons.pack(fill="x", before=subtabs, pady=(0, 6))
ttk.Button(chapter_buttons, text="Start blank chapter...", command=start_blank).pack(side="left")
ttk.Button(chapter_buttons, text="Restore original chapter", command=restore_chapter).pack(side="left", padx=6)

chapter_list.bind("<<ListboxSelect>>", choose_chapter)
block_box.bind("<<ComboboxSelected>>", load_block)
subtabs.bind("<<NotebookTabChanged>>", show_tab)

def index():
    return steps.curselection()[0] if steps.curselection() else None

def replace(i, text):
    dirty["events"] = True
    lines[span[0] + i] = "          " + text
    refresh(i)

def edit(_=None):
    i = index()
    if i is None:
        return
    text = lines[span[0] + i].strip()
    sound = re.match(r"(SET_MUSIC|PLAY_SOUND_FORCED)\s+(\$\w+)", text)
    move = re.match(r"MOVE_CHAR\s+(\w+),\s*\[(\d+),\s*(\d+)\](.*)", text)
    unit = re.match(UNIT, text)
    if unit:
        edit_unit(i, unit)
    elif sound:
        win = window("Music" if sound[1] == "SET_MUSIC" else "Sound")
        codes = {}
        for f in files:
            for code in re.findall(sound[1] + r"\s+(\$\w+)", f.read_text(encoding="utf-8")):
                codes.setdefault(code, set()).add(f.stem.replace("Chapter", "ch"))
        labels = {f"{names.get(sound[1] + c, 'unnamed')}  [{c}; used in {', '.join(sorted(u)[:4])}]": c
                  for c, u in sorted(codes.items())}
        choice = ttk.Combobox(win, values=list(labels), width=60, state="readonly")
        choice.set(next(k for k, v in labels.items() if v == sound[2]) if sound[2] in codes else "")
        choice.pack(padx=10, pady=10)
        name = tk.StringVar()
        ttk.Label(win, text="Give it a name (optional):").pack()
        ttk.Entry(win, textvariable=name, width=40).pack()

        def apply():
            code = labels.get(choice.get(), sound[2])
            if name.get():
                names[sound[1] + code] = name.get()
                CONFIG.write_text(json.dumps(cfg))
            win.destroy()
            replace(i, f"{sound[1]} {code}")
        ttk.Button(win, text="OK", command=apply).pack(pady=8)
    elif move:
        def chosen(who):
            x = simpledialog.askinteger("Move", "Tile X", initialvalue=int(move[2]))
            y = simpledialog.askinteger("Move", "Tile Y", initialvalue=int(move[3]))
            if x is not None and y is not None:
                replace(i, f"MOVE_CHAR {who}, [{x}, {y}]{move[4]}")
        pick(chars, lambda n: face(pid_of(n)), chosen)
    else:
        new = simpledialog.askstring("Edit command", "Command:", initialvalue=text)
        if new is not None:
            replace(i, new)

def edit_unit(i, u, full=False):
    """The unit window. With full=True it also edits the character's class, stats and skills."""
    known = nicks()
    ids = {v: k for k, v in known.items()}
    ids.setdefault(known.get(u[1], u[1]), u[1])
    win = window(f"Modify {known.get(u[1], u[1])}" if full else "Unit")
    form = ttk.Frame(win, padding=6)
    form.grid(row=0, column=0, sticky="n")
    who, level = tk.StringVar(value=known.get(u[1], u[1])), tk.StringVar(value=u[9])
    x, y = tk.StringVar(value=u[5]), tk.StringVar(value=u[6])
    held = [v.strip() for v in u[8].split(",") if v.strip()]
    slots = [tk.StringVar(value=held[n] if n < len(held) else "") for n in range(max(7, len(held)))]
    portrait = ttk.Label(form, image=face(pid_of(u[1]), 2))
    portrait.grid(row=0, column=0, columnspan=2, pady=6)

    def field(row, text, var, values=None):
        ttk.Label(form, text=text).grid(row=row, column=0, sticky="e", padx=6, pady=2)
        widget = ttk.Combobox(form, textvariable=var, values=values, width=24) if values else ttk.Entry(form, textvariable=var, width=26)
        widget.grid(row=row, column=1, padx=6)
        return widget

    box = field(1, "Character", who, list(ids))
    panel_ = None

    def another_character(_=None):
        portrait.config(image=face(pid_of(ids.get(who.get(), "")), 2))
        if panel_ and who.get() in ids:
            panel_[0](ids[who.get()])
    box.bind("<<ComboboxSelected>>", another_character)
    field(2, "Level", level)
    field(3, "Tile X", x)
    field(4, "Tile Y", y)
    def matches(var):
        return [v for v in items if v.lower().startswith(var.get().lower())]

    def complete(var):
        if var.get() and var.get() not in items and matches(var):
            exact = [v for v in items if v.lower() == var.get().lower()]
            var.set((exact or matches(var))[0])

    def swap(n, step):
        if 0 <= n + step < len(slots):
            one, two = slots[n].get(), slots[n + step].get()
            slots[n].set(two)
            slots[n + step].set(one)

    for n, var in enumerate(slots):
        arrows = ttk.Frame(form)
        arrows.grid(row=5 + n, column=0, sticky="e")
        for mark, step in (("\u25b2", -1), ("\u25bc", 1)):
            ttk.Button(arrows, text=mark, width=2, style="Small.TButton",
                       command=lambda n=n, step=step: swap(n, step)).pack(side="left")
        ttk.Label(arrows, text=f" Item {n + 1}").pack(side="left", padx=(2, 6))
        box_ = ttk.Combobox(form, textvariable=var, values=items, width=24)
        box_.grid(row=5 + n, column=1, padx=6)
        box_.bind("<FocusOut>", lambda e, v=var: win.after(250, lambda: win.winfo_exists() and complete(v)), add="+")

    def match(changes=None, ask=False):
        if who.get() not in ids:
            return
        if changes is None:
            changes = (panel_[1]() if panel_ else {}) or {}
        have = ranks_of(dict(character(ids[who.get()]), **changes))
        for v in slots:
            complete(v)
        bad = [v for v in slots if v.get() and not can_use(v.get(), have)]
        if bad and (not ask or messagebox.askyesno("Weapon ranks", "This unit cannot use: " +
                    ", ".join(v.get() for v in bad) + "\nSwap for weapons that match its ranks?", parent=win)):
            for v in bad:
                v.set(match_item(v.get(), have))
    ttk.Button(form, text="Match items to weapon ranks", command=match).grid(row=5 + len(slots), column=1, pady=4)
    was = ai_of(lines[span[0] + i])
    keep_label = behavior_of(was) or ("Keep current (custom)" if was else "Not set")
    behavior, for_group = tk.StringVar(value=keep_label), tk.BooleanVar(value=False)
    if u[2] != "Player":  # you control player units, so they have no behavior to set
        at = 6 + len(slots)
        ttk.Label(form, text="AI behavior").grid(row=at, column=0, sticky="e", padx=6, pady=2)
        choices = ([] if behavior_of(was) else [keep_label]) + list(BEHAVIORS)
        ai_box = ttk.Combobox(form, textvariable=behavior, values=choices, state="readonly", width=30)
        ai_box.grid(row=at, column=1, padx=6, sticky="w")
        ai_help = ttk.Label(form, wraplength=320, justify="left")
        ai_help.grid(row=at + 1, column=0, columnspan=2, sticky="w", padx=6)

        def explain(*_):
            chosen = behavior.get()
            ai_help.config(text=BEHAVIORS[chosen][1] if chosen in BEHAVIORS else describe_ai(was))
        behavior.trace_add("write", explain)
        explain()
        ttk.Checkbutton(form, text="Use this behavior for the whole group", variable=for_group).grid(
            row=at + 2, column=0, columnspan=2, sticky="w", padx=6, pady=2)

    def ok():
        if who.get() not in ids or not all(v.get().isdigit() for v in (level, x, y)):
            messagebox.showerror("Check the unit", "Pick a listed character and use whole numbers.", parent=win)
            return
        start = [u[3], u[4]]
        if start == [u[5], u[6]]:  # unit that doesn't walk in
            start = [x.get(), y.get()]
        for v in slots:
            complete(v)
        unknown = [v.get() for v in slots if v.get() and v.get() not in items and v.get() not in held]
        if unknown:
            messagebox.showerror("Unknown item", ", ".join(unknown), parent=win)
            return
        rest = (" " + u[10]) if u[10] and not u[10].startswith(",") else u[10]
        changes = panel_[1]() if panel_ else {}
        if changes is None:
            return
        match(changes, ask=True)
        carried = ", ".join(v.get() for v in slots if v.get())
        if panel_:
            try:
                save_character(ids[who.get()], changes)
            except OSError as error:
                messagebox.showerror("Character not saved", str(error), parent=win)
                return
        new_line = (f"UNIT {ids[who.get()]}, {u[2]}, [{start[0]}, {start[1]}], [{x.get()}, {y.get()}], "
                    f"{u[7]}, [{carried}], {level.get()}{rest}")
        chosen = BEHAVIORS[behavior.get()][0] if behavior.get() in BEHAVIORS else None
        if chosen and chosen != was:  # an untouched setting keeps its original spelling
            new_line = set_ai(new_line, chosen)
        win.destroy()
        replace(i, new_line)
        shared = chosen or was
        if for_group.get() and shared:
            for k in range(span[0], span[1]):
                other = re.match(UNIT, lines[k].strip())
                if other and other[2] != "Player" and ai_of(lines[k]) != shared:
                    lines[k] = set_ai(lines[k], shared)
            refresh(i)
    if full:
        panel_ = character_panel(win)
        panel_[0](ids[who.get()])
        ttk.Label(win, wraplength=760, justify="left", padding=(10, 0), text=
                  "Level, tile and items belong to this unit: use Save all afterwards. Class, stats, ranks and skills "
                  "belong to the character, change every appearance, and are saved when you press OK.").grid(
                  row=1, column=0, columnspan=2, sticky="w")
    buttons = ttk.Frame(win)
    buttons.grid(row=2, column=0, columnspan=2, pady=8)
    ttk.Button(buttons, text="OK", command=ok).pack(side="left", padx=4)
    ttk.Button(buttons, text="Cancel", command=win.destroy).pack(side="left", padx=4)

    def hold():  # keeps the rest of the program still, so the line being edited cannot move
        if win.winfo_exists():
            try:
                win.grab_set()
            except tk.TclError:
                win.after(50, hold)
    win.transient(root)
    hold()
    return ok

def block_now():
    """Re-read block positions after lines moved, and point the view at the same block."""
    scan()
    name = titles.get(block_box.get())
    if name in blocks:
        span[:] = blocks[name]

def show_selected(picked):
    refresh()
    for k in picked:
        steps.selection_set(k)
    if picked:
        steps.see(picked[0])

def change(action):
    if not span[1]:
        return
    picked = list(steps.curselection())
    a, count = span[0], span[1] - span[0]
    in_group = lines[span[1]].strip().startswith("UNIT")
    if action == "add":
        at = a + (picked[-1] if picked else count - 1)
        if in_group and (not picked or not re.match(UNIT, lines[at].strip())):
            messagebox.showinfo("Add unit", "Select a unit first; the new one starts as its copy.")
            return
        lines.insert(at + 1, lines[at] if in_group else "          PAUSE_SKIPPABLE 32")
        picked = [at + 1 - a]
    elif not picked:
        return
    elif action == "delete":
        for k in reversed(picked):
            del lines[a + k]
        picked = [min(picked[0], count - len(picked) - 1)] if count > len(picked) else []
    else:
        if not 0 <= picked[0] + action or picked[-1] + action >= count:
            return
        for k in (picked if action < 0 else reversed(picked)):
            lines[a + k], lines[a + k + action] = lines[a + k + action], lines[a + k]
        picked = [k + action for k in picked]
    dirty["events"] = True
    block_now()
    show_selected(picked)

def problem_with(new):
    """Why these lines cannot go in the current block, or None."""
    in_group = lines[span[1]].strip().startswith("UNIT")
    for x in new:
        t = x.split(";")[0].strip()
        if re.match(r"(END\d|END_DEFINITION\w*|UNIT$)\b", t) or re.match(r"(_\w+|ExtraGroup\w+|PlaceEvent\w+)$", t):
            return f"'{t}' marks the start or end of a block, so it cannot be typed here."
        if in_group and t and not re.match(UNIT, t):
            return "A unit group can only hold complete UNIT lines."
    return None

def put_lines(a, z, new):
    """Replace lines a to z, refusing anything that would not fit."""
    problem = problem_with(new)
    if problem:
        messagebox.showerror("Cannot use that", problem)
        return False
    old, before = lines[a:z], room_left()
    lines[a:z] = new
    block_now()
    if room_left() < 0 and room_left() < before:
        lines[a:a + len(new)] = old
        block_now()
        messagebox.showerror("No room", "The original chapters have no room for that many steps.")
        return False
    dirty["events"] = True
    return True

def indented(text):
    return ["          " + x.rstrip() if x.strip() else "" for x in textwrap.dedent(text).split("\n")]

def copy_steps(_=None):
    picked = steps.curselection()
    if picked:
        root.clipboard_clear()
        root.clipboard_append("\n".join(lines[span[0] + k].strip() for k in picked))
    return "break"

def cut_steps(_=None):
    copy_steps()
    change("delete")
    return "break"

def paste_steps(_=None):
    if not span[1]:
        return "break"
    try:
        new = indented(root.clipboard_get().rstrip("\n"))
    except tk.TclError:
        return "break"
    picked = steps.curselection()
    at = span[0] + (picked[-1] + 1 if picked else span[1] - span[0])
    if put_lines(at, at, new):
        show_selected(list(range(at - span[0], at - span[0] + len(new))))
    return "break"

def edit_as_text():
    if not span[1]:
        return
    name = titles.get(block_box.get())
    old = textwrap.dedent("\n".join(lines[span[0]:span[1]]))
    win = window("Edit " + block_box.get())
    bar_ = ttk.Frame(win, padding=6)
    bar_.pack(side="bottom", fill="x")
    box = tk.Text(win, width=90, height=32, undo=True, wrap="none", font=("Consolas", 11),
                  bg=steps.cget("bg"), fg=steps.cget("fg"), insertbackground=steps.cget("fg"))
    scrolled(box)
    box.insert("1.0", old)
    box.edit_reset()

    def apply():
        new = box.get("1.0", "end-1c")
        if new != old:
            span[:] = blocks[name]
            if not put_lines(span[0], span[1], indented(new)):
                return
            refresh()
        win.destroy()
    ttk.Button(bar_, text="Apply", command=apply).pack(side="left")
    ttk.Button(bar_, text="Cancel", command=win.destroy).pack(side="left", padx=6)
    win.transient(root)
    win.grab_set()

for sequence, handler in (("<Delete>", lambda e: change("delete")), ("<BackSpace>", lambda e: change("delete")),
                          ("<Control-c>", copy_steps), ("<Control-x>", cut_steps), ("<Control-v>", paste_steps),
                          ("<Control-a>", lambda e: steps.selection_set(0, "end"))):
    steps.bind(sequence, handler)
steps.bind("<Button-1>", lambda e: steps.focus_set(), add="+")

def save_events():
    if not lines:
        return
    path = files[chapter[0]]
    name = titles.get(block_box.get())
    sync_rout()
    backup(path)
    main_, added = split_extra(lines)
    path.write_text("\n".join(main_), encoding="utf-8")
    if any(l.strip() for l in added) or extra_file("Units").exists():
        write_extra("Units", added)
    dirty["events"] = False
    scan()
    show_blocks(name)

def follow(_=None):
    """Open the unit group or conversation a step refers to; otherwise edit it."""
    i = index()
    if i is None:
        return
    target = target_of(lines[span[0] + i])
    if not target:
        edit()
    elif target[0] == "units":
        wanted[0] = target[1]  # show_tab opens it once the tab has changed
        subtabs.select(0)
    else:
        talk_box.set(target[1])
        subtabs.select(2)
        show_talk()

steps.bind("<Double-Button-1>", follow)
tabs.bind("<<NotebookTabChanged>>", lambda e: refresh(index()))
ttk.Label(side, text="Blue steps open\non double-click.").pack(pady=4)
for text, command in [("Open", follow), ("Edit", edit), ("Add step", lambda: change("add")), ("Delete", lambda: change("delete")),
                      ("Move up", lambda: change(-1)), ("Move down", lambda: change(1)), ("Edit as text", edit_as_text)]:
    ttk.Button(side, text=text, command=command).pack(fill="x", pady=2)

# ---- Death quotes ----
death_file = project / "tables/DIALOGUE/DeathQuoteTable.csv"
ANYTIME = "Any chapter"

def custom_quotes():
    return project / "custom/DeathQuotes.asm"

def quote_text(label):
    """The words of a quote: one line per line, a blank line between text boxes."""
    for path in [custom_quotes()] + sorted((project / "text_dialogues").glob("*.asm")):
        if not path.exists():
            continue
        m = re.search(rf"(?ms)^{label}[ \t]*(?:;[^\n]*)?$(.*?)^[ \t]*\.byte EndText", path.read_text(encoding="utf-8"))
        if m:
            boxes = [re.findall(r'(?m)^\s*\.text "(.*)"', part) for part in re.split(r"\.byte WaitForA", m[1])]
            return "\n\n".join("\n".join(b).replace('""', '"') for b in boxes if b)
    return ""

def quote_row(data, who, when):
    return next((r for r in data[1:] if len(r) > 4 and r[1] == who and r[2] == when), None)

def move_death_table():
    """The table has no room to grow where it is, so it moves to free space."""
    build_file = project / "buildfile.asm"
    text = build_file.read_text(encoding="utf-8")
    if "aDeathQuoteTable moved" in text:
        return False
    old = re.search(r'(?m)^[ \t]*aDeathQuoteTable[ \t]+\.include "tables/DIALOGUE/DeathQuoteTable\.casm"[^\n]*\n[ \t]*\.word 0[^\n]*$', text)
    if not old:
        raise ValueError("buildfile.asm is laid out differently, so a new quote cannot be added.")
    saved = death_file.with_name(death_file.name + ".original")
    size = 7 * (len([r for r in rows(saved if saved.exists() else death_file) if r]) - 1) + 2
    backup(build_file)
    build_file.write_text(text[:old.start()] + f"      .fill {size}  ; aDeathQuoteTable moved" + text[old.end():], encoding="utf-8")
    return True

def save_quote(who, when, words_):
    boxes = [p for p in re.split(r"\n\s*\n", words_.strip()) if p.strip()]
    pages = [page for box in boxes for page in pages_of(box, 36)]
    if not pages:
        raise ValueError("Type the quote first.")
    data = [r for r in rows(death_file) if r]
    row = quote_row(data, who, when)
    label = f"dialogueDeathQuote{who}{when}"
    block = [label]
    for n, page in enumerate(pages):
        block += (["\t.byte ScrollText"] if n else []) + text_lines(page) + ["\t.byte WaitForA"]
    block += ["\t.byte EndText", ""]
    added = row is None
    if added:
        # keep the flag the game would have set for this death
        usual = quote_row(data, who, "AnyChapter")
        flag = usual[3] if usual else "FlagPlayerDeath" if default_groups().get(who) == "Player characters" else "None"
        row = [f"{who}{when}DeathQuote", who, when, flag, label]
        data.insert(len(data) if when == "AnyChapter" else 1, row)  # chapter entries must come first
    row[4] = label
    path = custom_quotes()
    path.parent.mkdir(exist_ok=True)
    old = path.read_text(encoding="utf-8") if path.exists() else '.enc "DialogueCharacters"\n'
    old = re.sub(rf"(?ms)^{label}\n.*?\.byte EndText\n+", "", old)
    moved = added and move_death_table()
    text = old.rstrip() + "\n\n" + "\n".join(block)
    if moved:
        text += '\naDeathQuoteTable .include "../tables/DIALOGUE/DeathQuoteTable.casm"\n  .word 0\n'
    backup(death_file)
    with open(death_file, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(data)
    path.write_text(text.rstrip() + "\n", encoding="utf-8")
    write_installer()
    build_file = project / "buildfile.asm"
    text = build_file.read_text(encoding="utf-8")
    if '"custom/_Installer.asm"' not in text:
        backup(build_file)
        build_file.write_text(text.rstrip() + '\n\n* = $5C8000\n.logical $398000\n.include "custom/_Installer.asm"\n.here\n', encoding="utf-8")

def death_quote():
    who = current[0]
    if not who:
        return
    win = window("Death quote: " + nicks().get(who, who))
    when = tk.StringVar()
    codes = {}
    def labels():
        data = rows(death_file)
        codes.clear()
        for code, name in [("AnyChapter", ANYTIME)] + [(f.stem, chapter_title(f)) for f in files]:
            own = " (has its own)" if quote_row(data, who, code) else ""
            codes[f"{name}  [{code}]{own}"] = code
        return list(codes)
    choice = ttk.Combobox(win, textvariable=when, state="readonly", width=52)
    choice.pack(padx=8, pady=8)
    box = tk.Text(win, width=40, height=8, wrap="word", undo=True, bg=steps.cget("bg"), fg=steps.cget("fg"),
                  insertbackground=steps.cget("fg"))
    box.pack(padx=8)
    note = ttk.Label(win, wraplength=340, padding=8)
    note.pack()

    def load(_=None):
        data = rows(death_file)
        code = codes[when.get()]
        row = quote_row(data, who, code)
        shown = row or quote_row(data, who, "AnyChapter")
        box.delete("1.0", "end")
        box.insert("1.0", quote_text(shown[4]) if shown and shown[4] != "None" else "")
        note.config(text=("This quote plays " + ("unless a chapter has its own." if code == "AnyChapter" else "only in this chapter.")
                          if row else "No quote of its own here yet; saving creates one.") +
                    "\n3 lines per box. A blank line starts a new box.")

    def refresh_choices(code):
        choice.config(values=labels())
        when.set(next(k for k, v in codes.items() if v == code))
        load()

    def save():
        code = codes[when.get()]
        try:
            save_quote(who, code, box.get("1.0", "end"))
        except Exception as error:
            messagebox.showerror("Not saved", str(error), parent=win)
            return
        refresh_choices(code)
        messagebox.showinfo("Saved", "Death quote saved.", parent=win)

    choice.bind("<<ComboboxSelected>>", load, add="+")
    ttk.Button(win, text="Save quote", command=save).pack(pady=(0, 8))
    refresh_choices("AnyChapter")
    return save, box, refresh_choices

ttk.Button(right, text="Death quote...", command=death_quote).grid(row=19, column=2, columnspan=2, pady=8)

# ---- Debug ----
dpage = ttk.Frame(tabs, padding=8)
tabs.add(dpage, text="Debug")
ttk.Label(dpage, wraplength=900, text="Hear in game builds sound_test.sfc and opens it. Start a new game and "
          "don't skip: your choice plays as Chapter 1's opening begins. Your files and ROM are put back.").pack(anchor="w")
dbar = ttk.Frame(dpage)
dbar.pack(side="bottom", fill="x", pady=6)
dmiddle = ttk.Frame(dpage)
dmiddle.pack(fill="both", expand=True, pady=6)
sounds = tk.Listbox(dmiddle, exportselection=False)
scrolled(sounds)
lists.append(sounds)
codes_shown = []
kind_var, code_var = tk.StringVar(value="Music"), tk.StringVar()
COMMAND = {"Music": "SET_MUSIC", "Sound": "PLAY_SOUND_FORCED"}

def list_sounds(_=None):
    used = {}
    for f in files:
        for command, code in re.findall(r"(SET_MUSIC|PLAY_SOUND_FORCED)\s+(\$\w+)", f.read_text(encoding="utf-8")):
            used.setdefault((command, code), set()).add(f.stem.replace("Chapter", "ch"))
    for key in names:  # codes named here but not used by a chapter
        command, code = key.split("$")
        used.setdefault((command, "$" + code), set())
    codes_shown[:] = sorted(used, key=lambda k: (k[0] != "SET_MUSIC", int(k[1][1:], 16)))
    sounds.delete(0, "end")
    for command, code in codes_shown:
        kind = "Music" if command == "SET_MUSIC" else "Sound"
        sounds.insert("end", f"{kind} {code}   {names.get(command + code, '(unnamed)')}   "
                             f"{', '.join(sorted(used[command, code])[:6])}")

def pick_sound(_=None):
    if sounds.curselection():
        command, code = codes_shown[sounds.curselection()[0]]
        kind_var.set("Music" if command == "SET_MUSIC" else "Sound")
        code_var.set(code)

def chosen_code():
    text = code_var.get().strip().lstrip("$").upper()
    if not re.fullmatch(r"[0-9A-F]{1,4}", text):
        messagebox.showerror("Code", "Pick a row, or type a hex code such as 39 or 00E0.")
        return None
    width = 2 if kind_var.get() == "Music" else 4
    return COMMAND[kind_var.get()], "$" + text.zfill(width)

def name_sound():
    found_ = chosen_code()
    if found_:
        new = simpledialog.askstring("Name", "Name for " + found_[1], initialvalue=names.get("".join(found_), ""))
        if new is not None:
            names["".join(found_)] = new
            CONFIG.write_text(json.dumps(cfg))
            list_sounds()

def test_event(command, code):
    """Return Chapter 1's event text with the chosen sound put first."""
    path = project / "events/Chapter01.event"
    original = path.read_bytes()
    text = original.decode("utf-8")
    m = re.search(r"^\s*_OpeningEvent\b.*\n", text, re.M)
    if not m:
        raise ValueError("Chapter 1's opening event was not found.")
    new = [f"{command} {code}", "YIELD"] + ["PAUSE_SKIPPABLE 255"] * 4
    added = "".join("          " + x + "\n" for x in new)
    return path, original, (text[:m.end()] + added + text[m.end():]).encode("utf-8")

def audition():
    found_ = chosen_code()
    if not found_:
        return
    rom, test = project / "fe5trans.sfc", project / "sound_test.sfc"
    old_rom = rom.read_bytes() if rom.exists() else None
    try:
        path, original, patched = test_event(*found_)
        try:
            path.write_bytes(patched)
            rom.unlink(missing_ok=True)
            errors = run_build()
            if errors or not rom.exists():
                raise ValueError("\n".join(errors[:8]) or "No ROM was produced. See log.txt.")
            shutil.copy(rom, test)
        finally:
            path.write_bytes(original)
            if old_rom is not None:
                rom.write_bytes(old_rom)
        os.startfile(test)
    except Exception as error:
        messagebox.showerror("Sound test", str(error))

sounds.bind("<<ListboxSelect>>", pick_sound)
ttk.Combobox(dbar, textvariable=kind_var, values=list(COMMAND), state="readonly", width=8).pack(side="left")
ttk.Label(dbar, text="  Code $").pack(side="left")
ttk.Entry(dbar, textvariable=code_var, width=8).pack(side="left", padx=4)
ttk.Button(dbar, text="Name it", command=name_sound).pack(side="left", padx=4)
ttk.Button(dbar, text="Hear in game", command=audition).pack(side="left")
list_sounds()
tabs.bind("<<NotebookTabChanged>>", list_sounds, add="+")
tabs.bind("<<NotebookTabChanged>>", lambda e: find_speakers(), add="+")

# ---- Play one chapter ----
def jump_text(text, stem):
    """Chapter 1's events, changed to load its party and then finish straight into another chapter."""
    m = re.search(r"(?m)^[ \t]*_OpeningEvent\b[^\n]*\n", text)
    if not m:
        raise ValueError("Chapter 1's opening event was not found.")
    new = []
    if re.search(r"(?m)^[ \t]*_LeifUnitGroup\b[^\n]*\n[ \t]*UNIT[ \t]+\w+,", text):
        new += ["LOAD_GROUP eventChapter01Data._LeifUnitGroup", "WAIT_MOVE", "YIELD"]
    # ending a chapter moves on to the next one, so name the one before the target
    new += [f"STORE_WORD wCurrentChapter, {stem} - 1", "STORE_BYTE bBufferINIDISP, INIDISP_Setting(false, 0)",
            "FADE_OUT $01", "YIELD", "CALL_ASM_LOOP rlASMCChapterEnd", "END1"]
    return text[:m.end()] + "".join("          " + x + "\n" for x in new) + text[m.end():]

def play_chapter():
    if chapter[0] is None:
        return
    stem = files[chapter[0]].stem
    try:
        rename_chapter()
        save_chars()
        if dirty["events"]:
            save_events()
        if dirty["dialogue"]:
            save_dialogue()
        rom, test = project / "fe5trans.sfc", project / "chapter_test.sfc"
        old_rom = rom.read_bytes() if rom.exists() else None
        path = project / "events/Chapter01.event"
        original = path.read_bytes()
        try:
            if stem != "Chapter01":
                path.write_bytes(jump_text(original.decode("utf-8"), stem).encode("utf-8"))
            rom.unlink(missing_ok=True)
            errors = run_build()
            if errors or not rom.exists():
                raise ValueError("\n".join(errors[:8]) or "No ROM was produced. See log.txt.")
            shutil.copy(rom, test)
        finally:
            path.write_bytes(original)
            if old_rom is not None:
                rom.write_bytes(old_rom)
        os.startfile(test)
    except Exception as error:
        messagebox.showerror("Play this chapter", str(error))

ttk.Button(chapter_buttons, text="Play this chapter", command=play_chapter).pack(side="left")

# ---- Renaming events and conversations ----
def rename(label, kind):
    """kind is "Scene" or "Talk". A blank name brings the original back."""
    current_name = own_name(label)
    if not current_name:
        if kind == "Talk":
            key = next(k for k, at in talks.items() if words[at].strip() == label)
            current_name = key.split(": ", 1)[1]
        else:
            current_name = title(label, kind).split(": ", 1)[1]
    new = simpledialog.askstring("Rename", "New name (leave blank for the original):", initialvalue=current_name)
    if new is None:
        return
    new = " ".join(new.split())
    taken = {own_name(words[at].strip()) or k.split(": ", 1)[1] for k, at in talks.items() if words[at].strip() != label}
    taken |= {title(n, "Scene").split(": ", 1)[1] for n in blocks if n != label}
    if new and new.lower() in {t.lower() for t in taken}:
        messagebox.showerror("Rename", "Something else in this chapter already has that name.")
        return
    key = f"{files[chapter[0]].stem}/{label}"
    if new and new != current_name:
        own_names[key] = new
    elif not new:
        own_names.pop(key, None)
    keep_own_names()
    open_talk = words[talks[talk_box.get()]].strip() if talk_box.get() in talks else None
    index_talks()
    talk_box.config(values=list(talks))
    talk_box.set(next((k for k, at in talks.items() if words[at].strip() == open_talk), ""))
    if subtabs.index("current") in (0, 1):
        show_blocks(titles.get(block_box.get()))
        if subtabs.index("current") == 1:
            draw_flow()
    group_pick.set("")  # the map's group list holds titles, which just changed

def rename_group():
    name = titles.get(block_box.get())
    if name:
        rename(name, "Units")

def rename_talk():
    if talk_box.get() in talks:
        rename(words[talks[talk_box.get()]].strip(), "Talk")

def rename_selected():
    """The event or conversation picked in the list, else the scene in the dropdown."""
    picked = flow_info.get(flow.focus()) if flow.selection() and flow.focus() in flow.selection() else None
    kind, value = picked or ("scene", titles.get(block_box.get()))
    if kind == "talk":
        rename(words[talks[value]].strip(), "Talk")
    elif value:
        rename(value, "Scene")

def rename_clicked(event):
    node = flow.identify_row(event.y)
    if node in flow_info:
        flow.selection_set(node)
        flow.focus(node)
        rename_selected()

ttk.Button(top, text="Rename...", command=rename_talk).pack(side="left")
ttk.Button(group_bar, text="Rename group...", command=rename_group).pack(side="left", padx=6)
ttk.Button(event_bar, text="Rename...", command=rename_selected).pack(side="left")
flow.bind(f"<Button-{RIGHT}>", rename_clicked)

# ---- Toolbar ----
def run_build():
    sync_speakers()
    for script in ("tablebuilder.bat", "build.bat"):
        subprocess.run(["cmd", "/c", script], cwd=project, input="\n", text=True, capture_output=True)
    log = (project / "log.txt").read_text(errors="ignore")
    return [l for l in log.splitlines() if "error:" in l]

def build():
    errors = run_build()
    messagebox.showinfo("Build", "\n".join(errors[:8]) if errors else "Build finished with no errors.")

def build_and_open():
    errors = run_build()
    rom = project / "fe5trans.sfc"
    if errors or not rom.exists():
        messagebox.showerror("Build", "\n".join(errors[:8]) or "No ROM was produced. See log.txt.")
        return
    try:
        os.startfile(rom)
    except OSError as error:
        messagebox.showerror("Open ROM", f"Built, but it could not be opened: {error}")

def save_all():
    try:
        rename_chapter()  # a name typed but not yet entered
        save_chars()
        if dirty["events"]:
            save_events()
        if dirty["dialogue"]:
            save_dialogue()
    except Exception as error:
        messagebox.showerror("Not saved", str(error))
    else:
        messagebox.showinfo("Saved", "All changes saved.")

ttk.Button(bar, text="Save all", command=save_all).pack(side="left")
ttk.Button(bar, text="Build ROM", command=build).pack(side="left", padx=6)
ttk.Button(bar, text="Build + Open ROM", command=build_and_open).pack(side="left")

ppage = ttk.Frame(tabs, padding=16)
tabs.add(ppage, text="Project")
ttk.Label(ppage, text="Current project folder").pack(anchor="w")
ttk.Label(ppage, text=str(project), font=("", 12)).pack(anchor="w", pady=(2, 12))

def open_project():
    chosen = filedialog.askdirectory(title="Choose a Lil' Manster build folder", initialdir=project.parent)
    if not chosen:
        return
    needed = ["buildfile.asm", "tables/UNITS/CharacterData.csv", "tables/UNITS/PortraitTable.csv",
              "text_menus/UnitNames.asm", "events/Chapter01.event"]
    missing = [n for n in needed if not (Path(chosen) / n).exists()]
    if missing:
        messagebox.showerror("Not a project", "That folder is missing:\n" + "\n".join(missing))
        return
    if not messagebox.askyesno("Load project", "Unsaved changes will be lost. Load this project?"):
        return
    cfg["project"] = chosen
    CONFIG.write_text(json.dumps(cfg))
    subprocess.Popen([sys.executable, str(Path(__file__).resolve())])  # restart with a clean slate
    root.destroy()

ttk.Button(ppage, text="Load project...", command=open_project).pack(anchor="w")
# ---- Clean slate ----
def blank_scripts(text, opening, ending):
    """Replace the chapter's scripts with just an opening and an ending. Every other label stays,
    so that nothing pointing at it breaks, and data tables are left as they are."""
    lines_ = text.split("\n")
    start = max(i for i, l in enumerate(lines_) if l.strip().startswith("END_DEFINITION")) + 1
    end = next(i for i in range(start, len(lines_)) if re.match(r"\s*\.(endsection|send)\b", lines_[i]))
    blocks_ = [[None]]
    for l in lines_[start:end]:
        if m := re.match(r"\s*(_\w+|PlaceEvent\w+)\s*(;.*)?$", l):
            blocks_.append([m[1], l])
        else:
            blocks_[-1].append(l)
    empty, data = [], []
    for label, *body in blocks_[1:]:
        code = [x.strip() for x in body[1:] if x.strip() and not x.strip().startswith(";")]
        if label in ("_OpeningEvent", "_EndingEvent"):
            continue
        if code and re.match(r"\.(byte|word|long|addr)\b|UNIT\b", code[0]):
            data += body
        else:
            empty.append(body[0])
    new = empty + ["        END2", ""] + data
    for label, body, close in (("_OpeningEvent", opening, "END3"), ("_EndingEvent", ending, "END1")):
        new += [f"        {label}"] + [f"          {x}" for x in body] + [f"        {close}", ""]
    return "\n".join(lines_[:start] + [""] + new + lines_[end:])

def emptied(text):
    """Remove the units from every group."""
    return re.sub(r"(?m)^[ \t]*UNIT[ \t]+\w+,.*\n", "", text)

def blank_events(stem, text, model, has_title, has_talk):
    units = {s_: re.search(rf"(?m)^\s*UNIT\s+\w+,\s*{s_},.*$", model)[0] for s_ in ("Player", "Enemy")}

    def unit(side_, who, x, y, gear, level):
        u = re.match(UNIT, units[side_].strip())
        rest = u[10] if u[10].startswith(",") else " " + u[10]
        leader = u[7] if side_ == "Player" else who
        return f"UNIT {who}, {side_}, [{x}, {y}], [{x}, {y}], {leader}, [{gear}], {level}{rest}"

    text = emptied(text)
    for array in re.findall(r"(?m)^[ \t]*(_\w+EventDefinitions)\b", text):
        body = {"_OpeningEventDefinitions": ["EVENT FlagAlwaysZero, _OpeningEvent", "  CMP_WORD wCurrentTurn, 0", "END_DEFINITION"],
                "_LocationEventDefinitions": ["EVENT FlagAlwaysZero, _EndingEvent", "  macroECCheckCoordinates [16, 3]",
                    "  CMP_WORD wCurrentPhase, Player", "  CMP_WORD aSelectedCharacterBuffer.Character, Leif", "END_DEFINITION"]}.get(array, [])
        # one original chapter lacks a closing line, so also stop at the next list
        new = "".join(f"          {l}\n" for l in body + ["END_DEFINITION_ARRAY"])
        text = re.sub(rf"(?m)(^[ \t]*{array}\b[^\n]*\n)(?:.*\n)*?(?:[ \t]*END_DEFINITION_ARRAY[^\n]*\n|(?=[ \t]*_\w+EventDefinitions\b))",
                      lambda m: m[1] + new, text, count=1)
    group = re.search(r"(?m)^[ \t]*(_\w+|ExtraGroup\w+)[ \t]*(;[^\n]*)?\n(?=(?:[ \t]*(?:;[^\n]*)?\n)*[ \t]*UNIT[ \t]*(;[^\n]*)?$)", text)
    if group:
        name, at = group[1], group.end()
    else:  # add a plain group after the last one
        last = list(re.finditer(r"(?m)^[ \t]*UNIT[ \t]*(;[^\n]*)?\n", text))
        if not last:
            raise ValueError("no unit group")
        name, at = "_CleanGroup", last[-1].end()
        text = text[:at] + "\n        _CleanGroup\n        UNIT\n" + text[at:]
        at = text.index("_CleanGroup\n", at) + len("_CleanGroup\n")
    two = [unit("Player", "Leif", 3, 12, "IronSword, Vulnerary", 1), unit("Enemy", "Weissmann", 16, 3, "IronSword", 5)]
    text = text[:at] + "".join(f"          {l}\n" for l in two) + text[at:]  # before other edits move things
    opening = ["SET_CAMERA_POSITION [0, 0]", "HALT_UNTIL_BYTE_SKIPPABLE bBufferINIDISP, INIDISP_Setting(false, 15)",
               "SET_MUSIC $39", "YIELD"]
    if has_title:
        opening += [f"macroChapterTitlePopup dialogue{stem}Title"]
    opening += [f"LOAD_GROUP event{stem}Data.{name}", "WAIT_MOVE", "YIELD", "CALL_ASM_LOOP rlASMCSetLordIndefatigable"]
    if has_talk:
        opening += [f"DIALOGUE dialogue{stem}Opening1", "YIELD"]
    ending = ["CALL_ASM_LOOP rlASMCSaveActiveUnitClearHDMA", "CALL_ASM_LOOP rlASMCSaveChapterTurncount",
              "STORE_BYTE bBufferINIDISP, INIDISP_Setting(false, 0)", "FADE_OUT $01", "YIELD", "CALL_ASM_LOOP rlASMCChapterEnd"]
    text = blank_scripts(text, opening, ending)
    return text

def blank_talk(text, stem):
    """Cut every conversation down to one empty box, keeping its name so the game can still find it."""
    body_lines = text.split("\n")
    starts = [i for i, l in enumerate(body_lines) if re.match(r"dialogue\w+\s*$", l)]
    for i in reversed(starts):
        z = None
        for k in range(i + 1, len(body_lines)):
            if re.match(r"dialogue\w+\s*$", body_lines[k]):
                break
            if re.match(r"\s*\.byte EndText\b", body_lines[k]):
                z = k + 1
                break
        if z is None:
            continue
        simple = re.compile(r"\s*($|;|\.text |\.byte (NewLine|WaitForA|ScrollText|EndText|\$09|(Left|Right)_[Ss]lot)\b|"
                            r"\.word (LoadPortrait|ClearPortrait|RetractBox|\w+_(portrait|potrait)\w*)\b)")
        if "WorldMap" in body_lines[i] or not all(simple.match(l) for l in body_lines[i + 1:z]):
            # special commands (narration, choices): keep the timing, blank only the words
            body_lines[i + 1:z] = [re.sub(r'(\.text ").*(")', r"\1...\2", l) for l in body_lines[i + 1:z]]
            continue
        boxes = parse(body_lines[i + 1:z])
        first = next((b for b in boxes if "slot" in b), None)
        if first is None:
            continue
        kept = []
        for b in boxes[:boxes.index(first) + 1]:
            for l in b["lines"]:
                if TEXT.match(l):
                    if not any(TEXT.match(x) for x in kept):
                        kept.append('\t.text "..."')
                elif "NewLine" not in l and not SCROLL.match(l):
                    kept.append(l)
        if not any("EndText" in l for l in kept):
            kept += ["\t.byte EndText", ""]
        body_lines[i + 1:z] = kept
    return "\n".join(body_lines)

def back_up_everything(why="clean_slate"):
    folder_ = project / "backups" / time.strftime(f"before_{why}_%Y%m%d_%H%M%S")
    for part in ("events", "text_dialogues", "maps", "custom", "tables/CHAPTERS"):
        if (project / part).exists():
            shutil.copytree(project / part, folder_ / part)
    shutil.copy(project / "buildfile.asm", folder_ / "buildfile.asm")
    if (project / "tables/DIALOGUE").exists():
        shutil.copytree(project / "tables/DIALOGUE", folder_ / "tables/DIALOGUE")
    if own_names_file.exists():
        shutil.copy(own_names_file, folder_ / own_names_file.name)
    return folder_

def wipe_chapters():
    """Empty every chapter. Returns (backup folder, chapters that could not be wiped)."""
    saved_at = back_up_everything()
    table_path = project / "tables/CHAPTERS/ChapterDataTable.csv"
    original_table = table_path.with_name(table_path.name + ".original")
    old_rows = {r[0]: r for r in rows(original_table if original_table.exists() else table_path) if r}
    first = old_rows["Chapter01ChapterData"]
    model = original_text(project / "events/Chapter01.event")
    source = unpack(int(first[4].strip("$"), 16))
    old_w = source[0] | source[1] << 8
    cell = lambda k: (source[4 + k * 2] | source[5 + k * 2] << 8) // 8
    every = [cell(k) for k in range((len(source) - 4) // 2)]
    gate = re.search(r"_EndingEvent\s*\n\s*macroECCheckCoordinates \[(\d+), (\d+)\]", model)
    tiles = [max(set(every), key=every.count)] * (20 * 16)
    tiles[3 * 20 + 16] = cell(int(gate[2]) * old_w + int(gate[1]))
    skipped, before = [], chapter[0]
    for n, path in enumerate(files):
        stem = path.stem
        chapter[0] = n
        try:
            talk_path = dialogue_file()
            talk = original_text(talk_path) if talk_path.exists() else ""
            events = blank_events(stem, original_text(path), model, f"dialogue{stem}Title" in
                                  "".join(d.read_text(encoding="utf-8") for d in (project / "text_dialogues").glob("*.asm")),
                                  bool(re.search(rf"(?m)^dialogue{stem}Opening1\b", talk)))
            table_, i = chapter_row()
            if i is None:
                raise ValueError("no map entry")
            for column in TILE_COLUMNS:
                table_[i][column] = first[column]
            write_chapter_table(table_)
            save_map(20, 16, tiles)
            backup(path)
            path.write_text(events, encoding="utf-8")
            if talk:
                # keep the chapter's name as it is now
                current_talk = talk_path.read_text(encoding="utf-8")
                pattern = title_pattern(path)
                now, was = pattern.search(current_talk), pattern.search(talk)
                if now and was:
                    talk = talk[:was.start(2)] + now[2] + talk[was.end(2):]
                backup(talk_path)
                talk_path.write_text(blank_talk(talk, stem), encoding="utf-8")
        except Exception as error:
            skipped.append(f"{stem} ({error})")
    extras = project / "custom"
    if extras.exists():
        for old in extras.glob("Chapter*.asm"):
            old.unlink()
        (extras / "_Installer.asm").write_text("", encoding="utf-8")
    chapter[0] = before
    forget_names()
    drawn.clear()
    load_chapter(before)
    return saved_at, skipped

def clean_slate():
    if not messagebox.askyesno("Clean slate", "Wipe the story from EVERY chapter?\n\nErased: maps, units, events and "
            "dialogue.\nKept: characters, classes, items, portraits, sprites, music, chapter names and the game's code.\n\n"
            "A backup is made first.", icon="warning"):
        return
    if simpledialog.askstring("Are you sure?", "Type ERASE to wipe all chapters:") != "ERASE":
        messagebox.showinfo("Clean slate", "Nothing was changed.")
        return
    try:
        save_chars()
        saved_at, skipped = wipe_chapters()
    except Exception as error:
        messagebox.showerror("Clean slate", str(error))
        return
    messagebox.showinfo("Clean slate", f"Done. Backup: {saved_at}" +
                        ("\n\nLeft unchanged:\n" + "\n".join(skipped) if skipped else ""))

ttk.Button(ppage, text="Clean slate...", command=clean_slate).pack(anchor="w", pady=(24, 4))
ttk.Label(ppage, text="Empties every chapter so you can build your own game.").pack(anchor="w")

# ---- Chapter order ----
# Slot names (Chapter01, Chapter02x, ...) stay where they are because the game counts by them.
# What moves is each slot's contents, with the chapter part of every name rewritten to match.
CHAPTER_TOKEN = re.compile(r"Chapter\d+x?(?!\d)")

def reorder_chapters(order):
    """order[k] is the index of the chapter that moves into slot k. Returns the backup folder."""
    moves = {files[src].stem: files[k].stem for k, src in enumerate(order) if src != k}
    if not moves:
        return None
    rename_ = lambda t: CHAPTER_TOKEN.sub(lambda m: moves.get(m[0], m[0]), t)
    original = lambda p: p.with_name(p.name + ".original")
    read = lambda p: p.read_text(encoding="utf-8")
    titles_ = [chapter_title(f) for f in files]
    out, labels = {}, {}  # path -> text, bytes, table rows, or None to delete

    for old, new in moves.items():
        for folder_, end, keep_original in (("events", ".event", True), ("text_dialogues", "Dialogue.asm", True),
                                            ("custom", "Units.asm", False), ("custom", "Talk.asm", False), ("maps", ".bin", False)):
            source, target = project / folder_ / (old + end), project / folder_ / (new + end)
            if keep_original and source.exists() != target.exists():
                raise ValueError(f"{old} and {new} do not have the same kinds of files, so they cannot trade places.")
            if not source.exists():
                out[target] = None
            elif end == ".bin":
                out[target] = source.read_bytes()
            else:
                out[target] = rename_(read(source))
                if end in ("Dialogue.asm", "Talk.asm"):
                    for label in re.findall(r"(?m)^(dialogue\w+)", read(source)):
                        if not label.endswith("Title") and rename_(label) != label:
                            labels[label] = rename_(label)
                if keep_original:
                    out[original(target)] = rename_(original_text(source))

    # chapter tables: every column after the name belongs to the chapter
    for path in (project / "tables/CHAPTERS").glob("*.csv"):
        now = rows(path)
        was = rows(original(path) if original(path).exists() else path)
        for table_, dest in ((now, path), (was, original(path))):
            where = {}
            for i, r in enumerate(table_):
                if r and (m := CHAPTER_TOKEN.search(r[0])):
                    where[m[0], r[0][:m.start()] + r[0][m.end():]] = i
            old_rows = [r[:] for r in table_]
            for (stem, rest), i in where.items():
                if stem in moves:
                    j = where.get((moves[stem], rest))
                    if j is None:
                        raise ValueError(f"{path.name} has no matching row for {moves[stem]}.")
                    table_[j][1:] = [rename_(v) for v in old_rows[i][1:]]
            out[dest] = table_

    # custom maps live at an address set by their row, so give them new ones
    chapter_table = project / "tables/CHAPTERS/ChapterDataTable.csv"
    build_file = project / "buildfile.asm"
    build_text = read(build_file)
    block_ = r'\n\n\* = \$\w+\n\.logical \$\w+\n\.binary "maps/(\w+)\.bin"\n\.here'
    mapped = [moves.get(s, s) for s in re.findall(block_, build_text)]
    build_text = re.sub(block_, "", build_text).rstrip() + "\n"
    for stem in mapped:
        i = next(i for i, r in enumerate(out[chapter_table]) if r and r[0] == stem + "ChapterData")
        address = (0x34 + i * 0x1000 // 0x8000) << 16 | 0x8000 + i * 0x1000 % 0x8000
        out[chapter_table][i][4] = f"${address:06X}"
        build_text += f'\n* = ${0x5A0000 + i * 0x1000:06X}\n.logical ${address:06X}\n.binary "maps/{stem}.bin"\n.here\n'

    # death quotes and other dialogue tables refer to chapters by name
    for path in list((project / "tables/DIALOGUE").glob("*.csv")) + [project / "custom/DeathQuotes.asm"]:
        if path.exists() and rename_(read(path)) != read(path):
            out[path] = rename_(read(path))

    # anything else that points at a conversation that just changed its name
    word = re.compile(r"\bdialogue\w+")
    relabel = lambda t: word.sub(lambda m: labels.get(m[0], m[0]), t)
    out[build_file] = relabel(build_text)
    for path in project.rglob("*"):
        if path.suffix in (".asm", ".event", ".inc", ".csv") and path not in out and "backups" not in path.parts:
            text = path.read_text(encoding="utf-8", errors="surrogateescape")
            if relabel(text) != text:
                out[path] = relabel(text)

    # names you typed, such as "Ch1-Opening", follow their chapter and take its new number
    def renumber(text, old, new):
        a, b = old[7:].lstrip("0"), new[7:].lstrip("0")
        return re.sub(rf"(?i)\b(ch(?:apter|p|\.)?[ _-]?)0*{a}(?![0-9a-z])", lambda m: m[1] + b, text)
    renamed = {}
    for key, value in own_names.items():
        stem, label = key.split("/", 1)
        if stem in moves:
            key, value = f"{moves[stem]}/{rename_(label)}", renumber(value, stem, moves[stem])
        renamed[key] = value

    saved_at = back_up_everything("reorder")
    before = {p: p.read_bytes() if p.exists() else None for p in out}
    try:
        for path, content in out.items():
            if content is None:
                path.unlink(missing_ok=True)
                continue
            if path.suffix != ".original" and path.parent.name not in ("maps", "custom"):
                backup(path)
            path.parent.mkdir(exist_ok=True)
            if isinstance(content, bytes):
                path.write_bytes(content)
            elif isinstance(content, list):
                with open(path, "w", newline="", encoding="utf-8") as f:
                    csv.writer(f).writerows(content)
            else:
                path.write_text(content, encoding="utf-8", errors="surrogateescape")
        # chapter names go with their chapters, wherever the title text is kept
        for k, src in enumerate(order):
            pattern = title_pattern(files[k])
            for d in (project / "text_dialogues").glob("*.asm"):
                text = read(d)
                if src != k and pattern.search(text):
                    before.setdefault(d, d.read_bytes())
                    backup(d)
                    safe = titles_[src].replace('"', '""')
                    d.write_text(pattern.sub(lambda m: m[1] + safe + m[3], text), encoding="utf-8")
        if (project / "custom/_Installer.asm").exists():
            write_installer()
    except Exception:
        for path, data in before.items():
            if data is None:
                path.unlink(missing_ok=True)
            else:
                path.write_bytes(data)
        raise
    own_names.clear()
    own_names.update(renamed)
    keep_own_names()
    return saved_at

def order_dialog():
    if any(dirty.values()):
        messagebox.showinfo("Chapter order", "Save your chapter changes first (Save all).")
        return
    win = window("Chapter order")
    order = list(range(len(files)))
    names_ = [chapter_title(f) for f in files]
    holder_ = ttk.Frame(win, padding=8)
    holder_.pack(fill="both", expand=True)
    box = tk.Listbox(holder_, width=60, height=24, exportselection=False, bg=steps.cget("bg"), fg=steps.cget("fg"))
    scrolled(box)

    def draw(select):
        top = box.yview()[0]
        box.delete(0, "end")
        for k, src in enumerate(order):
            was = f"   (was {files[src].stem})" if src != k else ""
            box.insert("end", f"{files[k].stem}:  {names_[src]}{was}")
        box.yview_moveto(top)
        box.selection_set(select)
        box.see(select)

    def move(step):
        if box.curselection():
            k = box.curselection()[0]
            if 0 <= k + step < len(order):
                order[k], order[k + step] = order[k + step], order[k]
                draw(k + step)

    def apply():
        if order == list(range(len(files))):
            win.destroy()
            return
        if not messagebox.askyesno("Chapter order", "Move maps, units, events, dialogue and names to their new "
                                   "places? A backup is made first.", parent=win):
            return
        try:
            saved_at = reorder_chapters(order)
        except Exception as error:
            messagebox.showerror("Not reordered", str(error), parent=win)
            return
        win.destroy()
        drawn.clear()
        chapter_list.delete(0, "end")
        for f in files:
            chapter_list.insert("end", chapter_title(f))
        chapter_list.selection_set(chapter[0])
        load_chapter(chapter[0])
        messagebox.showinfo("Chapter order", f"Done. Backup: {saved_at}\n\nBuild and play each moved chapter to check it.")

    buttons_ = ttk.Frame(win, padding=8)
    buttons_.pack(fill="x")
    for text, command in (("Move up", lambda: move(-1)), ("Move down", lambda: move(1)),
                          ("Apply order", apply), ("Cancel", win.destroy)):
        ttk.Button(buttons_, text=text, command=command).pack(side="left", padx=(0, 6))
    draw(chapter[0])
    win.transient(root)
    win.grab_set()

ttk.Button(chapter_buttons, text="Chapter order...", command=order_dialog).pack(side="left", padx=6)

def theme():
    dark = cfg.get("dark", True)
    bg, panel, fg = ("#1e1f22", "#2b2d31", "#e6e6e6") if dark else ("#f0f0f0", "#ffffff", "#111111")
    style = ttk.Style()
    style.theme_use("clam")
    style.configure(".", background=bg, foreground=fg, fieldbackground=panel, bordercolor="#55575d",
                    lightcolor=bg, darkcolor=bg, troughcolor=bg, insertcolor=fg, arrowcolor=fg)
    style.configure("Treeview", rowheight=66, background=panel, fieldbackground=panel)
    for name in ("TButton", "TNotebook.Tab", "TScrollbar"):
        style.configure(name, background=panel)
        style.map(name, background=[("active", "#4a6fa5"), ("selected", "#4a6fa5")], foreground=[("active", "#ffffff"), ("selected", "#ffffff")])
    style.map("Treeview", background=[("selected", "#4a6fa5")])
    style.map("TRadiobutton", background=[("active", panel)])
    style.map("TCheckbutton", background=[("active", panel)])
    style.map("TCombobox", fieldbackground=[("readonly", panel)], foreground=[("readonly", fg)])
    for key, value in (("background", panel), ("foreground", fg)):
        root.option_add("*TCombobox*Listbox." + key, value)
    root.config(bg=bg)
    for box in lists:
        box.config(bg=panel, fg=fg, selectbackground="#4a6fa5", selectforeground="#ffffff")
    style.configure("Small.TButton", padding=0)
    style.configure("Goal.TLabelframe", bordercolor="#facc15", borderwidth=2)
    style.configure("Goal.TLabelframe.Label", font=("", 13, "bold"), foreground=fg)
    style.configure("Goal.TButton", background="#4a6fa5", foreground="#ffffff", font=("", 11, "bold"), padding=6)
    style.map("Goal.TButton", background=[("active", "#5b85c0")])
    style.configure("Flow.Treeview", rowheight=22, background=panel, fieldbackground=panel)
    for box, size in ((tree, 13), (flow, 11)):  # the rows that open and close
        box.tag_configure("header", font=("", size, "bold"), background="#2f4a73" if dark else "#c9daf5",
                          foreground="#ffffff" if dark else "#0d2a52")
    entry.config(bg=panel, fg=fg, insertbackground=fg)
    tool_view.config(bg=bg)
    style.configure("TScrollbar", arrowsize=18, width=18, background="#7a7d85")

def toggle():
    cfg["dark"] = not cfg.get("dark", True)
    CONFIG.write_text(json.dumps(cfg))
    theme()
    refresh()

ttk.Button(bar, text="Light / dark", command=toggle).pack(side="right")
theme()
def closing():
    if not any(dirty.values()) or messagebox.askyesno("Unsaved changes", "Close without saving chapter changes?"):
        root.destroy()

root.protocol("WM_DELETE_WINDOW", closing)
who_box_.config(values=names_of_type())
chapter_list.selection_set(0)
load_chapter(0)
root.mainloop()
