"""Events, gate, houses, shops, doors and chests."""
from tkinter import messagebox
from tkinter import ttk
import re
import tkinter as tk
from . import core, people_tab, naming, chapter_tab, talk_tab, map_tab, added_content, flow_tab
from ._later import later
# defined further on; only used once the program is running
unit_info = later("unit_info")
chapter_setup = later("chapter_setup")
escape = later("escape")
step_editor = later("step_editor")

# ---- Gate, houses, shops and doors ----
XY = r"\[(\d+), (\d+)\]"
BADGE = {"chest": ("C", "#a3e635"), "gate": ("G", "#facc15"), "house": ("H", "#fb923c"), "shop": ("S", "#22d3ee"), "door": ("D", "#c084fc"), "escape": ("E", "#f87171"), "start": ("", "#f8fafc")}
feature_marks, held_mark, pending = {}, [None], [None]

# ---- Adding and removing events ----
ARRAY = {"Turn": "_TurnEventDefinitions", "Talk": "_TalkEventDefinitions"}

def add_event(kind, turn=1, phase="Player", first=None, second=None):
    """A new trigger in the chapter, with its own script in empty ROM space."""
    n = 1
    while any(l.strip() == f"PlaceEvent{chapter_tab.files[chapter_tab.chapter[0]].stem}T{n}" for l in chapter_tab.lines):
        n += 1
    label = f"PlaceEvent{chapter_tab.files[chapter_tab.chapter[0]].stem}T{n}"
    at = next((i for i, l in enumerate(chapter_tab.lines) if l.strip().startswith(ARRAY[kind])), None)
    if at is None:
        raise ValueError("This chapter has no list for that kind of event.")
    if added_content.room_left() < 40:
        raise ValueError("The original chapters have no room for more events.")
    flag = new_flag()
    at = next(i for i, l in enumerate(chapter_tab.lines) if l.strip().startswith(ARRAY[kind]))
    end = next(i for i in range(at, len(chapter_tab.lines)) if chapter_tab.lines[i].strip().startswith("END_DEFINITION_ARRAY"))
    conditions = [f"CMP_WORD wCurrentTurn, {turn}", f"CMP_WORD wCurrentPhase, {phase}"] if kind == "Turn" else [f"CHECK_CHARS2 {first}, {second}"]
    chapter_tab.lines[end:end] = [f"          EVENT {flag}, {label}"] + ["            " + c for c in conditions] + ["          END_DEFINITION"]
    chapter_tab.lines.extend([label, "          PAUSE_SKIPPABLE 16", "          YIELD", "        END2", ""])
    chapter_tab.dirty["events"] = True
    step_editor.save_events()
    return label

def remove_event(label):
    """Take away whatever starts this event; added events lose their script too."""
    if label.startswith("PlaceEvent"):
        chapter_tab.forget_names(f"{chapter_tab.files[chapter_tab.chapter[0]].stem}/{label}")
    for array, name, a, b in reversed(definition_spans()):
        if name == label:
            del chapter_tab.lines[a:b + 1]
    if label.startswith("PlaceEvent"):
        body = body_of(label)
        if len(body):
            del chapter_tab.lines[body[0]:body[-1] + 2]
    chapter_tab.dirty["events"] = True
    step_editor.save_events()

def definition_spans():
    found, array, start = [], None, None
    for i, l in enumerate(chapter_tab.lines):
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
    flow_tab.draw_flow()
    chosen = next((t for t, n in chapter_tab.titles.items() if n == label), None)
    if not chosen:
        chapter_tab.show_blocks(label)
    else:
        chapter_tab.block_box.set(chosen)
        chapter_tab.load_block()
    flow_tab.draw_flow()

def new_event():
    win = core.window("New event")
    known = naming.nicks()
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
    label = chapter_tab.titles.get(chapter_tab.block_box.get())
    if not label or "Opening" in label or "Ending" in label or not any(n == label for _, n, _, _ in definition_spans()):
        messagebox.showinfo("Delete event", "Choose a turn, talk, house or battle event. Openings, endings and story "
                            "scenes are needed by the chapter.")
        return
    if messagebox.askyesno("Delete event", f"Stop '{chapter_tab.block_box.get()}' from ever happening?"):
        remove_event(label)
        flow_tab.draw_flow()

