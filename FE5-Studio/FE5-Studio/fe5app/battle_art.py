"""Battle looks, colors and unique sprites."""
from PIL import Image
from PIL import ImageTk
from tkinter import colorchooser
from tkinter import messagebox
from tkinter import ttk
import csv
import re
import shutil
import tkinter as tk
from . import core, people_tab
from ._later import later
# defined further on; only used once the program is running
portrait_art = later("portrait_art")
naming = later("naming")
chapter_tab = later("chapter_tab")

# ---- Battle looks ----
battle = core.project / "tables/BATTLE"
looks_file = battle / "BattleAnimationCharacterPalettes.csv"
pal_table = battle / "BattleAnimationPaletteTable.csv"
pal_data = battle / "BattleAnimationPaletteData.csv"
installers = core.project / "graphics/battle_animations"

def asset(label, installer):
    m = re.search(re.escape(label) + r'\s+\.binary\s+"([^"]+)"', (installers / installer).read_text(encoding="utf-8"))
    return installers / m[1] if m else None

def lookup(path, key):
    return next((r[1] for r in core.rows(path) if r and r[0] == key), None)

def definitions(cls, name):
    found = [r for r in core.rows(battle / "BattleAnimationDefinitions.csv") if len(r) > 8 and r[1] == cls]
    mine = [r for r in found if r[3] == name]
    return mine or [r for r in found if r[3] == "$00"] or found

def palette_of(name, cls):
    for r in core.rows(looks_file):
        if len(r) > 3 and r[1] == name and r[2] == cls:
            return r[3]
    found = definitions(cls, name)
    return found[0][8] if found else None

def colors_of(pal):
    label = lookup(pal_data, lookup(pal_table, pal))
    data = asset(label, "_BattlePaletteInstaller.asm").read_bytes()
    words = [int.from_bytes(data[i:i + 2], "little") for i in range(0, len(data), 2)]
    return [(128, 128, 128)] + [portrait_art.snap(((w & 31) << 3, (w >> 5 & 31) << 3, (w >> 10 & 31) << 3)) for w in words]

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
        rom = (core.project / "base_rom/FE5.sfc").read_bytes()
        text = (core.project / "asm/constants/BattleAnimations.inc").read_text(encoding="utf-8")
        where = {m[0]: int(m[1], 16) for m in re.findall(r"(aBA\w+)\s*=\s*\$(\w+)", text)}
        found = rom.find(bytes.fromhex("040026004e00540060007a00"))  # the first soldier script
        if found < 0:
            raise ValueError("base_rom/FE5.sfc is not the expected ROM.")
        rom_cache.extend((rom, found - off(where["aBAScript_Soldier_Lance"]), where))
    return rom_cache

def graphic(table_name, data_name, key, column=0):
    label = next(r for r in core.rows(battle / data_name) if r and r[0] == lookup(battle / table_name, key))[1 + column]
    path = asset(label, "_UnitsInstaller.asm")
    return path.with_suffix("").read_bytes() if path.suffix == ".fe4" else path.read_bytes()

