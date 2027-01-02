"""Added unit groups, conversations and the command palette."""
from tkinter import messagebox
from tkinter import ttk
import re
import tkinter as tk
from . import core, people_tab, naming, chapter_tab, talk_tab, endings
from ._later import later
# defined further on; only used once the program is running
unit_info = later("unit_info")
chapter_setup = later("chapter_setup")
step_editor = later("step_editor")

# ---- Extra unit groups and conversations (kept in empty ROM space) ----
MARK = "; ---- added by FE5 Studio ----"

def extra_file(kind):
    return core.project / "custom" / (chapter_tab.files[chapter_tab.chapter[0]].stem + kind + ".asm")

def with_extra(path_lines, kind):
    """A chapter file's lines, followed by the additions kept in their own file."""
    path = extra_file(kind)
    return path_lines + [MARK] + (path.read_text(encoding="utf-8").split("\n") if path.exists() else [])

def write_extra(kind, added):
    folder_ = core.project / "custom"
    folder_.mkdir(exist_ok=True)
    extra_file(kind).write_text("\n".join(added), encoding="utf-8")
    write_installer()

def write_installer():
    folder_ = core.project / "custom"
    includes = "".join(('.enc "DialogueCharacters"\n' if p.name.endswith("Talk.asm") else "") + f'.include "{p.name}"\n'
                       for p in sorted(folder_.glob("Chapter*.asm")))
    for name in ("DeathQuotes.asm", "BattleQuotes.asm", "Escapes.asm"):
        if (folder_ / name).exists():
            includes += f'.include "{name}"\n'
    (folder_ / "_Installer.asm").write_text(includes, encoding="utf-8")
    build_file = core.project / "buildfile.asm"
    text = build_file.read_text(encoding="utf-8")
    if '"custom/_Installer.asm"' not in text:
        people_tab.backup(build_file)
        build_file.write_text(text.rstrip() + '\n\n* = $5C8000\n.logical $398000\n.include "custom/_Installer.asm"\n.here\n', encoding="utf-8")

def split_extra(all_lines):
    at = all_lines.index(MARK) if MARK in all_lines else len(all_lines)
    return all_lines[:at], all_lines[at + 1:]

def room_left():
    """Rough spare bytes for the original chapters' events: about 500 to share."""
    used = 0
    for f in chapter_tab.files:
        saved = f.with_name(f.name + ".original")
        current_ = f == chapter_tab.files[chapter_tab.chapter[0]]
        if not current_ and not saved.exists():
            continue
        def size(text):
            code = [l.split(";")[0].strip() for l in text.split("\n")]
            return sum(28 if l.startswith("macroDialogueWithBG") else 16 if re.match(r"UNIT\s+\w", l) else 2 if l.startswith(".byte [") else 4 for l in code if l and l not in ("YIELD", "WAIT_MOVE")) + sum(
                1 for l in code if l in ("YIELD", "WAIT_MOVE"))
        now = "\n".join(split_extra(chapter_tab.lines)[0]) if current_ else f.read_text(encoding="utf-8")
        used += size(now) - size((saved if saved.exists() else f).read_text(encoding="utf-8"))
    return 500 - used

def scene_names():
    return {chapter_tab.title(n, "Scene"): n for n, (a, b) in chapter_tab.blocks.items() if not chapter_tab.lines[b].strip().startswith("UNIT")}

def add_to_scene(scene, commands):
    chapter_tab.span[:] = chapter_tab.blocks[scene]
    end = endings.safe_spot(chapter_tab.span[1])
    chapter_tab.lines[end:end] = ["          " + c for c in commands]
    chapter_tab.dirty["events"] = True
    step_editor.save_events()

# ---- Unit groups ----
def group_label(name):
    return name if name.startswith("ExtraGroup") else f"event{chapter_tab.files[chapter_tab.chapter[0]].stem}Data.{name}"

