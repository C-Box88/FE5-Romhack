"""FE5 Battle Splicer 0.6.0: edit and splice battle sprite sheets exported from FE5 Studio. Needs Pillow."""
import os
import csv
import json
import re
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, colorchooser, messagebox
from PIL import Image, ImageTk, PngImagePlugin

TOOLS = ["Select", "Pencil", "Erase", "Fill", "Pick"]
hx = lambda c: "#%02x%02x%02x" % tuple(c)


BG, PANEL, FG, ACC = "#202020", "#333333", "#ffffff", "#0078d4"


def dark(r):
    r["bg"] = BG
    options = {"background": BG, "foreground": FG, "activeBackground": "#454545", "activeForeground": FG, "selectColor": PANEL,
               "selectBackground": ACC, "selectForeground": FG, "highlightBackground": BG, "Button.background": PANEL}
    for key, value in options.items():
        r.option_add("*" + key, value)
    st = ttk.Style(r)
    st.theme_use("clam")
    st.configure(".", background=PANEL, foreground=FG, fieldbackground=PANEL, troughcolor=BG, arrowcolor=FG, bordercolor=BG)
    for name in ("TFrame", "TLabel", "TCheckbutton", "TRadiobutton"):
        st.configure(name, background=BG)
    for name in ("TButton", "TCheckbutton", "TRadiobutton", "TScrollbar", "TSpinbox"):
        st.map(name, background=[("active", "#454545")])
    st.configure("TCheckbutton", indicatorbackground=PANEL, indicatorforeground=FG)
    st.configure("TRadiobutton", indicatorbackground=PANEL, indicatorforeground=FG)
    st.map("TSpinbox", fieldbackground=[("readonly", PANEL)], foreground=[("readonly", FG)])


def titlebar(w):  # dark title bar on Windows
    try:
        import ctypes
        w.update()
        value, handle = ctypes.c_int(1), ctypes.windll.user32.GetParent(w.winfo_id())
        ctypes.windll.dwmapi.DwmSetWindowAttribute(handle, 20, ctypes.byref(value), 4)
    except Exception:
        pass


def load_sheet(path):
    img = Image.open(path)
    if img.mode != "P" or img.width != 128 or img.height % 8:
        raise ValueError("Open a sheet made with Export PNG in FE5 Studio (don't re-save it as full color).")
    flat = (img.getpalette() + [0] * 48)[:48]
    pixels = list(img.getdata())
    if max(pixels) > 15:
        raise ValueError("This sheet uses more than 16 colors.")
    rows = [pixels[y * 128:y * 128 + 128] for y in range(img.height)]
    return rows, [tuple(flat[i:i + 3]) for i in range(0, 48, 3)]


CONFIG = Path.home() / ".fe5battlesplicer.json"


