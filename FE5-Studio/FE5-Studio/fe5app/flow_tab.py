"""Chapter flow and walk-ins."""
from tkinter import messagebox
from tkinter import ttk
import re
from . import core, stat_totals, naming, chapter_tab, talk_tab, map_tab
from ._later import later
# defined further on; only used once the program is running
places = later("places")
unit_info = later("unit_info")

# ---- Chapter flow ----
def triggers():
    """Every trigger in the chapter: (array, scene label, conditions)."""
    array, label, found, conditions = None, None, [], []
    for x in chapter_tab.lines:
        t = x.split(";")[0].strip()
        if m := re.match(r"_(\w+?)EventDefinitions", t):
            array = m[1]
        elif t == "END_DEFINITION_ARRAY":
            array = None
        elif array and (m := re.match(r"EVENT \w+, (\w+)", t)):
            label, conditions = m[1], []
        elif array and t == "END_DEFINITION" and label:
            found.append((array, label, " ".join(conditions)))
            label = None
        elif label:
            conditions.append(t)
    return found

def scene_talks(label):
    keys = {talk_tab.words[at].strip(): k for k, at in talk_tab.talks.items()}
    out = []
    for i in places.body_of(label):
        out += [keys[d] for d in re.findall(r"\bdialogue\w+", chapter_tab.lines[i].split(";")[0]) if d in keys and "Title" not in d]
    return list(dict.fromkeys(out))

def first_words(key):
    for x in talk_tab.words[talk_tab.talks[key] + 1:talk_tab.talks[key] + 40]:
        if m := talk_tab.TEXT.match(x):
            return m[1].replace('""', '"')
    return ""