def create_group(side_, who, at_start):
    stem = chapter_tab.files[chapter_tab.chapter[0]].stem
    text = chapter_setup.original_text(chapter_tab.files[chapter_tab.chapter[0]])
    model = re.search(rf"(?m)^\s*UNIT\s+\w+,\s*{side_},.*$", text) or re.search(r"(?m)^\s*UNIT\s+\w+,.*$", text)
    u = re.match(chapter_tab.UNIT, model[0].strip())
    n = next(k for k in range(1, 99) if f"ExtraGroup{k}{stem}" not in chapter_tab.blocks)
    name = f"ExtraGroup{n}{stem}"
    rest = u[10] if u[10].startswith(",") else " " + u[10]
    leader = "Leif" if side_ == "Player" else who
    chapter_tab.lines.extend([name, f"          UNIT {who}, {side_}, [5, 5], [5, 5], {leader}, [{', '.join(chapter_tab.starting_items('IronSword', chapter_tab.ranks_of(unit_info.character(who))))}], 1{rest}", "          UNIT", ""])
    chapter_tab.dirty["events"] = True
    chapter_tab.scan()
    opening = "_OpeningEvent" if "_OpeningEvent" in chapter_tab.blocks else None
    if at_start and opening:
        add_to_scene(opening, [f"LOAD_GROUP {name}", "WAIT_MOVE", "YIELD"])
    else:
        step_editor.save_events()
    chapter_tab.show_blocks(name)

def new_group():
    win = core.window("New unit group")
    side_, who, start = tk.StringVar(value="Enemy"), tk.StringVar(), tk.BooleanVar(value=True)
    known = naming.nicks()
    ids = {v: k for k, v in known.items()}
    for row_, (label, var, values) in enumerate((("Side", side_, ["Player", "Enemy", "NPC"]), ("First unit", who, sorted(ids)))):
        ttk.Label(win, text=label).grid(row=row_, column=0, sticky="e", padx=6, pady=4)
        ttk.Combobox(win, textvariable=var, values=values, state="readonly", width=28).grid(row=row_, column=1, padx=6)
    ttk.Checkbutton(win, text="Appears when the chapter starts", variable=start).grid(row=2, column=1, sticky="w", pady=4)

    def ok():
        if who.get() not in ids:
            messagebox.showinfo("New group", "Choose the first unit.", parent=win)
            return
        win.destroy()
        create_group(side_.get(), ids[who.get()], start.get())
    ttk.Button(win, text="Create", command=ok).grid(row=3, column=0, columnspan=2, pady=8)

def delete_group():
    name = chapter_tab.titles.get(chapter_tab.block_box.get())
    if not name or not messagebox.askyesno("Delete group", f"Delete {chapter_tab.block_box.get()} and the steps that make it appear?"):
        return
    a, b = chapter_tab.blocks[name]
    if name.startswith("ExtraGroup"):
        del chapter_tab.lines[a - 1:b + 1]
    else:  # the game's own groups must keep their name, so they are emptied
        del chapter_tab.lines[a:b]
    if name.startswith("ExtraGroup"):
        chapter_tab.forget_names(f"{chapter_tab.files[chapter_tab.chapter[0]].stem}/{name}")
    reference = re.compile(rf"LOAD_?\w*\s+{re.escape(group_label(name))}\b")
    chapter_tab.lines[:] = [l for l in chapter_tab.lines if not reference.search(l)]
    chapter_tab.dirty["events"] = True
    step_editor.save_events()

group_bar = ttk.Frame(chapter_tab.panel)
ttk.Button(group_bar, text="New group...", command=new_group).pack(side="left")
ttk.Button(group_bar, text="Delete group", command=delete_group).pack(side="left", padx=6)

# ---- New conversations ----
def create_talk(scene):
    stem = chapter_tab.files[chapter_tab.chapter[0]].stem
    n = next(k for k in range(1, 99) if not any(w_.strip() == f"dialogue{stem}Custom{k}" for w_ in talk_tab.words))
    label = f"dialogue{stem}Custom{n}"
    talk_tab.words.extend([label, "\t.byte Left_Slot", "\t.word LoadPortrait", "\t.word leif_portrait", "\t.byte $09",
                  '\t.text "..."', "\t.byte WaitForA", "\t.byte EndText", ""])
    write_extra("Talk", split_extra(talk_tab.words)[1])
    talk_tab.index_talks()
    talk_tab.talk_box.config(values=list(talk_tab.talks))
    talk_tab.talk_box.set(next(k for k, at in talk_tab.talks.items() if talk_tab.words[at] == label))
    talk_tab.show_talk()
    if scene:
        add_to_scene(scene, [f"DIALOGUE {label}", "YIELD"])
    return label

