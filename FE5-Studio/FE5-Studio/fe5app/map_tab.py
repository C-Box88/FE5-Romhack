"""Map drawing, unit placement and map files."""
from PIL import Image
from PIL import ImageTk
from pathlib import Path
from tkinter import filedialog
from tkinter import messagebox
from tkinter import ttk
import base64
import csv
import gzip
import re
import tkinter as tk
import xml.etree.ElementTree as ET
import zlib
from . import core, people_tab, battle_art, portrait_art, naming, grouping, chapter_tab
from ._later import later
# defined further on; only used once the program is running
added_content = later("added_content")
flow_tab = later("flow_tab")
places = later("places")
unit_info = later("unit_info")
objective_tab = later("objective_tab")
chapter_setup = later("chapter_setup")
step_editor = later("step_editor")

# ---- Map ----
lorom = battle_art.off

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

mpage = ttk.Frame(chapter_tab.subtabs, padding=6)
chapter_tab.subtabs.add(mpage, text="Map")
tool_holder = ttk.Frame(mpage)  # the side menu scrolls when the window is too short for it
tool_holder.pack(side="right", fill="y")
tool_view = tk.Canvas(tool_holder, highlightthickness=0, width=240)
core.scrolled(tool_view)
tool = ttk.Frame(tool_view, padding=(8, 0))
tool_view.create_window(0, 0, window=tool, anchor="nw")
tool.bind("<Configure>", lambda e: tool_view.config(scrollregion=(0, 0, e.width, e.height), width=e.width))

def wheel_tool(event):
    if tool.winfo_height() > tool_view.winfo_height():
        tool_view.yview_scroll(-1 if event.num == 4 or event.delta > 0 else 1, "units")

tool_view.config(yscrollincrement=30)
tool_holder.bind("<Enter>", lambda e: [core.root.bind_all(k, wheel_tool) for k in ("<MouseWheel>", "<Button-4>", "<Button-5>")])
tool_holder.bind("<Leave>", lambda e: [core.root.unbind_all(k) for k in ("<MouseWheel>", "<Button-4>", "<Button-5>")])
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
    data = core.rows(core.project / "tables/CHAPTERS/ChapterDataTable.csv")
    name = chapter_tab.files[chapter_tab.chapter[0]].stem + "ChapterData"
    return data, next((i for i, r in enumerate(data) if r and r[0] == name), None)

def unpack(at):
    rom, shift, _ = battle_art.rom_data()
    return bytes(core.rp.decompress(rom, lorom(at) + shift, bytearray())[0])

def map_bytes(row):
    saved = core.project / "maps" / (chapter_tab.files[chapter_tab.chapter[0]].stem + ".bin")
    if saved.exists():
        return bytes(core.rp.decompress(saved.read_bytes(), 0, bytearray())[0])
    return unpack(int(row[4].strip("$"), 16))

def render(row, data):
    rom, shift, _ = battle_art.rom_data()
    gfx, config, pal = (int(row[i].strip("$"), 16) for i in (1, 2, 3))
    return draw_map(rom, shift, unpack(gfx), unpack(config), pal, data)

def draw_chapter_map():
    n = chapter_tab.chapter[0]
    unit_info.hide_card()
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
    canvas.config(bg=chapter_tab.steps.cget("bg"))
    canvas.create_image(0, 0, image=photo, anchor="nw", tags="map")
    show_size()
    canvas.config(scrollregion=(0, 0, w * 32, h * 32))
    draw_units()

def small_face(who):
    key = ("small", core.pid_of(who))
    if key not in core.cache:
        core.cache[key] = ImageTk.PhotoImage(ImageTk.getimage(core.face(core.pid_of(who))).crop((0, 4, 48, 52)).resize((30, 30)))
    return core.cache[key]

# ---- Map sprites: generic units are drawn as they stand on the map ----
# File offsets in the unheadered ROM. The idle frames are uncompressed: 16x16 ones are 0x180 bytes
# apart, 16x24 ones (mounted, numbered from 128) are 0x240 apart.
SHORT_SPRITES, TALL_SPRITES, SPRITE_COLORS = 0x388000, 0x398000, 0x3A7F80
SIDE_COLORS = {"Player": 0, "Enemy": 1, "NPC": 2}
# portraits that stand for a type of person rather than one character
STOCK_FACE = re.compile(r"(NPC(Man|Woman|Boy|Girl)|(Bow|Axe|Magic|Pegasus|Draco)?[Kk]night|Ballistician|MagicSword|"
                        r"HighPriest|Priest|Priestess|Archer|Armor|Brigand|Dancer|Fighter|General|Mage|Myrmidon|"
                        r"Soldier|Thief)\d+Portrait")

