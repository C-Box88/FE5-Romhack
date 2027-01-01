"""Replacing characters and in-game names."""
from PIL import Image
from tkinter import filedialog
from tkinter import messagebox
from tkinter import simpledialog
from tkinter import ttk
import csv
import re
import sys
import tkinter as tk
from . import core, people_tab, battle_art, portrait_art
from ._later import later
# defined further on; only used once the program is running
grouping = later("grouping")
talk_tab = later("talk_tab")

# ---- Replace a character ----
name_file = core.project / "text_menus/UnitNames.asm"
POINTER = r"\.word\s+<>(menutextUnit\w+)"

def shown_names():
    text = name_file.read_text(encoding="utf-8")
    words = dict(re.findall(r'(menutextUnit\w+)\s+\.text\s+"(.*?)(?:\\n)?"', text))
    return {n: portrait_art.from_menu(words.get(label, "")).strip() for n, label in zip(core.chars, re.findall(POINTER, text)[1:])}

def nicks():
    """Map each ID to its in-game name, adding the ID only when several share a name."""
    shown = shown_names()
    seen = list(shown.values())
    return {n: n if not v else v if seen.count(v) == 1 or v == n else f"{v} ({n})" for n, v in shown.items()}

def label_row(name):
    shown = shown_names().get(name, "")
    people_tab.tree.item(name, text=name if shown in ("", name) else f"{shown}  ({name})")