def new_talk():
    win = core.window("New conversation")
    names_ = scene_names()
    scene = tk.StringVar(value=next((k for k, v in names_.items() if v == "_OpeningEvent"), "(none)"))
    ttk.Label(win, text="Play it at the end of").grid(row=0, column=0, padx=8, pady=8)
    ttk.Combobox(win, textvariable=scene, values=["(none)"] + list(names_), state="readonly", width=34).grid(row=0, column=1, padx=8)

    def ok():
        chosen = names_.get(scene.get())
        win.destroy()
        create_talk(chosen)
    ttk.Button(win, text="Create", command=ok).grid(row=1, column=0, columnspan=2, pady=8)

ttk.Button(talk_tab.top, text="Add dialogue...", command=new_talk).pack(side="left", padx=8)

# ---- Command palette ----
def talk_labels():
    return {k: talk_tab.words[at].strip() for k, at in talk_tab.talks.items()}

def group_labels():
    return {chapter_tab.title(n, "Units"): group_label(n) for n, (a, b) in chapter_tab.blocks.items() if chapter_tab.lines[b].strip().startswith("UNIT")}

def people():
    return {v: k for k, v in naming.nicks().items()}

def codes(command):
    found = {c for f in chapter_tab.files for c in re.findall(command + r"\s+(\$\w+)", f.read_text(encoding="utf-8"))}
    return {chapter_tab.names.get(command + c, c): c for c in sorted(found)}

def number(default):
    return str(default)

# name: (what it does, [(field, choices or default)], lines to insert)
COMMANDS = {
    "Show conversation": ("Plays a conversation.", [("talk", talk_labels)], ["DIALOGUE {talk}", "YIELD"]),
    "Units appear": ("A unit group arrives.", [("group", group_labels)], ["LOAD_GROUP {group}", "WAIT_MOVE", "YIELD"]),
    "Move unit": ("A unit walks to a tile.", [("who", people), ("x", "5"), ("y", "5")], ["MOVE_CHAR {who}, [{x}, {y}], 1", "WAIT_MOVE", "YIELD"]),
    "Remove unit": ("A unit leaves the map.", [("who", people)], ["macroASMCRemoveUnit {who}", "WAIT_MOVE", "YIELD"]),
    "Move camera": ("Scrolls the view to a tile.", [("x", "0"), ("y", "0")], ["SCROLL_CAMERA_COORDS [{x}, {y}], 4", "YIELD"]),
    "Pause": ("Waits. 60 is about a second.", [("length", "60")], ["PAUSE_SKIPPABLE {length}", "YIELD"]),
    "Play music": ("Changes the song.", [("song", lambda: codes("SET_MUSIC"))], ["SET_MUSIC {song}", "YIELD"]),
    "Play sound": ("Plays a sound effect.", [("sound", lambda: codes("PLAY_SOUND_FORCED"))], ["PLAY_SOUND_FORCED {sound}", "YIELD"]),
    "Fade out": ("Screen fades to black.", [], ["FADE_OUT $02", "YIELD"]),
    "Fade in": ("Screen fades back.", [], ["FADE_IN 2", "YIELD"]),
    "Unit gives chase": ("A unit starts pursuing.", [("who", people)], ["macroSetCharacterAI {who}, [ActionAI_IgnoreNone, $00, MovementAI_Pursue, $00]"]),
    endings.SCENE: ("A conversation over a background picture, for endings.", [], []),
}