event_bar = ttk.Frame(flow_tab.flow_box)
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
    start = next((i for i, l in enumerate(chapter_tab.lines) if re.match(rf"\s*{label}\b", l)), None)
    if start is None:
        return range(0)
    return range(start, next((i for i in range(start, len(chapter_tab.lines)) if re.match(r"\s*END\d\b", chapter_tab.lines[i])), start))

def house_line(label):
    return next((i for i in body_of(label) if "macroItemHouse " in chapter_tab.lines[i]), None)

def shop_lines():
    """Shop positions that the chapter currently switches on."""
    active = {m[1] for l in chapter_tab.lines if (m := re.match(r"\s*macroECShop \w+\.(\w+)", l))}
    label = None
    for i, l in enumerate(chapter_tab.lines):
        if m := re.match(r"\s*(_\w+)\b", l):
            label = m[1]
        if (m := re.search("SHOP " + XY, l)) and label in active:
            yield i, label, (int(m[1]), int(m[2]))

# ---- Starting positions: where the army you carry over is placed, in order ----
def start_lines(text_lines=None):
    """(line number, (x, y)) of each starting position."""
    out, inside = [], False
    for i, l in enumerate(chapter_tab.lines if text_lines is None else text_lines):
        t = l.split(";")[0].strip()
        if t == "_StartingPositions":
            inside = True
        elif inside and (m := re.match(r"\.byte " + XY, t)):
            out.append((i, (int(m[1]), int(m[2]))))
        elif inside and t:
            break
    return out

def deploys_army():
    return any(l.split(";")[0].strip() == "macroLoadPlayerUnitsByStartingPositions" for l in chapter_tab.lines)

def set_start_column(value):
    """Tell the chapter table where this chapter's list is."""
    table_, i = map_tab.chapter_row()
    column = table_[0].index("StartingPositions")
    if table_[i][column] != value:
        table_[i][column] = value
        map_tab.write_chapter_table(table_)

def reset_start_column():
    """After a chapter's events are put back, drop a reference to a list they no longer have."""
    path = core.project / "tables/CHAPTERS/ChapterDataTable.csv"
    saved = path.with_name(path.name + ".original")
    if not saved.exists():
        return
    table_, i = map_tab.chapter_row()
    old = next(r for r in core.rows(saved) if r and r[0] == table_[i][0])
    set_start_column(old[table_[0].index("StartingPositions")])

def start_list():
    """The line that opens this chapter's list, making an empty list if there is none."""
    def find():
        return next((i for i, l in enumerate(chapter_tab.lines) if l.split(";")[0].strip() == "_StartingPositions"), None)
    if find() is None:  # it goes at the end of the chapter's data
        stem = chapter_tab.files[chapter_tab.chapter[0]].stem
        data = next((i for i, l in enumerate(chapter_tab.lines) if re.match(rf"\s*event{stem}Data\b", l)), None)
        end = None if data is None else next((i for i in range(data, len(chapter_tab.lines))
                                              if re.match(r"\s*\.(endsection|send)\b", chapter_tab.lines[i])), None)
        if end is None:
            return None
        chapter_tab.lines[end:end] = ["        _StartingPositions", "        .char -1", ""]
    return find()

def add_start(x, y):
    if any(where == (x, y) for _, where, _ in features()):
        messagebox.showinfo("Starting spot", "Something is already on that tile.")
        return
    if added_content.room_left() < 2:
        messagebox.showinfo("Starting spot", "The original chapters have no room for more.")
        return
    end = start_list()
    if end is None:
        messagebox.showinfo("Starting spot", "This chapter is laid out differently, so a list cannot be added.")
        return
    stem = chapter_tab.files[chapter_tab.chapter[0]].stem
    set_start_column(f"event{stem}Data._StartingPositions")
    spots = start_lines()
    at = spots[-1][0] if spots else end
    chapter_tab.lines.insert(at + 1, f"          .byte [{x}, {y}]")
    features_changed()
    map_tab.info.set(f"Starting spot {len(spots) + 1} added." + ("" if deploys_army() else
                     " The opening does not use these yet: it needs macroLoadPlayerUnitsByStartingPositions."))

