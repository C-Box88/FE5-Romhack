"""Character groups."""
from tkinter import ttk
import json
import re
import tkinter as tk
from . import core, people_tab, naming
from ._later import later
# defined further on; only used once the program is running
map_tab = later("map_tab")

# ---- Events ----
# ---- Character groups ----
GROUPS = ["Player characters", "NPCs", "Unique enemies", "Generic enemies", "Dialogue only", "Unused"]

def default_groups():
    sides = {}
    for path in (core.project / "events").glob("Chapter*.event"):
        for who, side_ in re.findall(r"^\s*UNIT\s+(\w+),\s*(\w+)", path.read_text(encoding="utf-8"), re.M):
            sides.setdefault(who, set()).add(side_)
    shown, order = naming.shown_names(), list(core.chars)
    count = list(shown.values())
    cast = order.index("Raydrik") if "Raydrik" in order else 0
    result = {}
    for i, n in enumerate(order):
        seen = sides.get(n, set())
        if re.search("Dialogue|Portrait", n):
            group = "Dialogue only"
        elif "Player" in seen or i < cast and n not in ("Dalsin", "Conomor", "CedChp23") or i >= 342:
            group = "Player characters"
        elif "Enemy" in seen:
            group = "Generic enemies" if count.count(shown.get(n)) > 1 or n[-1].isdigit() else "Unique enemies"
        else:
            group = "NPCs" if "NPC" in seen else "Unused"
        result[n] = group
    return result

# older versions let the mouse wheel over the Group box move a character by accident
if not core.cfg.get("lord_group_fixed"):
    if core.cfg.get("groups", {}).get("Leif") == "NPCs":
        del core.cfg["groups"]["Leif"]
    core.cfg["lord_group_fixed"] = True
    core.CONFIG.write_text(json.dumps(core.cfg))

placed = {}  # each character's group, including ones the search is hiding

def apply_search(*_):
    """Show only the characters whose name or ID begins with the typed text, and their groups."""
    tree = people_tab.tree
    typed = search_var.get().strip().lower()
    shown = naming.shown_names() if typed else {}
    at = 0
    for group in GROUPS:
        iid = "group:" + group
        found = [n for n in core.chars if placed.get(n) == group
                 and (n.lower().startswith(typed) or shown.get(n, "").lower().startswith(typed))]
        tree.set_children(iid, *found)  # the rest are only hidden
        if found or not typed:
            tree.move(iid, "", at)
            at += 1
        else:
            tree.detach(iid)
        tree.item(iid, text=f"{group} ({len(found)})")

def regroup():
    result = default_groups()
    result.update({k: v for k, v in core.cfg.get("groups", {}).items() if k in result})
    for group in GROUPS:
        iid = "group:" + group
        if not people_tab.tree.exists(iid):
            people_tab.tree.insert("", "end", iid=iid, open=group == GROUPS[0], tags="header")
    placed.clear()
    placed.update(result)
    apply_search()

# ---- Search ----
search_var = tk.StringVar()
search_bar = ttk.Frame(people_tab.holder, padding=(4, 4))
search_bar.pack(side="top", fill="x", before=people_tab.tree)
ttk.Label(search_bar, text="Search").pack(side="left", padx=(0, 6))
search_entry = ttk.Entry(search_bar, textvariable=search_var)
search_entry.pack(side="left", fill="x", expand=True)
search_entry.bind("<Escape>", lambda e: search_var.set(""))
search_var.trace_add("write", apply_search)

group_var = tk.StringVar()
group_box = ttk.Combobox(people_tab.cbar, textvariable=group_var, values=GROUPS, state="readonly", width=18)

def set_group(name, group):
    """Put a character in a group by hand, or back in its automatic one (group None)."""
    if group:
        core.cfg.setdefault("groups", {})[name] = group
    else:
        core.cfg.get("groups", {}).pop(name, None)
    core.CONFIG.write_text(json.dumps(core.cfg))
    regroup()
    if people_tab.tree.parent(name):  # not hidden by the search
        people_tab.tree.see(name)
    group_var.set(placed[name])
    if hasattr(map_tab, "who_box_"):
        map_tab.who_box_.config(values=map_tab.names_of_type())

def move_group(_=None):
    if people_tab.current[0] and group_var.get() in GROUPS:
        set_group(people_tab.current[0], group_var.get())

def group_menu(event):
    name = people_tab.tree.identify_row(event.y)
    if not name or name.startswith("group:"):
        return
    people_tab.tree.selection_set(name)
    now = people_tab.tree.parent(name)[len("group:"):]
    menu = tk.Menu(people_tab.tree, tearoff=False)
    menu.add_command(label="Move to group:", state="disabled")
    for group in GROUPS:
        menu.add_command(label=("\u2713 " if group == now else "    ") + group,
                         command=lambda g=group: set_group(name, g))
    menu.add_separator()
    menu.add_command(label="    Back to automatic", command=lambda: set_group(name, None))
    menu.tk_popup(event.x_root, event.y_root)

for button in ([2, 3] if core.root.tk.call("tk", "windowingsystem") == "aqua" else [3]):
    people_tab.tree.bind(f"<Button-{button}>", group_menu)
for wheel in ("<MouseWheel>", "<Button-4>", "<Button-5>"):  # scrolling must never regroup anyone
    group_box.bind(wheel, lambda e: "break")

ttk.Label(people_tab.cbar, text="  Move to group").pack(side="left", padx=4)
group_box.pack(side="left")
ttk.Label(people_tab.cbar, text="(or right-click a character)").pack(side="left", padx=4)
group_box.bind("<<ComboboxSelected>>", move_group, add="+")
people_tab.tree.bind("<<TreeviewSelect>>", lambda e: people_tab.current[0] and group_var.set(placed.get(people_tab.current[0], "")), add="+")
regroup()
