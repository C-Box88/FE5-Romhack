"""Chapters tab, items, ranks and step list."""
from tkinter import messagebox
from tkinter import ttk
import json
import re
import tkinter as tk
from . import core, people_tab, stat_totals, naming, endings
from ._later import later
# defined further on; only used once the program is running
talk_tab = later("talk_tab")
map_tab = later("map_tab")
added_content = later("added_content")
flow_tab = later("flow_tab")
step_editor = later("step_editor")
gaiden = later("gaiden")

epage = ttk.Frame(core.tabs, padding=8)
core.tabs.add(epage, text="Chapters")
files = sorted((core.project / "events").glob("Chapter*.event"))

def chapter_title(path):
    label = "dialogue" + path.stem + "Title"
    for d in (core.project / "text_dialogues").glob("*.asm"):
        m = re.search(label + r'\s*\n\s*\.text "((?:[^"\n]|"")*)"', d.read_text(encoding="utf-8"))
        if m:
            return m[1].replace('""', '"')
    return path.stem.replace("Chapter", "Chapter ")

left = ttk.Frame(epage)
left.pack(side="left", fill="y", padx=(0, 8))
chapter_list = tk.Listbox(left, width=32, exportselection=False, activestyle="none")
core.scrolled(chapter_list)
for path in files:
    chapter_list.insert("end", chapter_title(path))
area = ttk.Frame(epage)
area.pack(side="left", fill="both", expand=True)
name_bar = ttk.Frame(area)
name_bar.pack(fill="x", pady=(0, 6))
ttk.Label(name_bar, text="Chapter name").pack(side="left")
chapter_name = tk.StringVar()
name_entry = ttk.Entry(name_bar, textvariable=chapter_name, font=("", 13))
name_entry.pack(side="left", fill="x", expand=True, padx=6)

def title_pattern(path):
    return re.compile("(dialogue" + path.stem + r'Title\s*\n\s*\.text ")((?:[^"\n]|"")*)(")')

def rename_chapter(_=None):
    n = chapter[0]
    new = chapter_name.get().strip()
    if n is None or new == chapter_title(files[n]):
        return
    if not 0 < len(new) <= 37:
        messagebox.showerror("Chapter name", "Use 1 to 37 characters, the length of the longest original.")
        return
    pattern = title_pattern(files[n])
    for d in (core.project / "text_dialogues").glob("*.asm"):
        text = d.read_text(encoding="utf-8")
        if pattern.search(text):
            people_tab.backup(d)
            safe = new.replace('"', '""')
            d.write_text(pattern.sub(lambda m: m[1] + safe + m[3], text), encoding="utf-8")
            chapter_list.delete(n)
            chapter_list.insert(n, new)
            chapter_list.selection_set(n)
            if d == talk_tab.dialogue_file():
                talk_tab.load_dialogue()
            return
    messagebox.showerror("Chapter name", "This chapter has no name entry to change.")

name_entry.bind("<Return>", rename_chapter)
ttk.Button(name_bar, text="Rename", command=rename_chapter).pack(side="left")
subtabs = ttk.Notebook(area)
subtabs.pack(fill="both", expand=True)
pages = {}
for text in ("Units", "Events", "Dialogue"):
    pages[text] = ttk.Frame(subtabs, padding=6)
    subtabs.add(pages[text], text=text)
panel = ttk.Frame(area)  # shared by Units and Events
block_box = ttk.Combobox(panel, state="readonly", width=40)
block_box.pack(anchor="w", pady=4)
side = ttk.Frame(panel, padding=(8, 0))
side.pack(side="right", fill="y")
middle = ttk.Frame(panel)
middle.pack(side="left", fill="both", expand=True)
steps = tk.Listbox(middle, font=("Consolas", 11), exportselection=False, selectmode="extended")
core.scrolled(steps)
core.lists.extend([chapter_list, steps])
chapter, dirty = [None], {"events": False, "dialogue": False}
names = core.cfg.setdefault("names", {})
lines, blocks, span = [], {}, [0, 0]

UNIT = r"UNIT\s+(\w+),\s*(\w+),\s*\[(\d+),\s*(\d+)\],\s*\[(\d+),\s*(\d+)\],\s*(\w+),\s*\[(.*?)\],\s*(\d+)\s*(.*)"
items = [r[0] for r in core.rows(core.project / "tables/ITEMS/ItemData.csv")[1:] if r and r[0]]
titles = {}
item_rows = core.rows(core.project / "tables/ITEMS/ItemData.csv")
item_info = {r[0]: dict(zip(item_rows[0], r)) for r in item_rows[1:] if r and r[0]}
WEAPONS = ("Sword", "Lance", "Axe", "Bow", "Staff", "Fire", "Thunder", "Wind", "Light", "Dark")