def sprite_image(cls, row, colors):
    rom, shift, where = rom_data()
    script, sub = next(r for r in core.rows(battle / "BattleAnimationScriptData.csv")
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
    people_tab.backup(looks_file)
    with open(looks_file, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(table_rows)

def add_look(data, who, cls, pal):
    used = {r[0] for r in data if r}
    number = next(n for n in range(999) if f"BattlePalette{n:02X}" not in used)
    data.append([f"BattlePalette{number:02X}", who, cls, pal])

def set_look(name, cls, pal):
    """Change a character's existing color entry. The table cannot grow."""
    data = [r for r in core.rows(looks_file) if r]
    mine = [r for r in data if r[1] == name and r[2] == cls]
    if not mine:
        return False
    mine[0][3] = pal
    write_looks(data)
    return True

def copy_looks(source, target):
    """Copy battle colors wherever the target already has an entry for that class."""
    for r in [r for r in core.rows(looks_file)[1:] if len(r) > 3 and r[1] == source]:
        set_look(target, r[2], r[3])

def palette_file(pal):
    return asset(lookup(pal_data, lookup(pal_table, pal)), "_BattlePaletteInstaller.asm")

def new_palette(name, cls, colors, parent=None):
    """Overwrite the palette this character uses (there is no room for new ones).
    Returns False if it is shared and the player backs out."""
    path = palette_file(palette_of(name, cls))
    uses = [(r[1], r[2], r[3]) for r in core.rows(looks_file)[1:] if len(r) > 3]
    uses += [(r[3], r[1], r[8]) for r in core.rows(battle / "BattleAnimationDefinitions.csv")[1:] if len(r) > 8]
    same, known, others = {}, naming.nicks(), {}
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
    people_tab.backup(path)
    path.write_bytes(b"".join(w.to_bytes(2, "little") for w in words)[:size])
    return True

def repair_palette_tables():
    """Undo entries an earlier version added; they overwrote the data after them."""
    changed = False
    for path in (pal_table, pal_data, looks_file):
        saved = path.with_name(path.name + ".original")
        if saved.exists() and len(core.rows(path)) > len(core.rows(saved)):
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

look_frame = ttk.Frame(people_tab.cpage, padding=(8, 10))
look_frame.pack(side="left", fill="y", before=people_tab.right)
ttk.Frame(look_frame, width=270, height=1).pack()  # steady width between characters
ttk.Label(look_frame, text="In battle").pack()
look_label = ttk.Label(look_frame, text="")
look_label.pack(pady=4)

def show_look():
    if "sprite_owner" in globals() and people_tab.current[0]:
        owner = sprite_owner(people_tab.current[0], people_tab.fields["Class"].get())
        sprite_label.config(text=f"Sprite: {naming.nicks().get(owner, owner)}'s" if owner else "Sprite: generic")
    try:
        name, cls = people_tab.current[0], people_tab.fields["Class"].get()
        look_label.photo = look_picture(cls, name, colors_of(palette_of(name, cls)))
        look_label.config(image=look_label.photo, text="")
    except Exception:
        look_label.config(image="", text="No battle colors\nfor this class")

def choose_look():
    name, cls = people_tab.current[0], people_tab.fields["Class"].get()
    if not name or not definitions(cls, name):
        messagebox.showinfo("Battle look", "This class has no battle animation to preview.")
        return
    choices = {palette_of(name, cls), definitions(cls, name)[0][8]}
    choices |= {r[3] for r in core.rows(looks_file)[1:] if len(r) > 3 and r[2] == cls}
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

    win = core.window(f"Battle look: {cls}")
    box = tk.Text(win, width=64, height=32, cursor="arrow", bg=chapter_tab.steps.cget("bg"))
    core.scrolled(box)
    for pal, picture in pictures.items():
        label = pal.replace("BA_", "").replace("_Palette", "").replace("_", " ")[:28]
        button = ttk.Button(box, text=label, image=picture, compound="top",
                            command=lambda p=pal: (win.destroy(), done(p)))
        button.photo = picture
        box.window_create("end", window=button)
    box.config(state="disabled")

def edit_colors():
    name, cls = people_tab.current[0], people_tab.fields["Class"].get()
    try:
        colors = colors_of(palette_of(name, cls))
    except Exception:
        messagebox.showinfo("Battle colors", "This class has no battle animation to edit.")
        return
    win = core.window("Battle colors")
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
            colors[i] = portrait_art.snap(tuple(int(v) for v in chosen))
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
    return core.rows(saved if saved.exists() else defs_file)

def family(cls):
    base = cls.replace("Dismounted", "")
    return {base, base + "Dismounted"}

def unique_owners(cls):
    """Characters who originally had their own sprite in this class."""
    return sorted({r[3] for r in original_defs()[1:] if len(r) > 8 and r[1] in family(cls) and r[3] != "$00"})

def sprite_owner(name, cls):
    for now, was in zip(core.rows(defs_file), original_defs()):
        if len(now) > 8 and now[1] in family(cls) and now[3] == name:
            return was[3]
    return None

def set_sprite(name, cls, owner):
    """Give name the sprite that was made for owner, or None for the class's generic one."""
    if owner and list(core.chars).index(name) + 1 > 255:
        raise ValueError("The game cannot give a unique sprite to a character this far down the list.")
    data, first = core.rows(defs_file), original_defs()
    for now, was in zip(data, first):
        if len(now) <= 8 or now[1] not in family(cls) or was[3] == "$00":
            continue
        if owner and was[3] == owner:
            now[3] = name
        elif now[3] == name:  # give the old sprite back, or park it unused
            now[3] = "$FF" if was[3] == name else was[3]
    people_tab.backup(defs_file)
    with open(defs_file, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(data)
    if owner:
        pal = next((r[3] for r in core.rows(looks_file)[1:] if len(r) > 3 and r[1] == owner and r[2] == cls), None)
        pal = pal or next(r[8] for r in first[1:] if len(r) > 8 and r[1] in family(cls) and r[3] == owner)
        set_look(name, cls, pal)

def choose_sprite():
    name, cls = people_tab.current[0], people_tab.fields["Class"].get()
    if not name:
        return
    owners = unique_owners(cls)
    if not owners:
        messagebox.showinfo("Battle sprite", f"{cls or 'This class'} only has the generic sprite.")
        return
    win = core.window(f"Battle sprite: {cls}")
    known = naming.nicks()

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
            picture = core.face(core.pid_of(owner or name))
        button = ttk.Button(win, text=f"{known.get(owner, owner)}'s unique sprite" if owner else "Generic class sprite",
                            image=picture, compound="left", command=lambda o=owner: done(o))
        button.photo = picture
        button.pack(fill="x", padx=12, pady=2)
    ttk.Label(win, wraplength=300, padding=8, text="A unique sprite can belong to one character. "
              "Picking it takes it from whoever has it now.").pack()

sprite_label = ttk.Label(look_frame, text="")
sprite_label.pack(pady=(10, 2))
ttk.Button(look_frame, text="Battle sprite...", command=choose_sprite).pack(fill="x", pady=2)
