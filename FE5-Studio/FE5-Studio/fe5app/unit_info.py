"""Hover card, unit details and movement range."""
from PIL import Image
from PIL import ImageTk
from tkinter import messagebox
from tkinter import ttk
import csv
import heapq
import re
import tkinter as tk
from . import core, people_tab, stat_totals, naming, chapter_tab, map_tab, flow_tab, places, escape

# ---- Character details (hover card and the middle-click window) ----
STATS = ("HP", "STR", "MAG", "SKL", "SPD", "DEF", "CON", "LUK", "MOV")
RANKS = [w + "Rank" for w in ("Sword", "Lance", "Axe", "Bow", "Staff", "Fire", "Thunder", "Wind", "Light", "Dark")]
SKILLS = {1: "Dance Steal FakeImmortal Bargain Renewal Mount MountMove Noncombatant".split(),
          2: "Adept Charm Anchor Miracle Vantage Accost Pavise Nihil".split(),
          3: "Wrath Astra Luna Sol Paragon Scroll Brave Immortal".split()}
auto_file = core.project / "tables/UNITS/AutolevelData.csv"
schemes = {}
if auto_file.exists():
    table_rows_ = core.rows(auto_file)
    schemes = {r[0]: dict(zip(table_rows_[0][1:], r[1:])) for r in table_rows_[1:] if r and r[0]}

def spaced(name):
    return re.sub(r"(?<=[a-z])(?=[A-Z0-9])", " ", name)

def number_of(text):
    try:
        return int(str(text).replace("$", "0x"), 0)
    except ValueError:
        return 0

def character(name):
    people_tab.keep()  # include edits still sitting on the Characters tab
    return dict(zip(core.head, core.chars[name]))

def skill_names(text):
    return [s.strip() for s in text.split("|") if s.strip() not in ("", "None")]

def skills_of(char):
    """The character's own skills, then any extra ones the class gives."""
    base = stat_totals.class_stats.get(char.get("Class"), {})
    own = [s for n in SKILLS for s in skill_names(char.get(f"Skills{n}", ""))]
    extra = [s for n in SKILLS for s in skill_names(base.get(f"Skills{n}", "")) if s not in own]
    return [spaced(re.sub(r"^Skill\d", "", s)) for s in own], [spaced(re.sub(r"^Skill\d", "", s)) for s in extra]