def features():
    found = {}
    for label, a, b, where in definitions_in(chapter_tab.lines):
        if where:
            kind = "gate" if label == "_EndingEvent" else "house"
            found.setdefault((kind, where), label)
    for i, label, where in shop_lines():
        found[("shop", where)] = label
    for l in chapter_tab.lines:
        if m := re.match(r"\s*macroECDoor \w+, " + XY + r", (\w+)", l):
            found[("door", (int(m[1]), int(m[2])))] = m[3]
    a, b = location_range(chapter_tab.lines)
    for i in range(a, b - 1):
        x_ = re.match(r"\s*CMP_BYTE wCursorXCoord, (\d+)", chapter_tab.lines[i])
        y_ = re.match(r"\s*CMP_BYTE wCursorYCoord, (\d+)", chapter_tab.lines[i + 1])
        if x_ and y_:
            found[("chest", (int(x_[1]), int(y_[1])))] = ""
    for _, name, _, where in chest_data():
        found[("chest", where)] = name
    for where in escape.tiles() if escape.is_on() else []:  # other arrows only point at a gate or exit
        found[("escape", where)] = ""
    for n, (_, where) in enumerate(start_lines(), 1):
        found[("start", where)] = str(n)
    return [(kind, where, label) for (kind, where), label in found.items()]

def draw_features():
    map_tab.canvas.delete("feature")
    feature_marks.clear()
    for kind, (x, y), label in features():
        letter, color = BADGE[kind]
        if kind == "shop" and "Armory" in label:
            letter = "A"
        if kind == "start":
            letter = label  # its place in the deployment order
        wrong = terrain_missing(kind, (x, y)) is not None
        a = map_tab.canvas.create_rectangle(x * 32, y * 32, x * 32 + 15, y * 32 + 15, fill=color,
                                    outline="red" if wrong else "black", width=3 if wrong else 1, tags="feature")
        b = map_tab.canvas.create_text(x * 32 + 8, y * 32 + 8, text=letter, fill="black", font=("", 9, "bold"), tags="feature")
        feature_marks[a] = feature_marks[b] = (kind, (x, y), label)