def rank_level(text):
    m = re.match(r"Rank([A-E])", text or "")
    return "EDCBA".index(m[1]) + 1 if m else 0

def rank_points(text):
    """Weapon experience for "RankE", "RankD+10", "40" or "None"; each rank is 50 points."""
    m = re.match(r"(?:Rank([A-E]))?\+?(\d*)$", (text or "").strip())
    if not m:
        return 0
    return (1 + 50 * "EDCBA".index(m[1]) if m[1] else 0) + int(m[2] or 0)

def ranks_of(char):
    """Ranks as the game works them out: the class decides which types can be used at all,
    and the character's own experience is added to the class's."""
    base = stat_totals.class_stats.get(char.get("Class"), {})
    have = {}
    for t in WEAPONS:
        start = rank_points(base.get(t + "Rank"))
        total = start + rank_points(char.get(t + "Rank")) if start else 0
        have[t] = min(5, (total + 49) // 50)
    return have

def can_use(item, have):
    info_ = item_info.get(item, {})
    need = rank_level(info_.get("WeaponRank"))  # personal weapon locks count as usable
    kinds = [k for k in (info_.get("Type", "")[4:], info_.get("AlternateType", "")[4:]) if k in have]
    return not need or not kinds or any(have[k] >= need for k in kinds)

def match_item(item, have):
    """The item itself, or a weapon this unit can use that is no stronger in rank; "" if none."""
    if can_use(item, have):
        return item
    info_ = item_info[item]
    own = info_["Type"][4:]
    for kind in [own] + sorted(have, key=have.get, reverse=True):
        cap = min(have.get(kind, 0), rank_level(info_["WeaponRank"]))
        fits = [n for n, i in item_info.items() if i["Type"] == "Type" + kind
                and 0 < rank_level(i["WeaponRank"]) <= cap and i["Cost"] != "0"]
        if fits:
            return max(fits, key=lambda n: rank_level(item_info[n]["WeaponRank"]))
    return ""

def equips(item, have):
    """Is this a weapon or staff that the unit can hold ready?"""
    info_ = item_info.get(item, {})
    kinds = (info_.get("Type", "")[4:], info_.get("AlternateType", "")[4:])
    return can_use(item, have) and any(have.get(k) for k in kinds)

def starting_items(item, have):
    """Items for a new unit, with a weapon it can use first so that it starts equipped."""
    chosen = match_item(item, have) if item in item_info else item
    if equips(chosen, have):
        return [chosen]
    weapon = ""
    for kind in sorted(have, key=have.get, reverse=True):  # its best type, then the basic weapon
        fits = [n for n, i in item_info.items() if i["Type"] == "Type" + kind and 0 < rank_level(i["WeaponRank"]) <= have[kind]]
        if fits:
            weapon = min(fits, key=lambda n: (item_info[n]["Cost"] == "0", rank_level(item_info[n]["WeaponRank"])))
            break
    return [v for v in (weapon, chosen) if v]

own_names_file = core.project / "fe5studio_names.json"
try:
    own_names = json.loads(own_names_file.read_text(encoding="utf-8"))
except (OSError, ValueError):
    own_names = {}

def own_name(label):
    """The name you gave this event or conversation in the current chapter, or None."""
    return own_names.get(f"{files[chapter[0]].stem}/{label}")

def keep_own_names():
    own_names_file.write_text(json.dumps(own_names, indent=1, ensure_ascii=False), encoding="utf-8")

def forget_names(prefix=""):
    """Drop names whose events were removed, so a later event cannot inherit them."""
    gone = [k for k in own_names if k.startswith(prefix)]
    for k in gone:
        del own_names[k]
    if gone:
        keep_own_names()

def title(label, kind):
    if own_name(label):
        return f"{kind}: {own_name(label)}"
    return f"{kind}: " + re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", label.strip("_"))

def pretty(line):
    known = naming.nicks()
    u = re.match(UNIT, line.strip())
    if u:
        return f"{known.get(u[1], u[1])}  |  {u[2]}  |  level {u[9]}  |  tile {u[5]},{u[6]}  |  {u[8] or 'no items'}"
    if line.strip() == "UNIT":
        return ""
    if m := re.match(r"\s*LOAD_GROUP\w*\s+(?:\w+\.)?(\w+)", line):
        if own_name(m[1]):  # a group you renamed
            return f"Units appear: {own_name(m[1])}"
    if shown := endings.plain(line):
        return shown
    m = re.match(r"\s*(SET_MUSIC|PLAY_SOUND_FORCED)\s+(\$\w+)", line)
    if m:
        kind = "Music" if m[1] == "SET_MUSIC" else "Sound"
        return f"{kind}: {names.get(m[1] + m[2], 'unnamed ' + m[2])}"
    if m := re.match(r"\s*(?:DIALOGUE|macroDialogueWithBG) (\w+)(?:\s*,\s*(\d+))?", line):
        on = f" on background {m[2]}" if m[2] else ""
        for key, at in talk_tab.talks.items():
            if talk_tab.words[at].strip() == m[1]:
                return f"Say{on}: {own_name(m[1])}" if own_name(m[1]) else f'Say{on}: "{flow_tab.first_words(key)[:44]}"'
    return re.sub(r"(?<![\w.])[A-Z]\w*", lambda w: known.get(w[0], w[0]), line.strip())

def target_of(line):
    """What a step links to: ("units", group), ("talk", menu entry) or None."""
    text = line.split(";")[0]
    group = re.search(r"(?:Data\.|LOAD_GROUP )(_\w+|ExtraGroup\w+)", text)
    if group and group[1] in blocks and lines[blocks[group[1]][1]].strip().startswith("UNIT"):
        return "units", group[1]
    for label in re.findall(r"\bdialogue\w+", text):
        for key, at in talk_tab.talks.items():
            if talk_tab.words[at].strip() == label:
                return "talk", key
    return None

def refresh(select=None):
    steps.delete(0, "end")
    for line in lines[span[0]:span[1]]:
        steps.insert("end", pretty(line))
        if target_of(line):
            steps.itemconfig("end", fg="#6cb6ff" if core.cfg.get("dark", True) else "#0b57d0")
    if select is not None:
        steps.selection_set(select)
        steps.see(select)

def scan():
    blocks.clear()
    start = None
    targets = endings.jump_targets(lines)
    for i, line in enumerate(lines):
        m = re.match(r"\s*(_\w+|ExtraGroup\w+|PlaceEvent\w+|eventChapter\w+WorldMapEvents)\s*(;.*)?$", line)
        if m and not (start and m[1] in targets):
            start, label = i + 1, m[1]
        elif start and re.match(r"\s*(END\d\b|UNIT\s*(;.*)?$)", line):
            blocks[label] = [start, i]
            start = None

def show_blocks(keep_name=None):
    units = subtabs.index("current") == 0
    titles.clear()
    for name, (a, b) in blocks.items():
        if lines[b].strip().startswith("UNIT") == units:
            titles[title(name, "Units" if units else "Scene")] = name
    order = sorted(titles, key=lambda t: not units and "Opening" not in titles[t])
    block_box.config(values=order)
    chosen = next((t for t, n in titles.items() if n == keep_name), order[0] if order else "")
    block_box.set(chosen)
    load_block()

def load_block(_=None):
    name = titles.get(block_box.get())
    span[:] = blocks[name] if name else [0, 0]
    refresh()

def load_chapter(n):
    chapter[0] = n
    chapter_name.set(chapter_title(files[n]))
    lines[:] = added_content.with_extra(files[n].read_text(encoding="utf-8").split("\n"), "Units")
    dirty.update(events=False, dialogue=False)
    scan()
    talk_tab.load_dialogue()
    show_tab()
    if hasattr(gaiden, "show_state"):
        gaiden.show_state()

def choose_chapter(_=None):
    if not chapter_list.curselection():
        return
    n = chapter_list.curselection()[0]
    if n == chapter[0]:
        return
    if any(dirty.values()):
        answer = messagebox.askyesnocancel("Unsaved changes", "Save this chapter first?")
        if answer is None:
            chapter_list.selection_clear(0, "end")
            chapter_list.selection_set(chapter[0])
            return
        if answer:
            if dirty["events"]:
                step_editor.save_events()
            if dirty["dialogue"]:
                talk_tab.save_dialogue()
    load_chapter(n)

wanted = [None]

def show_tab(_=None):
    current_tab = subtabs.index("current")
    panel.pack_forget()
    if current_tab < 2:
        panel.pack(in_=pages["Units" if current_tab == 0 else "Events"], fill="both", expand=True)
        panel.lift()
        added_content.group_bar.pack_forget()
        added_content.palette_frame.pack_forget()
        if current_tab == 0:
            flow_tab.flow_box.pack_forget()
            if not block_box.winfo_manager():
                block_box.pack(anchor="w", pady=4, before=side)
            added_content.group_bar.pack(anchor="w", before=block_box)
        else:
            block_box.pack_forget()
            flow_tab.flow_box.pack(side="left", fill="y", before=side)
            added_content.palette_frame.pack(in_=flow_tab.flow_box, fill="x")
            added_content.palette_frame.lift()
        show_blocks(wanted[0])
        wanted[0] = None
        if current_tab == 1:
            flow_tab.draw_flow()
    elif current_tab == 2:
        talk_tab.find_speakers()
    elif current_tab == 3:
        map_tab.group_pick.set("")
        map_tab.draw_chapter_map()