def replace_character(target, shown, model, image, angry=""):
    if shown and (len(shown) > 14 or '"' in shown):
        raise ValueError("The in-game name can be up to 14 characters, without quotes.")
    writes = {}
    if shown == shown_names().get(target):
        shown = ""
    if shown:
        text = name_file.read_text(encoding="utf-8")
        place = list(re.finditer(POINTER, text))
        if len(place) != len(core.chars) + 1:
            raise ValueError("The name list and character table are out of step, so nothing was changed.")
        spot = place[list(core.chars).index(target) + 1]
        # a name the editor already added for this character is rewritten in place
        own = (f"menutextUnitNew{target}Name", f"menutextUnitRep{target}Name")
        label = spot[1] if spot[1] in own else own[1]
        written = portrait_art.to_menu(shown)
        line = f'\t\t{label}\n\t\t\t.text "{written + " " * (len(written) % 2)}\\n"'
        text = text[:spot.start(1)] + label + text[spot.end(1):]
        existing = re.compile(rf'\t\t{label}\n\t\t\t\.text "(.*?)(?:\\n)?"')
        old = existing.search(text)
        size = len(written) + len(written) % 2
        portrait_art.check_room(size - len(old[1]) if old else size + 2)  # only the extra bytes
        if old:
            text = existing.sub(lambda m: line, text)
        else:
            text = portrait_art.insert(text, ".endsection UnitNameTextSection", line + "\n")
        writes[name_file] = text
        words = core.project / "text_menus/textformatter/TextEntries.txt"
        writes[words] = words.read_text(encoding="utf-8").rstrip("\n") + "\n" + written + "\n"
    if image:
        portrait_art.save_art(core.pid_of(target), *portrait_art.encode(*portrait_art.from_picture(image)))
    if angry:
        portrait_art.save_art(portrait_art.ANGRY[target], *portrait_art.encode(*portrait_art.from_picture(angry)))
    for path, content in writes.items():
        people_tab.backup(path)
        path.write_text(content, encoding="utf-8")
    people_tab.keep()
    if model and model != target:
        col = core.head.index("PortraitID")
        for i in range(1, len(core.head)):
            if i != col:
                core.chars[target][i] = core.chars[model][i]
        if people_tab.current[0] == target:
            for h, value in zip(core.head[1:], core.chars[target][1:]):
                people_tab.fields[h].set(value)
    if model:
        battle_art.copy_looks(model, target)
    people_tab.backup(core.char_file)
    with open(core.char_file, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(core.table)
    core.cache.clear()
    for each in core.chars:
        people_tab.tree.item(each, image=core.face(core.pid_of(each)))
    if shown and place_names():
        check_names()
    label_row(target)
    grouping.regroup()  # the new name may change its group and whether the search shows it
    people_tab.tree.selection_set(target)
    people_tab.tree.see(target)
    people_tab.show()

def replace_dialog(target):
    win = core.window("Replace " + target)
    shown, image = tk.StringVar(value=shown_names().get(target, target)), tk.StringVar()
    model = tk.StringVar(value=target)
    ttk.Label(win, image=core.face(core.pid_of(target), 2)).grid(row=0, column=0, columnspan=2, pady=6)
    ttk.Label(win, text="New in-game name").grid(row=1, column=0, sticky="e", padx=6)
    ttk.Entry(win, textvariable=shown, width=30).grid(row=1, column=1, padx=6)
    ttk.Label(win, text="Take stats from").grid(row=2, column=0, sticky="e", padx=6)
    ttk.Combobox(win, textvariable=model, values=list(core.chars), state="readonly", width=28).grid(row=2, column=1, pady=4)
    ttk.Button(win, text="Choose new portrait image...", command=lambda: image.set(filedialog.askopenfilename(
        parent=win, filetypes=[("Images", "*.png *.bmp *.gif *.jpg")]) or image.get())).grid(row=3, column=0, padx=6)
    ttk.Label(win, textvariable=image, wraplength=250).grid(row=3, column=1)

    angry = tk.StringVar()
    if portrait_art.ANGRY.get(target) in core.portraits:
        ttk.Button(win, text="Choose new angry image...", image=core.face(portrait_art.ANGRY[target]), compound="left",
                   command=lambda: angry.set(filedialog.askopenfilename(parent=win, filetypes=[
                       ("Images", "*.png *.bmp *.gif *.jpg")]) or angry.get())).grid(row=4, column=0, padx=6, pady=4)
        ttk.Label(win, textvariable=angry, wraplength=250).grid(row=4, column=1)

    def ok():
        changed_ = ([core.pid_of(target)] if image.get() else []) + ([portrait_art.ANGRY[target]] if angry.get() else [])
        sharing = list(dict.fromkeys(p for pid in changed_ if pid in core.portraits for p, v in core.portraits.items()
                                     if p not in changed_ and (v[0] == core.portraits[pid][0] or v[1] == core.portraits[pid][1])))
        if sharing and not messagebox.askyesno("Shared art",
                "These portraits share art or colors and will change too:\n" + ", ".join(sharing[:10]) + "\nContinue?", parent=win):
            return
        try:
            replace_character(target, shown.get().strip(), model.get(), image.get(), angry.get())
        except Exception as error:
            messagebox.showerror("Not replaced", str(error), parent=win)
        else:
            win.destroy()
    ttk.Button(win, text="Replace", command=ok).grid(row=5, column=0, columnspan=2, pady=8)

def rename_character():
    """Change only the in-game name; stats, portrait and battle looks stay."""
    target = people_tab.current[0]
    if not target:
        messagebox.showinfo("Rename character", "Select a character first.")
        return
    old = shown_names().get(target, target)
    new = simpledialog.askstring("Rename character", f"New in-game name for {target}:",
                                 initialvalue=old, parent=core.root)
    if new is None or new.strip() in ("", old):
        return
    try:
        replace_character(target, new.strip(), "", "")
    except Exception as error:
        messagebox.showerror("Not renamed", str(error))
        return
    talk_tab.find_speakers()
    battle_art.show_look()

# The map pop-up only draws the first 320 letter tiles. The font builder hands tiles out in the order
# words are listed, so names added here go at the start of the name list.
MAP_TILES = 320
BLOCK = ("//FE5 Studio names", "//FE5 Studio names end")
formatter = core.project / "text_menus/textformatter"

def place_names():
    """Returns True if the word list changed."""
    path = formatter / "TextEntries.txt"
    custom = [m.rstrip() for m in re.findall(r'menutextUnit(?:New|Rep)\w+Name\s+\.text\s+"(.*?)\\n"',
                                             name_file.read_text(encoding="utf-8"))]
    listed = path.read_text(encoding="utf-8").split("\n")
    old = listed[:]
    if BLOCK[0] in listed and BLOCK[1] in listed:
        del listed[listed.index(BLOCK[0]):listed.index(BLOCK[1]) + 1]
    at = next((i for i, l in enumerate(listed) if l.startswith("//NAMES")), None)
    if at is None or not custom:
        return False
    listed[at + 1:at + 1] = [BLOCK[0], *dict.fromkeys(custom), BLOCK[1]]
    if listed == old:
        return False
    people_tab.backup(path)
    path.write_text("\n".join(listed), encoding="utf-8")
    return True

def cut_off(word_list):
    """Unit names that would lose letters in the map pop-up, using the project's own font builder."""
    import runpy
    sys.path.insert(0, str(formatter))
    try:
        tool = runpy.run_path(str(formatter / "MenuTextFormatter.py"), run_name="fe5studio")
    finally:
        sys.path.remove(str(formatter))
    base = Image.open(formatter / "Vanilla.png")
    if base.mode != "P":
        base = tool["convert_image"](base, (120, 40))
    used, table_, at = tool["process_base_files"](base, (formatter / "FixedLayout.txt").read_text(encoding="utf-8").splitlines(), "layout")
    _, table_, _ = tool["process_text_entries"](base, Image.open(formatter / "Font.png"),
        (formatter / "Font.txt").read_text(encoding="utf-8"), word_list.read_text(encoding="utf-8").splitlines(), used, table_, at)
    tile = {v[0].strip('"'): max(tool["c2i"](t[0], base) for t in v[1:]) for v in table_.values()}
    found = set()
    for word in re.findall(r'\.text\s+"(.*?)(?:\\n)?"', name_file.read_text(encoding="utf-8")):
        word = word.rstrip()
        word += " " * (len(word) % 2)
        if any(tile.get(word[i:i + 2], 0) >= MAP_TILES for i in range(0, len(word), 2)):
            found.add(portrait_art.from_menu(word).strip())
    return found

def check_names():
    """Warn about names this editor's changes would cut off on the map."""
    path = formatter / "TextEntries.txt"
    before = path.with_name(path.name + ".original")
    try:
        new = cut_off(path) - (cut_off(before) if before.exists() else set())
    except (Exception, SystemExit) as error:
        messagebox.showwarning("Names not checked", f"The font could not be checked: {error}")
        return
    if new:
        messagebox.showwarning("Cut off on the map", "These names will lose letters in the map pop-up: " +
                               ", ".join(sorted(new)) + ".\nTry a shorter or different spelling for your new names.")

def repair_names():
    text = name_file.read_text(encoding="utf-8")
    fixed, skipped = [], []
    for m in list(re.finditer(r'(menutextUnit(?:New|Rep)\w+Name\s+\.text\s+")(.*?)(\\n")', text)):
        old = m[2].rstrip(" ")
        new = portrait_art.to_menu(old)
        if new == old:
            continue
        padded = new + " " * (len(new) % 2)
        try:
            portrait_art.check_room(len(padded) - len(m[2]))
        except ValueError:
            skipped.append(portrait_art.from_menu(old))
            continue
        text = text.replace(m[0], m[1] + padded + m[3])
        people_tab.backup(name_file)
        name_file.write_text(text, encoding="utf-8")  # so the next room check counts it
        fixed.append(new)
    if fixed:
        words = core.project / "text_menus/textformatter/TextEntries.txt"
        people_tab.backup(words)
        words.write_text(words.read_text(encoding="utf-8").rstrip("\n") + "\n" + "\n".join(fixed) + "\n", encoding="utf-8")
        messagebox.showinfo("Names repaired", "Fixed cut-off wide letters in: " + ", ".join(map(portrait_art.from_menu, fixed)) +
                            ".\nBuild the ROM again to see it.")
    if skipped:
        messagebox.showwarning("Names not repaired", "There is no room to fix: " + ", ".join(skipped) +
                               ".\nUse Replace character to give a shorter name.")

repair_names()
if place_names():
    messagebox.showinfo("Names updated", "Your added names were moved where the map pop-up can draw them.\n"
                        "Build the ROM again to see it.")
    check_names()
for each in core.chars:
    label_row(each)
ttk.Button(people_tab.cbar, text="Rename character", command=rename_character).pack(side="left", padx=(0, 6))
ttk.Button(people_tab.cbar, text="Replace character",
           command=lambda: core.pick(core.chars, lambda n: core.face(core.pid_of(n)), replace_dialog)).pack(side="left", padx=(0, 6))