def mark_at(event):
    x, y = map_tab.canvas.canvasx(event.x), map_tab.canvas.canvasy(event.y)
    hit = [feature_marks[k] for k in map_tab.canvas.find_overlapping(x, y, x, y) if k in feature_marks]
    return (hit[-1] if hit else None), int(x // 32), int(y // 32)

def original_tile(kind):
    """The tile the game expects for this kind of place, taken from the untouched chapter."""
    text = chapter_setup.original_text(chapter_tab.files[chapter_tab.chapter[0]]).split("\n")
    where = None
    if kind in ("gate", "house"):
        where = next((w_ for label, a, b, w_ in definitions_in(text) if w_ and (label == "_EndingEvent") == (kind == "gate")), None)
    else:
        m = re.search({"shop": "SHOP ", "chest": r"VANILLA_CHEST \w+, ", "door": r"macroECDoor \w+, "}[kind] + XY, "\n".join(text))
        where = m and (int(m[1]), int(m[2]))
    if not where:
        return None
    path = core.project / "tables/CHAPTERS/ChapterDataTable.csv"
    saved = path.with_name(path.name + ".original")
    name = chapter_tab.files[chapter_tab.chapter[0]].stem + "ChapterData"
    data = map_tab.unpack(int(next(r for r in core.rows(saved if saved.exists() else path) if r and r[0] == name)[4].strip("$"), 16))
    at = 4 + (where[1] * (data[0] | data[1] << 8) + where[0]) * 2
    return (data[at] | data[at + 1] << 8) // 8

def terrain_missing(kind, where):
    """The tile to paint if this spot lacks the terrain the game needs, else None.
    -1 means the tileset has no suitable tile."""
    if kind == "shop":
        need = ARMORY_TERRAIN if is_armory(where) else VENDOR_TERRAIN
        table_, i = map_tab.chapter_row()
        terrain = map_tab.unpack(int(table_[i][2].strip("$"), 16))[8192:]
        w, h, ids = map_tab.current_ids()
        if where[0] < w and where[1] < h and terrain[ids[where[1] * w + where[0]]] == need:
            return None
        return next((n for n, t in enumerate(terrain[:1024]) if t == need), -1)
    if kind in ("escape", "start"):
        return None
    wanted_tile = original_tile(kind)
    if wanted_tile is None:
        return None
    table_, i = map_tab.chapter_row()
    terrain = map_tab.unpack(int(table_[i][2].strip("$"), 16))[8192:]
    w, h, ids = map_tab.current_ids()
    if where[0] < w and where[1] < h and terrain[ids[where[1] * w + where[0]]] == terrain[wanted_tile]:
        return None
    return wanted_tile

def tile_help(kind, tile):
    name = {"gate": "gate", "house": "house door", "shop": "shop", "armory": "armory", "door": "door", "chest": "chest"}[kind]
    if tile < 0:
        return f"Red outline: this tileset has no {name} tile, so the {name} may not work here."
    return (f"Red outline: the game needs a {name} tile here. Paint it in Tiled: "
            f"tileset row {tile // 32 + 1}, column {tile % 32 + 1}.")

def features_changed():
    chapter_tab.dirty["events"] = True
    step_editor.save_events()
    map_tab.draw_units()

def move_feature(kind, old, new):
    if any(where == new for _, where, _ in features()):
        messagebox.showinfo("Move", "Something is already on that tile.")
        return
    if kind == "escape":
        return escape.move(old, new)
    if kind == "start":
        i = next(i for i, where in start_lines() if where == old)
        chapter_tab.lines[i] = chapter_tab.lines[i].replace(f"[{old[0]}, {old[1]}]", f"[{new[0]}, {new[1]}]")
        return features_changed()
    if kind == "chest":
        rules, _ = read_rules(kind, old)
        write_rules(kind, old, [])
        write_rules(kind, new, rules)
        features_changed()
        return
    starts = {"gate": ("macroECCheckCoordinates",), "house": ("macroECCheckCoordinates", "macroItemHouse", "macroASMCSingleTileChangeByCoords"),
              "shop": ("SHOP",), "door": ("macroECDoor",)}[kind]
    for i, l in enumerate(chapter_tab.lines):
        if any(s in l for s in starts):
            chapter_tab.lines[i] = l.replace(f"[{old[0]}, {old[1]}]", f"[{new[0]}, {new[1]}]")
    features_changed()
    if kind == "house":
        sync_raids()

# an armory and a shop are the same kind of event; the label and the map tile tell them apart
STOCK_FOR = {"_Vendor": "Vulnerary", "_Armory": "IronSword, IronLance, IronAxe, IronBow"}
ARMORY_TERRAIN, VENDOR_TERRAIN = 26, 27

def is_armory(where):
    return any("Armory" in label and w == where for _, label, w in shop_lines())

def add_shop(x, y, name="_Vendor"):
    title = "armory" if name == "_Armory" else "shop"
    if any(label == name for _, label, _ in shop_lines()):
        messagebox.showinfo(f"Add {title}", f"This chapter already has its {title}. Drag it where you want it.")
        return
    if any(where == (x, y) for _, where, _ in features()):
        messagebox.showinfo(f"Add {title}", "Something is already on that tile.")
        return
    lines_ = chapter_tab.lines
    stem = chapter_tab.files[chapter_tab.chapter[0]].stem
    at = next((i for i, l in enumerate(lines_) if l.strip().startswith("_ShopEventDefinitions")), None)
    end = next((i for i, l in enumerate(lines_) if re.match(r"\s*\.endsection\s+\w+DataSection", l)), None)
    if at is None or end is None:
        messagebox.showinfo(f"Add {title}", f"This chapter is laid out differently, so the {title} cannot be added.")
        return
    block = next((i for i, l in enumerate(lines_) if re.match(rf"\s*{name}\b", l)), None)
    stock = None if block is None else next((i for i in range(block, min(block + 3, len(lines_))) if re.search("SHOP " + XY, lines_[i])), None)
    if stock is None:  # this chapter never had one, so give it its own stock list
        lines_[end:end] = [f"        {name}", f"          SHOP [{x}, {y}], [{STOCK_FOR[name]}]", ""]
    else:
        lines_[stock] = re.sub("SHOP " + XY, f"SHOP [{x}, {y}]", lines_[stock])
    lines_.insert(at + 1, f"          macroECShop event{stem}Data.{name}")
    features_changed()
    tile = terrain_missing("shop", (x, y))
    if tile is not None:
        map_tab.info.set(tile_help("armory" if name == "_Armory" else "shop", tile))

# ---- Houses, chests and shops: who gets what ----
ANY = "Any unit"

def chest_data():
    """Original-style chests: line number, item and position, for those switched on."""
    active = {m[1] for l in chapter_tab.lines if (m := re.match(r"\s*macroECVanillaChest \w+, \w+\.(\w+)", l))}
    for i, l in enumerate(chapter_tab.lines):
        if (m := re.match(r"\s*(_\w+) VANILLA_CHEST (\w+), " + XY, l)) and m[1] in active:
            yield i, m[1], m[2], (int(m[3]), int(m[4]))

def place_events(kind, where):
    """(label, first line, last line, flag) of the location events at this spot."""
    a, b = location_range(chapter_tab.lines)
    found, start = [], None
    for i in range(a, b):
        t = chapter_tab.lines[i].split(";")[0].strip()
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

def raids_at(kind, where):
    """The events that let an enemy destroy the house here."""
    return [e for e in place_events(kind, where)
            if any("wCurrentPhase, Enemy" in l for l in chapter_tab.lines[e[1]:e[2] + 1])]

def sync_raids():
    """A raided house shows its Tiled change layer if it has one (the largest layer over the door),
    otherwise just a closed door. Only events added by Studio are touched."""
    changes = map_tab.change_list()
    changed = False
    a, b = location_range(chapter_tab.lines)
    spots = {(int(m[1]), int(m[2])) for l in chapter_tab.lines[a:b] if (m := re.search("macroECCheckCoordinates " + XY, l))}
    for x, y in spots:
        cover = [(w * h, -n) for n, (left, top, w, h, _, _) in enumerate(changes)
                 if left <= x < left + w and top <= y < top + h]
        line = "          " + (f"macroDestroyHouseByTileChangeID {-max(cover)[1]}" if cover
                              else f"macroASMCSingleTileChangeByCoords [{x}, {y}], $03F0")
        for label, *_ in raids_at("house", (x, y)):
            if not label.startswith("PlaceEvent"):
                continue
            for i in list(body_of(label))[1:]:
                if ("macroDestroyHouseByTileChangeID" in chapter_tab.lines[i]
                        or "macroASMCSingleTileChangeByCoords" in chapter_tab.lines[i]) and chapter_tab.lines[i] != line:
                    chapter_tab.lines[i] = line
                    changed = True
    if changed:
        chapter_tab.dirty["events"] = True
        step_editor.save_events()

def player_only(lines_):
    """Add the missing Player phase check to house visits that Studio wrote. Returns True if any changed."""
    a, b = location_range(lines_)
    missing, start = [], None
    for i in range(a, b):
        t = lines_[i].split(";")[0].strip()
        if re.match(r"EVENT \w+, PlaceEvent", t):
            start, body = i, []
        elif t == "END_DEFINITION" and start is not None:
            text = " ".join(body)
            if "macroECCheckCoordinates" in text and "wCurrentPhase" not in text:
                missing.append(i)
            start = None
        elif start is not None:
            body.append(t)
    for i in reversed(missing):
        lines_.insert(i, "            CMP_WORD wCurrentPhase, Player")
    return bool(missing)

def gold_steps(amount):
    return [f"STORE_WORD wEventEngineParameter1, {amount}", "CALL_ASM_LOOP rlASMCAddGoldShortSilent"]

def fix_gold(lines_):
    """Earlier versions wrote a gold command that the build files do not define. Returns True if any changed."""
    changed = False
    for i in reversed(range(len(lines_))):
        if m := re.match(r"(\s*)macroASMCAddGoldWord (\d+)", lines_[i]):
            lines_[i:i + 1] = [m[1] + step for step in gold_steps(m[2])]
            changed = True
    return changed

def repair_house_visits():
    """Fix houses saved by earlier versions: raiders could empty them, and gold did not build."""
    for path in chapter_tab.files:
        lines_ = path.read_text(encoding="utf-8").split("\n")
        if player_only(lines_) | fix_gold(lines_):
            people_tab.backup(path)
            path.write_text("\n".join(lines_), encoding="utf-8")

repair_house_visits()

def read_rules(kind, where):
    """What each visitor gets now, and whether the script does anything this editor cannot keep."""
    rules, unusual = [], False
    known = ("macroItemHouse", "macroDialogue", "DIALOGUE", "YIELD", "macroASMCActiveUnit", "macroGiveActiveUnitItem",
             "STORE_WORD wEventEngineParameter1",
             "CALL_ASM_LOOP rlASMCAddGoldShortSilent", "macroASMCSingleTileChangeByCoords")
    raids = raids_at(kind, where)
    for label, a, b, flag, who in [e for e in place_events(kind, where) if e not in raids]:
        rule = {"who": who, "talk": None, "item": None, "gold": 0}
        for i in list(body_of(label))[1:]:
            t = chapter_tab.lines[i].split(";")[0].strip()
            if not t:
                continue
            unusual |= not t.startswith(known)
            if m := re.search(r"\b(dialogue\w+)", t):
                rule["talk"] = m[1]
            if m := re.match(r"macroItemHouse \w+, (\w+)", t) or re.match(r"macroGiveActiveUnitItem (\w+)", t):
                rule["item"] = m[1]
            if m := re.match(r"STORE_WORD wEventEngineParameter1, (\d+)", t):
                rule["gold"] = int(m[1])
        rules.append(rule)
    if kind == "chest":
        rules += [{"who": None, "talk": None, "item": item, "gold": 0} for _, _, item, spot in chest_data() if spot == where]
    return rules, unusual

def new_flag():
    """A flag of its own, so that each new house or chest can only be emptied once."""
    n = 1
    while any(f"_FlagAdded{n} " in l for l in chapter_tab.lines):
        n += 1
    at = max((i for i, l in enumerate(chapter_tab.lines) if re.match(r"\s*_Flag\w+\s*=\s*enum\.enum\(", l)), default=None)
    if at is None:
        raise ValueError("This chapter has no flag list, so nothing new can be added.")
    chapter_tab.lines.insert(at + 1, f"          _FlagAdded{n} = enum.enum()")
    return f"_FlagAdded{n}"

def write_rules(kind, where, rules, raid=False):
    """Replace the events at a spot with one event per rule (none removes the place)."""
    x, y = where
    old = place_events(kind, where)
    raids = raids_at(kind, where)
    # a house that only talks has no flag of its own, so keep sharing the raid's
    flag = next((e[3] for e in [e for e in old if e not in raids] + raids if e[3] != "FlagAlwaysZero"), None)
    if raid and raids and rules:  # keep the raid that is already there, as it is
        old = [e for e in old if e not in raids]
    stale = {label for label, *_ in old if label.startswith("PlaceEvent")}
    for label, a, b, _, _ in reversed(old):
        del chapter_tab.lines[a:b + 1]
    if kind == "chest":
        for i, name, _, spot in list(chest_data()):
            if spot == where:
                for k in reversed(range(len(chapter_tab.lines))):
                    if re.match(rf"\s*macroECVanillaChest (\w+), \w+\.{name}\b", chapter_tab.lines[k]):
                        flag = flag or chapter_tab.lines[k].split()[1].rstrip(",")
                        del chapter_tab.lines[k]
    for label in stale:
        span_ = body_of(label)
        if len(span_):
            del chapter_tab.lines[span_[0]:span_[-1] + 2]
    if not rules:
        return
    flag = flag or new_flag()
    definitions_, scripts, n = [], [], 1
    for rule in sorted(rules, key=lambda r: r["who"] is None):
        while any(l.strip() == f"PlaceEvent{chapter_tab.files[chapter_tab.chapter[0]].stem}N{n}" for l in chapter_tab.lines):
            n += 1
        label = f"PlaceEvent{chapter_tab.files[chapter_tab.chapter[0]].stem}N{n}"
        n += 1
        reward = kind == "chest" or rule["item"] or rule["gold"]
        definitions_ += [f"          EVENT {flag if reward else 'FlagAlwaysZero'}, {label}"]
        if not reward:
            definitions_ += [f"            TEST_FLAG_UNSET {flag}"]
        if kind == "house":
            definitions_ += [f"            macroECCheckCoordinates [{x}, {y}]",
                             "            CMP_WORD wCurrentPhase, Player"]  # or a raider would get the reward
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
            body += gold_steps(rule["gold"])
        if kind == "house" and reward:
            body.append(f"macroASMCSingleTileChangeByCoords [{x}, {y}], $03F0")
        scripts += [label] + ["          " + l for l in body] + ["        END2", ""]
    if raid and not raids:
        # it shares the house's flag, so a destroyed house cannot be visited and a visited one is safe
        while any(l.strip() == f"PlaceEvent{chapter_tab.files[chapter_tab.chapter[0]].stem}N{n}" for l in chapter_tab.lines):
            n += 1
        label = f"PlaceEvent{chapter_tab.files[chapter_tab.chapter[0]].stem}N{n}"
        definitions_ += [f"          EVENT {flag}, {label}", f"            macroECCheckCoordinates [{x}, {y}]",
                         "            CMP_WORD wCurrentPhase, Enemy", "          END_DEFINITION"]
        scripts += [label, f"          macroASMCSingleTileChangeByCoords [{x}, {y}], $03F0", "        END1", ""]
    end = location_range(chapter_tab.lines)[1]
    chapter_tab.lines[end:end] = definitions_
    chapter_tab.lines.extend(scripts)
    if raid:
        sync_raids()

def edit_place(kind, where):
    rules, unusual = read_rules(kind, where)
    if unusual and not messagebox.askyesno("Special event", "This one does more than talk and reward (for example it recruits "
                                           "someone). Saving here removes that. Continue?"):
        return
    known = naming.nicks()
    ids = {v: k for k, v in known.items()}
    by_label = {talk_tab.words[at].strip(): key for key, at in talk_tab.talks.items()}
    win = core.window(f"{'House' if kind == 'house' else 'Chest'} at {where[0]}, {where[1]}")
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
                   ttk.Combobox(table_, textvariable=values[1], values=["(none)", "(new conversation)"] + list(talk_tab.talks), state="readonly", width=24),
                   ttk.Combobox(table_, textvariable=values[2], values=["(none)"] + chapter_tab.items, state="readonly", width=18),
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

    had_raid = bool(raids_at(kind, where))
    raid = tk.BooleanVar(win, value=had_raid)
    if kind == "house":
        ttk.Checkbutton(win, text="Enemies can destroy this house", variable=raid).pack(anchor="w", padx=8)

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
        extra = max(0, len(new) - len(rules)) + (raid.get() and not had_raid)
        if added_content.room_left() < 30 * extra:
            messagebox.showerror("No room", "The original chapters have no room for more rows.", parent=win)
            return
        wanted = raid.get()
        win.destroy()
        for rule in new:
            if rule["talk"] == "(new conversation)":
                rule["talk"] = added_content.create_talk(None)
            elif rule["talk"] == "(none)":
                rule["talk"] = None
            elif rule["talk"] in talk_tab.talks:
                rule["talk"] = talk_tab.words[talk_tab.talks[rule["talk"]]].strip()
        write_rules(kind, where, new, wanted)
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
    m = re.search(r"(SHOP \[\d+, \d+\], )\[(.*?)\]", chapter_tab.lines[i])
    stock = [v.strip() for v in m[2].split(",") if v.strip()]
    original = re.search(rf"{label} SHOP \[\d+, \d+\], \[(.*?)\]", chapter_setup.original_text(chapter_tab.files[chapter_tab.chapter[0]]))
    limit = len((original[1] if original else m[2]).split(",")) + 4
    win = core.window("Shop stock")
    box = tk.Listbox(win, height=12, width=30, exportselection=False, bg=chapter_tab.steps.cget("bg"), fg=chapter_tab.steps.cget("fg"))
    box.pack(padx=8, pady=8)
    box.insert("end", *stock)
    pick_ = tk.StringVar(value="Vulnerary")
    ttk.Combobox(win, textvariable=pick_, values=chapter_tab.items, state="readonly", width=28).pack(padx=8)
    row_ = ttk.Frame(win, padding=8)
    row_.pack()

    def add():
        if box.size() >= limit:
            messagebox.showinfo("Shop", f"This shop can hold {limit} items.", parent=win)
        elif pick_.get() in chapter_tab.items:
            box.insert("end", pick_.get())

    def remove_():
        if box.curselection():
            box.delete(box.curselection()[0])

    def save():
        new = box.get(0, "end")
        if not new:
            messagebox.showinfo("Shop", "A shop needs at least one item.", parent=win)
            return
        chapter_tab.lines[i] = chapter_tab.lines[i].replace(m[0], m[1] + "[" + ", ".join(new) + "]")
        win.destroy()
        features_changed()
    for text, command in (("Add item", add), ("Remove", remove_), ("Save", save)):
        ttk.Button(row_, text=text, command=command).pack(side="left", padx=3)
    return add, save

def add_place(kind, x, y):
    if any(where == (x, y) for _, where, _ in features()):
        messagebox.showinfo("Add", "Something is already on that tile.")
        return
    if added_content.room_left() < 40:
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
    map_tab.held_unit[0] = held_mark[0] = flow_tab.walking[0] = pending[0] = None
    unit_info.hide_card()
    unit_info.paint_button.config(text="Done setting AI" if on else "Set AI by clicking")
    map_tab.canvas.config(cursor="hand2" if on else "")
    map_tab.info.set("Click each unit to give it this AI. Press Done or Esc to stop." if on else "")

def paint_ai(event):
    hit = map_tab.unit_at(event)[0]
    if not hit:
        return
    i = hit[0]
    u = re.match(chapter_tab.UNIT, chapter_tab.lines[i].strip())
    name = naming.nicks().get(u[1], u[1])
    if u[2] == "Player":
        map_tab.info.set(f"{name} is a player unit, so it has no AI to set.")
        return
    pair = map_tab.BEHAVIORS[paint_pick.get()][0]
    if map_tab.ai_of(chapter_tab.lines[i]) != pair:  # an untouched setting keeps its original spelling
        chapter_tab.lines[i] = map_tab.set_ai(chapter_tab.lines[i], pair)
        map_tab.changed()
    map_tab.info.set(f"{name}: {paint_pick.get()}\nPress Save all to keep it.")

def map_press(event):
    if ai_painting[0]:
        return paint_ai(event)
    mark, x, y = mark_at(event)
    photo, w, h = map_tab.drawn.get(chapter_tab.chapter[0], (None, 0, 0))
    if pending[0] and x < w and y < h:
        add, pending[0] = pending[0], None
        add(x, y)
    elif mark:
        held_mark[0] = mark
        tile = terrain_missing(mark[0], mark[1])
        map_tab.info.set(tile_help(mark[0], tile) if tile is not None else
                 {"gate": "Gate (seize point)", "house": "House", "shop": "Shop", "door": "Door", "chest": "Chest",
                  "escape": "Escape tile. Drag to move, right-click to remove.",
                  "start": f"Starting spot {mark[2]}. Drag to move, right-click to remove."}[mark[0]])
    else:
        map_tab.press(event)

def map_drag(event):
    if flow_tab.walking[0] is not None:
        u = re.match(chapter_tab.UNIT, chapter_tab.lines[flow_tab.walking[0]].strip())
        map_tab.canvas.delete("aim")
        flow_tab.walk_arrow((int(map_tab.canvas.canvasx(event.x) // 32), int(map_tab.canvas.canvasy(event.y) // 32)),
                   (int(u[5]), int(u[6])), "#facc15", "aim")
    elif not held_mark[0]:
        map_tab.drag(event)

def map_drop(event):
    if flow_tab.walking[0] is not None:
        i, flow_tab.walking[0] = flow_tab.walking[0], None
        map_tab.canvas.delete("aim")
        _, w, h = map_tab.drawn[chapter_tab.chapter[0]]
        x, y = int(map_tab.canvas.canvasx(event.x) // 32), int(map_tab.canvas.canvasy(event.y) // 32)
        if 0 <= x < w and 0 <= y < h:
            if not flow_tab.walkable(i, x, y):
                map_tab.info.set(flow_tab.NO_ROUTE)
                return
            chapter_tab.lines[i] = flow_tab.set_start(chapter_tab.lines[i], x, y)
            map_tab.changed()
            flow_tab.walk_note([i])
        return
    if not held_mark[0]:
        return map_tab.drop(event)
    (kind, old, label), held_mark[0] = held_mark[0], None
    photo, w, h = map_tab.drawn[chapter_tab.chapter[0]]
    new = int(map_tab.canvas.canvasx(event.x) // 32), int(map_tab.canvas.canvasy(event.y) // 32)
    if new != old and 0 <= new[0] < w and 0 <= new[1] < h:
        move_feature(kind, old, new)
        tile = terrain_missing(kind, new)
        if tile is not None:
            map_tab.info.set(tile_help(kind, tile))

def map_right(event):
    mark = mark_at(event)[0]
    if not mark:
        return map_tab.remove(event)
    kind, where, label = mark
    if kind not in ("house", "shop", "chest", "escape", "start"):
        messagebox.showinfo("Remove", "This can be moved, but not removed.")
    elif messagebox.askyesno("Remove", f"Remove this {'starting spot' if kind == 'start' else kind}?"):
        if kind == "start":
            del chapter_tab.lines[next(i for i, spot in start_lines() if spot == where)]
            return features_changed()
        if kind == "escape":
            return escape.remove(where)
        if kind in ("house", "chest"):
            write_rules(kind, where, [])
        else:
            chapter_tab.lines[:] = [l for l in chapter_tab.lines if not re.match(rf"\s*macroECShop \w+\.{label}\b", l)]
        features_changed()