def flow_rows():
    known = naming.nicks()
    say = lambda n: known.get(n, n)
    sections = {k: [] for k in ("Before the map", "Opening", "Turn events", "Talks between units",
                                "Houses and places", "During battle", "Ending", "Other scenes")}
    listed = set()
    for array, label, cond in triggers():
        if label.startswith("eventMap") or not places.body_of(label):
            continue
        nice = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", label.strip("_"))
        if "Ending" in label:
            where = "Ending"
        elif array == "Opening":
            where = "Opening"
        elif array == "Turn":
            where = "Turn events"
            nice = re.sub(r"^Place Event Chapter\w+? T(\d+)$", r"Added event \1", nice)
            turn = re.search(r"wCurrentTurn, (\d+)", cond)
            if turn:
                phase = re.search(r"wCurrentPhase, (\w+)", cond)
                nice = f"Turn {turn[1]} ({phase[1] if phase else 'any'} phase): {nice}"
        elif array == "Talk":
            where = "Talks between units"
            if pair := re.search(r"CHECK_CHARS2 (\w+), (\w+)", cond):
                nice = f"{say(pair[1])} talks to {say(pair[2])}"
        elif array == "Location":
            where = "Houses and places"
            if spot := re.search(r"\[(\d+), (\d+)\]", cond):
                nice += f"  ({spot[1]}, {spot[2]})"
        else:
            where = "During battle"
        sections[where].append((nice, label))
        listed.add(label)
    sections["Turn events"].sort(key=lambda r: int(re.match(r"Turn (\d+)", r[0])[1]) if r[0].startswith("Turn ") else 999)
    for name, (a, b) in chapter_tab.blocks.items():
        if name in listed or chapter_tab.lines[b].strip().startswith("UNIT") or not places.body_of(name):
            continue
        world = any("WMDialogue" in chapter_tab.lines[i] for i in places.body_of(name))
        sections["Before the map" if world else "Ending" if "Ending" in name else "Other scenes"].append(
            ("World map story" if world else re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", name.strip("_")), name))
    return sections

flow_box = ttk.Frame(chapter_tab.panel, padding=(0, 0, 8, 0))
flow_holder = ttk.Frame(flow_box)
flow_holder.pack(fill="both", expand=True)
flow = ttk.Treeview(flow_holder, show="tree", selectmode="browse", style="Flow.Treeview", height=12)
flow.column("#0", width=270)
core.scrolled(flow)
flow_info = {}

def draw_flow():
    flow.delete(*flow.get_children())
    flow_info.clear()
    current_ = chapter_tab.titles.get(chapter_tab.block_box.get())
    for section, entries in flow_rows().items():
        if not entries:
            continue
        head_ = flow.insert("", "end", text=section, open=section != "Other scenes", tags="header")
        for nice, label in entries:
            shown = chapter_tab.own_name(label)
            if shown and (turn := re.match(r"Turn \d+", nice)):
                shown = f"{turn[0]}: {shown}"
            node = flow.insert(head_, "end", text=shown or nice, open=True)
            flow_info[node] = ("scene", label)
            if label == current_:
                flow.selection_set(node)
                core.root.after_idle(lambda n_=node: flow.exists(n_) and flow.see(n_))
            for key in scene_talks(label):
                said = chapter_tab.own_name(talk_tab.words[talk_tab.talks[key]].strip()) or first_words(key)[:34]
                child = flow.insert(node, "end", text=f"\u25b8 {said}", tags="talk")
                flow_info[child] = ("talk", key)
    flow.tag_configure("talk", foreground="#6cb6ff" if core.cfg.get("dark", True) else "#0b57d0")

def flow_click(event):
    info_ = flow_info.get(flow.identify_row(event.y))
    if not info_:
        return
    kind, value = info_
    if kind == "talk":
        talk_tab.talk_box.set(value)
        chapter_tab.subtabs.select(2)
        talk_tab.show_talk()
    else:
        chosen = next((t for t, n in chapter_tab.titles.items() if n == value), None)
        if chosen and value != chapter_tab.titles.get(chapter_tab.block_box.get()):
            chapter_tab.block_box.set(chosen)
            chapter_tab.load_block()

flow.bind("<ButtonRelease-1>", flow_click)

# ---- Walk-ins: a UNIT line's first tile is where it appears, the second is where it walks to ----
walking = [None]

def set_start(line, x, y):
    u = re.match(chapter_tab.UNIT, line.strip())
    rest = (" " + u[10]) if u[10] and not u[10].startswith(",") else u[10]
    return f"          UNIT {u[1]}, {u[2]}, [{x}, {y}], [{u[5]}, {u[6]}], {u[7]}, [{u[8]}], {u[9]}{rest}"

def walk_arrow(start, end, color, tag="unit"):
    if start == end:
        return
    ax, ay, bx, by = (v * 32 + 16 for v in (*start, *end))
    map_tab.canvas.create_rectangle(ax - 12, ay - 12, ax + 12, ay + 12, outline=color, width=2, dash=(3, 3), tags=tag)
    map_tab.canvas.create_line(ax, ay, bx, by, fill=color, width=3, arrow="last", arrowshape=(12, 14, 5), tags=tag)

def can_walk(who, start, end):
    """Is there a route from start to end over terrain this unit's class can cross?"""
    try:
        kind = stat_totals.class_stats[unit_info.character(who)["Class"]]["MovementTypePointer"].replace("MovementTypeEntry", "")
        costs = next(r[1:] for r in core.rows(core.project / "tables/UNITS/MovementType.csv") if r and r[0] == kind)
        table_, i = map_tab.chapter_row()
        terrain = map_tab.unpack(int(table_[i][2].strip("$"), 16))[8192:]
        w, h, ids = map_tab.current_ids()
        open_ = lambda x, y: 0 <= x < w and 0 <= y < h and int(costs[terrain[ids[y * w + x]]]) >= 0
        corner = start != end and start[0] in (0, w - 1) and start[1] in (0, h - 1)
        if corner or not (open_(*start) and open_(*end)):
            return False
        seen, todo = {start}, [start]
        while todo:
            x, y = todo.pop()
            for step in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if step not in seen and open_(*step):
                    seen.add(step)
                    todo.append(step)
        return end in seen
    except Exception:
        return True  # the terrain could not be read, so do not block the edit

def walkable(i, x, y):
    u = re.match(chapter_tab.UNIT, chapter_tab.lines[i].strip())
    end = int(u[5]), int(u[6])
    return (x, y) == end or can_walk(u[1], (x, y), end)

NO_ROUTE = "A walk cannot start in a map corner or without a route on foot; the game could stall."

def walk_note(changed_lines):
    """Remind the player when no event would actually show the walk."""
    for name, (a, b) in chapter_tab.blocks.items():
        if any(a <= i < b for i in changed_lines) and not map_tab.group_is_loaded(name):
            map_tab.info.set("Set, but no event loads this group, so it will not walk. Add a Units appear step.")
            return
    map_tab.info.set("Walk-in set. Press Save all, then build.")

def walk_start(event):
    if places.ai_painting[0]:
        return places.paint_ai(event)
    unit_info.hide_card()
    hit = map_tab.unit_at(event)[0]
    map_tab.held_unit[0] = places.held_mark[0] = None
    walking[0] = hit[0] if hit else None

def group_walk(x, y):
    name = map_tab.groups_.get(map_tab.group_pick.get())
    if not name:
        messagebox.showinfo("Walk in", "Choose a unit group at the top first.")
        return
    picked = [i for i in range(*chapter_tab.blocks[name]) if re.match(chapter_tab.UNIT, chapter_tab.lines[i].strip())]
    good = [i for i in picked if walkable(i, x, y)]
    for i in good:
        chapter_tab.lines[i] = set_start(chapter_tab.lines[i], x, y)
    map_tab.changed()
    walk_note(good)
    if len(good) < len(picked):
        messagebox.showinfo("Walk in", f"{len(picked) - len(good)} of {len(picked)} units were left as they were. {NO_ROUTE}")

def stop_walks():
    name = map_tab.groups_.get(map_tab.group_pick.get())
    if not name:
        messagebox.showinfo("Walk in", "Choose a unit group at the top first.")
        return
    for i in range(*chapter_tab.blocks[name]):
        if u := re.match(chapter_tab.UNIT, chapter_tab.lines[i].strip()):
            chapter_tab.lines[i] = set_start(chapter_tab.lines[i], u[5], u[6])
    map_tab.changed()

def preview_walks():
    """A straight-line sketch of who comes from where; the game picks the real path."""
    map_tab.draw_units()
    moves = []
    for i, box, pic in set(map_tab.shown_units.values()):
        u = re.match(chapter_tab.UNIT, chapter_tab.lines[i].strip())
        dx, dy = (int(u[3]) - int(u[5])) * 32, (int(u[4]) - int(u[6])) * 32
        if dx or dy:
            map_tab.canvas.move(box, dx, dy)
            map_tab.canvas.move(pic, dx, dy)
            if pic in map_tab.ai_marks:
                map_tab.canvas.move(map_tab.ai_marks[pic], dx, dy)
            moves.append((box, pic, -dx / 30, -dy / 30))

    def step(n=0):
        if n < 30 and moves and map_tab.canvas.find_withtag(moves[0][0]):
            for box, pic, sx, sy in moves:
                map_tab.canvas.move(box, sx, sy)
                map_tab.canvas.move(pic, sx, sy)
                if pic in map_tab.ai_marks:
                    map_tab.canvas.move(map_tab.ai_marks[pic], sx, sy)
            map_tab.canvas.after(30, step, n + 1)
    map_tab.canvas.after(400, step)