def sprite_numbers():
    """Map each map sprite name to the number the game knows it by."""
    out = {}
    for kind, first in (("Normal", 0), ("Tall", 128)):
        table_ = core.rows(core.project / f"tables/MAP/{kind}MapSpriteIndexes.csv")
        out.update({r[0]: first + n for n, r in enumerate(r for r in table_[1:] if r and r[0])})
    return out

def decode_sprite(rom, shift, number, colors_at):
    """The first standing frame of a map sprite, as a transparent image."""
    tall = number >= 128
    at = shift + (TALL_SPRITES + (number - 128) * 0x240 if tall else SHORT_SPRITES + number * 0x180)
    data = rom[at:at + (192 if tall else 128)]
    if tall:  # stored as middle, bottom, then top row of tiles
        data = data[128:] + data[:128]
    at = shift + SPRITE_COLORS + colors_at * 32
    words = [int.from_bytes(rom[at + i:at + i + 2], "little") for i in range(0, 32, 2)]
    colors = [((w & 31) << 3, (w >> 5 & 31) << 3, (w >> 10 & 31) << 3) for w in words]
    img = Image.new("RGBA", (16, len(data) // 8))
    for n in range(len(data) // 32):
        tile = data[n * 32:n * 32 + 32]
        for y in range(8):
            for x in range(8):
                v = sum((tile[p // 2 * 16 + y * 2 + p % 2] >> (7 - x) & 1) << p for p in range(4))
                if v:
                    img.putpixel((n % 2 * 8 + x, n // 2 * 8 + y), colors[v] + (255,))
    return img

def map_sprite(who, side_):
    """The sprite picture for a unit without a face of its own, or None to show the portrait."""
    if side_ == "Player" or not STOCK_FACE.fullmatch(core.pid_of(who)):
        return None
    try:
        name = core.chars[who][core.head.index("MapSprite")]
        key = ("sprite", name, side_)
        if key not in core.cache:
            rom, shift, _ = battle_art.rom_data()
            img = decode_sprite(rom, shift, sprite_numbers()[name], SIDE_COLORS.get(side_, 2))
            if not img.getbbox():
                return None
            core.cache[key] = ImageTk.PhotoImage(img.resize((32, img.height * 2), Image.NEAREST))
        return core.cache[key]
    except Exception:
        return None  # fall back to the portrait

def units_at(x, y):
    """Units standing on the tile under this canvas point. Tall sprites reaching into it do not count."""
    hit = [shown_units[k] for k in canvas.find_overlapping(x // 32 * 32 + 1, y // 32 * 32 + 1, x // 32 * 32 + 31,
                                                           y // 32 * 32 + 31) if k in shown_units]
    return [u for u in hit if [int(v) // 32 for v in canvas.coords(u[1])[:2]] == [x // 32, y // 32]]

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
    "Raid houses": ((0x02, 0x09), "Goes for houses that can be destroyed."),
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
    return f"Custom: {unit_info.spaced(move_name)} / {unit_info.spaced(action_name)}" + (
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

AI_SIZE = 13  # pixels, drawn in the lower right corner of the tile

def ai_icon(kind):
    if kind not in icon_cache:
        color, art = ICON_ART[kind]
        img = Image.new("RGB", (16, 16), "black")
        img.paste(color, (1, 1, 15, 15))
        for y, row in enumerate(art):
            for x, dot in enumerate(row):
                if dot == "#":
                    img.putpixel((x + 1, y + 1), (0, 0, 0))
        icon_cache[kind] = ImageTk.PhotoImage(img.resize((AI_SIZE, AI_SIZE), Image.LANCZOS))
    return icon_cache[kind]

def draw_units():
    unit_info.hide_card()
    canvas.delete("unit")
    shown_units.clear()
    ai_marks.clear()
    groups_.clear()
    for name, (a, b) in chapter_tab.blocks.items():
        if not chapter_tab.lines[b].strip().startswith("UNIT"):
            continue
        groups_[chapter_tab.title(name, "Units")] = name
        if group_pick.get() and group_pick.get() != chapter_tab.title(name, "Units"):
            continue
        for i in range(a, b):
            u = re.match(chapter_tab.UNIT, chapter_tab.lines[i].strip())
            if u and u[1] in core.chars:
                x, y = int(u[5]) * 32, int(u[6]) * 32
                box = canvas.create_rectangle(x, y, x + 32, y + 32, outline=TINT.get(u[2], "white"), width=3, tags="unit")
                sprite = map_sprite(u[1], u[2])
                pic = canvas.create_image(x + 1, y + 31, image=sprite or small_face(u[1]), anchor="sw", tags="unit")
                if not sprite:  # a sprite stays above its frame, so tall ones are not cut across
                    canvas.tag_raise(box)
                shown_units[pic] = shown_units[box] = i, box, pic
                pair = ai_of(chapter_tab.lines[i]) if u[2] != "Player" else None
                if pair:
                    ai_marks[pic] = canvas.create_image(x + 32 - AI_SIZE, y + 32 - AI_SIZE, image=ai_icon(ai_kind(pair)),
                                                        anchor="nw", tags=("unit", "ai"))
                if (u[3], u[4]) != (u[5], u[6]):
                    start, end = (int(u[3]), int(u[4])), (int(u[5]), int(u[6]))
                    ok_ = flow_tab.can_walk(u[1], start, end)
                    flow_tab.walk_arrow(start, end, TINT.get(u[2], "white") if ok_ else "#ff00ff")
                    if not ok_:
                        info.set("Magenta arrow: " + flow_tab.NO_ROUTE)
    canvas.tag_raise("ai")  # keep walk arrows from covering the icons
    places.draw_features()
    if hasattr(objective_tab, "describe_objectives"):
        win, lose = objective_tab.describe_objectives()
        win_text.set(win)
        lose_text.set(lose)
    group_box_.config(values=[""] + list(groups_))

def unit_at(event):
    x, y = canvas.canvasx(event.x), canvas.canvasy(event.y)
    x, y = int(x), int(y)
    hit = units_at(x, y)
    return (hit[-1] if hit else None), x // 32, y // 32

def changed():
    chapter_tab.dirty["events"] = True
    chapter_tab.scan()
    draw_units()

def set_tile(line, x, y):
    u = re.match(chapter_tab.UNIT, line.strip())
    start = (x, y) if (u[3], u[4]) == (u[5], u[6]) else (u[3], u[4])
    rest = (" " + u[10]) if u[10] and not u[10].startswith(",") else u[10]
    return f"          UNIT {u[1]}, {u[2]}, [{start[0]}, {start[1]}], [{x}, {y}], {u[7]}, [{u[8]}], {u[9]}{rest}"

def unit_total(text):
    return len(re.findall(r"^\s*UNIT\s+\w+,", text, re.M))

def spare_units():
    """Event data has room for about 30 units more than the original game."""
    extra = 0
    for f in chapter_tab.files:
        saved = f.with_name(f.name + ".original")
        if f == chapter_tab.files[chapter_tab.chapter[0]]:
            now = unit_total("\n".join(added_content.split_extra(chapter_tab.lines)[0]))
        elif saved.exists():
            now = unit_total(f.read_text(encoding="utf-8"))
        else:
            continue
        extra += now - unit_total((saved if saved.exists() else f).read_text(encoding="utf-8"))
    return 30 - extra

def empty_group_unit(name, side_, who):
    """The leader, level and AI settings for the first unit of an empty group, copied from a similar unit."""
    original = chapter_setup.original_text(chapter_tab.files[chapter_tab.chapter[0]])
    found = re.search(rf"(?ms)^[ \t]*{name}[ \t]*(?:;[^\n]*)?$(.*?)^[ \t]*(?:END\d|UNIT[ \t]*(?:;[^\n]*)?$)", original)
    every = [f.read_text(encoding="utf-8") for f in chapter_tab.files]
    # best first: this group as the game shipped it, then this chapter, then any chapter
    for place, text in enumerate([found[1] if found else "", "\n".join(chapter_tab.lines), original] + every):
        for line in text.split("\n"):
            u = re.match(chapter_tab.UNIT, line.strip())
            if u and u[2] == side_:
                leader = "Leif" if side_ == "Player" else u[7] if place == 0 else who
                return leader, u[9] if place == 0 else "1", u[10]
    return "Leif" if side_ == "Player" else who, "1", "false"

def group_is_loaded(name):
    header = chapter_tab.blocks[name][0] - 1
    return any(re.search(rf"(?<!\w){name}\b", l.split(";")[0]) for k, l in enumerate(chapter_tab.lines) if k != header)

def press(event):
    unit_info.hide_card()
    hit, x, y = unit_at(event)
    held_unit[0] = hit
    photo, w, h = drawn.get(chapter_tab.chapter[0], (None, 0, 0))
    if hit:
        u = re.match(chapter_tab.UNIT, chapter_tab.lines[hit[0]].strip())
        info.set(f"{naming.nicks().get(u[1], u[1])}  {u[2]}  level {u[9]}\n{u[8] or 'no items'}")
    elif placing.get() and x < w and y < h:
        name = groups_.get(group_pick.get())
        who = {v: k for k, v in naming.nicks().items()}.get(who_pick.get(), who_pick.get())
        if not name or who not in core.chars:
            messagebox.showinfo("Add unit", "Choose a unit group and a character first.")
            return
        a, b = chapter_tab.blocks[name]
        model = next((chapter_tab.lines[i] for i in range(a, b) if re.match(chapter_tab.UNIT, chapter_tab.lines[i].strip())), None)
        if not name.startswith("ExtraGroup") and spare_units() <= 0:
            messagebox.showinfo("Add unit", "No room for more units. Delete some first.")
            return
        side_of = {"Player Units": "Player", "NPCs": "NPC"}.get(type_pick.get(), "Enemy")
        if model:
            u = re.match(chapter_tab.UNIT, model.strip())
            if u[2] != side_of and not messagebox.askyesno("Different side",
                    f"This group's units are {u[2]}, so the new unit will be {u[2]} too. Add it anyway?"):
                return
            side_of, leader, level, rest = u[2], u[7], u[9], u[10]
        else:
            leader, level, rest = empty_group_unit(name, side_of, who)
        rest = rest if rest.startswith(",") else " " + rest
        new = f"UNIT {who}, {side_of}, [{x}, {y}], [{x}, {y}], {leader}, [{', '.join(chapter_tab.starting_items(weapon_pick.get(), chapter_tab.ranks_of(unit_info.character(who))))}], {level}{rest}"
        chapter_tab.lines.insert(b, "          " + new.rstrip())
        changed()
        if not group_is_loaded(name):
            info.set("Added. No event loads this group yet; it needs a LOAD_GROUP step.")

def drag(event):
    if held_unit[0]:
        _, box, pic = held_unit[0]
        x, y = int(canvas.canvasx(event.x) // 32) * 32, int(canvas.canvasy(event.y) // 32) * 32
        canvas.coords(box, x, y, x + 32, y + 32)
        canvas.coords(pic, x + 1, y + 31)
        if pic in ai_marks:
            canvas.coords(ai_marks[pic], x + 32 - AI_SIZE, y + 32 - AI_SIZE)

def drop(event):
    if not held_unit[0]:
        return
    i = held_unit[0][0]
    photo, w, h = drawn[chapter_tab.chapter[0]]
    x, y = int(canvas.canvasx(event.x) // 32), int(canvas.canvasy(event.y) // 32)
    u = re.match(chapter_tab.UNIT, chapter_tab.lines[i].strip())
    held_unit[0] = None
    if 0 <= x < w and 0 <= y < h and (x, y) != (int(u[5]), int(u[6])):
        chapter_tab.lines[i] = set_tile(chapter_tab.lines[i], x, y)
        changed()
    else:
        draw_units()

def remove(event):
    hit = unit_at(event)[0]
    if hit:
        delete_unit(hit[0])

def redraw_units():
    chapter_tab.scan()
    draw_units()

def open_unit(event):
    unit_info.hide_card()
    hit = unit_at(event)[0]
    held_unit[0] = None
    if hit:
        for name, (a, b) in chapter_tab.blocks.items():
            if a <= hit[0] < b:
                chapter_tab.span[:] = [a, b]
        step_editor.edit_unit(hit[0] - chapter_tab.span[0], re.match(chapter_tab.UNIT, chapter_tab.lines[hit[0]].strip()), full=True)
        win_ = core.root.winfo_children()[-1]
        win_.bind("<Destroy>", lambda e: e.widget is win_ and core.root.after_idle(redraw_units), add="+")

def export_map():
    folder_ = filedialog.askdirectory(title="Folder for the Tiled files")
    if not folder_:
        return
    table_, i = chapter_row()
    data = map_bytes(table_[i])
    every = bytearray((32).to_bytes(2, "little") * 2)
    for n in range(1024):
        every += (n * 8).to_bytes(2, "little")
    stem = chapter_tab.files[chapter_tab.chapter[0]].stem
    render(table_[i], bytes(every))[0].save(Path(folder_) / f"{stem}_tiles.png")
    w, h = data[0] | data[1] << 8, data[2] | data[3] << 8
    ids = [str((data[4 + k * 2] | data[5 + k * 2] << 8) // 8 + 1) for k in range(w * h)]
    grid = ",\n".join(",".join(ids[y * w:(y + 1) * w]) for y in range(h))
    extra = ""
    for n, (left, top, cw, ch, hidden, tiles) in enumerate(change_list()):
        cells = [0] * (w * h)
        for k, tile in enumerate(tiles):
            cells[(top + k // cw) * w + left + k % cw] = tile + 1
        rows_ = ",\n".join(",".join(map(str, cells[y * w:(y + 1) * w])) for y in range(h))
        prop = '<properties><property name="Reveal" value="False"/></properties>' if hidden else ""
        extra += f'<layer name="Change {n}" width="{w}" height="{h}" visible="0">{prop}<data encoding="csv">\n{rows_}\n</data></layer>\n'
    (Path(folder_) / f"{stem}.tmx").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<map version="1.0" orientation="orthogonal" width="{w}" height="{h}" tilewidth="16" tileheight="16">\n'
        f'<tileset firstgid="1" name="{stem}" tilewidth="16" tileheight="16" tilecount="1024" columns="32"><image source="{stem}_tiles.png" width="512" height="512"/></tileset>\n'
        f'<layer name="Main" width="{w}" height="{h}"><data encoding="csv">\n{grid}\n</data></layer>\n{extra}</map>\n', encoding="utf-8")
    messagebox.showinfo("Exported", f"Open {stem}.tmx in Tiled, save it, then use Import map.")

def layer_gids(layer):
    node = layer.find("data")
    if node.get("encoding") == "csv":
        gids = [int(v) for v in node.text.replace("\n", "").split(",") if v.strip()]
    elif node.get("encoding") == "base64":
        raw = base64.b64decode(node.text.strip())
        raw = zlib.decompress(raw) if node.get("compression") == "zlib" else gzip.decompress(raw) if node.get("compression") == "gzip" else raw
        gids = [int.from_bytes(raw[k:k + 4], "little") for k in range(0, len(raw), 4)]
    else:
        raise ValueError("In Tiled, set the tile layer format to CSV.")
    return gids

def main_layer(layers):
    return next((l for l in layers if l.get("name", "").lower() == "main"), layers[0])

# ---- Map changes: every tile layer besides Main, numbered from 0 in Tiled's list from bottom to top ----
def read_changes(path):
    """The change data in the game's format, or b"" if the map has only its main layer."""
    tree_ = ET.parse(path).getroot()
    layers = tree_.findall("layer")
    main = main_layer(layers)
    width = int(main.get("width"))
    firsts = sorted(int(t.get("firstgid")) for t in tree_.findall("tileset"))
    first = [f for f in firsts if f <= max(layer_gids(main))][-1]
    found = []
    for layer in layers:
        if layer is main:
            continue
        name = layer.get("name", "?")
        cells = {(k % width, k // width): g for k, g in enumerate(layer_gids(layer)) if g}
        if not cells:
            continue
        left, top = min(x for x, y in cells), min(y for x, y in cells)
        w = max(x for x, y in cells) - left + 1
        h = max(y for x, y in cells) - top + 1
        # the game changes whole rectangles, so gaps (beside a roof peak) keep the Main layer's tile
        under = layer_gids(main)
        for y in range(top, top + h):
            for x in range(left, left + w):
                cells.setdefault((x, y), under[y * width + x])
        if any(g & 0xE0000000 or not 0 <= g - first < 1024 for g in cells.values()):
            raise ValueError(f"Layer '{name}' must use unflipped tiles from the same tileset as Main.")
        hidden = any(q.get("name", "").lower() == "reveal" and q.get("value", "").lower() == "false"
                     for q in layer.iter("property"))
        tiles = [cells[x, y] - first for y in range(top, top + h) for x in range(left, left + w)]
        found.append((left, top, w, h, hidden, tiles))
    return pack_changes(found)

def pack_changes(changes):
    if not changes:
        return b""
    if len(changes) > 255:
        raise ValueError("Too many change layers.")
    heads, body = bytearray(), bytearray()
    for x, y, w, h, hidden, tiles in changes:
        heads += (2 + 6 * len(changes) + len(body)).to_bytes(2, "little") + bytes([x | (0x80 if hidden else 0), y, w, h])
        body += b"".join((n * 8).to_bytes(2, "little") for n in tiles)
    return bytes([len(changes), sum(c[4] for c in changes)]) + bytes(heads + body)

def unpack_changes(data):
    out = []
    for n in range(data[0] if data else 0):
        at = 2 + n * 6
        start = data[at] | data[at + 1] << 8
        x, y, w, h = data[at + 2:at + 6]
        tiles = [(data[start + k * 2] | data[start + k * 2 + 1] << 8) // 8 for k in range(w * h)]
        out.append((x & 0x7F, y, w, h, bool(x & 0x80), tiles))
    return out

def slot_of(i):
    """The address of the space kept for chapter table row i's custom map."""
    return (0x34 + i * 0x1000 // 0x8000) << 16 | 0x8000 + i * 0x1000 % 0x8000

def own_changes():
    """The packed changes stored after this chapter's custom map, or b""."""
    table_, i = chapter_row()
    saved = core.project / "maps" / (chapter_tab.files[chapter_tab.chapter[0]].stem + ".bin")
    value = table_[i][5]
    if not saved.exists() or not value.startswith("$") or not 0 < int(value[1:], 16) - slot_of(i) < 0x1000:
        return b""
    return saved.read_bytes()[int(value[1:], 16) - slot_of(i):]

def change_list():
    """This chapter's map changes. The original ones count only while the original map is in use."""
    tail = own_changes()
    if tail:
        return unpack_changes(bytes(core.rp.decompress(tail, 0, bytearray())[0]))
    table_, i = chapter_row()
    saved = core.project / "maps" / (chapter_tab.files[chapter_tab.chapter[0]].stem + ".bin")
    if saved.exists() or not table_[i][5].startswith("$"):
        return []
    return unpack_changes(unpack(int(table_[i][5][1:], 16)))

def read_tmx(path):
    """Returns (width, height, tile numbers, chapter stem whose tileset the map uses, or None)."""
    tree_ = ET.parse(path).getroot()
    layers = tree_.findall("layer")
    layer = main_layer(layers)
    w, h = int(layer.get("width")), int(layer.get("height"))
    gids = layer_gids(layer)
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
    known = {f.stem for f in chapter_tab.files}
    stem = next((m[0] for t in hints if (m := re.search(r"Chapter\d+x?(?!\d)", t)) and m[0] in known), None)
    return w, h, [g - first for g in gids], stem

def tileset_row(stem):
    """The table row holding a chapter's tiles. A custom tileset is read as it is now; otherwise the
    untouched table is used, because Clean slate points every chapter at Chapter 1's tiles."""
    path = core.project / "tables/CHAPTERS/ChapterDataTable.csv"
    saved = path.with_name(path.name + ".original")
    name = stem + "ChapterData"
    now = next((r for r in core.rows(path) if r and r[0] == name), None)
    if now and (core.project / "graphics/custom_tilesets" / (now[1].strip("$") + ".bin")).exists():
        return now
    return next((r for r in core.rows(saved if saved.exists() else path) if r and r[0] == name), None)

def change_tileset(source):
    """Give this chapter another chapter's tiles. The map layout stays as it is."""
    other = tileset_row(chapter_tab.files[source].stem)
    if other is None:
        raise ValueError("That chapter has no entry in the chapter table.")
    table_, i = chapter_row()
    for column in TILE_COLUMNS:
        table_[i][column] = other[column]
    write_chapter_table(table_)
    drawn.pop(chapter_tab.chapter[0], None)
    draw_chapter_map()

def tileset_dialog():
    win = core.window("Change tileset")
    titles_ = [chapter_tab.chapter_list.get(k) for k in range(chapter_tab.chapter_list.size())]
    style_ = tk.StringVar(value=titles_[chapter_tab.chapter[0]])
    ttk.Label(win, text="Use the tiles from").grid(row=0, column=0, padx=6, pady=8)
    ttk.Combobox(win, textvariable=style_, values=titles_, state="readonly", width=38).grid(row=0, column=1, padx=6)
    ttk.Label(win, wraplength=380, text="Your map layout is kept. Pick the chapter whose tile sheet you painted with.").grid(
        row=1, column=0, columnspan=2, padx=8)

    def ok():
        try:
            table_, i = chapter_row()
            custom = core.project / "graphics/custom_tilesets" / (table_[i][1].strip("$") + ".bin")
            if custom.exists() and not messagebox.askyesno(
                    "Custom tileset", "This chapter stops using its custom tileset. Continue?", parent=win):
                return
            change_tileset(titles_.index(style_.get()))
        except Exception as error:
            messagebox.showerror("Tileset not changed", str(error), parent=win)
        else:
            win.destroy()
    ttk.Button(win, text="Change", command=ok).grid(row=2, column=0, columnspan=2, pady=8)

def install_map(path):
    """Save the map and, if it was painted with another chapter's tileset, switch this chapter to it.
    Returns (width, height, note)."""
    w, h, ids, stem = read_tmx(path)
    changes = read_changes(path)
    if not stem or stem == chapter_tab.files[chapter_tab.chapter[0]].stem:
        size = save_map(w, h, ids, changes)
        places.sync_raids()
        return (*size, "")
    table_, i = chapter_row()
    other = tileset_row(stem)
    if other is None:
        raise ValueError(f"{stem} has no entry in the chapter table.")
    old = [table_[i][c] for c in TILE_COLUMNS]
    for c in TILE_COLUMNS:
        table_[i][c] = other[c]
    write_chapter_table(table_)
    try:
        size = save_map(w, h, ids, changes)
    except Exception:
        table_, i = chapter_row()  # put the old tileset back
        for c, v in zip(TILE_COLUMNS, old):
            table_[i][c] = v
        write_chapter_table(table_)
        raise
    places.sync_raids()
    return (*size, f"\nThis chapter now uses the tileset from {stem}.")

def current_ids():
    table_, i = chapter_row()
    data = map_bytes(table_[i])
    w, h = data[0] | data[1] << 8, data[2] | data[3] << 8
    return w, h, [(data[4 + k * 2] | data[5 + k * 2] << 8) // 8 for k in range(w * h)]

def save_map(w, h, ids, changes=None):
    """changes: new change data (b"" for none), or None to keep what this chapter has."""
    table_, i = chapter_row()
    if not (15 <= w <= 64 and 10 <= h <= 64) or w * h > 1200:
        raise ValueError("Use 15 to 64 tiles wide, 10 to 64 tall, and no more than 1200 tiles in total.")
    data = w.to_bytes(2, "little") + h.to_bytes(2, "little") + b"".join((n * 8).to_bytes(2, "little") for n in ids)
    packed = portrait_art.compress(data)
    stem = chapter_tab.files[chapter_tab.chapter[0]].stem
    offset = i * 0x1000
    address = (0x34 + offset // 0x8000) << 16 | 0x8000 + offset % 0x8000
    old_tail = own_changes()
    tail = old_tail if changes is None else portrait_art.compress(changes) if changes else b""
    if len(packed) + len(tail) > 0x1000:
        raise ValueError("This map and its changes are too large.")
    (core.project / "maps").mkdir(exist_ok=True)
    (core.project / "maps" / f"{stem}.bin").write_bytes(packed + tail)
    table_path = core.project / "tables/CHAPTERS/ChapterDataTable.csv"
    people_tab.backup(table_path)
    table_[i][4] = f"${address:06X}"
    if tail:
        table_[i][5] = f"${address + len(packed):06X}"
    elif old_tail:
        saved_table = table_path.with_name(table_path.name + ".original")
        table_[i][5] = next(r for r in core.rows(saved_table) if r and r[0] == table_[i][0])[5]
    with open(table_path, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(table_)
    build_file = core.project / "buildfile.asm"
    text = build_file.read_text(encoding="utf-8")
    if f'"maps/{stem}.bin"' not in text:
        people_tab.backup(build_file)
        build_file.write_text(text.rstrip() + f'\n\n* = ${0x5A0000 + offset:06X}\n.logical ${address:06X}\n.binary "maps/{stem}.bin"\n.here\n', encoding="utf-8")
    drawn.pop(chapter_tab.chapter[0], None)
    draw_chapter_map()
    return w, h

width_var, height_var = tk.StringVar(), tk.StringVar()

def resize_map():
    try:
        w, h, ids = current_ids()
        new_w, new_h = int(width_var.get()), int(height_var.get())
        fill = max(set(ids), key=ids.count)  # the commonest tile, usually open ground
        out = [ids[y * w + x] if x < w and y < h else fill for y in range(new_h) for x in range(new_w)]
        cut = sum(int(m[5]) >= new_w or int(m[6]) >= new_h for l in chapter_tab.lines if (m := re.match(chapter_tab.UNIT, l.strip())))
        if (new_w < w or new_h < h) and not messagebox.askyesno(
                "Shrink map", f"Tiles on the right and bottom edges are lost, and {cut} units would be off the map. Continue?"):
            return
        save_map(new_w, new_h, out)
    except Exception as error:
        messagebox.showerror("Map not resized", str(error))

def show_size():
    photo, w, h = drawn.get(chapter_tab.chapter[0], (None, "", ""))
    width_var.set(w)
    height_var.set(h)

# choosing what kind of unit to add
TYPES = {"Player Units": "Player characters", "NPCs": "NPCs", "Enemies": "Generic enemies", "Unique Enemies": "Unique enemies"}
type_pick = tk.StringVar(value="Player Units")

def names_of_type():
    kinds = grouping.default_groups()
    kinds.update({k: v for k, v in core.cfg.get("groups", {}).items() if k in kinds})
    known = naming.nicks()
    return sorted(known.get(n, n) for n in core.chars if kinds[n] == TYPES[type_pick.get()])

# deleting a unit: show what mentions it
def references(who, skip):
    found = []
    for i, line in enumerate(chapter_tab.lines):
        text = line.split(";")[0].strip()
        if i == skip or not re.search(rf"(?<![\w.]){who}\b", text):
            continue
        u = re.match(chapter_tab.UNIT, text)
        if u and u[7] != who:  # another copy of the same character is not a reference
            continue
        block = next((n for n, (a, b) in chapter_tab.blocks.items() if a <= i < b), None)
        found.append((i, block, "Leader of " + u[1] if u else chapter_tab.pretty(text)))
    return found

def jump(i, block):
    units = chapter_tab.lines[chapter_tab.blocks[block][1]].strip().startswith("UNIT")
    tab = 0 if units else 1
    chapter_tab.wanted[0] = block
    chapter_tab.subtabs.select(tab)

    def pick_step():
        chapter_tab.steps.selection_clear(0, "end")
        chapter_tab.steps.selection_set(i - chapter_tab.span[0])
        chapter_tab.steps.see(i - chapter_tab.span[0])
    core.root.after(100, pick_step)

def delete_unit(i):
    u = re.match(chapter_tab.UNIT, chapter_tab.lines[i].strip())
    who = u[1]
    others = any((m := re.match(chapter_tab.UNIT, l.strip())) and m[1] == who for k, l in enumerate(chapter_tab.lines) if k != i)
    refs = [] if others else references(who, i)
    win = core.window("Delete " + naming.nicks().get(who, who))

    def confirm():
        win.destroy()
        del chapter_tab.lines[i]
        changed()

    note = ("Other copies of this unit remain, so events still work." if others else
            "These mention this unit and may break:" if refs else "No events in this chapter mention this unit.")
    ttk.Label(win, text=note, padding=10).pack(anchor="w")
    for at, block, text in refs:
        row_ = ttk.Frame(win, padding=(10, 2))
        row_.pack(fill="x")
        ttk.Label(row_, text=f"{chapter_tab.title(block, 'Event') if block else 'Chapter settings'}:  {text[:70]}").pack(side="left")
        if block:
            ttk.Button(row_, text="Jump", command=lambda a=at, b=block: (win.destroy(), jump(a, b))).pack(side="right", padx=(10, 0))
    ttk.Button(win, text="Delete anyway" if refs else "Delete", command=confirm).pack(side="left", padx=10, pady=10)
    ttk.Button(win, text="Cancel", command=win.destroy).pack(side="left", pady=10)
    return confirm

TILE_COLUMNS = (1, 2, 3, -2, -1)  # graphics, layout, colors, alternates, animations

def write_chapter_table(table_):
    path = core.project / "tables/CHAPTERS/ChapterDataTable.csv"
    people_tab.backup(path)
    with open(path, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(table_)

def make_new_map(source, w, h):
    """A blank map for this chapter, using another chapter's tiles."""
    if not (15 <= w <= 64 and 10 <= h <= 64) or w * h > 1200:
        raise ValueError("Use 15 to 64 tiles wide, 10 to 64 tall, and no more than 1200 tiles in total.")
    table_, i = chapter_row()
    other = tileset_row(chapter_tab.files[source].stem)
    # pick the blank tile from the source chapter's map, preferring one drawn with these same tiles
    saved = core.project / "maps" / (chapter_tab.files[source].stem + ".bin")
    now = next(r for r in table_ if r and r[0] == other[0])
    if saved.exists() and now[1] == other[1]:
        data = bytes(core.rp.decompress(saved.read_bytes(), 0, bytearray())[0])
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
    save_map(w, h, [next((n for n in ranked if visible(n)), ranked[0])] * (w * h), b"")

def restore_map():
    """Remove a custom map so the chapter uses its original one again."""
    table_, i = chapter_row()
    path = core.project / "tables/CHAPTERS/ChapterDataTable.csv"
    saved = path.with_name(path.name + ".original")
    stem = chapter_tab.files[chapter_tab.chapter[0]].stem
    if not saved.exists() or not (core.project / "maps" / f"{stem}.bin").exists():
        raise ValueError("This chapter already uses its original map.")
    old = next(r for r in core.rows(saved) if r and r[0] == table_[i][0])
    for column in TILE_COLUMNS + (4, 5):
        table_[i][column] = old[column]
    write_chapter_table(table_)
    build_file = core.project / "buildfile.asm"
    text = build_file.read_text(encoding="utf-8")
    block = rf'\n\n\* = \$\w+\n\.logical \$\w+\n\.binary "maps/{stem}\.bin"\n\.here'
    build_file.write_text(re.sub(block, "", text), encoding="utf-8")
    (core.project / "maps" / f"{stem}.bin").unlink()
    drawn.pop(chapter_tab.chapter[0], None)
    draw_chapter_map()

def new_map():
    win = core.window("New map")
    titles_ = [chapter_tab.chapter_list.get(k) for k in range(chapter_tab.chapter_list.size())]
    style_, w, h = tk.StringVar(value=titles_[chapter_tab.chapter[0]]), tk.StringVar(value="24"), tk.StringVar(value="20")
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
    outside = sum(int(m[5]) >= w or int(m[6]) >= h for l in chapter_tab.lines if (m := re.match(chapter_tab.UNIT, l.strip())))
    messagebox.showinfo("Imported", f"Map saved. {outside} units are now outside it; move or delete them. "
                        "Houses, doors and scenes still use the old map's tiles." + note)

# the chapter's objectives sit above everything else on this tab
win_text, lose_text = tk.StringVar(), tk.StringVar()
goal_box = ttk.LabelFrame(tool, text="Objectives", style="Goal.TLabelframe", padding=8)
goal_box.pack(fill="x", pady=(0, 10))
for heading, var, color in (("WIN", win_text, "#22a447"), ("LOSE", lose_text, "#e5484d")):
    ttk.Label(goal_box, text=heading, foreground=color, font=("", 13, "bold")).pack(anchor="w")
    ttk.Label(goal_box, textvariable=var, font=("", 12), wraplength=210, justify="left").pack(anchor="w", pady=(0, 6))
ttk.Button(goal_box, text="Change objectives...", style="Goal.TButton", command=lambda: objective_tab.edit_objectives()).pack(fill="x")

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
ttk.Combobox(tool, textvariable=weapon_pick, values=chapter_tab.items, width=26).pack()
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
ttk.Button(tool, text="Change tileset...", command=tileset_dialog).pack(fill="x", pady=(0, 4))
canvas.bind("<Button-1>", press)
canvas.bind("<B1-Motion>", drag)
canvas.bind("<ButtonRelease-1>", drop)