def insert_command(name, position):
    help_, fields_, template = COMMANDS[name]
    if not chapter_tab.span[1]:
        return
    if name == endings.SCENE:
        return endings.scene_dialog(position)

    def put(values):
        new = [t.format(**values) for t in template]
        if room_left() < 4 * len(new):
            messagebox.showerror("No room", "The original chapters have no room for more steps. Delete some first.")
            return
        at = endings.safe_spot(chapter_tab.span[0] + min(position, chapter_tab.span[1] - chapter_tab.span[0]))
        chapter_tab.lines[at:at] = ["          " + t for t in new]
        chapter_tab.dirty["events"] = True
        step_editor.save_events()
    if name == "Move camera":  # pick the view on the map instead of typing numbers
        return step_editor.pick_view(0, 0, step_editor.CAMERA_OFFSET["SCROLL_CAMERA_COORDS"],
                                     lambda x, y: put({"x": x, "y": y}))
    if not fields_:
        return put({})
    win = core.window(name)
    held = {}
    for row_, (key, source) in enumerate(fields_):
        options = source() if callable(source) else None
        var = tk.StringVar(value=next(iter(options), "") if options is not None else source)
        ttk.Label(win, text=key).grid(row=row_, column=0, sticky="e", padx=6, pady=4)
        if options is None:
            ttk.Entry(win, textvariable=var, width=8).grid(row=row_, column=1, sticky="w", padx=6)
        else:
            ttk.Combobox(win, textvariable=var, values=list(options), state="readonly", width=34).grid(row=row_, column=1, padx=6)
        held[key] = (var, options)

    def ok():
        values = {}
        for key, (var, options) in held.items():
            v = var.get()
            if (options is not None and v not in options) or (options is None and not v.isdigit()):
                messagebox.showerror(name, f"Check the {key} field.", parent=win)
                return
            values[key] = options[v] if options is not None else v
        win.destroy()
        put(values)
    ttk.Button(win, text="Add", command=ok).grid(row=len(fields_), column=0, columnspan=2, pady=8)

palette_frame = ttk.Frame(chapter_tab.panel, padding=(0, 4))
ttk.Label(palette_frame, text="Drag a command onto the steps").pack()
palette = tk.Listbox(palette_frame, width=30, height=len(COMMANDS), exportselection=False)
palette.pack()
palette.insert("end", *COMMANDS)
core.lists.append(palette)
palette_help = ttk.Label(palette_frame, wraplength=260)
palette_help.pack(pady=6)

held_command = [None]
drag_tag = tk.Label(core.root, bg="#4a6fa5", fg="white", padx=6, pady=2)
drop_mark = tk.Frame(chapter_tab.steps, bg="#facc15", height=3)

def drop_position(event):
    """Where in the step list the pointer is, or None when it is elsewhere."""
    if core.root.winfo_containing(event.x_root, event.y_root) not in (chapter_tab.steps, drop_mark):
        return None
    y = event.y_root - chapter_tab.steps.winfo_rooty()
    at = chapter_tab.steps.nearest(y)
    box_ = chapter_tab.steps.bbox(at)
    return at + (1 if box_ and y > box_[1] + box_[3] / 2 else 0)

def palette_pick(event):
    k = palette.nearest(event.y)
    held_command[0] = palette.get(k)
    palette.selection_clear(0, "end")
    palette.selection_set(k)
    palette_help.config(text=COMMANDS[held_command[0]][0])
    return "break"

def palette_drag(event):
    if held_command[0]:
        drag_tag.config(text=held_command[0])
        drag_tag.place(x=event.x_root - core.root.winfo_rootx() + 14, y=event.y_root - core.root.winfo_rooty() + 10)
        drag_tag.lift()
        at = drop_position(event)
        if at is None:
            drop_mark.place_forget()
        else:
            last = chapter_tab.steps.bbox(min(at, chapter_tab.steps.size() - 1)) if chapter_tab.steps.size() else None
            y = 0 if not last else last[1] + (last[3] if at >= chapter_tab.steps.size() else 0)
            drop_mark.place(x=0, y=y, relwidth=1)
    return "break"

def palette_drop(event):
    name, held_command[0] = held_command[0], None
    at = drop_position(event)
    drag_tag.place_forget()
    drop_mark.place_forget()
    if name and at is not None:
        insert_command(name, at)
    return "break"

palette.bind("<ButtonPress-1>", palette_pick)
palette.bind("<B1-Motion>", palette_drag)
palette.bind("<ButtonRelease-1>", palette_drop)
palette.bind("<B1-Leave>", lambda e: "break")  # stops the list scrolling and reselecting