def table(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return [[c.strip() for c in r] for r in csv.reader(f) if r]


def value_of(path, key):
    return next(r for r in table(path) if r[0] == key)


def decode(raw):
    """4bpp tiles to pixel rows, 16 tiles wide, like FE5 Studio's export."""
    rows = [[0] * 128 for _ in range(len(raw) // 512 * 8)]
    for y in range(len(rows)):
        for x in range(128):
            at = (y // 8 * 16 + x // 8) * 32 + y % 8 * 2
            rows[y][x] = sum((raw[at + p // 2 * 16 + p % 2] >> (7 - x % 8) & 1) << p for p in range(4))
    return rows


class Project:
    def __init__(self, root):
        self.tables = root / "tables/BATTLE"
        self.art = root / "graphics/battle_animations"
        self.rom = (root / "base_rom/FE5.sfc").read_bytes()
        text = (root / "asm/constants/BattleAnimations.inc").read_text(encoding="utf-8")
        self.where = {n: int(v, 16) for n, v in re.findall(r"(aBA\w+)\s*=\s*\$(\w+)", text)}
        found = self.rom.find(bytes.fromhex("040026004e00540060007a00"))
        if found < 0:
            raise ValueError("base_rom/FE5.sfc is not the expected ROM.")
        self.shift = found - self.offset("aBAScript_Soldier_Lance")
        self.cache = {}

    def offset(self, name):
        a = self.where[name]
        return ((a & 0x7F0000) >> 1 | a & 0x7FFF)

    def sheet(self, kind, key):
        if (kind, key) not in self.cache:
            column = 2 if kind == "Static" else 1
            label = value_of(self.tables / f"BattleAnimation{kind}SpriteData.csv",
                             value_of(self.tables / f"BattleAnimation{kind}SpriteTable.csv", key)[1])[column]
            text = (self.art / "_UnitsInstaller.asm").read_text(encoding="utf-8")
            path = self.art / re.search(re.escape(label) + r'\s+\.binary\s+"([^"]+)"', text)[1]
            if path.suffix == ".fe4":
                path = path.with_suffix("")
            self.cache[kind, key] = decode(path.read_bytes())
        return self.cache[kind, key]

    def matches(self, data):
        """Animations that use the opened sheet, found by comparing tiles."""
        found = []
        for row in table(self.tables / "BattleAnimationDefinitions.csv")[1:]:
            if len(row) <= 8:
                continue
            mounted = "Mount" in row[6] or "Mounted" in row[7]
            for kind, key in (("Dynamic", row[6]), ("Static", row[7])):
                if kind == "Static" and not mounted:
                    continue
                try:
                    other = self.sheet(kind, key)
                except Exception:
                    continue
                if len(other) != len(data):
                    continue
                score = total = 0
                for y in range(0, len(data), 8):
                    for x in range(0, 128, 8):
                        tile = [r[x:x + 8] for r in other[y:y + 8]]
                        if any(map(any, tile)):
                            total += 1
                            score += tile == [r[x:x + 8] for r in data[y:y + 8]]
                if total and score / total > 0.4:
                    found.append((score / total, f"{row[1]} {row[3]} ({row[5]})", row, kind))
        return sorted(found, key=lambda f: -f[0])

    def poses(self, row, kind):
        """Each pose maps a screen pixel to its tile pixels, front first: (sheet position or None, fixed value)."""
        rom = self.rom
        w = lambda a: rom[a] | rom[a + 1] << 8
        script_name, sub_name = value_of(self.tables / "BattleAnimationScriptData.csv",
                                         value_of(self.tables / "BattleAnimationScriptTable.csv", row[5])[1])[1:3]
        script, sub = self.offset(script_name) + self.shift, self.offset(sub_name) + self.shift
        main = self.sheet("Dynamic", row[6])
        rider = self.sheet("Static", row[7]) if "Mount" in row[6] or "Mounted" in row[7] else []
        poses, seen = [], set()
        for i in range(200):  # scan every entry, as FE5 Studio does
            at = script + w(script + i * 2)
            index, count = rom[at], w(at + 1)
            block = rom[at:at + 3 + count * 5]
            if index > 40 or not 1 <= count <= 60 or block in seen:
                continue
            seen.add(block)
            rec = sub + w(sub + index * 2)
            vram = {}
            for n in range(min(rom[rec], 4)):
                src, size = w(rec + 1 + n * 4), w(rec + 3 + n * 4) & 0x7FFF
                for k in range(size // 32):
                    vram[n * 16 + k] = ("Dynamic", src // 32 + k)
            for k in range(len(rider) // 8 * 16):
                vram[0x80 + k] = ("Static", k)
            pose, parts = {}, 0
            for e in range(at + 3, at + 3 + count * 5, 5):
                x, y, attr = w(e), rom[e + 2], w(e + 3)
                if (attr >> 9) & 7 >= 2 or attr & 0x1FF >= 0x100:
                    continue
                size = 16 if x & 0x8000 else 8
                x = (x & 0x1FF) - (512 if x & 0x100 else 0)
                y -= 256 if y > 127 else 0
                if not (-128 <= x <= 112 and -128 <= y <= 64):
                    continue  # far off screen: not a real body part
                parts += (attr & 0x1FF) in vram
                for py in range(size):
                    for px in range(size):
                        tx = size - 1 - px if attr & 0x4000 else px
                        ty = size - 1 - py if attr & 0x8000 else py
                        source = vram.get((attr & 0x1FF) + ty // 8 * 16 + tx // 8)
                        if not source:
                            continue
                        sheet = main if source[0] == "Dynamic" else rider
                        sx, sy = source[1] % 16 * 8 + tx % 8, source[1] // 16 * 8 + ty % 8
                        if sy >= len(sheet):
                            continue
                        spot = ((sx, sy), 0) if source[0] == kind else (None, sheet[sy][sx])
                        pose.setdefault((x + px, y + py), []).append(spot)
            if parts >= 3 and pose:
                poses.append(pose)
        if not poses:
            raise ValueError(f"No poses found for {row[1]} {row[3]} ({row[5]}, sheet {row[6]}).")
        left = min(x for p in poses for x, _ in p)
        top = min(y for p in poses for _, y in p)
        self.size = (max(x for p in poses for x, _ in p) - left + 1, max(y for p in poses for _, y in p) - top + 1)
        return [{(x - left, y - top): stack for (x, y), stack in p.items()} for p in poses]


def load_picture(path):
    """Any other image, such as a portrait: up to 15 colors, with 0 for see-through."""
    img = Image.open(path).convert("RGBA")
    if img.width * img.height > 512 * 512:
        raise ValueError("That image is too large to be a portrait.")
    rgb = img.convert("RGB")
    if len(rgb.getcolors(1 << 20)) > 15:
        rgb = rgb.quantize(15, dither=0).convert("RGB")
    colors, pixels = [(90, 90, 90)], []
    for color, alpha in zip(rgb.getdata(), img.getchannel("A").getdata()):
        if alpha < 128:
            pixels.append(0)
            continue
        if color not in colors[1:]:
            colors.append(color)
        pixels.append(colors.index(color, 1))
    return [pixels[y * img.width:(y + 1) * img.width] for y in range(img.height)], colors


class Sheet:
    """One zoomable sheet with a box selection."""
    def __init__(self, app, parent, editable):
        self.app, self.editable = app, editable
        self.rows, self.colors, self.box, self.start = None, None, None, None
        self.data, self.palette, self.poses, self.pose, self.found = None, None, [], 0, []
        head = ttk.Frame(parent)
        head.pack(fill="x")
        ttk.Label(head, text="Pose (0 = sheet)").pack(side="left")
        self.number = tk.IntVar(value=0)
        self.spin = ttk.Spinbox(head, from_=0, to=0, textvariable=self.number, width=4, state="readonly", command=self.turn)
        self.spin.pack(side="left", padx=4)
        self.which = ttk.Combobox(head, state="readonly", width=34)
        self.which.pack(side="left")
        self.which.bind("<<ComboboxSelected>>", lambda e: self.animation(self.which.current()))
        self.canvas = tk.Canvas(parent, width=520, height=560, bg="#222222", highlightthickness=0, cursor="crosshair")
        bar = ttk.Scrollbar(parent, command=self.canvas.yview)
        across = ttk.Scrollbar(parent, orient="horizontal", command=self.canvas.xview)
        across.pack(side="bottom", fill="x")
        self.canvas.config(yscrollcommand=bar.set, xscrollcommand=across.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        bar.pack(side="left", fill="y")
        self.canvas.bind("<Button-1>", lambda e: self.mouse(e, True))
        self.canvas.bind("<B1-Motion>", lambda e: self.mouse(e, False))
        self.canvas.bind("<ButtonRelease-1>", lambda e: self.commit())
        # wheel zooms; Shift+wheel scrolls down, Ctrl+wheel scrolls sideways; middle-drag moves around
        self.canvas.bind("<MouseWheel>", lambda e: self.wheel(e, 1 if e.delta > 0 else -1))
        self.canvas.bind("<Button-4>", lambda e: self.wheel(e, 1))
        self.canvas.bind("<Button-5>", lambda e: self.wheel(e, -1))
        if app.root.tk.call("tk", "windowingsystem") != "aqua":
            self.canvas.bind("<Button-2>", lambda e: self.canvas.scan_mark(e.x, e.y))
            self.canvas.bind("<B2-Motion>", lambda e: self.canvas.scan_dragto(e.x, e.y, gain=1))

    def show_picture(self, data, colors):
        self.data, self.palette, self.portrait = data, colors, True
        self.pose, self.box, self.poses, self.found = 0, None, [], []
        self.number.set(0)
        self.spin.config(to=0)
        self.which.config(values=[])
        self.which.set("Portrait")
        self.refresh()

    def grab(self, event):
        """Send the clicked color to the selected square of your palette."""
        if not self.rows:
            return
        z = self.app.zoom.get()
        x, y = int(self.canvas.canvasx(event.x) // z), int(self.canvas.canvasy(event.y) // z)
        if 0 <= y < len(self.rows) and 0 <= x < len(self.rows[0]) and 0 < self.rows[y][x] < 16:
            self.app.take(self.colors[self.rows[y][x]])

    def wheel(self, event, step):
        if event.state & 1:
            self.canvas.yview_scroll(-3 * step, "units")
        elif event.state & 4:
            self.canvas.xview_scroll(-3 * step, "units")
        elif self.rows:
            old = self.app.zoom.get()
            x, y = self.canvas.canvasx(event.x) / old, self.canvas.canvasy(event.y) / old
            new = self.app.set_zoom(old + step)
            # keep the pixel under the pointer where it is
            self.canvas.xview_moveto(max(0, x * new - event.x) / (len(self.rows[0]) * new))
            self.canvas.yview_moveto(max(0, y * new - event.y) / (len(self.rows) * new))

    def load(self, data, palette):
        self.portrait = False
        self.data, self.palette, self.pose, self.box, self.poses, self.found = data, palette, 0, None, [], []
        self.number.set(0)
        if self.app.project:
            try:
                self.found = self.app.project.matches(data)
            except Exception as error:
                messagebox.showerror("Poses", f"Could not read the project: {error}")
        self.which.config(values=[f[1] for f in self.found])
        self.which.set("" if self.found else "No poses: set ROMHACK folder")
        if self.found:
            self.which.current(0)
            self.animation(0)
        else:
            self.spin.config(to=0)
            self.refresh()

    def animation(self, k):
        try:
            self.poses = self.app.project.poses(*self.found[k][2:])
            self.size = self.app.project.size
        except Exception as error:
            self.poses = []
            messagebox.showerror("Poses", str(error))
        self.spin.config(to=len(self.poses))
        self.number.set(min(1, len(self.poses)))
        self.turn()

    def turn(self):
        self.pose, self.box = self.number.get(), None
        self.refresh()

    def value(self, stack):
        for spot, fixed in stack:
            v = self.data[spot[1]][spot[0]] if spot else fixed
            if v:
                return v
        return 0

    def refresh(self):
        if self.data is None:
            return
        if not self.pose:
            self.rows, self.colors = self.data, self.palette
        else:  # 16 marks places where this pose has no tile
            width, height = self.size
            self.rows = [[16] * width for _ in range(height)]
            for (x, y), stack in self.poses[self.pose - 1].items():
                self.rows[y][x] = self.value(stack)
            self.colors = self.palette + [(40, 40, 40)]
            self.before = [r[:] for r in self.rows]
        self.draw()

    def commit(self):
        """Write changes made on a pose back to the tiles."""
        if not self.pose or self.data is None:
            return
        changed = False
        for (x, y), stack in self.poses[self.pose - 1].items():
            new = self.rows[y][x]
            if new != self.before[y][x] and new < 16:
                front = next((s for s in stack if (self.data[s[0][1]][s[0][0]] if s[0] else s[1])), stack[0])
                if front[0]:
                    self.data[front[0][1]][front[0][0]] = new
                changed = True
        if changed or self.rows != self.before:
            self.refresh()

    def draw(self):
        self.canvas.delete("all")
        if not self.rows:
            return
        z, h, wide = self.app.zoom.get(), len(self.rows), len(self.rows[0])
        img = Image.new("RGB", (wide, h))
        img.putdata([self.colors[v] for row in self.rows for v in row])
        self.photo = ImageTk.PhotoImage(img.resize((wide * z, h * z), Image.NEAREST))
        self.canvas.create_image(0, 0, image=self.photo, anchor="nw")
        self.canvas.config(scrollregion=(0, 0, wide * z, h * z))
        self.outline()

    def outline(self):
        self.canvas.delete("box")
        if self.box:
            z = self.app.zoom.get()
            x1, y1, x2, y2 = self.box
            self.canvas.create_rectangle(x1 * z, y1 * z, (x2 + 1) * z, (y2 + 1) * z, outline="#ffff00", width=2, tags="box")

    def mouse(self, event, click):
        if not self.rows:
            return
        z = self.app.zoom.get()
        x, y = int(self.canvas.canvasx(event.x) // z), int(self.canvas.canvasy(event.y) // z)
        x, y = max(0, min(x, len(self.rows[0]) - 1)), max(0, min(y, len(self.rows) - 1))
        if not self.editable and self.app.tool.get() == "Pick":
            if click:
                self.grab(event)
            return
        tool = self.app.tool.get() if self.editable else "Select"
        if tool == "Select":
            if click:
                self.start = (x, y)
            if self.start:
                a, b = self.start
                if self.app.snap.get():  # whole 8x8 tiles
                    self.box = (min(a, x) // 8 * 8, min(b, y) // 8 * 8, max(a, x) // 8 * 8 + 7, max(b, y) // 8 * 8 + 7)
                else:
                    self.box = (min(a, x), min(b, y), max(a, x), max(b, y))
                self.outline()
        elif tool == "Pick":
            self.app.choose(self.rows[y][x])
        else:
            if click:
                self.app.remember()
            value = 0 if tool == "Erase" else self.app.color
            if tool == "Fill":
                if click:
                    self.fill(x, y, value)
                    self.draw()
            elif self.rows[y][x] != value:
                self.rows[y][x] = value
                self.photo.tk.call(self.photo, "put", hx(self.colors[value]), "-to", x * z, y * z, (x + 1) * z, (y + 1) * z)

    def fill(self, x, y, value):
        old, todo = self.rows[y][x], [(x, y)]
        left, top, right, bottom = 0, 0, len(self.rows[0]) - 1, len(self.rows) - 1
        if self.box and self.box[0] <= x <= self.box[2] and self.box[1] <= y <= self.box[3]:
            left, top, right, bottom = self.box
        while todo and old != value:
            x, y = todo.pop()
            if left <= x <= right and top <= y <= bottom and self.rows[y][x] == old:
                self.rows[y][x] = value
                todo += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]


class App:
    def __init__(self, root):
        self.root, self.color, self.clip, self.history, self.original = root, 1, None, [], None
        root.title("FE5 Battle Splicer 0.6.0")
        self.project = None
        try:
            self.project = Project(Path(json.loads(CONFIG.read_text())["project"]))
        except Exception:
            pass
        dark(root)
        titlebar(root)
        self.tool, self.zoom, self.snap = tk.StringVar(value="Pencil"), tk.IntVar(value=4), tk.BooleanVar(value=True)
        top = ttk.Frame(root, padding=4)
        top.pack(fill="x")
        for text, command in (("ROMHACK folder...", self.set_project), ("Open base sheet...", self.open_base), ("Open donor or portrait...", self.open_donor),
                              ("Copy", self.copy), ("Paste", self.paste), ("Flip left-right", lambda: self.flip(False)),
                              ("Flip up-down", lambda: self.flip(True)), ("Undo", self.undo), ("Save for game...", self.save)):
            ttk.Button(top, text=text, command=command).pack(side="left", padx=2)
        row = ttk.Frame(root, padding=4)
        row.pack(fill="x")
        for i, name in enumerate(TOOLS, 1):
            ttk.Radiobutton(row, text=f"{i} {name}", variable=self.tool, value=name).pack(side="left")
            root.bind(str(i), lambda e, n=name: self.tool.set(n))
        ttk.Checkbutton(row, text="Select whole tiles", variable=self.snap).pack(side="left", padx=10)
        ttk.Label(row, text="Zoom").pack(side="left")
        self.slider = ttk.Scale(row, from_=1, to=12, length=160, command=lambda v: self.set_zoom(round(float(v))))
        self.slider.set(4)
        self.slider.pack(side="left", padx=4)
        ttk.Label(row, textvariable=self.zoom, width=3).pack(side="left")
        self.swatches = tk.Canvas(root, width=16 * 34, height=30, highlightthickness=0)
        self.swatches.pack(pady=4)
        self.swatches.bind("<Button-1>", lambda e: self.choose(min(15, e.x // 34)))
        self.swatches.bind("<Double-Button-1>", lambda e: self.recolor())
        ttk.Label(root, text="Left: your sprite. Right: donor or portrait. Click a square, then right-click a color on the right to use it.").pack()
        panes = ttk.Frame(root)
        panes.pack(fill="both", expand=True)
        frames = [ttk.Frame(panes, padding=4) for _ in range(2)]
        for frame in frames:
            frame.pack(side="left", fill="both", expand=True)
        self.base, self.donor = Sheet(self, frames[0], True), Sheet(self, frames[1], False)
        self.active = self.base
        for button in ("<Button-3>",) + (("<Button-2>",) if root.tk.call("tk", "windowingsystem") == "aqua" else ()):
            self.donor.canvas.bind(button, self.donor.grab)
        for sheet in (self.base, self.donor):
            sheet.canvas.bind("<ButtonPress-1>", lambda e, s=sheet: setattr(self, "active", s), add="+")
        for mod in ("Control",) + (("Command",) if root.tk.call("tk", "windowingsystem") == "aqua" else ()):
            for key, command in (("c", self.copy), ("v", self.paste), ("z", self.undo), ("s", self.save)):
                root.bind(f"<{mod}-{key}>", lambda e, c=command: c())

    def set_project(self):
        folder = filedialog.askdirectory(title="Choose your ROMHACK folder")
        if not folder:
            return
        try:
            self.project = Project(Path(folder))
        except Exception as error:
            messagebox.showerror("ROMHACK folder", str(error))
            return
        CONFIG.write_text(json.dumps({"project": folder}))
        for sheet in (self.base, self.donor):
            if sheet.data and not getattr(sheet, "portrait", False):
                sheet.load(sheet.data, sheet.palette)
        self.redraw()

    def ask_sheet(self):
        path = filedialog.askopenfilename(filetypes=[("PNG", "*.png")])
        if path:
            try:
                return path, *load_sheet(path)
            except Exception as error:
                messagebox.showerror("Could not open", str(error))

    def open_base(self):
        if self.history and not messagebox.askyesno("Open", "Drop the current edits?"):
            return
        if found := self.ask_sheet():
            path, data, palette = found
            self.name = os.path.splitext(os.path.basename(path))[0]
            self.original, self.history = palette[:], []
            self.base.load(data, palette)
            self.redraw()

    def open_donor(self):
        path = filedialog.askopenfilename(filetypes=[("Sprite sheet or portrait", "*.png *.gif *.bmp")])
        if not path:
            return
        try:
            try:
                sheet = load_sheet(path)
            except ValueError:
                self.donor.show_picture(*load_picture(path))
            else:
                self.donor.load(*sheet)
        except Exception as error:
            messagebox.showerror("Could not open", str(error))

    def take(self, color):
        if not self.base.data or not self.color:
            messagebox.showinfo("Take color", "Open your sprite, then click the palette square to replace.")
            return
        self.remember()
        self.base.palette[self.color] = tuple(v // 8 * 8 for v in color)
        self.base.refresh()
        self.redraw()

    def set_zoom(self, value):
        value = max(1, min(12, value))
        if value != self.zoom.get():
            self.zoom.set(value)
            self.slider.set(value)
            if hasattr(self, "donor"):
                self.redraw()
        return value

    def redraw(self):
        self.base.draw()
        self.donor.draw()
        self.swatches.delete("all")
        for i, c in enumerate((self.base.colors or [])[:16]):
            self.swatches.create_rectangle(i * 34 + 2, 2, i * 34 + 32, 28, fill=hx(c),
                                           outline="#ffff00" if i == self.color else "#000000", width=3 if i == self.color else 1)
        if self.base.colors:
            self.swatches.create_text(17, 15, text="clear", fill="#ffffff")

    def choose(self, index):
        self.color = index
        if self.tool.get() == "Pick":
            self.tool.set("Pencil")
        self.redraw()

    def recolor(self):
        if self.base.colors and self.color:
            chosen = colorchooser.askcolor(hx(self.base.colors[self.color]))[0]
            if chosen:
                self.remember()
                self.base.palette[self.color] = tuple(int(v) // 8 * 8 for v in chosen)
                self.base.refresh()
                self.redraw()

    def copy(self):
        s = self.active
        if s.rows and s.box:
            x1, y1, x2, y2 = s.box
            # keep the colors too, so a donor's pixels can be matched to your palette
            self.clip = [[s.colors[v] if 0 < v < 16 else None for v in row[x1:x2 + 1]] for row in s.rows[y1:y2 + 1]]

    def nearest(self, color):
        if color is None:
            return 0
        return min(range(1, 16), key=lambda i: sum((a - b) ** 2 for a, b in zip(color, self.base.colors[i])))

    def paste(self):
        if not (self.clip and self.base.rows and self.base.box):
            messagebox.showinfo("Paste", "Copy an area, then use Select to mark where it goes on your sprite.")
            return
        self.remember()
        left, top = self.base.box[:2]
        for y, row in enumerate(self.clip[:len(self.base.rows) - top]):
            for x, color in enumerate(row[:len(self.base.rows[0]) - left]):
                self.base.rows[top + y][left + x] = self.nearest(color)
        self.base.commit()
        self.base.draw()

    def flip(self, vertical):
        if not (self.base.rows and self.base.box):
            return
        self.remember()
        x1, y1, x2, y2 = self.base.box
        area = [row[x1:x2 + 1] for row in self.base.rows[y1:y2 + 1]]
        area = area[::-1] if vertical else [row[::-1] for row in area]
        for row, new in zip(self.base.rows[y1:y2 + 1], area):
            row[x1:x2 + 1] = new
        self.base.commit()
        self.base.draw()

    def remember(self):
        self.history = self.history[-99:] + [([r[:] for r in self.base.data], self.base.palette[:])]

    def undo(self):
        if self.history:
            self.base.data, self.base.palette = self.history.pop()
            self.base.refresh()
            self.redraw()

    def save(self):
        if not self.base.data:
            return
        path = filedialog.asksaveasfilename(defaultextension=".png", initialfile=self.name + "_new.png", filetypes=[("PNG", "*.png")])
        if not path:
            return
        img = Image.new("P", (128, len(self.base.data)))
        img.putdata([v for row in self.base.data for v in row])
        img.putpalette([v for c in self.base.palette for v in c])
        note = PngImagePlugin.PngInfo()
        note.add_text("fe5splicer", "colors")  # tells FE5 Studio to load these colors too
        img.save(path, pnginfo=note)


if __name__ == "__main__":
    window = tk.Tk()
    App(window)
    window.mainloop()
