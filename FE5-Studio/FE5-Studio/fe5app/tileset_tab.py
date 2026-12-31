"""Custom 16x16 map tiles and their terrain."""
from collections import Counter
from PIL import Image, ImageTk
from tkinter import ttk, filedialog, messagebox
import tkinter as tk
from . import core, chapter_tab, map_tab, portrait_art, people_tab

# Config data: 1024 tiles of four 16-bit entries, then 1024 terrain bytes.
TERRAINS = {0x01: "Peak", 0x02: "Thicket", 0x03: "Cliff", 0x04: "Plains", 0x05: "Forest", 0x06: "Sea",
            0x07: "River", 0x08: "Mountain", 0x09: "Sand", 0x0A: "Castle", 0x0B: "Fort", 0x0C: "House",
            0x0D: "Gate", 0x10: "Bridge", 0x11: "Lake", 0x12: "Village", 0x13: "Ruins", 0x19: "Road",
            0x1D: "Floor", 0x1E: "Indoor wall", 0x1F: "Throne", 0x23: "Pillar"}
BANKS = (0x3A, 0x3B, 0x3C, 0x3D)  # one custom tileset per bank, at file $5D0000 onwards

def folder():
    return core.project / "graphics/custom_tilesets"

_rom_unpack = map_tab.unpack
def unpack(at):
    """Custom tilesets are read from the project; everything else from the ROM."""
    saved = folder() / f"{at:06X}.bin"
    if saved.exists():
        return bytes(core.rp.decompress(saved.read_bytes(), 0, bytearray())[0])
    return _rom_unpack(at)
map_tab.unpack = unpack

page = ttk.Frame(chapter_tab.subtabs, padding=6)
chapter_tab.subtabs.add(page, text="Tileset")
canvas = tk.Canvas(page, width=512, height=512, highlightthickness=0)
canvas.pack(side="left", anchor="n")
side = ttk.Frame(page, padding=10)
side.pack(side="left", fill="y")
state, picked = {}, [None]
terrain, info = tk.StringVar(), tk.StringVar()

def address(row, column):
    return int(row[column].strip("$"), 16)

