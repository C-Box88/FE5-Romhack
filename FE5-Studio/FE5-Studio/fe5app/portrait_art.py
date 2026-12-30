"""New characters and the portrait editor."""
from PIL import Image
from PIL import ImageTk
from tkinter import colorchooser
from tkinter import filedialog
from tkinter import messagebox
from tkinter import ttk
import csv
import re
import shutil
import tkinter as tk
from . import core, people_tab, battle_art
from ._later import later
# defined further on; only used once the program is running
naming = later("naming")
grouping = later("grouping")
talk_tab = later("talk_tab")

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
    label, pal = core.portraits[pid]
    name = label.replace("g4bppc", "") + ".4bpp.comp"
    sprites = core.project / "graphics/portraits/sprites"
    art = sprites / name
    colors = sprites / f"PortraitPalette{pal.strip('$').upper()}.bin"
    people_tab.backup(art)
    size = len(art.with_name(name + ".original").read_bytes())
    inst = core.project / "graphics/portraits/_PortraitInstaller.asm"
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
            people_tab.backup(inst)
            inst.write_text(text, encoding="utf-8")
    people_tab.backup(colors)
    art.write_bytes(graphics)
    colors.write_bytes(palette)
    core.refresh_faces()

def repair_portraits():
    """Remove portrait slots from earlier versions: they overwrote game data."""
    table_file = core.project / "tables/UNITS/PortraitTable.csv"
    saved = table_file.with_name(table_file.name + ".original")
    if len(core.portraits) <= 249 or not saved.exists():
        return
    before = {r[0]: r[PID] for r in core.rows(core.char_file.with_name(core.char_file.name + ".original"))[1:] if r}
    for n, r in core.chars.items():
        if r[PID].endswith("CustomPortrait"):
            r[PID] = before.get(n, "LeifPortrait")
    with open(core.char_file, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(core.table)
    for path in (table_file, core.project / "buildfile.asm", core.project / "graphics/portraits/_PortraitInstaller.asm",
                 core.project / "text_dialogues/PortraitDefinitions.asm"):
        old = path.with_name(path.name + ".original")
        if old.exists():
            shutil.copy(old, path)
    core.portraits.clear()
    core.portraits.update({r[0]: r[1:3] for r in core.rows(table_file)[1:] if len(r) > 2})
    messagebox.showinfo("Project repaired", "Added portrait slots were removed because they crash the game. "
                        "Those characters have their earlier portraits again; use Edit portrait to replace the art.")

PID = core.head.index("PortraitID")
repair_portraits()

# art replaced by earlier versions may have changed size where it sits
for pid_, (label_, pal_) in list(core.portraits.items()):
    art_ = core.project / "graphics/portraits/sprites" / (label_.replace("g4bppc", "") + ".4bpp.comp")
    saved_ = art_.with_name(art_.name + ".original")
    if saved_.exists() and art_.stat().st_size != saved_.stat().st_size:
        colors_ = core.project / "graphics/portraits/sprites" / f"PortraitPalette{pal_.strip('$').upper()}.bin"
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
    used = 50 * (len(core.chars) - 342)  # 48 bytes of stats and a name pointer each
    for text in re.findall(r'menutextUnit(?:New|Rep)\w+Name\s+\.text\s+"(.*?)\\n"',
                           (core.project / "text_menus/UnitNames.asm").read_text(encoding="utf-8")):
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
    taken = {n.lower() for n in core.chars} | {r[0].lower() for r in core.rows(core.project / "tables/UNITS/ClassData.csv") if r}
    if ident.lower() in taken:
        raise ValueError("That ID is already a character or class.")
    if not 0 < len(shown) <= 14 or '"' in shown:
        raise ValueError("The in-game name needs 1 to 14 characters, without quotes.")
    check_room(52 + len(to_menu(shown)))
    name_file = core.project / "text_menus/UnitNames.asm"
    names_asm = name_file.read_text(encoding="utf-8")
    if len(re.findall(r"\.word\s+<>menutextUnit", names_asm)) != len(core.chars) + 1:
        raise ValueError("The name list and character table are out of step, so nothing was changed.")
    label = f"menutextUnitNew{ident}Name"
    names_asm = insert(names_asm, ".endsection UnitNamePointersSection", f"\t\t.word\t<>{label}")
    written = to_menu(shown)
    padded = written + " " * (len(written) % 2)
    names_asm = insert(names_asm, ".endsection UnitNameTextSection", f'\t\t{label}\n\t\t\t.text "{padded}\\n"\n')
    writes = {name_file: names_asm}
    words = core.project / "text_menus/textformatter/TextEntries.txt"  # names must be listed to be drawable
    writes[words] = words.read_text(encoding="utf-8").rstrip("\n") + "\n" + written + "\n"
    row = [ident] + core.chars[model][1:]
    for path, text in writes.items():
        people_tab.backup(path)
        path.write_text(text, encoding="utf-8")
    people_tab.keep()
    core.table.append(row)
    core.chars[ident] = row
    people_tab.backup(core.char_file)
    with open(core.char_file, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(core.table)
    battle_art.copy_looks(model, ident)
    if naming.place_names():
        naming.check_names()
    people_tab.tree.insert("", "end", iid=ident, text=ident, image=core.face(core.pid_of(ident)))
    grouping.regroup()
    people_tab.tree.selection_set(ident)
    people_tab.tree.see(ident)
    talk_tab.find_speakers()

def new_character():
    win = core.window("New character")
    ident, shown, image = tk.StringVar(), tk.StringVar(), tk.StringVar()
    model = tk.StringVar(value=people_tab.current[0] or next(iter(core.chars)))
    for r, (text, var) in enumerate([("ID (used in code)", ident), ("Name shown in game", shown)]):
        ttk.Label(win, text=text).grid(row=r, column=0, sticky="e", padx=6, pady=4)
        ttk.Entry(win, textvariable=var, width=30).grid(row=r, column=1, padx=6)
    ttk.Label(win, text="Mimic stats of").grid(row=2, column=0, sticky="e", padx=6)
    ttk.Combobox(win, textvariable=model, values=list(core.chars), state="readonly", width=28).grid(row=2, column=1, pady=4)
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
    if not people_tab.current[0]:
        return
    def copy(source):
        for h, value in zip(core.head[1:], core.chars[source][1:]):
            if h != "PortraitID":
                people_tab.fields[h].set(value)
        people_tab.keep()
        battle_art.copy_looks(source, people_tab.current[0])
        battle_art.show_look()
    core.pick(core.chars, lambda n: core.face(core.pid_of(n)), copy)

ttk.Button(people_tab.right, text="Mimic another character...", command=mimic).grid(row=0, column=4, columnspan=2)
ttk.Button(people_tab.cbar, text="New character", command=new_character).pack(side="left", padx=(0, 6))

def load_portrait(pid):
    label, pal = core.portraits[pid]
    sprites = core.project / "graphics/portraits/sprites"
    raw, _ = core.rp.decompress((sprites / (label.replace("g4bppc", "") + ".4bpp.comp")).read_bytes(), 0, bytearray())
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
    name = people_tab.current[0]
    if not name or (angry and ANGRY.get(name) not in core.portraits):
        return
    target_pid = lambda: ANGRY[name] if angry else core.pid_of(name)
    try:
        face_px, mouths, colors = load_portrait(target_pid())
    except Exception as error:
        messagebox.showerror("Cannot open portrait", str(error))
        return
    win = core.window(("Angry portrait of " if angry else "Portrait of ") + name)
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
        sharing = [p for p, v in core.portraits.items() if p != pid and (v[0] == core.portraits[pid][0] or v[1] == core.portraits[pid][1])]
        if sharing and not messagebox.askyesno("Shared art", "These also change:\n" + ", ".join(sharing[:10]), parent=win):
            return
        try:
            save_art(pid, *encode(face_px, mouths, colors))
        except Exception as error:
            messagebox.showerror("Not saved", str(error), parent=win)
            return
        core.cache.clear()
        if not angry:  # the angry face must not become the character's normal one
            people_tab.fields["PortraitID"].set(pid)
        people_tab.keep()
        people_tab.backup(core.char_file)
        with open(core.char_file, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerows(core.table)
        for each in core.chars:
            people_tab.tree.item(each, image=core.face(core.pid_of(each)))
        people_tab.big.config(image=core.face(core.pid_of(name), 3))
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

ttk.Button(people_tab.right, text="Edit portrait...", command=edit_portrait).grid(row=0, column=2, columnspan=2, sticky="s")

angry_button = ttk.Button(people_tab.right, text="Edit angry portrait...", command=lambda: edit_portrait(angry=True))

def show_angry(_=None):
    if ANGRY.get(people_tab.current[0]) in core.portraits:
        angry_button.grid(row=0, column=4, columnspan=2, sticky="s")
    else:
        angry_button.grid_remove()

people_tab.tree.bind("<<TreeviewSelect>>", show_angry, add="+")
