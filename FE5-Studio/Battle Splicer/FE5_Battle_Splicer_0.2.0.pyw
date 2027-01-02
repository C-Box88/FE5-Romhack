"""FE5 Battle Splicer 0.2.0: edit and splice battle sprite sheets exported from FE5 Studio. Needs Pillow."""
import os
import tkinter as tk
from tkinter import ttk, filedialog, colorchooser, messagebox
from PIL import Image, ImageTk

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


class Sheet:
    """One zoomable sheet with a box selection."""
    def __init__(self, app, parent, editable):
        self.app, self.editable = app, editable
        self.rows, self.colors, self.box, self.start = None, None, None, None
        self.canvas = tk.Canvas(parent, width=520, height=560, bg="#222222", highlightthickness=0, cursor="crosshair")
        bar = ttk.Scrollbar(parent, command=self.canvas.yview)
        self.canvas.config(yscrollcommand=bar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        bar.pack(side="left", fill="y")
        self.canvas.bind("<Button-1>", lambda e: self.mouse(e, True))
        self.canvas.bind("<B1-Motion>", lambda e: self.mouse(e, False))
        self.canvas.bind("<MouseWheel>", lambda e: self.canvas.yview_scroll(-1 if e.delta > 0 else 1, "units"))

    def draw(self):
        self.canvas.delete("all")
        if not self.rows:
            return
        z, h = self.app.zoom.get(), len(self.rows)
        img = Image.new("RGB", (128, h))
        img.putdata([self.colors[v] for row in self.rows for v in row])
        self.photo = ImageTk.PhotoImage(img.resize((128 * z, h * z), Image.NEAREST))
        self.canvas.create_image(0, 0, image=self.photo, anchor="nw")
        self.canvas.config(scrollregion=(0, 0, 128 * z, h * z))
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
        x, y = max(0, min(x, 127)), max(0, min(y, len(self.rows) - 1))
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
        left, top, right, bottom = 0, 0, 127, len(self.rows) - 1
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
        root.title("FE5 Battle Splicer 0.2.0")
        dark(root)
        titlebar(root)
        self.tool, self.zoom, self.snap = tk.StringVar(value="Pencil"), tk.IntVar(value=4), tk.BooleanVar(value=True)
        top = ttk.Frame(root, padding=4)
        top.pack(fill="x")
        for text, command in (("Open base sheet...", self.open_base), ("Open donor sheet...", self.open_donor),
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
        ttk.Spinbox(row, from_=2, to=8, textvariable=self.zoom, width=3, state="readonly", command=self.redraw).pack(side="left")
        self.swatches = tk.Canvas(root, width=16 * 34, height=30, highlightthickness=0)
        self.swatches.pack(pady=4)
        self.swatches.bind("<Button-1>", lambda e: self.choose(min(15, e.x // 34)))
        self.swatches.bind("<Double-Button-1>", lambda e: self.recolor())
        ttk.Label(root, text="Left: your sprite. Right: donor. Double-click a color to preview a new one.").pack()
        panes = ttk.Frame(root)
        panes.pack(fill="both", expand=True)
        frames = [ttk.Frame(panes, padding=4) for _ in range(2)]
        for frame in frames:
            frame.pack(side="left", fill="both", expand=True)
        self.base, self.donor = Sheet(self, frames[0], True), Sheet(self, frames[1], False)
        self.active = self.base
        for sheet in (self.base, self.donor):
            sheet.canvas.bind("<ButtonPress-1>", lambda e, s=sheet: setattr(self, "active", s), add="+")
        for mod in ("Control",) + (("Command",) if root.tk.call("tk", "windowingsystem") == "aqua" else ()):
            for key, command in (("c", self.copy), ("v", self.paste), ("z", self.undo), ("s", self.save)):
                root.bind(f"<{mod}-{key}>", lambda e, c=command: c())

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
            path, self.base.rows, self.base.colors = found
            self.name = os.path.splitext(os.path.basename(path))[0]
            self.original, self.history, self.base.box = self.base.colors[:], [], None
            self.redraw()

    def open_donor(self):
        if found := self.ask_sheet():
            _, self.donor.rows, self.donor.colors = found
            self.donor.box = None
            self.donor.draw()

    def redraw(self):
        self.base.draw()
        self.donor.draw()
        self.swatches.delete("all")
        for i, c in enumerate(self.base.colors or []):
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
                self.base.colors[self.color] = tuple(int(v) // 8 * 8 for v in chosen)
                self.redraw()

    def copy(self):
        s = self.active
        if s.rows and s.box:
            x1, y1, x2, y2 = s.box
            # keep the colors too, so a donor's pixels can be matched to your palette
            self.clip = [[s.colors[v] if v else None for v in row[x1:x2 + 1]] for row in s.rows[y1:y2 + 1]]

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
            for x, color in enumerate(row[:128 - left]):
                self.base.rows[top + y][left + x] = self.nearest(color)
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
        self.base.draw()

    def remember(self):
        self.history = self.history[-99:] + [([r[:] for r in self.base.rows], self.base.colors[:])]

    def undo(self):
        if self.history:
            self.base.rows, self.base.colors = self.history.pop()
            self.redraw()

    def save(self):
        if not self.base.rows:
            return
        path = filedialog.asksaveasfilename(defaultextension=".png", initialfile=self.name + "_new.png", filetypes=[("PNG", "*.png")])
        if not path:
            return
        img = Image.new("P", (128, len(self.base.rows)))
        img.putdata([v for row in self.base.rows for v in row])
        # FE5 Studio matches by color on import, so the file keeps the colors it was exported with
        img.putpalette([v for c in self.original for v in c])
        img.save(path)
        changed = [f"Color square {i}: {hx(c)}" for i, c in enumerate(self.base.colors) if c != self.original[i]]
        if changed:
            messagebox.showinfo("Set your new colors", "After importing, set these with Replace color in FE5 Studio:\n"
                                + "\n".join(changed))


if __name__ == "__main__":
    window = tk.Tk()
    App(window)
    window.mainloop()