def stats_of(char, level):
    """(stat, value) pairs, and whether they are only averages for a randomly levelled unit."""
    base = stat_totals.class_stats.get(char.get("Class"), {})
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
    people_tab.backup(core.char_file)
    disk = core.rows(core.char_file)
    for r in disk:
        if r and r[0] == name:
            for h, value in changes.items():
                r[disk[0].index(h)] = value
    with open(core.char_file, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(disk)
    for h, value in changes.items():
        core.chars[name][core.head.index(h)] = value
        if people_tab.current[0] == name:
            people_tab.fields[h].set(value)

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
    ttk.Combobox(frame, textvariable=var["Class"], values=list(stat_totals.class_stats), state="readonly", width=24).grid(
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
                ok_ = value in stat_totals.class_stats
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
            old = stat_totals.class_stats.get(original["Class"], {}).get("DefaultMapSprite")
            new = stat_totals.class_stats[out["Class"]].get("DefaultMapSprite")
            if new and original.get("MapSprite") == old:
                out["MapSprite"] = new
        return out

    return load, changes

card = [None, None]  # the hover window and the unit line it describes

def hide_card(_=None):
    map_tab.canvas.delete("range")
    if card[0]:
        card[0].destroy()
    card[:] = [None, None]

def build_card(i, stacked):
    u = re.match(chapter_tab.UNIT, chapter_tab.lines[i].strip())
    char = character(u[1])
    level = number_of(u[9])
    stats, auto = stats_of(char, level)
    frame = ttk.Frame(core.root, padding=8, borderwidth=2, relief="solid")
    top_ = ttk.Frame(frame)
    top_.pack(anchor="w")
    ttk.Label(top_, image=core.face(core.pid_of(u[1]))).pack(side="left", padx=(0, 8))
    ttk.Label(top_, justify="left", text=f"{naming.nicks().get(u[1], u[1])}\n{spaced(char.get('Class', ''))}\n"
              f"Level {u[9]}  {u[2]}").pack(side="left")
    grid = ttk.Frame(frame)
    grid.pack(anchor="w", pady=6)
    for k, (stat, value) in enumerate(stats):
        ttk.Label(grid, text=stat).grid(row=k % 5, column=k // 5 * 2, sticky="w")
        ttk.Label(grid, text=value, width=5, anchor="e").grid(row=k % 5, column=k // 5 * 2 + 1, padx=(4, 18))
    if auto:
        ttk.Label(frame, text="~ average; the game rolls these randomly", wraplength=240).pack(anchor="w")
    if u[2] != "Player":
        ttk.Label(frame, justify="left", wraplength=240, text="AI behavior\n" + map_tab.describe_ai(map_tab.ai_of(chapter_tab.lines[i]))).pack(anchor="w", pady=(4, 0))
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
    u = re.match(chapter_tab.UNIT, chapter_tab.lines[i].strip())
    char = character(u[1])
    base = stat_totals.class_stats[char["Class"]]
    move = number_of(base.get("MOV", 0))
    if not char.get("HPOrAutolevel", "").startswith("-"):  # random units may roll +1; show the usual value
        move += number_of(char.get("MOV", 0))
    kind = base["MovementTypePointer"].replace("MovementTypeEntry", "")
    costs = next(r[1:] for r in core.rows(core.project / "tables/UNITS/MovementType.csv") if r and r[0] == kind)
    table_, n = map_tab.chapter_row()
    pointer = table_[n][2].strip("$")
    if ("terrain", pointer) not in range_cache:
        range_cache["terrain", pointer] = map_tab.unpack(int(pointer, 16))[8192:]
    terrain = range_cache["terrain", pointer]
    w, h, ids = map_tab.current_ids()
    others, hostile = set(), set()
    for j in {v[0] for v in map_tab.shown_units.values()} - {i}:  # the units drawn on the map
        o = re.match(chapter_tab.UNIT, chapter_tab.lines[j].strip())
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
    have = chapter_tab.ranks_of(char)
    reach = set()
    for item in (v.strip() for v in u[8].split(",")):
        data = chapter_tab.item_info.get(item, {})
        if "TraitWeapon" not in data.get("Traits", "") or data.get("Type") == "TypeStaff" or not chapter_tab.can_use(item, have):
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
    map_tab.canvas.delete("range")
    try:
        moves, attack = ranges(i)
    except Exception as error:
        map_tab.info.set(f"Range not shown: {error}")
        return
    for tiles, color in ((moves, (40, 110, 255)), (attack, (235, 40, 40))):
        for x, y in tiles:
            map_tab.canvas.create_image(x * 32, y * 32, image=shade(color), anchor="nw", tags="range")
    map_tab.canvas.tag_raise("range", "map")  # above the map, under units and markers

def hover(event):
    hit = map_tab.unit_at(event)[0]
    if not hit:
        hide_card()
        return
    if card[1] != hit[0]:
        hide_card()
        x, y = map_tab.canvas.canvasx(event.x), map_tab.canvas.canvasy(event.y)
        stacked = len({u[0] for u in map_tab.units_at(int(x), int(y))})
        card[:] = [build_card(hit[0], stacked), hit[0]]
        draw_ranges(hit[0])
        card[0].update_idletasks()
    # beside the pointer, never under it, and inside the program window
    w, h = card[0].winfo_reqwidth(), card[0].winfo_reqheight()
    px, py = event.x_root - core.root.winfo_rootx(), event.y_root - core.root.winfo_rooty()
    left_ = px + 20 if px + 20 + w <= core.root.winfo_width() else px - 20 - w
    card[0].place(x=max(0, left_), y=max(0, min(py - 20, core.root.winfo_height() - h)))
    card[0].lift()

def modify_unit(event):
    """Double, middle or Shift+click: a house, shop or chest opens its own window; a unit opens the unit window."""
    if places.ai_painting[0]:  # a quick second click must not open the unit window
        return places.paint_ai(event)
    places.held_mark[0] = None
    mark, x, y = places.mark_at(event)
    if not mark and not map_tab.unit_at(event)[0]:  # anywhere on the tile counts
        mark = next((m for m in places.features() if m[1] == (x, y)), None)
    if mark and mark[0] in ("house", "shop", "chest"):
        hide_card()
        places.edit_feature(mark[0], mark[2], mark[1])
    else:
        map_tab.open_unit(event)

def clear_tile(event):
    w, h, ids = map_tab.current_ids()
    x, y = int(map_tab.canvas.canvasx(event.x) // 32), int(map_tab.canvas.canvasy(event.y) // 32)
    if x < w and y < h:
        ids[y * w + x] = max(set(ids), key=ids.count)
        try:
            map_tab.save_map(w, h, ids)
        except Exception as error:
            messagebox.showerror("Clear tile", str(error))

old_mac = core.root.tk.call("tk", "windowingsystem") == "aqua" and tk.TkVersion < 8.7
MIDDLE, RIGHT = (3, 2) if old_mac else (2, 3)
map_tab.canvas.bind(f"<Shift-Button-{RIGHT}>", clear_tile)

def want(action):
    places.set_painting(False)
    places.pending[0] = action
    map_tab.info.set("Now click the tile.")

ttk.Combobox(map_tab.ai_row, textvariable=places.paint_pick, values=list(map_tab.BEHAVIORS), state="readonly", width=28).pack(fill="x")
paint_button = ttk.Button(map_tab.ai_row, text="Set AI by clicking", command=lambda: places.set_painting(not places.ai_painting[0]))
paint_button.pack(fill="x", pady=(3, 0))
core.root.bind("<Escape>", lambda e: places.ai_painting[0] and places.set_painting(False), add="+")
ttk.Label(map_tab.tool, text="G gate  H house  S shop  A armory  D door  E escape").pack(anchor="w", pady=(8, 2))
ttk.Button(map_tab.map_buttons, text="Add house", command=lambda: want(places.add_house)).grid(row=2, column=0, sticky="ew", padx=1, pady=1)
ttk.Button(map_tab.map_buttons, text="Add armory", command=lambda: want(lambda x, y: places.add_shop(x, y, "_Armory"))).grid(row=2, column=1, sticky="ew", padx=1, pady=1)
ttk.Button(map_tab.map_buttons, text="Add shop", command=lambda: want(places.add_shop)).grid(row=3, column=0, sticky="ew", padx=1, pady=1)
ttk.Button(map_tab.map_buttons, text="Add chest", command=lambda: want(places.add_chest)).grid(row=3, column=1, sticky="ew", padx=1, pady=1)
ttk.Button(map_tab.map_buttons, text="Add escape tile", command=lambda: want(lambda x, y: escape.add(x, y))).grid(row=7, column=0, columnspan=2, sticky="ew", padx=1, pady=1)
ttk.Button(map_tab.map_buttons, text="Add starting spot", command=lambda: want(places.add_start)).grid(row=8, column=0, columnspan=2, sticky="ew", padx=1, pady=1)
for k, (text, command) in enumerate((("Group walks in from...", lambda: want(flow_tab.group_walk)), ("Stop group walking", flow_tab.stop_walks),
                                     ("Preview walk-ins", flow_tab.preview_walks))):
    ttk.Button(map_tab.map_buttons, text=text, command=command).grid(row=4 + k, column=0, columnspan=2, sticky="ew", padx=1, pady=1)
legend = ttk.Frame(map_tab.mframe, padding=(0, 4))  # under the map, where it is never cut off
legend.pack(side="bottom", fill="x", before=map_tab.canvas)
for k, (kind, text) in enumerate((("boot", "Move to attack / other"), ("yellow", "Move when it can attack"),
                                  ("orange", "Wait, then charge"), ("charge", "Charges"),
                                  ("shield", "Guard: doesn't move"), ("leaf", "Never attacks"))):
    ttk.Label(legend, image=map_tab.ai_icon(kind), text=" " + text, compound="left").grid(
        row=k // 3, column=k % 3, sticky="w", padx=(0, 14), pady=1)
ttk.Label(map_tab.tool, text="Ctrl+drag a unit: set where it walks from\n(drag back onto it to cancel)").pack(anchor="w")
for sequence, handler in (("<Control-Button-1>", flow_tab.walk_start), ("<Button-1>", places.map_press), ("<B1-Motion>", places.map_drag), ("<ButtonRelease-1>", places.map_drop),
                          ("<Double-Button-1>", modify_unit), (f"<Button-{RIGHT}>", places.map_right),
                          (f"<Button-{MIDDLE}>", modify_unit), ("<Shift-Button-1>", modify_unit),
                          ("<Motion>", hover), ("<Leave>", hide_card)):
    map_tab.canvas.bind(sequence, handler)
