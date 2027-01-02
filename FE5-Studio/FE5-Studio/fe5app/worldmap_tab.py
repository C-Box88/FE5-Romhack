"""Replace the world map with your own picture."""
import csv, shutil
from PIL import Image, ImageTk
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from . import core, chapter_tab, map_tab, people_tab, portrait_art

PALETTES = (0, 3, 4, 5)        # the background colour rows the original world map uses
TILES, BLOCKS = 768, 1024      # room for 8x8 pieces and 16x16 blocks
ART_AT, ART_LOGICAL = 0x5F8000, 0x3F8000    # pieces and colours
MAP_AT, MAP_LOGICAL = 0x5C5000, 0x38D000    # layout and map
MARK = "; FE5 Studio world map"

def flips(t):
    """A piece and its mirror images, with the flag bits that draw each one."""
    h = b"".join(t[y:y + 8][::-1] for y in range(0, 64, 8))
    v = b"".join(t[y:y + 8] for y in range(56, -1, -8))
    return ((t, 0), (h, 0x4000), (v, 0x8000), (t[::-1], 0xC000))

def convert(image, w, h):
    """Fit any picture to w x h tiles. Returns (cells, pieces, colours, preview, merged)."""
    W, H = w * 16, h * 16
    scale = max(W / image.width, H / image.height)
    image = image.convert("RGB").resize((max(W, round(image.width * scale)), max(H, round(image.height * scale))), Image.LANCZOS)
    left, top = (image.width - W) // 2, (image.height - H) // 2
    image = image.crop((left, top, left + W, top + H))
    parts = [image.crop((x, y, x + 8, y + 8)) for y in range(0, H, 8) for x in range(0, W, 8)]
    # sort the 8x8 pieces into four colour families, one palette each
    means = [p.resize((1, 1), Image.BOX).getpixel((0, 0)) for p in parts]
    dist = lambda a, b: sum((i - j) ** 2 for i, j in zip(a, b))
    centres = [sorted(means, key=sum)[len(means) * k // 8] for k in (1, 3, 5, 7)]
    for _ in range(8):
        group = [min(range(4), key=lambda k: dist(m, centres[k])) for m in means]
        for k in range(4):
            own = [m for m, g in zip(means, group) if g == k]
            if own:
                centres[k] = tuple(sum(c) // len(own) for c in zip(*own))
    colours, indexed = [], [None] * len(parts)
    for k in range(4):
        members = [i for i, g in enumerate(group) if g == k]
        sheet = Image.new("RGB", (8, 8 * max(1, len(members))))
        for n, i in enumerate(members):
            sheet.paste(parts[i], (0, n * 8))
        flat = sheet.quantize(15, dither=Image.Dither.NONE).getpalette()[:45]
        flat = [(v & 0xF8) | (v >> 5) for v in flat + [0] * (45 - len(flat))]
        row = [tuple(flat[n:n + 3]) for n in range(0, 45, 3)]
        colours.append(row)
        target = Image.new("P", (1, 1))
        target.putpalette(flat + flat[:3] * 241)
        for i in members:   # colour 0 is see-through, so pixels use numbers 1-15
            data = parts[i].quantize(palette=target, dither=Image.Dither.NONE).tobytes()
            indexed[i] = bytes(v + 1 if v < 15 else 1 for v in data)
    looks = lambda i: [colours[group[i]][v - 1] for v in indexed[i]]
    # share identical pieces; if there are still too many, merge the most alike
    limit = 0
    while True:
        known, reps, use = {}, [], []
        for i, t in enumerate(indexed):
            hit = known.get((group[i], t))
            if hit is None and limit:
                sig = Image.frombytes("RGB", (8, 8), bytes(c for p in looks(i) for c in p)).resize((4, 4), Image.BOX).tobytes()
                for n, (_, _, other) in enumerate(reps):
                    if sum(map(lambda a, b: abs(a - b), sig, other)) <= limit:
                        hit = (n, 0)
                        break
            else:
                sig = None
            if hit is None:
                if len(reps) == TILES:
                    break
                if sig is None:
                    sig = Image.frombytes("RGB", (8, 8), bytes(c for p in looks(i) for c in p)).resize((4, 4), Image.BOX).tobytes()
                hit = (len(reps), 0)
                reps.append((t, group[i], sig))
                for flipped, bits in flips(t):
                    known.setdefault((group[i], flipped), (hit[0], bits))
            use.append(hit)
        if len(use) == len(indexed):
            break
        limit = int(limit * 1.2) + 30
    preview = Image.new("RGB", (W, H))
    cells = []
    for i, (n, bits) in enumerate(use):
        t, g, _ = reps[n]
        shown = dict((b, f) for f, b in flips(t))[bits]
        part = Image.new("RGB", (8, 8))
        part.putdata([colours[g][v - 1] for v in shown])
        preview.paste(part, (i % (w * 2) * 8, i // (w * 2) * 8))
        cells.append((n, PALETTES[g], bits))
    return cells, [t for t, _, _ in reps], colours, preview, bool(limit)

def pack(cells, pieces, w, h, priority):
    """Graphics, block list and map data in the game's layouts."""
    gfx = bytearray(TILES * 32)
    for n, t in enumerate(pieces):
        for i, v in enumerate(t):
            for bit in range(4):
                gfx[n * 32 + bit // 2 * 16 + i // 8 * 2 + bit % 2] |= (v >> bit & 1) << (7 - i % 8)
    blocks, order = {}, []
    for y in range(h):
        for x in range(w):
            entries = []
            for k in range(4):      # top left, bottom left, top right, bottom right
                n, pal, bits = cells[(y * 2 + k % 2) * w * 2 + x * 2 + k // 2]
                entries.append(128 + n | pal << 10 | priority | bits)
            key = b"".join(e.to_bytes(2, "little") for e in entries)
            order.append(blocks.setdefault(key, len(blocks)))
    if len(blocks) > BLOCKS:
        raise ValueError("This picture needs more 16x16 blocks than the game can hold.")
    data = w.to_bytes(2, "little") + h.to_bytes(2, "little") + b"".join((n * 8).to_bytes(2, "little") for n in order)
    return bytes(gfx), b"".join(blocks), data

def original_row():
    path = core.project / "tables/CHAPTERS/ChapterDataTable.csv"
    saved = path.with_name(path.name + ".original")
    return next(r for r in core.rows(saved if saved.exists() else path) if r and r[0] == "WorldMapChapterData")

def original():
    """The untouched world map: (row, block data, colours, width, height)."""
    row = original_row()
    at = [int(v.strip("$"), 16) for v in row[1:5]]
    rom, shift, _ = map_tab.battle_art.rom_data()
    data = map_tab.unpack(at[3])
    start = map_tab.lorom(at[2]) + shift
    return row, map_tab.unpack(at[1]), rom[start:start + 256], data[0] | data[1] << 8, data[2] | data[3] << 8

def set_pointers(values):
    path = core.project / "tables/CHAPTERS/ChapterDataTable.csv"
    table = core.rows(path)
    people_tab.backup(path)
    next(r for r in table if r and r[0] == "WorldMapChapterData")[1:5] = values
    with open(path, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(table)

def save(made):
    cells, pieces, colours, _, _ = made
    _, config, palette, w, h = original()
    priority = int.from_bytes(config[:2], "little") & 0x2000
    gfx, blocks, data = pack(cells, pieces, w, h, priority)
    palette = bytearray(palette)
    for p, row in zip(PALETTES, colours):
        for n, (r, g, b) in enumerate(row, 1):
            palette[p * 32 + n * 2:p * 32 + n * 2 + 2] = ((r >> 3) | (g >> 3) << 5 | (b >> 3) << 10).to_bytes(2, "little")
    terrain = config[8192:]
    art = portrait_art.compress(gfx)
    layout = portrait_art.compress(blocks.ljust(8192, b"\0") + terrain)
    path_data = portrait_art.compress(data)
    if len(art) + 256 > 0x8000 or len(layout) + len(path_data) > 0x3000:
        raise ValueError("This picture is too detailed to fit. Try one with flatter colours.")
    folder = core.project / "graphics/custom_worldmap"
    folder.mkdir(parents=True, exist_ok=True)
    for name, content in (("art.bin", art), ("colors.bin", bytes(palette)), ("layout.bin", layout), ("map.bin", path_data)):
        (folder / name).write_bytes(content)
    build_file = core.project / "buildfile.asm"
    text = build_file.read_text(encoding="utf-8")
    people_tab.backup(build_file)
    block = f"\n\n{MARK}\n"
    for offset, logical, names in ((ART_AT, ART_LOGICAL, ("art", "colors")), (MAP_AT, MAP_LOGICAL, ("layout", "map"))):
        lines = "".join(f'.binary "graphics/custom_worldmap/{n}.bin"\n' for n in names)
        block += f"* = ${offset:06X}\n.logical ${logical:06X}\n{lines}.here\n"
    build_file.write_text(text.split("\n\n" + MARK)[0].rstrip() + block + after_block(text), encoding="utf-8")
    set_pointers([f"${a:06X}" for a in (ART_LOGICAL, MAP_LOGICAL, ART_LOGICAL + len(art), MAP_LOGICAL + len(layout))])

def after_block(text):
    """Anything other tools appended after the world map's own lines."""
    if MARK not in text:
        return "\n"
    tail = text.split(MARK, 1)[1]
    return "\n" + tail[tail.rfind('custom_worldmap/map.bin"\n.here\n') + len('custom_worldmap/map.bin"\n.here\n'):]

def restore():
    build_file = core.project / "buildfile.asm"
    text = build_file.read_text(encoding="utf-8")
    if MARK in text:
        build_file.write_text(text.split("\n\n" + MARK)[0].rstrip() + "\n" + after_block(text), encoding="utf-8")
    set_pointers(original_row()[1:5])
    shutil.rmtree(core.project / "graphics/custom_worldmap", ignore_errors=True)

page = ttk.Frame(core.tabs, padding=8)
core.tabs.add(page, text="World Map")
bar = ttk.Frame(page)
bar.pack(fill="x")
holder = ttk.Frame(page)
holder.pack(fill="both", expand=True, pady=6)
canvas = tk.Canvas(holder, highlightthickness=0)
across = ttk.Scrollbar(holder, orient="horizontal", command=canvas.xview)
across.pack(side="bottom", fill="x")
canvas.config(xscrollcommand=across.set)
core.scrolled(canvas)
made = [None]
for event in ("<Map>", "<Expose>"):     # dark or light around the picture, like the chapter map
    canvas.bind(event, lambda e: canvas.config(bg=chapter_tab.steps.cget("bg")))
note = ttk.Label(page, wraplength=800, text="Choose any picture. It is cropped to the world map's shape and reduced to "
                 "60 colours. Nothing changes until you press Use this map.")
note.pack(anchor="w")

def choose():
    path = filedialog.askopenfilename(filetypes=[("Pictures", "*.png *.jpg *.jpeg *.bmp *.gif")])
    if not path:
        return
    try:
        _, _, _, w, h = original()
        core.root.config(cursor="watch")
        core.root.update()
        made[0] = convert(Image.open(path), w, h)
        preview = made[0][3]
        canvas.photo = ImageTk.PhotoImage(preview.resize((preview.width * 2, preview.height * 2), Image.NEAREST))
        canvas.delete("all")
        canvas.create_image(0, 0, image=canvas.photo, anchor="nw")
        canvas.config(scrollregion=(0, 0, preview.width * 2, preview.height * 2))
        note.config(text=f"Map size {preview.width} x {preview.height} pixels. " +
                    ("Some similar detail was merged to fit; flatter art stays sharper." if made[0][4] else "Everything fits."))
    except Exception as error:
        messagebox.showerror("World map", str(error))
    finally:
        core.root.config(cursor="")

def use():
    if not made[0]:
        return messagebox.showinfo("World map", "Choose a picture first.")
    try:
        core.root.config(cursor="watch")
        core.root.update()
        save(made[0])
        messagebox.showinfo("World map", "Saved. Build the ROM to see it.")
    except Exception as error:
        messagebox.showerror("World map not saved", str(error))
    finally:
        core.root.config(cursor="")

def bring_back():
    if messagebox.askyesno("World map", "Put the original world map back?"):
        restore()
        note.config(text="The original world map is back.")

for label, command in (("Choose picture...", choose), ("Use this map", use), ("Restore original", bring_back)):
    ttk.Button(bar, text=label, command=command).pack(side="left", padx=(0, 6))
