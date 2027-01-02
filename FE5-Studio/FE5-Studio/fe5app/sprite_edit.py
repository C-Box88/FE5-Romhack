"""Battle sprite piece editor."""
from PIL import Image
from PIL import ImageTk
from tkinter import colorchooser
from tkinter import filedialog
from tkinter import messagebox
from tkinter import ttk
import re
import tkinter as tk
from . import core, people_tab, battle_art
from ._later import later
# defined further on; only used once the program is running
portrait_art = later("portrait_art")
naming = later("naming")

# ---- Editing battle sprite pieces ----
SPRITE_AT = "* = $5D0000"

def sheet_file(row, second):
    table_, data_, column = (("Static", "Static", 1) if second else ("Dynamic", "Dynamic", 0))
    key = row[7] if second else row[6]
    label = next(r for r in core.rows(battle_art.battle / f"BattleAnimation{data_}SpriteData.csv")
                 if r and r[0] == battle_art.lookup(battle_art.battle / f"BattleAnimation{table_}SpriteTable.csv", key))[1 + column]
    return label, battle_art.asset(label, "_UnitsInstaller.asm")

def save_sheet(label, path, raw):
    """Store edited pieces. Art that no longer fits its space moves to empty ROM space."""
    plain = path.with_suffix("") if path.suffix == ".fe4" else path
    packed = portrait_art.compress(bytes(raw)) if path.suffix == ".fe4" else bytes(raw)
    people_tab.backup(path)
    if plain != path:
        people_tab.backup(plain)
    size = len(path.with_name(path.name + ".original").read_bytes())
    inst = battle_art.installers / "_UnitsInstaller.asm"
    text = inst.read_text(encoding="utf-8")
    block = text[text.find(SPRITE_AT):] if SPRITE_AT in text else ""
    name = path.relative_to(battle_art.installers).as_posix()
    if f'"{name}"' not in block:
        if len(packed) <= size:
            packed = packed.ljust(size, b"\xff")
        else:
            line = re.search(rf'^[ \t]*{label}[ \t]+\.binary[ \t]+"{re.escape(name)}".*$', text, re.M)
            if not line:
                raise ValueError("This sprite cannot be moved, and the new art is too detailed to fit.")
            text = text[:line.start()] + f"\t.fill {size}  ; {label} moved" + text[line.end():]
            if not block:
                text = text.rstrip() + f"\n\n{SPRITE_AT}\n.logical $3A8000\n{portrait_art.MOVED}\n"
            text = portrait_art.insert(text, portrait_art.MOVED, f'\t{label} .binary "{name}"')
            people_tab.backup(inst)
            inst.write_text(text, encoding="utf-8")
    path.write_bytes(packed)
    if plain != path:
        plain.write_bytes(bytes(raw))

def edit_sprite():
    name, cls = people_tab.current[0], people_tab.fields["Class"].get()
    try:
        row = battle_art.definitions(cls, name)[0]
        colors = battle_art.colors_of(battle_art.palette_of(name, cls))
        sheet_file(row, False)
    except Exception:
        messagebox.showinfo("Battle sprite", "This class has no battle sprite to edit.")
        return
    second = bool("Mount" in row[6] or "Mounted" in row[7])
    win = core.window(f"Edit sprite: {cls}")
    side_ = ttk.Frame(win, padding=8)
    side_.pack(side="right", fill="y")
    holder_ = ttk.Frame(win)
    holder_.pack(side="left", fill="both", expand=True)
    canvas_ = tk.Canvas(holder_, width=520, height=560, bg="#444444", highlightthickness=0, cursor="crosshair")
    core.scrolled(canvas_)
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
        rom, shift, where = battle_art.rom_data()
        try:
            script, sub = next(r for r in core.rows(battle_art.battle / "BattleAnimationScriptData.csv")
                               if r and r[0] == battle_art.lookup(battle_art.battle / "BattleAnimationScriptTable.csv", row[5]))[1:3]
            main = bytes(art["raw"]) if not which.get() else battle_art.graphic("BattleAnimationDynamicSpriteTable.csv", "BattleAnimationDynamicSpriteData.csv", row[6])
            fixed = b""
            if second:
                fixed = bytes(art["raw"]) if which.get() else sheet_file(row, True)[1].with_suffix("").read_bytes()
            img = battle_art.frame_image(rom, battle_art.off(where[script]) + shift, battle_art.off(where[sub]) + shift, main, colors, fixed)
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
            colors[i] = portrait_art.snap(tuple(int(v) for v in chosen))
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
        img = Image.open(path)
        # a Battle Splicer file says which color slot each pixel uses, and what the slots now hold
        spliced = img.mode == "P" and "fe5splicer" in img.info
        if img.size != (128, len(art["raw"]) // 512 * 8):
            messagebox.showerror("Import", "Edit a copy of the exported sheet and keep its size.", parent=win)
            return
        remember()
        if spliced:
            flat = img.getpalette()
            for i in range(1, len(flat) // 3):
                new = tuple(flat[i * 3:i * 3 + 3])
                if i < 16 and new != colors[i]:
                    colors[i] = portrait_art.snap(new)
            for k, value in enumerate(img.getdata()):
                set_pixel(k % 128, k // 128, value & 15)
        else:
            img = img.convert("RGB")
            near = {}
            for y in range(img.height):
                for x in range(128):
                    c = img.getpixel((x, y))
                    if c not in near:
                        near[c] = min(range(16), key=lambda i: sum((a - b) ** 2 for a, b in zip(c, shade(i))))
                    set_pixel(x, y, near[c])
        draw()

    def sharers():
        known = naming.nicks()
        mine = row[7 if which.get() else 6]
        found = [f"{known.get(r[3], r[3]) if r[3] != '$00' else 'every generic'} {r[1]}" for r in
                 core.rows(battle_art.battle / "BattleAnimationDefinitions.csv")[1:] if len(r) > 8 and r[7 if which.get() else 6] == mine]
        return list(dict.fromkeys(found))

    def save():
        painted = bytes(art["raw"]) != art["loaded"]
        if painted and not messagebox.askyesno("Shared art", "This sheet is used by: " + ", ".join(sharers()[:12]) +
                                               ".\nThey all change. Save?", parent=win):
            return
        try:
            if colors != first_colors:
                if not battle_art.new_palette(name, cls, colors, win):
                    return
                first_colors[:] = colors
            if painted:
                save_sheet(art["label"], art["path"], art["raw"])
                art["loaded"] = bytes(art["raw"])
        except Exception as error:
            messagebox.showerror("Not saved", str(error), parent=win)
            return
        core.cache.clear() if not hasattr(core, "refresh_faces") else core.refresh_faces()
        battle_art.show_look()

    for text, command in (("Replace color...", replace_color),
                          ("Undo", undo), ("Export PNG...", export), ("Import PNG...", bring_in), ("Save sprite", save)):
        ttk.Button(side_, text=text, command=command).pack(fill="x", pady=2)
    ttk.Label(side_, wraplength=200, text="Pieces of every pose, not a whole body. The picture above shows the standing pose.").pack(pady=4)
    load()
    return set_pixel, art, save

ttk.Button(battle_art.look_frame, text="Edit sprite pieces...", command=edit_sprite).pack(fill="x", pady=2)
