"""Editing event steps and units."""
from tkinter import messagebox
from tkinter import simpledialog
from tkinter import ttk
from PIL import Image, ImageTk
import json
import re
import textwrap
import tkinter as tk
from . import core, people_tab, naming, chapter_tab, talk_tab, map_tab, added_content, unit_info, objective_tab, endings

def index():
    return chapter_tab.steps.curselection()[0] if chapter_tab.steps.curselection() else None

def replace(i, text):
    chapter_tab.dirty["events"] = True
    chapter_tab.lines[chapter_tab.span[0] + i] = "          " + text
    chapter_tab.refresh(i)

# The screen shows 16 x 14 tiles. The game puts its top left corner this many tiles left of and above
# the command's coordinates (a scroll uses 7, an instant jump 8), never past the edge of the map.
CAMERA_OFFSET = {"SCROLL_CAMERA_COORDS": 7, "SET_CAMERA_POSITION": 8}

def view_corner(x, y, offset, w, h):
    return max(0, min(x - offset, w - 16)), max(0, min(y - offset, h - 14))

def view_image():
    table_, i = map_tab.chapter_row()
    return map_tab.render(table_[i], map_tab.map_bytes(table_[i]))

hooks = []      # other editors that can open a step: each takes (index, text)

def pick_view(x, y, offset, done):
    """A map window with a draggable camera view; done gets the new coordinates."""
    try:
        img, w, h = view_image()
    except Exception as error:
        messagebox.showerror("Camera", f"This map cannot be drawn: {error}")
        return
    win = core.window("Camera view")
    size = max(8, min(32, (win.winfo_screenwidth() - 100) // w, (win.winfo_screenheight() - 200) // h))
    canvas = tk.Canvas(win, width=w * size, height=h * size, highlightthickness=0, cursor="fleur")
    canvas.pack(padx=8, pady=8)
    win.photo = ImageTk.PhotoImage(img.resize((w * size, h * size), Image.NEAREST))
    canvas.create_image(0, 0, image=win.photo, anchor="nw")
    start = view_corner(x, y, offset, w, h)
    corner, grab = list(start), [0, 0]
    wide, tall = min(16, w) * size, min(14, h) * size
    boxes = [canvas.create_rectangle(0, 0, 0, 0, outline=color, width=width) for color, width in (("black", 6), ("#facc15", 2))]
    label = ttk.Label(win)
    label.pack()

    def result():  # keep the original numbers when the view has not moved
        return (x, y) if tuple(corner) == start else (corner[0] + offset, corner[1] + offset)

    def draw():
        left, top = corner[0] * size, corner[1] * size
        for box in boxes:
            canvas.coords(box, left, top, left + wide, top + tall)
        label.config(text="Drag the view. Coordinates: %d, %d" % result())

    def move(left, top):
        corner[0], corner[1] = max(0, min(left, w - 16)), max(0, min(top, h - 14))
        draw()

    def press(event):
        column, row = event.x // size, event.y // size
        inside = 0 <= column - corner[0] < 16 and 0 <= row - corner[1] < 14
        grab[:] = [column - corner[0], row - corner[1]] if inside else [8, 7]  # outside: jump there
        move(column - grab[0], row - grab[1])

    canvas.bind("<Button-1>", press)
    canvas.bind("<B1-Motion>", lambda e: move(e.x // size - grab[0], e.y // size - grab[1]))

    def ok():
        values = result()
        win.destroy()
        done(*values)
    buttons = ttk.Frame(win)
    buttons.pack(pady=8)
    ttk.Button(buttons, text="OK", command=ok).pack(side="left", padx=4)
    ttk.Button(buttons, text="Cancel", command=win.destroy).pack(side="left", padx=4)
    draw()
    win.transient(core.root)
    win.grab_set()

def edit(_=None):
    i = index()
    if i is None:
        return
    text = chapter_tab.lines[chapter_tab.span[0] + i].strip()
    if any(hook(i, text) for hook in hooks):
        return
    sound = re.match(r"(SET_MUSIC|PLAY_SOUND_FORCED)\s+(\$\w+)", text)
    move = re.match(r"MOVE_CHAR\s+(\w+),\s*\[(\d+),\s*(\d+)\](.*)", text)
    unit = re.match(chapter_tab.UNIT, text)
    camera = re.match(r"(SCROLL_CAMERA_COORDS|SET_CAMERA_POSITION)\s*\[(\d+),\s*(\d+)\](.*)", text)
    if unit:
        edit_unit(i, unit)
    elif camera:
        pick_view(int(camera[2]), int(camera[3]), CAMERA_OFFSET[camera[1]],
                  lambda x, y: replace(i, f"{camera[1]} [{x}, {y}]{camera[4]}"))
    elif sound:
        win = core.window("Music" if sound[1] == "SET_MUSIC" else "Sound")
        codes = {}
        for f in chapter_tab.files:
            for code in re.findall(sound[1] + r"\s+(\$\w+)", f.read_text(encoding="utf-8")):
                codes.setdefault(code, set()).add(f.stem.replace("Chapter", "ch"))
        labels = {f"{chapter_tab.names.get(sound[1] + c, 'unnamed')}  [{c}; used in {', '.join(sorted(u)[:4])}]": c
                  for c, u in sorted(codes.items())}
        choice = ttk.Combobox(win, values=list(labels), width=60, state="readonly")
        choice.set(next(k for k, v in labels.items() if v == sound[2]) if sound[2] in codes else "")
        choice.pack(padx=10, pady=10)
        name = tk.StringVar()
        ttk.Label(win, text="Give it a name (optional):").pack()
        ttk.Entry(win, textvariable=name, width=40).pack()

        def apply():
            code = labels.get(choice.get(), sound[2])
            if name.get():
                chapter_tab.names[sound[1] + code] = name.get()
                core.CONFIG.write_text(json.dumps(core.cfg))
            win.destroy()
            replace(i, f"{sound[1]} {code}")
        ttk.Button(win, text="OK", command=apply).pack(pady=8)
    elif move:
        def chosen(who):
            x = simpledialog.askinteger("Move", "Tile X", initialvalue=int(move[2]))
            y = simpledialog.askinteger("Move", "Tile Y", initialvalue=int(move[3]))
            if x is not None and y is not None:
                replace(i, f"MOVE_CHAR {who}, [{x}, {y}]{move[4]}")
        core.pick(core.chars, lambda n: core.face(core.pid_of(n)), chosen)
    else:
        new = simpledialog.askstring("Edit command", "Command:", initialvalue=text)
        if new is not None:
            replace(i, new)

def edit_unit(i, u, full=False):
    """The unit window. With full=True it also edits the character's class, stats and skills."""
    known = naming.nicks()
    ids = {v: k for k, v in known.items()}
    ids.setdefault(known.get(u[1], u[1]), u[1])
    win = core.window(f"Modify {known.get(u[1], u[1])}" if full else "Unit")
    form = ttk.Frame(win, padding=6)
    form.grid(row=0, column=0, sticky="n")
    who, level = tk.StringVar(value=known.get(u[1], u[1])), tk.StringVar(value=u[9])
    x, y = tk.StringVar(value=u[5]), tk.StringVar(value=u[6])
    held = [v.strip() for v in u[8].split(",") if v.strip()]
    slots = [tk.StringVar(value=held[n] if n < len(held) else "") for n in range(max(7, len(held)))]
    portrait = ttk.Label(form, image=core.face(core.pid_of(u[1]), 2))
    portrait.grid(row=0, column=0, columnspan=2, pady=6)

    def field(row, text, var, values=None):
        ttk.Label(form, text=text).grid(row=row, column=0, sticky="e", padx=6, pady=2)
        widget = ttk.Combobox(form, textvariable=var, values=values, width=24) if values else ttk.Entry(form, textvariable=var, width=26)
        widget.grid(row=row, column=1, padx=6)
        return widget

    box = field(1, "Character", who, list(ids))
    panel_ = None

    def another_character(_=None):
        portrait.config(image=core.face(core.pid_of(ids.get(who.get(), "")), 2))
        if panel_ and who.get() in ids:
            panel_[0](ids[who.get()])
    box.bind("<<ComboboxSelected>>", another_character)
    field(2, "Level", level)
    field(3, "Tile X", x)
    field(4, "Tile Y", y)
    def matches(var):
        return [v for v in chapter_tab.items if v.lower().startswith(var.get().lower())]

    def complete(var):
        if var.get() and var.get() not in chapter_tab.items and matches(var):
            exact = [v for v in chapter_tab.items if v.lower() == var.get().lower()]
            var.set((exact or matches(var))[0])

    def swap(n, step):
        if 0 <= n + step < len(slots):
            one, two = slots[n].get(), slots[n + step].get()
            slots[n].set(two)
            slots[n + step].set(one)

    for n, var in enumerate(slots):
        arrows = ttk.Frame(form)
        arrows.grid(row=5 + n, column=0, sticky="e")
        for mark, step in (("\u25b2", -1), ("\u25bc", 1)):
            ttk.Button(arrows, text=mark, width=2, style="Small.TButton",
                       command=lambda n=n, step=step: swap(n, step)).pack(side="left")
        ttk.Label(arrows, text=f" Item {n + 1}").pack(side="left", padx=(2, 6))
        box_ = ttk.Combobox(form, textvariable=var, values=chapter_tab.items, width=24)
        box_.grid(row=5 + n, column=1, padx=6)
        box_.bind("<FocusOut>", lambda e, v=var: win.after(250, lambda: win.winfo_exists() and complete(v)), add="+")

    def match(changes=None, ask=False):
        if who.get() not in ids:
            return
        if changes is None:
            changes = (panel_[1]() if panel_ else {}) or {}
        have = chapter_tab.ranks_of(dict(unit_info.character(ids[who.get()]), **changes))
        for v in slots:
            complete(v)
        bad = [v for v in slots if v.get() and not chapter_tab.can_use(v.get(), have)]
        if bad and (not ask or messagebox.askyesno("Weapon ranks", "This unit cannot use: " +
                    ", ".join(v.get() for v in bad) + "\nSwap for weapons that match its ranks?", parent=win)):
            for v in bad:
                v.set(chapter_tab.match_item(v.get(), have))
    ttk.Button(form, text="Match items to weapon ranks", command=match).grid(row=5 + len(slots), column=1, pady=4)
    was = map_tab.ai_of(chapter_tab.lines[chapter_tab.span[0] + i])
    keep_label = map_tab.behavior_of(was) or ("Keep current (custom)" if was else "Not set")
    behavior, for_group = tk.StringVar(value=keep_label), tk.BooleanVar(value=False)
    if u[2] != "Player":  # you control player units, so they have no behavior to set
        at = 6 + len(slots)
        ttk.Label(form, text="AI behavior").grid(row=at, column=0, sticky="e", padx=6, pady=2)
        choices = ([] if map_tab.behavior_of(was) else [keep_label]) + list(map_tab.BEHAVIORS)
        ai_box = ttk.Combobox(form, textvariable=behavior, values=choices, state="readonly", width=30)
        ai_box.grid(row=at, column=1, padx=6, sticky="w")
        ai_help = ttk.Label(form, wraplength=320, justify="left")
        ai_help.grid(row=at + 1, column=0, columnspan=2, sticky="w", padx=6)

        def explain(*_):
            chosen = behavior.get()
            ai_help.config(text=map_tab.BEHAVIORS[chosen][1] if chosen in map_tab.BEHAVIORS else map_tab.describe_ai(was))
        behavior.trace_add("write", explain)
        explain()
        ttk.Checkbutton(form, text="Use this behavior for the whole group", variable=for_group).grid(
            row=at + 2, column=0, columnspan=2, sticky="w", padx=6, pady=2)

    def ok():
        if who.get() not in ids or not all(v.get().isdigit() for v in (level, x, y)):
            messagebox.showerror("Check the unit", "Pick a listed character and use whole numbers.", parent=win)
            return
        start = [u[3], u[4]]
        if start == [u[5], u[6]]:  # unit that doesn't walk in
            start = [x.get(), y.get()]
        for v in slots:
            complete(v)
        unknown = [v.get() for v in slots if v.get() and v.get() not in chapter_tab.items and v.get() not in held]
        if unknown:
            messagebox.showerror("Unknown item", ", ".join(unknown), parent=win)
            return
        rest = (" " + u[10]) if u[10] and not u[10].startswith(",") else u[10]
        changes = panel_[1]() if panel_ else {}
        if changes is None:
            return
        match(changes, ask=True)
        carried = ", ".join(v.get() for v in slots if v.get())
        if panel_:
            try:
                unit_info.save_character(ids[who.get()], changes)
            except OSError as error:
                messagebox.showerror("Character not saved", str(error), parent=win)
                return
        new_line = (f"UNIT {ids[who.get()]}, {u[2]}, [{start[0]}, {start[1]}], [{x.get()}, {y.get()}], "
                    f"{u[7]}, [{carried}], {level.get()}{rest}")
        chosen = map_tab.BEHAVIORS[behavior.get()][0] if behavior.get() in map_tab.BEHAVIORS else None
        if chosen and chosen != was:  # an untouched setting keeps its original spelling
            new_line = map_tab.set_ai(new_line, chosen)
        win.destroy()
        replace(i, new_line)
        shared = chosen or was
        if for_group.get() and shared:
            for k in range(chapter_tab.span[0], chapter_tab.span[1]):
                other = re.match(chapter_tab.UNIT, chapter_tab.lines[k].strip())
                if other and other[2] != "Player" and map_tab.ai_of(chapter_tab.lines[k]) != shared:
                    chapter_tab.lines[k] = map_tab.set_ai(chapter_tab.lines[k], shared)
            chapter_tab.refresh(i)
    if full:
        panel_ = unit_info.character_panel(win)
        panel_[0](ids[who.get()])
        ttk.Label(win, wraplength=760, justify="left", padding=(10, 0), text=
                  "Level, tile and items belong to this unit: use Save all afterwards. Class, stats, ranks and skills "
                  "belong to the character, change every appearance, and are saved when you press OK.").grid(
                  row=1, column=0, columnspan=2, sticky="w")
    buttons = ttk.Frame(win)
    buttons.grid(row=2, column=0, columnspan=2, pady=8)
    ttk.Button(buttons, text="OK", command=ok).pack(side="left", padx=4)
    ttk.Button(buttons, text="Cancel", command=win.destroy).pack(side="left", padx=4)

    def hold():  # keeps the rest of the program still, so the line being edited cannot move
        if win.winfo_exists():
            try:
                win.grab_set()
            except tk.TclError:
                win.after(50, hold)
    win.transient(core.root)
    hold()
    return ok

def block_now():
    """Re-read block positions after lines moved, and point the view at the same block."""
    chapter_tab.scan()
    name = chapter_tab.titles.get(chapter_tab.block_box.get())
    if name in chapter_tab.blocks:
        chapter_tab.span[:] = chapter_tab.blocks[name]

def show_selected(picked):
    chapter_tab.refresh()
    for k in picked:
        chapter_tab.steps.selection_set(k)
    if picked:
        chapter_tab.steps.see(picked[0])

def change(action):
    if not chapter_tab.span[1]:
        return
    picked = list(chapter_tab.steps.curselection())
    a, count = chapter_tab.span[0], chapter_tab.span[1] - chapter_tab.span[0]
    in_group = chapter_tab.lines[chapter_tab.span[1]].strip().startswith("UNIT")
    if action == "add":
        at = a + (picked[-1] if picked else count - 1)
        if in_group and (not picked or not re.match(chapter_tab.UNIT, chapter_tab.lines[at].strip())):
            messagebox.showinfo("Add unit", "Select a unit first; the new one starts as its copy.")
            return
        if not in_group:  # never after the chapter has ended
            at = endings.safe_spot(at + 1) - 1
        chapter_tab.lines.insert(at + 1, chapter_tab.lines[at] if in_group else "          PAUSE_SKIPPABLE 32")
        picked = [at + 1 - a]
    elif not picked:
        return
    elif action == "delete":
        for k in reversed(picked):
            del chapter_tab.lines[a + k]
        picked = [min(picked[0], count - len(picked) - 1)] if count > len(picked) else []
    else:
        if not 0 <= picked[0] + action or picked[-1] + action >= count:
            return
        for k in (picked if action < 0 else reversed(picked)):
            chapter_tab.lines[a + k], chapter_tab.lines[a + k + action] = chapter_tab.lines[a + k + action], chapter_tab.lines[a + k]
        picked = [k + action for k in picked]
    chapter_tab.dirty["events"] = True
    block_now()
    show_selected(picked)

def problem_with(new):
    """Why these lines cannot go in the current block, or None."""
    in_group = chapter_tab.lines[chapter_tab.span[1]].strip().startswith("UNIT")
    targets = endings.jump_targets(chapter_tab.lines + new)
    for x in new:
        t = x.split(";")[0].strip()
        if t in targets and not in_group:
            continue
        if re.match(r"(END\d|END_DEFINITION\w*|UNIT$)\b", t) or re.match(r"(_\w+|ExtraGroup\w+|PlaceEvent\w+)$", t):
            return f"'{t}' marks the start or end of a block, so it cannot be typed here."
        if in_group and t and not re.match(chapter_tab.UNIT, t):
            return "A unit group can only hold complete UNIT lines."
    return None

def put_lines(a, z, new):
    """Replace lines a to z, refusing anything that would not fit."""
    problem = problem_with(new)
    if problem:
        messagebox.showerror("Cannot use that", problem)
        return False
    old, before = chapter_tab.lines[a:z], added_content.room_left()
    chapter_tab.lines[a:z] = new
    block_now()
    if added_content.room_left() < 0 and added_content.room_left() < before:
        chapter_tab.lines[a:a + len(new)] = old
        block_now()
        messagebox.showerror("No room", "The original chapters have no room for that many steps.")
        return False
    chapter_tab.dirty["events"] = True
    return True

def indented(text):
    return ["          " + x.rstrip() if x.strip() else "" for x in textwrap.dedent(text).split("\n")]

def copy_steps(_=None):
    picked = chapter_tab.steps.curselection()
    if picked:
        core.root.clipboard_clear()
        core.root.clipboard_append("\n".join(chapter_tab.lines[chapter_tab.span[0] + k].strip() for k in picked))
    return "break"

def cut_steps(_=None):
    copy_steps()
    change("delete")
    return "break"

def paste_steps(_=None):
    if not chapter_tab.span[1]:
        return "break"
    try:
        new = indented(core.root.clipboard_get().rstrip("\n"))
    except tk.TclError:
        return "break"
    picked = chapter_tab.steps.curselection()
    at = chapter_tab.span[0] + (picked[-1] + 1 if picked else chapter_tab.span[1] - chapter_tab.span[0])
    if put_lines(at, at, new):
        show_selected(list(range(at - chapter_tab.span[0], at - chapter_tab.span[0] + len(new))))
    return "break"

def edit_as_text():
    if not chapter_tab.span[1]:
        return
    name = chapter_tab.titles.get(chapter_tab.block_box.get())
    old = textwrap.dedent("\n".join(chapter_tab.lines[chapter_tab.span[0]:chapter_tab.span[1]]))
    win = core.window("Edit " + chapter_tab.block_box.get())
    bar_ = ttk.Frame(win, padding=6)
    bar_.pack(side="bottom", fill="x")
    box = tk.Text(win, width=90, height=32, undo=True, wrap="none", font=("Consolas", 11),
                  bg=chapter_tab.steps.cget("bg"), fg=chapter_tab.steps.cget("fg"), insertbackground=chapter_tab.steps.cget("fg"))
    core.scrolled(box)
    box.insert("1.0", old)
    box.edit_reset()

    def apply():
        new = box.get("1.0", "end-1c")
        if new != old:
            chapter_tab.span[:] = chapter_tab.blocks[name]
            if not put_lines(chapter_tab.span[0], chapter_tab.span[1], indented(new)):
                return
            chapter_tab.refresh()
        win.destroy()
    ttk.Button(bar_, text="Apply", command=apply).pack(side="left")
    ttk.Button(bar_, text="Cancel", command=win.destroy).pack(side="left", padx=6)
    win.transient(core.root)
    win.grab_set()

for sequence, handler in (("<Delete>", lambda e: change("delete")), ("<BackSpace>", lambda e: change("delete")),
                          ("<Control-c>", copy_steps), ("<Control-x>", cut_steps), ("<Control-v>", paste_steps),
                          ("<Control-a>", lambda e: chapter_tab.steps.selection_set(0, "end"))):
    chapter_tab.steps.bind(sequence, handler)
chapter_tab.steps.bind("<Button-1>", lambda e: chapter_tab.steps.focus_set(), add="+")

def save_events():
    if not chapter_tab.lines:
        return
    path = chapter_tab.files[chapter_tab.chapter[0]]
    name = chapter_tab.titles.get(chapter_tab.block_box.get())
    objective_tab.sync_rout()
    people_tab.backup(path)
    main_, added = added_content.split_extra(chapter_tab.lines)
    path.write_text("\n".join(main_), encoding="utf-8")
    if any(l.strip() for l in added) or added_content.extra_file("Units").exists():
        added_content.write_extra("Units", added)
    chapter_tab.dirty["events"] = False
    chapter_tab.scan()
    chapter_tab.show_blocks(name)

def follow(_=None):
    """Open the unit group or conversation a step refers to; otherwise edit it."""
    i = index()
    if i is None:
        return
    target = chapter_tab.target_of(chapter_tab.lines[chapter_tab.span[0] + i])
    if not target:
        edit()
    elif target[0] == "units":
        chapter_tab.wanted[0] = target[1]  # show_tab opens it once the tab has changed
        chapter_tab.subtabs.select(0)
    else:
        talk_tab.talk_box.set(target[1])
        chapter_tab.subtabs.select(2)
        talk_tab.show_talk()

chapter_tab.steps.bind("<Double-Button-1>", follow)
core.tabs.bind("<<NotebookTabChanged>>", lambda e: chapter_tab.refresh(index()))
ttk.Label(chapter_tab.side, text="Blue steps open\non double-click.").pack(pady=4)
for text, command in [("Open", follow), ("Edit", edit), ("Add step", lambda: change("add")), ("Delete", lambda: change("delete")),
                      ("Move up", lambda: change(-1)), ("Move down", lambda: change(1)), ("Edit as text", edit_as_text)]:
    ttk.Button(chapter_tab.side, text=text, command=command).pack(fill="x", pady=2)