def load():
    table, i = map_tab.chapter_row()
    row = table[i]
    gfx, config = bytearray(unpack(address(row, 1))), bytearray(unpack(address(row, 2)))
    every = (32).to_bytes(2, "little") * 2 + b"".join((n * 8).to_bytes(2, "little") for n in range(1024))
    sheet = map_tab.render(row, every)[0]
    entries = [bytes(config[n * 8:n * 8 + 8]) for n in range(1024)]
    filler = Counter(entries).most_common(1)[0][0]
    used = set(map_tab.current_ids()[2])
    blank = {n for n in range(1024) if entries[n] == filler and n not in used}
    taken = {(int.from_bytes(config[k:k + 2], "little") & 0x3FF) - 128 for k in range(0, 0x2000, 2)}
    free = sorted((t for t in range(len(gfx) // 32) if t not in taken),
                  key=lambda t: len(set(gfx[t * 32:t * 32 + 32])) > 1)  # empty ones first
    state.update(row=row, gfx=gfx, config=config, sheet=sheet, blank=blank, free=free, picture=None)

def draw():
    canvas.delete("all")
    canvas.photo = ImageTk.PhotoImage(state["sheet"])
    canvas.create_image(0, 0, image=canvas.photo, anchor="nw")
    for n in state["blank"]:
        x, y = n % 32 * 16, n // 32 * 16
        canvas.create_rectangle(x + 6, y + 6, x + 9, y + 9, outline="#facc15")
    if picked[0] is not None:
        x, y = picked[0] % 32 * 16, picked[0] // 32 * 16
        canvas.create_rectangle(x, y, x + 15, y + 15, outline="red", width=2)

def refresh(_=None):
    picked[0] = None
    try:
        load()
        draw()
        info.set(f"{len(state['blank'])} blank slots (yellow dots)\n{len(state['free'])} free 8x8 pieces\nClick a tile.")
    except Exception as error:
        state.clear()
        canvas.delete("all")
        info.set(f"Cannot open this tileset: {error}")

def click(event):
    x, y = event.x // 16, event.y // 16
    if state and 0 <= x < 32 and 0 <= y < 32:
        picked[0] = n = y * 32 + x
        state["picture"] = None
        value = state["config"][0x2000 + n]
        terrain.set(TERRAINS.get(value, f"${value:02X}"))
        info.set(f"Tile {n} (column {x}, row {y})" + ("\nBlank: safe to use" if n in state["blank"] else "\nAlready in use"))
        draw()

def palettes():
    at = map_tab.lorom(address(state["row"], 3))
    rom, shift, _ = map_tab.battle_art.rom_data()
    words = [int.from_bytes(rom[at + shift + k:at + shift + k + 2], "little") for k in range(0, 256, 2)]
    colors = [((w & 31) << 3, (w >> 5 & 31) << 3, (w >> 10 & 31) << 3) for w in words]
    config = state["config"]
    used = sorted({config[k + 1] >> 2 & 7 for k in range(0, 0x2000, 2)})  # only palettes the map tiles use
    return {p: colors[p * 16:p * 16 + 16] for p in used}

def fit(part):
    """Best (error, palette, pixel numbers) for one 8x8 piece. Colour 0 is see-through, so skip it."""
    options = []
    for p, colors in palettes().items():
        total, numbers = 0, []
        for c in part.getdata():
            error, k = min((sum((a - b) ** 2 for a, b in zip(c, colors[k])), k) for k in range(1, 16))
            total += error
            numbers.append(k)
        options.append((total, p, numbers))
    return min(options)

def convert(image):
    """[(palette, 32 bytes)] in the game's order: top left, bottom left, top right, bottom right."""
    out, preview, error = [], Image.new("RGB", (16, 16)), 0
    for k in range(4):
        x, y = k // 2 * 8, k % 2 * 8
        total, p, numbers = fit(image.crop((x, y, x + 8, y + 8)))
        raw = bytearray(32)
        for i, v in enumerate(numbers):
            for bit in range(4):
                raw[bit // 2 * 16 + i // 8 * 2 + bit % 2] |= (v >> bit & 1) << (7 - i % 8)
        part = Image.new("RGB", (8, 8))
        part.putdata([palettes()[p][v] for v in numbers])
        preview.paste(part, (x, y))
        out.append((p, bytes(raw)))
        error += total
    return out, preview, (error / 256) ** 0.5

def import_picture():
    n = picked[0]
    if n is None:
        return messagebox.showinfo("Tileset", "Click a slot first.")
    path = filedialog.askopenfilename(filetypes=[("16x16 picture", "*.png *.bmp *.gif")])
    if not path:
        return
    image = Image.open(path).convert("RGB")
    if image.size != (16, 16):
        return messagebox.showerror("Tileset", "The picture must be exactly 16x16 pixels.")
    pieces, preview, error = convert(image)
    state["picture"] = pieces
    state["sheet"].paste(preview, (n % 32 * 16, n // 32 * 16))
    draw()
    info.set("Preview shown in the slot. Not saved yet." + ("\nColours changed a lot; edit an exported tile to match." if error > 20 else ""))

def export_tile():
    n = picked[0]
    if n is None:
        return
    path = filedialog.asksaveasfilename(defaultextension=".png", initialfile=f"tile{n}.png")
    if path:
        x, y = n % 32 * 16, n // 32 * 16
        state["sheet"].crop((x, y, x + 16, y + 16)).save(path)

def save():
    n = picked[0]
    if n is None:
        return
    try:
        gfx, config = bytearray(state["gfx"]), bytearray(state["config"])
        if state["picture"]:
            free, entries = list(state["free"]), bytearray()
            for p, raw in state["picture"]:
                t = next((t for t in range(len(gfx) // 32) if bytes(gfx[t * 32:t * 32 + 32]) == raw), None)
                if t is None:
                    if not free:
                        raise ValueError("No free 8x8 pieces are left in this tileset.")
                    t = free.pop(0)
                    gfx[t * 32:t * 32 + 32] = raw
                entries += ((t + 128) | p << 10).to_bytes(2, "little")
            config[n * 8:n * 8 + 8] = entries
        chosen = next((k for k, v in TERRAINS.items() if v == terrain.get()), None)
        if chosen is not None:
            config[0x2000 + n] = chosen
        write(bytes(gfx), bytes(config))
    except Exception as error:
        return messagebox.showerror("Not saved", str(error))
    map_tab.drawn.clear()
    refresh()
    info.set("Saved. Use Export for Tiled on the Map tab for the new tile sheet.")

def write(gfx, config):
    table, i = map_tab.chapter_row()
    current = address(table[i], 1)
    if (folder() / f"{current:06X}.bin").exists():
        bank = current >> 16
    else:  # first edit: make this chapter its own copy
        bank = next((b for b in BANKS if not (folder() / f"{b:02X}8000.bin").exists()), None)
        if bank is None:
            raise ValueError("All four custom tileset spaces are used.")
    packed_gfx, packed_config = portrait_art.compress(gfx), portrait_art.compress(config)
    if len(packed_gfx) > 0x5800 or len(packed_config) > 0x2800:
        raise ValueError("The tileset is too large to save.")
    names = (f"{bank:02X}8000", f"{bank:02X}D800")
    folder().mkdir(parents=True, exist_ok=True)
    build = core.project / "buildfile.asm"
    text = build.read_text(encoding="utf-8")
    for name, data, column in zip(names, (packed_gfx, packed_config), (1, 2)):
        (folder() / f"{name}.bin").write_bytes(data)
        table[i][column] = "$" + name
        line = f'.binary "graphics/custom_tilesets/{name}.bin"'
        if line not in text:
            at = int(name, 16)
            offset = 0x400000 + (at >> 16) * 0x8000 + (at & 0x7FFF)
            people_tab.backup(build)
            text = text.rstrip() + f"\n\n* = ${offset:06X}\n.logical ${name}\n{line}\n.here\n"
    build.write_text(text, encoding="utf-8")
    map_tab.write_chapter_table(table)

ttk.Label(side, textvariable=info, wraplength=220).pack(anchor="w", pady=(0, 10))
ttk.Button(side, text="Import 16x16 picture...", command=import_picture).pack(fill="x")
ttk.Button(side, text="Export this tile...", command=export_tile).pack(fill="x", pady=4)
ttk.Label(side, text="Terrain").pack(anchor="w", pady=(10, 0))
ttk.Combobox(side, textvariable=terrain, values=list(TERRAINS.values()), state="readonly").pack(fill="x")
ttk.Button(side, text="Save tile to this chapter", command=save).pack(fill="x", pady=10)
canvas.bind("<Button-1>", click)
page.bind("<Map>", refresh)
chapter_tab.chapter_list.bind("<<ListboxSelect>>", lambda e: page.winfo_ismapped() and page.after(100, refresh), add="+")
